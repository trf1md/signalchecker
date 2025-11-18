# prueba_mejora/core/compare/engine.py
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from core.models import Signal, ComparisonResult


# ----------------------------
# Reglas de comparación
# ----------------------------

def _eq(a: Optional[str], b: Optional[str]) -> bool:
    """Igualdad segura para strings (None == None -> True)."""
    return a == b


def _module_match(eng: Signal, hw: Signal) -> bool:
    """
    Equivalente a la regla antigua:
      - Debe coincidir módulo y BMK para considerarse "module match".
    """
    return _eq(eng.module, hw.module) and _eq(eng.bmk, hw.bmk)


def _position_match(eng: Signal, hw: Signal) -> bool:
    """
    Equivalente a la regla antigua:
      - Debe coincidir canal (channel) y tipo (typec) para considerarse "position match".
    """
    return _eq(eng.channel, hw.channel) and _eq(eng.typec, hw.typec)


def _decide_status_for_pair(eng: Signal, hw: Signal) -> str:
    """
    Replica la decisión del compare antiguo:
      - Si coinciden todas las dimensiones -> OK
      - Si no coincide módulo/BMK -> WRONG_MODULE
      - elif no coincide posición -> WRONG_POSITION
    (El nombre 'name' no se usa para decidir; la clave ya es el emparejamiento.)
    """
    if _module_match(eng, hw) and _position_match(eng, hw):
        return "OK"
    if not _module_match(eng, hw):
        return "WRONG_MODULE"
    if not _position_match(eng, hw):
        return "WRONG_POSITION"
    # Fallback imposible por el flujo anterior
    return "WRONG_POSITION"


# ----------------------------
# API pública
# ----------------------------

def compare_sets(eng: Dict[str, Signal], hw: Dict[str, Signal]) -> List[ComparisonResult]:
    """
    Compara dos diccionarios de señales (ENG vs HW) y devuelve una lista plana de resultados.

    Reglas (idénticas al proyecto original):
      - Si key ∈ ENG y key ∈ HW:
           * OK               si coinciden módulo+BMK y posición (channel+typec)
           * WRONG_MODULE     si difiere módulo o BMK
           * WRONG_POSITION   si difiere canal o tipo
      - Si key ∈ ENG y key ∉ HW:  MISSING_IN_EPLAN
      - Si key ∈ HW  y key ∉ ENG: MISSING_IN_PLC
    """
    results: List[ComparisonResult] = []

    all_keys = set(eng.keys()) | set(hw.keys())

    for key in sorted(all_keys):
        e = eng.get(key)
        h = hw.get(key)

        if e is not None and h is not None:
            status = _decide_status_for_pair(e, h)
            results.append(ComparisonResult(key=key, eng=e, hw=h, status=status))
        elif e is not None and h is None:
            results.append(ComparisonResult(key=key, eng=e, hw=None, status="MISSING_IN_EPLAN"))
        elif e is None and h is not None:
            results.append(ComparisonResult(key=key, eng=None, hw=h, status="MISSING_IN_PLC"))
        # No hay caso de (None, None) porque el key proviene de la unión

    return results


# ----------------------------
# Utilidades opcionales
# ----------------------------

def split_by_status(results: List[ComparisonResult]) -> Dict[str, List[ComparisonResult]]:
    """
    Agrupa los resultados por 'status' para facilitar exportaciones/estadísticas.
    """
    out: Dict[str, List[ComparisonResult]] = {}
    for r in results:
        out.setdefault(r.status, []).append(r)
    return out


def to_legacy_buckets(results: List[ComparisonResult]) -> Tuple[
    Dict[str, Tuple[Optional[Signal], Optional[Signal]]],  # matching
    Dict[str, Tuple[Optional[Signal], Optional[Signal]]],  # not_matching
    Dict[str, Tuple[Optional[Signal], Optional[Signal]]],  # wrong_module
    Dict[str, Tuple[Optional[Signal], Optional[Signal]]],  # wrong_position
]:
    """
    (Opcional) Proyección a las cuatro “cestas” del proyecto antiguo para
    quienes quieran reutilizar exportadores legacy sin cambios.

    Retorna:
      matching, not_matching, wrong_module, wrong_position
      donde cada dict es { key: (eng_signal, hw_signal) }
    """
    matching: Dict[str, Tuple[Optional[Signal], Optional[Signal]]] = {}
    not_matching: Dict[str, Tuple[Optional[Signal], Optional[Signal]]] = {}
    wrong_module: Dict[str, Tuple[Optional[Signal], Optional[Signal]]] = {}
    wrong_position: Dict[str, Tuple[Optional[Signal], Optional[Signal]]] = {}

    for r in results:
        pair = (r.eng, r.hw)
        if r.status == "OK":
            matching[r.key] = pair
        elif r.status == "WRONG_MODULE":
            wrong_module[r.key] = pair
        elif r.status == "WRONG_POSITION":
            wrong_position[r.key] = pair
        elif r.status == "MISSING_IN_EPLAN":
            not_matching[r.key] = pair
        elif r.status == "MISSING_IN_PLC":
            not_matching[r.key] = pair

    return matching, not_matching, wrong_module, wrong_position
