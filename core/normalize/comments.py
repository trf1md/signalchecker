# prueba_mejora/core/normalize/comments.py
from __future__ import annotations

import re
import html
from typing import Optional, Iterable


_WS_RE = re.compile(r"[ \t\f\v]+")
_MULTI_NL_RE = re.compile(r"\n{3,}")


def clean_comment(text: Optional[str], *, max_len: int = 1000) -> Optional[str]:
    """
    Limpia comentarios provenientes de XML/AML:
      - Convierte entidades HTML (&amp; -> &).
      - Normaliza saltos de línea a '\n'.
      - Colapsa espacios repetidos.
      - Elimina espacios al inicio/fin de línea.
      - Limita la longitud máxima (por defecto 1000 chars).
    Devuelve None si el resultado queda vacío.
    """
    if text is None:
        return None

    # Unescape de entidades XML/HTML
    s = html.unescape(str(text))

    # Normalizar saltos de línea a '\n'
    s = s.replace("\r\n", "\n").replace("\r", "\n")

    # Quitar espacios a extremos de cada línea
    s = "\n".join(part.strip() for part in s.split("\n"))

    # Colapsar espacios en líneas
    s = _WS_RE.sub(" ", s)

    # Reducir múltiples saltos seguidos
    s = _MULTI_NL_RE.sub("\n\n", s)

    # Trim global
    s = s.strip()

    if not s:
        return None

    # Recorte seguro
    if max_len is not None and max_len > 0 and len(s) > max_len:
        s = s[: max_len - 1].rstrip() + "…"

    return s


def coalesce_comments(parts: Iterable[Optional[str]], sep: str = " | ", max_len: int = 1000) -> Optional[str]:
    """
    Combina varios comentarios (posiblemente None) en uno:
      - Limpia cada pieza con clean_comment.
      - Elimina duplicados preservando el orden.
      - Une con 'sep'.
      - Aplica límite de longitud total.
    """
    seen = set()
    cleaned = []
    for p in parts:
        c = clean_comment(p, max_len=max_len)
        if c and c not in seen:
            seen.add(c)
            cleaned.append(c)

    if not cleaned:
        return None

    out = sep.join(cleaned)
    if len(out) > max_len:
        out = out[: max_len - 1].rstrip() + "…"
    return out
