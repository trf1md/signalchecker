# prueba_mejora/core/parsing/preprocess.py
from __future__ import annotations

from pathlib import Path
import re
import xml.etree.ElementTree as ET
from typing import Tuple, Dict


# Patrón robusto: <OpConData xmlns="Bosch.OpCon.Data"> con posibles espacios y comillas
_OPCONDATA_NAMESPACE_RE = re.compile(
    r'<\s*OpConData\s+xmlns\s*=\s*["\']Bosch\.OpCon\.Data["\']\s*>'
)


def reformat_xml(xml_path: str, out_dir: str) -> str:
    """
    Quita el namespace de <OpConData> y escribe un *_reformat.xml en out_dir.
    NO borra el archivo original.

    Args:
        xml_path: ruta al Engineering_Data.xml original.
        out_dir:  carpeta de salida para el archivo reformateado.

    Returns:
        Ruta (str) del archivo *_reformat.xml generado.
    """
    p_in = Path(xml_path)
    if not p_in.exists() or not p_in.is_file():
        raise FileNotFoundError(f"Engineering XML no encontrado: {p_in}")

    out_dir_p = Path(out_dir)
    out_dir_p.mkdir(parents=True, exist_ok=True)
    p_out = out_dir_p / f"{p_in.stem}_reformat.xml"

    text = p_in.read_text(encoding="utf-8")

    # Sustitución segura del namespace en OpConData (solo el tag de apertura)
    new_text = _OPCONDATA_NAMESPACE_RE.sub("<OpConData>", text)

    p_out.write_text(new_text, encoding="utf-8")
    return str(p_out)


def _strip_ns(tag: str) -> str:
    """Devuelve el nombre local del tag sin namespace, e.g. '{ns}Tag' -> 'Tag'."""
    if "}" in tag:
        return tag.split("}", 1)[1]
    return tag


def create_dictionaries(xml_path: str) -> Tuple[Dict[str, ET.Element], Dict[str, ET.Element], Dict[str, str]]:
    """
    Construye los diccionarios a partir del Engineering_Data *_reformat.xml
    (o del original si ya no tiene namespace). Equivale a tu createDictionaries() antigua,
    pero tolerante a namespaces.

    Returns:
        (digital_input_data, digital_output_data, digital_io_data)
        - digital_input_data:  dict[guid] -> Element (DigitalInputData)
        - digital_output_data: dict[guid] -> Element (DigitalOutputData)
        - digital_io_data:     dict[guid] -> key_name (str)
    """
    p = Path(xml_path)
    if not p.exists() or not p.is_file():
        raise FileNotFoundError(f"XML para diccionarios no encontrado: {p}")

    tree = ET.parse(str(p))
    root = tree.getroot()

    digital_input_data: Dict[str, ET.Element] = {}
    digital_output_data: Dict[str, ET.Element] = {}
    digital_io_data: Dict[str, str] = {}

    for child in list(root):
        tag = _strip_ns(child.tag)

        if tag == "DigitalInputData":
            guid_el = child.find("Guid")
            guid = guid_el.text if guid_el is not None else None
            if guid:
                digital_input_data[guid] = child

        elif tag == "DigitalOutputData":
            guid_el = child.find("Guid")
            guid = guid_el.text if guid_el is not None else None
            if guid:
                digital_output_data[guid] = child

        elif tag == "DigitalIoData":
            guid_el = child.find("Guid")
            guid = guid_el.text if guid_el is not None else None
            if guid:
                key_el = child.find("KeyName")
                key_name = key_el.text if key_el is not None else None
                if key_name is not None:
                    digital_io_data[guid] = key_name

    return digital_input_data, digital_output_data, digital_io_data
