# prueba_mejora/core/normalize/module_id.py
from __future__ import annotations

from typing import Optional

# --- Deducción de módulo a partir del TEXTO de la señal (Engineering) ---

# Si el texto de la señal contiene una de estas claves, devolvemos el módulo destino.
# (Basado en tu lógica previa de moduleModification)
MODULE_MAP_FROM_SIGNAL: dict[str, str | callable] = {
    "(AES-D-BC-ECAT Gen2)": "V000001B2_P000F9DDD",
    "32 Byte Valve Unit (0x7F)": "M0000007F",
    "(r/w head, 16 bytes I/O)": "M00002308",
    "(BIS V-6110-063-C002)": "V010000E8_P0006110A",
    "EtherCAT": "EtherCAT",
    "MarkingLaserTrumpfChannel": "VE0000044_P00000001_R00020001",
    "RC700_Slave": "V0000057E_P00000004",
    "V00000002_P24C23052": "EL9410",
    "EL2008": "EL2008-0015",
    "EL2809": "EL2809-0015",
    # Caso especial: extraer literal dentro de paréntesis
    "(PNOZ m ES EtherCAT)": lambda s: s.split("(", 1)[1].replace(")", ""),
}


def module_from_signal_text(signal_text: Optional[str], fallback: Optional[str] = None) -> Optional[str]:
    """
    Intenta deducir el módulo solo a partir del TEXTO de la señal (no del TypeIdentifier).
    Busca patrones en MODULE_MAP_FROM_SIGNAL. Si no encuentra nada, devuelve 'fallback'.
    """
    if not signal_text:
        return fallback
    for key, val in MODULE_MAP_FROM_SIGNAL.items():
        if key in signal_text:
            return val(signal_text) if callable(val) else val
    return fallback


# --- Normalización desde TypeIdentifier (Hardware/InternalElement) ---

def module_from_type_identifier(type_identifier_text: Optional[str]) -> Optional[str]:
    """
    Normaliza un 'TypeIdentifier' procedente del AML (HardwareDefinition).
    - Elimina prefijo 'OrderNumber:' si aparece.
    - Mapea identificadores especiales a nombres de módulo usados en la comparación.
    """
    if not type_identifier_text:
        return None

    s = type_identifier_text.strip()
    if s.startswith("OrderNumber:"):
        s = s.replace("OrderNumber:", "", 1)

    # Casos especiales (idénticos a tu lógica antigua)
    if "V00000002_P090C4052" in s:
        return "EP2316-0008"
    if "V00000569_P000BC828" in s:
        # En InternalElement lo dejabas sin paréntesis; usamos ese formato
        return "PNOZ m ES EtherCAT"
    if "ETHERCATPROT" in s:
        return "EtherCAT"

    return s or None


# --- Ajustes de sufijo comunes ---

def normalize_module_suffixes(module: Optional[str]) -> Optional[str]:
    """
    Ajusta sufijos conocidos:
    - EL2008/EL2809 → asegurar '-0015' si falta.
    (No realiza otros cambios para no sobre-normalizar.)
    """
    if not module:
        return module
    m = module
    if ("EL2809 " in m or "EL2008" in m) and "-0015" not in m:
        return m + "-0015"
    return m
