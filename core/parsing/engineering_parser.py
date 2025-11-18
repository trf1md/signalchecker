# prueba_mejora/core/parsing/engineering_parser.py
from __future__ import annotations

from typing import Dict, Tuple, Optional
import lxml.etree as lx

from core.models import Signal
from core.normalize.bmk import normalize_bmk, parent_modification
from core.normalize.module_id import module_from_signal_text
from core.normalize.channel import normalize_channel
from core.normalize.comments import clean_comment
from core.parsing.preprocess import create_dictionaries


def parse_engineering_data(xml_path: str) -> Dict[str, Signal]:
    """
    Lee Engineering_Data (ya reformateado sin namespace) y devuelve dict[key -> Signal].
    Replica la lógica del proyecto antiguo (engineeringLogicExtraction), pero:
      - Sin efectos laterales (no se borra el XML).
      - Reutilizando funciones de normalización.
      - Sin variables globales.
    """
    tree = lx.parse(xml_path)
    root = tree.getroot()

    # Índices auxiliares
    class_table_map = _build_class_table_map(root)
    digital_input_data, digital_output_data, digital_io_data = create_dictionaries(xml_path)

    eng_by_name: Dict[str, Signal] = {}
    eng_by_guid: Dict[str, Signal] = {}

    for node in root.findall("EngineeringLogic"):
        name_el = node.find("Name")
        guid_el = node.find("Guid")
        parent_el = node.find("ParentGuid")

        signal_bmk = name_el.text if name_el is not None else None
        guid = guid_el.text if guid_el is not None else None
        parent = parent_el.text if parent_el is not None else None

        if not signal_bmk or "=" not in signal_bmk:
            continue

        # Tipo DI/DO según presencia del GUID en los diccionarios
        type_value: Optional[str] = None
        if guid:
            if guid in digital_input_data:
                type_value = "DI"
            elif guid in digital_output_data:
                type_value = "DO"

        # Canal desde DigitalIoData → normalizado
        channel: Optional[str] = None
        if guid and guid in digital_io_data:
            channel = normalize_channel(digital_io_data[guid])

        # Normalización de BMK
        signal_bmk_norm = normalize_bmk(signal_bmk)

        # Determinar módulo y BMK del padre
        has_space = " " in signal_bmk_norm
        special_skip = any(k in signal_bmk_norm for k in ["_OUT D", "_0V (IMM)"])

        if has_space and not special_skip:
            first_token = signal_bmk_norm.split(" ")[0]
            # Módulo inferido por texto + por ancestro
            module = _module_from_signal(signal_bmk_norm, first_token, eng_by_name)
            _, bmk = _parent_module_bmk_extraction(
                root, parent, signal_bmk_norm, class_table_map, eng_by_name
            )
            key_name = first_token  # como en el código antiguo
        else:
            module, bmk = _parent_module_bmk_extraction(
                root, parent, signal_bmk_norm, class_table_map, eng_by_name
            )
            key_name = signal_bmk_norm

        # Ajuste del BMK según módulo (EtherCAT, etc.)
        bmk = parent_modification(module, bmk)

        sig = Signal(
            name=key_name,
            bmk=bmk,
            module=module,
            typec=type_value,
            channel=channel,
            comment=None,
            source="engineering",
        )

        eng_by_name[key_name] = sig
        if guid:
            eng_by_guid[guid] = sig

    # Extraer comentarios (_Lng_*) y asignarlos por GUID
    _attach_lng_descriptions(root, eng_by_guid)

    return eng_by_name


# ---------- Helpers (equivalen a funciones del proyecto antiguo, pero limpias) ----------

def _build_class_table_map(root: lx._Element) -> Dict[str, str]:
    """
    class_guid -> class_name (sin sufijo 'Data' y quedándonos con el último segmento tras '.')
    """
    out: Dict[str, str] = {}
    for class_table in root.findall("ClassTable"):
        name_el = class_table.find("ClassName")
        guid_el = class_table.find("ClassGuid")
        if name_el is None or guid_el is None:
            continue
        cls_name = name_el.text or ""
        cls_guid = guid_el.text or ""
        pretty = cls_name.split(".")[-1].replace("Data", "") if cls_name else ""
        if cls_guid:
            out[cls_guid] = pretty
    return out


