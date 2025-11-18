# prueba_mejora/core/parsing/hardware_parser.py
from __future__ import annotations

from typing import Dict, Optional
import lxml.etree as lx

from core.models import Signal
from core.normalize.bmk import normalize_bmk
from core.normalize.channel import normalize_channel, channel_mod_ep2316
from core.normalize.comments import clean_comment


def parse_hardware_definition(aml_path: str) -> Dict[str, Signal]:
    """
    Lee HardwareDefinition.aml y devuelve dict[key -> Signal].
    Replica la lógica del proyecto antiguo (hardwareDefinitionExtraction) con dos fuentes:
      1) Atributos de InternalElement/ExternalInterface
      2) Enlaces InternalLink (RefPartnerSideA/RefPartnerSideB)
    Después adjunta comentarios.
    """
    tree = lx.parse(aml_path)
    root = tree.getroot()

    signals: Dict[str, Signal] = {}

    _extract_from_internal_elements(root, signals)
    _extract_from_refpartners(root, signals)
    _attach_comments(root, signals)

    print("DEBUG: número señales EPLAN =", len(signals))
    for k, sig in signals.items():
        if "K016" in k:
            print("DEBUG MATCH EPLAN:", k, sig)


    return signals


# ---------- Extracción desde InternalElement (equivalente a dictionaryInternalElementExtraction) ----------

def _extract_from_internal_elements(root: lx._Element, signals: Dict[str, Signal]) -> None:
    for internal_element in root.findall(".//InternalElement"):
        plant_designation_value = None
        location_identifier_value = None
        signal_bmk = None
        bmk = None
        module = None
        type_value = None
        channel: Optional[str] = None

        # BMK base: usar nombre del padre (saltando GenericRack/ObjectName) o el propio nombre
        parent = internal_element.getparent()
        if parent is not None:
            bmk = parent.get("Name")
            while parent is not None and bmk and any(k in bmk for k in ("GenericRack", "ObjectName")):
                parent = parent.getparent()
                bmk = parent.get("Name") if parent is not None else bmk
        else:
            bmk = internal_element.get("Name")

        # Atributos del InternalElement
        for attr in internal_element.findall("Attribute"):
            name = attr.get("Name")
            if not name:
                continue
            val_el = attr.find("Value")
            val = val_el.text.strip() if (val_el is not None and val_el.text) else None
            if not val:
                continue

            if name == "PlantDesignation IEC":
                plant_designation_value = val
            elif name == "LocationIdentifier IEC":
                location_identifier_value = val
            elif name == "TypeIdentifier":
                module = val.replace("OrderNumber:", "")
                # Mapeos especiales antiguos
                if "V00000002_P090C4052" in module:
                    module = "EP2316-0008"
                elif "V00000569_P000BC828" in module:
                    module = "PNOZ m ES EtherCAT"
                elif "ETHERCATPROT" in module:
                    module = "EtherCAT"
            elif name == "DeviceItemType":
                if val == "HeadModule" and plant_designation_value and location_identifier_value:
                    bmk = plant_designation_value + location_identifier_value

        # ExternalInterface: tipo/canal
        for ext_if in internal_element.findall("ExternalInterface"):
            for attr in ext_if.findall("Attribute"):
                aname = attr.get("Name")
                if not aname:
                    continue
                aval_el = attr.find("Value")
                aval = aval_el.text.strip() if (aval_el is not None and aval_el.text) else None
                if not aval:
                    continue

                if aname == "Type":
                    type_value = aval
                elif aname == "IoType":
                    # En el código viejo parecía intención de usar IoType -> typec
                    type_value = type_value or aval
                elif aname == "Number":
                    # En el código viejo había un bug (==). Aquí lo corregimos.
                    channel = aval

        # Ajustes especiales
        if module and "EP2316-0008" in module and channel:
            channel = channel_mod_ep2316(channel)

        if plant_designation_value and location_identifier_value:
            signal_bmk = plant_designation_value + location_identifier_value
            if module and any(k in module for k in ("EL2809 ", "EL2008")) and ("-0015" not in module):
                module = module + "-0015"

            # Normalizaciones de nombre, y filtrado como en el código antiguo
            name_norm = signal_bmk
            # antiguo: si contiene "=", y no contiene "_L1 ", "_L2", "_L3"
            if ("=" in name_norm) and not any(k in name_norm for k in ["_L1 ", "_L2", "_L3"]):
                sig = Signal(
                    name=name_norm,
                    bmk=bmk,
                    module=module,
                    typec=type_value,
                    channel=normalize_channel(channel) if channel else None,
                    comment=None,
                    source="hardware",
                )
                signals[name_norm] = sig


# ---------- Extracción desde InternalLink/RefPartner (equivalente a dictionaryRefPartnerExtraction) ----------

