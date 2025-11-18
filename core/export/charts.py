# prueba_mejora/core/export/charts.py
from __future__ import annotations

from typing import List, Tuple
from collections import Counter
import matplotlib.pyplot as plt

from core.models import ComparisonResult


def save_errors_pie(results: List[ComparisonResult], out_path: str) -> None:
    """
    Gráfico de pastel con la distribución porcentual de fallos (excluye OK).
    """
    counts = Counter(r.status for r in results if r.status != "OK")
    if not counts:
        plt.figure()
        plt.title("No hay fallos")
        plt.savefig(out_path, bbox_inches="tight")
        plt.close()
        return

    # Ordenar por tamaño descendente para una lectura más clara
    labels, sizes = zip(*sorted(counts.items(), key=lambda kv: kv[1], reverse=True))

    plt.figure()
    plt.title("Distribución de fallos (%)")
    plt.pie(sizes, labels=labels, autopct="%1.1f%%", startangle=90)
    plt.axis("equal")  # pastel circular
    plt.tight_layout()
    plt.savefig(out_path, bbox_inches="tight")
    plt.close()


def save_top_modules_bars(results: List[ComparisonResult], out_path: str, top_n: int = 10) -> None:
    """
    Barras con los módulos que acumulan más incidencias (cualquier estado != OK).
    Se prioriza el módulo de ENG; si no existe, se usa el de HW.
    """
    c = Counter()
    for r in results:
        if r.status == "OK":
            continue
        mod = r.eng.module if (r.eng and r.eng.module) else (r.hw.module if r.hw and r.hw.module else None)
        if mod:
            c[mod] += 1

    most: List[Tuple[str, int]] = c.most_common(max(0, top_n))
    if not most:
        plt.figure()
        plt.title("Sin módulos con fallos")
        plt.savefig(out_path, bbox_inches="tight")
        plt.close()
        return

    labels = [m[0] for m in most]
    vals   = [m[1] for m in most]

    plt.figure()
    plt.title("Top módulos con fallos")
    plt.bar(labels, vals)
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(out_path, bbox_inches="tight")
    plt.close()