def _module_from_signal(signal_text: str, signal_bmk_module: str, known_eng: Dict[str, Signal]) -> Optional[str]:
    """
    Lógica de moduleModification antigua, simplificada:
      - Buscar en tabla MODULE_MAP (por texto).
      - Si no, mirar si 'signal_bmk_module' ya fue resuelto en known_eng y reutilizar su módulo.
      - Si no, fallback: último token entre paréntesis si existe.
    """
    # 1) Mapeo directo por texto
    mod = module_from_signal_text(signal_text, fallback=None)
    if mod:
        return mod

    # 2) Reutilizar módulo ya resuelto de otra señal con el mismo prefijo
    if signal_bmk_module in known_eng and known_eng[signal_bmk_module].module:
        return known_eng[signal_bmk_module].module

    # 3) Fallback: patrón "(XXXX)" → XXXX
    if "(" in signal_text and ")" in signal_text:
        try:
            inside = signal_text.split("(", 1)[1].split(")", 1)[0]
            return inside
        except Exception:
            pass

    # 4) Sin info
    return None


def _parent_module_bmk_extraction(
    root: lx._Element,
    parent_guid: Optional[str],
    current_signal_name: str,
    class_table_map: Dict[str, str],
    known_eng: Dict[str, Signal],
) -> Tuple[Optional[str], Optional[str]]:
    """
    Equivalente a parentModuleBMKExtraction del proyecto antiguo.
    Regresa (module, bmk) para la señal actual basándose en su padre en EngineeringLogic.
    """
    module = None
    bmk = None
    name_module_search = current_signal_name

    if not parent_guid:
        return module, name_module_search  # sin padre: usar el propio nombre como BMK

    for finding in root.findall("EngineeringLogic"):
        guid_el = finding.find("Guid")
        if guid_el is None:
            continue
        if guid_el.text != parent_guid:
            continue

        parent_name_el = finding.find("Name")
        class_guid_el = finding.find("ClassGuid")

        parent_name = parent_name_el.text if parent_name_el is not None else None

        if parent_name and " " in parent_name:
            parent_name_norm = normalize_bmk(parent_name)
            parent_first = parent_name_norm.split(" ")[0]
            module = _module_from_signal(parent_name_norm, parent_first, known_eng)

            # Caso especial Port D/Port B (como en el código antiguo)
            if any(k in parent_name_norm for k in ["Port D", "Port B"]):
                # Si el hijo tiene espacio, BMK = primer token del hijo; si no, todo el hijo
                if " " in name_module_search:
                    bmk = name_module_search.split(" ")[0]
                else:
                    bmk = name_module_search
            else:
                bmk = parent_first
        else:
            # Sin espacio: deducir por class_guid
            class_guid = class_guid_el.text if class_guid_el is not None else ""
            module = class_table_map.get(class_guid, "") if class_guid else ""
            bmk = name_module_search

        break

    return module, bmk


def _attach_lng_descriptions(root: lx._Element, eng_by_guid: Dict[str, Signal]) -> None:
    """
    Emula lngDescriptionExtraction: para cada GUID en DigitalIoData->_Lng_Description
    busca _Lng_EngineeringLogic y toma 'en_US' (si existe).
    """
    for guid, sig in eng_by_guid.items():
        # DigitalIoData[Guid='...']/_Lng_Description -> GUID de lng
        digital_io_node = root.find(f".//DigitalIoData[Guid='{guid}']")
        if digital_io_node is None:
            continue
        lng_desc_el = digital_io_node.find("_Lng_Description")
        if lng_desc_el is None or lng_desc_el.text is None:
            continue

        lng_guid = lng_desc_el.text
        lng_eng_logic = root.find(f".//_Lng_EngineeringLogic[Guid='{lng_guid}']")
        if lng_eng_logic is None:
            continue

        en_us = lng_eng_logic.find("en_US")
        if en_us is not None and en_us.text:
            # dataclass es frozen, así que creamos una copia con el comment
            updated = Signal(
                name=sig.name,
                bmk=sig.bmk,
                module=sig.module,
                typec=sig.typec,
                channel=sig.channel,
                comment=clean_comment(en_us.text),
                source=sig.source,
            )
            eng_by_guid[guid] = updated  # actualizar en el índice
