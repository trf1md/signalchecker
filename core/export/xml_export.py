# prueba_mejora/core/export/xml_export.py
from __future__ import annotations

import xml.etree.ElementTree as ET
from xml.dom import minidom
from typing import List, Optional
from core.models import ComparisonResult, Signal


def _add_if_text(parent: ET.Element, tag: str, value: Optional[str]) -> None:
    """Crea subelemento solo si hay texto útil (ni None ni 'None' ni '')."""
    if value is None:
        return
    s = str(value)
    if not s or s == "None":
        return
    ET.SubElement(parent, tag).text = s


def export_to_xml(results: List[ComparisonResult], out_path: str) -> None:
    """
    Exporta un XML con la misma estructura que exportSignalChecker.py (legacy):
      <Results>
        <Match>
          <Data>
            <EngName>...</EngName> <BMK>...</BMK> <EngModule>...</EngModule> <EngType>...</EngType> <EngChannel>...</EngChannel>
            <!-- (solo campos ENG; el legacy no imprimía los del HW en Match) -->
          </Data>
          ...
        </Match>
        <NotMatch>
          <EngNotMatch>
            <Data>
              <Name>...</Name> <BMK>...</BMK> <Module>...</Module> <Type>...</Type> <Channel>...</Channel>
            </Data>
            ...
          </EngNotMatch>
          <EplanNotMatch>
            <Data>
              <Name>...</Name> <BMK>...</BMK> <Module>...</Module> <Type>...</Type> <Channel>...</Channel>
            </Data>
            ...
          </EplanNotMatch>
        </NotMatch>
        <WrongModule>
          <Data>
            <EngName>...</EngName> ... <EngChannel>...</EngChannel>
            <EplanName>...</EplanName> ... <EplanChannel>...</EplanChannel>
          </Data>
          ...
        </WrongModule>
        <WrongPosition>
          <Data> ... (igual que WrongModule) ... </Data>
        </WrongPosition>
      </Results>
    """
    root = ET.Element("Results")

    # Secciones raíz
    sec_match = ET.SubElement(root, "Match")
    sec_not = ET.SubElement(root, "NotMatch")
    sec_eng_not = ET.SubElement(sec_not, "EngNotMatch")
    sec_hw_not = ET.SubElement(sec_not, "EplanNotMatch")
    sec_wrong_mod = ET.SubElement(root, "WrongModule")
    sec_wrong_pos = ET.SubElement(root, "WrongPosition")

    # Helpers para escribir bloques
    def _write_eng_fields(parent: ET.Element, s: Optional[Signal]) -> None:
        if not s:
            return
        _add_if_text(parent, "EngName", s.name)
        _add_if_text(parent, "EngBMK", s.bmk)
        _add_if_text(parent, "EngModule", s.module)
        _add_if_text(parent, "EngType", s.typec)
        _add_if_text(parent, "EngChannel", s.channel)

    def _write_hw_fields(parent: ET.Element, s: Optional[Signal]) -> None:
        if not s:
            return
        _add_if_text(parent, "EplanName", s.name)
        _add_if_text(parent, "EplanBMK", s.bmk)
        _add_if_text(parent, "EplanModule", s.module)
        _add_if_text(parent, "EplanType", s.typec)
        _add_if_text(parent, "EplanChannel", s.channel)

    def _write_plain_fields(parent: ET.Element, s: Optional[Signal]) -> None:
        if not s:
            return
        _add_if_text(parent, "Name", s.name)
        _add_if_text(parent, "BMK", s.bmk)
        _add_if_text(parent, "Module", s.module)
        _add_if_text(parent, "Type", s.typec)
        _add_if_text(parent, "Channel", s.channel)

    # Iterar resultados y volcar según estado
    for r in results:
        if r.status == "OK":
            # Legacy: en Match solo volcabas la parte ENG
            data = ET.SubElement(sec_match, "Data")
            _write_eng_fields(data, r.eng)

        elif r.status == "WRONG_MODULE":
            data = ET.SubElement(sec_wrong_mod, "Data")
            _write_eng_fields(data, r.eng)
            _write_hw_fields(data, r.hw)

        elif r.status == "WRONG_POSITION":
            data = ET.SubElement(sec_wrong_pos, "Data")
            _write_eng_fields(data, r.eng)
            _write_hw_fields(data, r.hw)

        elif r.status == "MISSING_IN_EPLAN":
            # Falta en HW/Eplan: volcamos la parte ENG en EngNotMatch
            data = ET.SubElement(sec_eng_not, "Data")
            _write_plain_fields(data, r.eng)

        elif r.status == "MISSING_IN_PLC":
            # Falta en ENG/PLC: volcamos la parte HW en EplanNotMatch
            data = ET.SubElement(sec_hw_not, "Data")
            _write_plain_fields(data, r.hw)

        else:
            # Por robustez: si aparece un estado desconocido, lo tratamos como NotMatch sin sub-sección
            data = ET.SubElement(sec_not, "Data")
            _write_plain_fields(data, r.eng or r.hw)

    # Salida bonita
    xml_str = ET.tostring(root, encoding="utf-8", method="xml")
    pretty = minidom.parseString(xml_str).toprettyxml(indent="  ")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(pretty)
