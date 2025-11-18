# prueba_mejora/core/export/md_report.py
from __future__ import annotations

from typing import List, Optional, Dict
from core.models import ComparisonResult

# Plantillas base
TEMPLATES = {
    "MISSING_IN_PLC":    "PLC: Añadir la señal '{name}' en el lugar '{bmk}' (BMK '{bmk}').",
    "MISSING_IN_EPLAN":  "EPLAN: Añadir la señal '{name}' en el lugar '{bmk}' (BMK '{bmk}').",
    # En WRONG_MODULE queremos pedir cambio en EPLAN para alinearlo con ENG:
    #   'mod_from' = módulo actual en EPLAN (hw)
    #   'mod_to'   = módulo objetivo según ENG
    "WRONG_MODULE":      "EPLAN: Cambiar la señal '{name}' del módulo '{mod_from}' al módulo '{mod_to}' (BMK '{bmk}').",
    # WRONG_POSITION: añadimos detalle si hay canal/tipo en ambos lados.
    "WRONG_POSITION":    "PLC/EPLAN: Revisar canal/tipo de '{name}' (BMK '{bmk}'){details}.",
}

# Prioridad de líneas en el informe (primero lo más crítico a corregir)
PRIORITY = {
    "MISSING_IN_PLC": 0,     # priorizar
    "MISSING_IN_EPLAN": 1,
    "WRONG_MODULE": 2,
    "WRONG_POSITION": 3,
    "OK": 9,                 # no se imprime
}


def _val(s: Optional[str], fallback: str = "?") -> str:
    return s if (s is not None and s != "None" and s != "") else fallback


def _format_wrong_position_details(r: ComparisonResult) -> str:
    e = r.eng
    h = r.hw
    parts = []
    if e and (e.typec or e.channel):
        parts.append(f"ENG={_val(e.typec, '-')}/{_val(e.channel, '-')}")
    if h and (h.typec or h.channel):
        parts.append(f"EPLAN={_val(h.typec, '-')}/{_val(h.channel, '-')}")
    if parts:
        return " — " + ", ".join(parts)
    return ""


def _message_for(r: ComparisonResult) -> Optional[str]:
    if r.status == "OK":
        return None

    name = _val(r.eng.name if (r.eng and r.eng.name) else (r.hw.name if r.hw else None), "?")
    bmk  = _val(r.eng.bmk  if (r.eng and r.eng.bmk)  else (r.hw.bmk  if r.hw else None), "?")

    if r.status == "MISSING_IN_PLC":
        return TEMPLATES["MISSING_IN_PLC"].format(name=name, bmk=bmk)

    if r.status == "MISSING_IN_EPLAN":
        return TEMPLATES["MISSING_IN_EPLAN"].format(name=name, bmk=bmk)

    if r.status == "WRONG_MODULE":
        # Dirección correcta: EPLAN debe cambiarse para igualar ENG
        mod_from = _val(r.hw.module if r.hw else None, "?")
        mod_to   = _val(r.eng.module if r.eng else None, "?")
        return TEMPLATES["WRONG_MODULE"].format(name=name, bmk=bmk, mod_from=mod_from, mod_to=mod_to)

    if r.status == "WRONG_POSITION":
        details = _format_wrong_position_details(r)
        return TEMPLATES["WRONG_POSITION"].format(name=name, bmk=bmk, details=details)

    return None


def write_text_report(results: List[ComparisonResult], out_path: str) -> None:
    """
    Genera un informe en texto, una línea por incidencia:
      - Ordenado por prioridad: Missing in PLC > Missing in EPLAN > Wrong module > Wrong position
      - Sin duplicados exactos
      - Detalle de canal/tipo en WRONG_POSITION cuando se dispone
    """
    # Ordenar por prioridad manteniendo el orden estable dentro de cada bloque
    results_sorted = sorted(results, key=lambda r: (PRIORITY.get(r.status, 99), r.key))

    lines: List[str] = []
    seen = set()

    for r in results_sorted:
        msg = _message_for(r)
        if not msg:
            continue
        if msg in seen:
            continue
        seen.add(msg)
        lines.append(msg)

    header = "INFORME DE INCIDENCIAS (una línea por fallo)\n\n"
    body = "\n".join(lines) if lines else "Sin incidencias."
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(header + body + ("\n" if not body.endswith("\n") else ""))