def _extract_from_refpartners(root: lx._Element, signals: Dict[str, Signal]) -> None:
    # Recorremos InternalLink para completar señales
    for ilink in root.findall(".//InternalLink"):
        rp_a = ilink.get("RefPartnerSideA")
        rp_b = ilink.get("RefPartnerSideB")
        if not rp_a and not rp_b:
            continue

        signal_bmk = None
        bmk = None
        module = None
        type_value = None
        channel: Optional[str] = None
        used_id = None

        # Side A: contiene ID y tipo/canal embebido (p.ej. "..._Channel_XX")
        if rp_a:
            # El id usado para localizar el InternalElement
            parts = rp_a.split(":")
            if len(parts) >= 2:
                used_id = parts[0]
                full_type_value = parts[1]
                # Canal desde el sufijo _NN
                last_token = rp_a.split("_")[-1]
                if last_token.isdigit():
                    channel = last_token.zfill(2)
                # Tipo
                if "Channel" in full_type_value:
                    # p.ej "...:DIG_Outputs_Channel_XX" -> "DIG" o similar
                    try:
                        type_value = full_type_value.split("_")[1]
                    except Exception:
                        type_value = full_type_value
                else:
                    type_value = parts[1]

        # Side B: contiene el nombre visible de la señal (con posibles corchetes)
        if rp_b:
            # rp_b: "XXXX:SEÑAL[algo]" -> nos quedamos con la parte tras la 1ª ':'
            signal_bmk = rp_b.split(":", 1)[1] if ":" in rp_b else rp_b
            signal_bmk = signal_bmk.replace("[", "").replace("]", "")
            # recorte de sufijos especiales (como en código antiguo), salvo uno concreto
            endings = (
                "1_14","2_14","3_14","4_14","5_14","6_14","7_14","8_14","9_14",
                "01_1","02_1","03_1","04_1","05_1","06_1","07_1","08_1","09_1"
            )
            if signal_bmk.endswith(endings) and not signal_bmk.endswith("CON602_1"):
                signal_bmk = signal_bmk.split("_")[0]

        if used_id:
            # Localizamos el InternalElement por ID y extraemos módulo y BMK
            for ie in root.findall(".//InternalElement"):
                if ie.attrib.get("ID") != used_id:
                    continue

                # Módulo
                mod_el = ie.find(".//Attribute[@Name='TypeIdentifier']/Value")
                if mod_el is not None and mod_el.text:
                    module = mod_el.text
                    if "OrderNumber:" in module:
                        module = module.replace("OrderNumber:", "")
                    if "V00000002_P090C4052" in module:
                        module = "EP2316-0008"
                    if "V00000569_P000BC828" in module:
                        module = "(PNOZ m ES EtherCAT)"

                # BMK (plant + location)
                bmk_plant = ie.find(".//Attribute[@Name='PlantDesignation IEC']/Value")
                bmk_loc = ie.find(".//Attribute[@Name='LocationIdentifier IEC']/Value")
                if bmk_plant is not None and bmk_plant.text and bmk_loc is not None and bmk_loc.text:
                    bmk = bmk_plant.text + bmk_loc.text

                # ExternalInterface: diagnóstico de entrada → LogicalAddress como canal
                for ext_if in ie.findall(".//ExternalInterface"):
                    diag_name = ext_if.get("Name")
                    if signal_bmk and diag_name == signal_bmk:
                        diag_input = ext_if.find(".//Attribute[@Name='Comment']/Value")
                        if diag_input is not None and diag_input.text and "Diagnose Eingang" in diag_input.text:
                            lad = ext_if.find(".//Attribute[@Name='LogicalAddress']/Value")
                            if lad is not None and lad.text:
                                channel = lad.text.zfill(2)

                # Ajustes módulo y canal como en el código antiguo
                if module:
                    if any(k in module for k in ("EL2809 ", "EL2008")) and "-0015" not in module:
                        module = module + "-0015"
                    elif "EP2316-0008" in module and channel:
                        channel = channel_mod_ep2316(channel)

        # Filtrar y registrar señal
        if signal_bmk and ("=" in signal_bmk) and not any(k in signal_bmk for k in ["_L1 ", "_L2", "_L3"]):
            sig = Signal(
                name=signal_bmk,
                bmk=bmk,
                module=module,
                typec=type_value,
                channel=normalize_channel(channel) if channel else None,
                comment=None,
                source="hardware",
            )
            signals[signal_bmk] = sig


# ---------- Comentarios (equivalente a commentExtraction) ----------

def _attach_comments(root: lx._Element, signals: Dict[str, Signal]) -> None:
    for ie in root.findall(".//InternalElement"):
        for ext_if in ie.findall(".//ExternalInterface"):
            signal_bmk = ext_if.get("Name")
            if signal_bmk in signals:
                cmt = ext_if.find(".//Attribute[@Name='aml-lang=de-DE']/Value")
                if cmt is not None and cmt.text:
                    # sobrescribimos con la versión con comentario
                    base = signals[signal_bmk]
                    signals[signal_bmk] = Signal(
                        name=base.name,
                        bmk=base.bmk,
                        module=base.module,
                        typec=base.typec,
                        channel=base.channel,
                        comment=clean_comment(cmt.text),
                        source=base.source,
                    )
