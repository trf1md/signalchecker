# prueba_mejora/core/models.py
from dataclasses import dataclass
from typing import Optional, Literal

# Estados de comparación canónicos (mantienen compatibilidad con el proyecto antiguo)
StatusLiteral = Literal[
    "OK",
    "MISSING_IN_EPLAN",
    "MISSING_IN_PLC",
    "WRONG_MODULE",
    "WRONG_POSITION",
]

SourceLiteral = Literal["engineering", "hardware", ""]


@dataclass(frozen=True)
class Signal:
    """
    Representa una señal unificada tanto de Engineering_Data.xml como de HardwareDefinition.aml.
    Los nombres de campo se alinean con los usados en el exportador antiguo (exportSignalChecker).
    """
    name: str
    bmk: Optional[str]
    module: Optional[str]
    typec: Optional[str]     # p. ej. "DI" / "DO"
    channel: Optional[str]   # p. ej. "01".."32"
    comment: Optional[str] = None
    source: SourceLiteral = ""   # "engineering" | "hardware" | ""

@dataclass(frozen=True)
class ComparisonResult:
    """
    Resultado de la comparación por clave (key).
    - key: clave de emparejamiento (normalmente el BMK/Signal name usado en ambos diccionarios)
    - eng: señal del Engineering (puede ser None si falta en PLC/EPLAN según el caso)
    - hw:  señal de EPLAN/HardwareDefinition (puede ser None)
    - status: uno de los estados canónicos definidos en StatusLiteral
    - note: campo libre para observaciones (opcional)
    """
    key: str
    eng: Optional[Signal]
    hw: Optional[Signal]
    status: StatusLiteral
    note: Optional[str] = None
