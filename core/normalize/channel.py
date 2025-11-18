# prueba_mejora/core/normalize/channel.py
from __future__ import annotations

import re
from typing import Optional

# Mapeo explícito de válvulas (idéntico a la lógica antigua)
VALVE_MAP: dict[str, str] = {
    "O1_Valve1_14": "01", "O1_Valve1_12": "02",
    "O1_Valve2_14": "03", "O1_Valve2_12": "04",
    "O1_Valve3_14": "05", "O1_Valve3_12": "06",
    "O1_Valve4_14": "07", "O1_Valve4_12": "08",

    "O2_Valve1_14": "09", "O2_Valve1_12": "10",
    "O2_Valve2_14": "11", "O2_Valve2_12": "12",
    "O2_Valve3_14": "13", "O2_Valve3_12": "14",
    "O2_Valve4_14": "15", "O2_Valve4_12": "16",

    "O3_Valve1_14": "17", "O3_Valve1_12": "18",
    "O3_Valve2_14": "19", "O3_Valve2_12": "20",
    "O3_Valve3_14": "21", "O3_Valve3_12": "22",
    "O3_Valve4_14": "23", "O3_Valve4_12": "24",

    "O4_Valve1_14": "25", "O4_Valve1_12": "26",
    "O4_Valve2_14": "27", "O4_Valve2_12": "28",
    "O4_Valve3_14": "29", "O4_Valve3_12": "30",
    "O4_Valve4_14": "31", "O4_Valve4_12": "32",
}

# Patrones útiles
_RE_CHANNEL_OUTPUT = re.compile(r"Channel\s+(1|2)\s+Output\b", re.IGNORECASE)
_RE_CHANNEL_N = re.compile(r"Channel\s+(\d+)\b", re.IGNORECASE)
_RE_LAST_NUMBER = re.compile(r"(\d+)\s*$")
_RE_DIG_GROUPS = re.compile(r"(DIG\s+(Inputs|Outputs)\s+(Input|Output)|DIG\s+Diag\s+(Inputs|Outputs))", re.IGNORECASE)


def _z2(n: int | str) -> str:
    try:
        return str(int(n)).zfill(2)
    except Exception:
        return str(n)


def normalize_channel(s: Optional[str]) -> Optional[str]:
    """
    Normaliza el canal a dos dígitos si es posible.
    Reglas (en orden):
      1) Mapeo de válvulas O1..O4 → "01".."32".
      2) "Channel 1 Output" -> último número (1)  -> "01"
         "Channel 2 Output" -> último número + 8  -> "09"
      3) "Channel N" -> "NN"
      4) Si hay grupos DIG... -> tomar el último número
      5) Último número al final -> "NN"
      6) Cualquier dígito único -> zfill(2)
    """
    if s is None:
        return None

    t = s.strip()
    if not t:
        return t

    # 1) Mapeo de válvulas
    if t in VALVE_MAP:
        return VALVE_MAP[t]

    # 2) Channel 1/2 Output (regla especial antigua)
    m_out = _RE_CHANNEL_OUTPUT.search(t)
    if m_out:
        ch = int(m_out.group(1))
        if ch == 1:
            return "01"
        elif ch == 2:
            return _z2(1 + 8)  # 9 -> "09"
        # Si apareciese otro (no esperado), caerá a reglas genéricas

    # 3) Channel N
    m_ch = _RE_CHANNEL_N.search(t)
    if m_ch:
        return _z2(m_ch.group(1))

    # 4) DIG... (Inputs/Outputs/Diag)
    if _RE_DIG_GROUPS.search(t):
        m_last = _RE_LAST_NUMBER.search(t)
        if m_last:
            return _z2(m_last.group(1))

    # 5) Último número al final
    m_last = _RE_LAST_NUMBER.search(t)
    if m_last:
        return _z2(m_last.group(1))

    # 6) Si es un dígito suelto
    if t.isdigit() and len(t) == 1:
        return "0" + t

    return t


def channel_mod_ep2316(channel: Optional[str]) -> Optional[str]:
    """
    Ajuste especial para EP2316-0008:
      - Si canal >= 17, restar 16 y zero-pad.
    """
    if channel is None:
        return None
    try:
        n = int(channel)
        if n >= 17:
            return _z2(n - 16)
        return _z2(n)
    except Exception:
        return channel
