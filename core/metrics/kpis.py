# prueba_mejora/core/metrics/kpis.py
from __future__ import annotations

from typing import List, Dict, Tuple, Literal
from collections import Counter
from core.models import ComparisonResult

Status = Literal["OK", "MISSING_IN_EPLAN", "MISSING_IN_PLC", "WRONG_MODULE", "WRONG_POSITION"]


def compute_kpis(results: List[ComparisonResult]) -> Dict[str, float]:
    """
    Calcula totales y porcentajes por estado.
    Mantiene las claves esperadas por main.py (compatibilidad absoluta).
    """
    total = len(results)
    ok = sum(1 for r in results if r.status == "OK")
    mie = sum(1 for r in results if r.status == "MISSING_IN_EPLAN")
    mip = sum(1 for r in results if r.status == "MISSING_IN_PLC")
    wm  = sum(1 for r in results if r.status == "WRONG_MODULE")
    wp  = sum(1 for r in results if r.status == "WRONG_POSITION")

    def pct(n: int) -> float:
        return (100.0 * n / total) if total else 0.0

    return {
        "total": total,
        "ok_count": ok, "ok_pct": pct(ok),
        "missing_in_eplan_count": mie, "missing_in_eplan_pct": pct(mie),
        "missing_in_plc_count": mip, "missing_in_plc_pct": pct(mip),
        "wrong_module_count": wm, "wrong_module_pct": pct(wm),
        "wrong_position_count": wp, "wrong_position_pct": pct(wp),
    }


def top_modules_by_errors(
    results: List[ComparisonResult],
    n: int = 3,
    side: Literal["eng", "hw", "prefer_eng"] = "prefer_eng",
) -> List[Tuple[str, int]]:
    """
    Devuelve el TOP-N de módulos con más incidencias para estado WRONG_MODULE.
    - side="prefer_eng": usa eng.module si existe, si no hw.module (comportamiento previo).
    - side="eng":        solo contabiliza módulos ENG (ignora None).
    - side="hw":         solo contabiliza módulos HW (ignora None).
    """
    c = Counter()
    for r in results:
        if r.status != "WRONG_MODULE":
            continue
        mod_e = r.eng.module if r.eng else None
        mod_h = r.hw.module if r.hw else None

        if side == "eng":
            if mod_e:
                c[mod_e] += 1
        elif side == "hw":
            if mod_h:
                c[mod_h] += 1
        else:  # prefer_eng
            if mod_e:
                c[mod_e] += 1
            elif mod_h:
                c[mod_h] += 1

    return c.most_common(max(0, n))


# --- Utilidades opcionales para gráficos/texto ---

def count_by_status(results: List[ComparisonResult]) -> Dict[Status, int]:
    """Conteo de resultados por estado."""
    counts: Dict[Status, int] = {
        "OK": 0,
        "MISSING_IN_EPLAN": 0,
        "MISSING_IN_PLC": 0,
        "WRONG_MODULE": 0,
        "WRONG_POSITION": 0,
    }
    for r in results:
        counts[r.status] += 1
    return counts


def error_breakdown_for_pie(results: List[ComparisonResult]) -> Dict[str, int]:
    """
    Desglose de errores (sin OK) para gráficos tipo pastel.
    Claves: 'MISSING_IN_EPLAN', 'MISSING_IN_PLC', 'WRONG_MODULE', 'WRONG_POSITION'
    """
    counts = count_by_status(results)
    counts.pop("OK", None)
    return counts
