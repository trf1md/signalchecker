# prueba_mejora/core/normalize/bmk.py
from __future__ import annotations

import re
from typing import Optional


# Reemplazos exactos que venías aplicando en el proyecto antiguo
BMK_REPLACEMENTS: dict[str, str] = {
    "-IO_": "-I/O_",
    "_EXHAUST_TRUMPF": "-EXHAUST_TRUMPF",
    "_POWER_OK": "-POWER_OK",
    "_MARCK_ACTIVE": "-MARCK_ACTIVE",
    "_SYSTEM_READY": "-SYSTEM_READY",
}

# " ... Channel NN" -> "-XNN" (robusto a espacios múltiples)
_RE_CHANNEL = re.compile(r"\sChannel\s+(\d+)")


def normalize_bmk(text: Optional[str]) -> Optional[str]:
    """
    Normaliza el BMK/nombre de señal para alinear Engineering vs Hardware.
    - Reemplazos específicos (IO_, EXHAUST_TRUMPF, etc.).
    - ' Channel NN' -> '-XNN' (p.ej. '... Channel 12' -> '-X12').
    No elimina otros espacios ni toca mayúsculas/minúsculas deliberadamente.
    """
    if not text:
        return text

    s = str(text)

    # Reemplazos específicos
    for k, v in BMK_REPLACEMENTS.items():
        if k in s:
            s = s.replace(k, v)

    # " Channel NN" -> "-XNN"
    s = _RE_CHANNEL.sub(lambda m: f"-X{m.group(1)}", s)

    return s


def parent_modification(module: Optional[str], bmk: Optional[str]) -> Optional[str]:
    """
    Ajustes al BMK en función del módulo (idénticos a la lógica antigua):
    - EtherCAT: recorta el último segmento tras '-' → "AAA-BBB-CCC" -> "AAA-BBB"
    - M0000007F y M00002308: si el BMK termina en letra, quítala (p.ej., "...A" -> "...")
    """
    if not bmk or not module:
        return bmk

    m = str(module)
    s = str(bmk)

    if m == "EtherCAT":
        parts = s.rsplit("-", 1)
        return parts[0] if len(parts) == 2 else s

    if m in {"M0000007F", "M00002308"}:
        if s and s[-1].isalpha():
            return s[:-1]

    return s
