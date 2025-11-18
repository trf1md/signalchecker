# Signal Checker (bootstrap)

Estructura base para comparar señales entre Engineering_Data.xml y HardwareDefinition.aml,
exportar resultados (Excel/XML), generar KPIs, informe en texto y gráficos.

## Estructura
- app/: interfaz (CLI/GUI) sin lógica de negocio
- core/: modelos, parsing, normalización, comparación, métricas y export
- data/: inputs, outputs, tmp
- logs/: ficheros de log
- tests/: pruebas unitarias mínimas
- main.py: orquestador (parse → compare → metrics → export)

## Requisitos
```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt   # Windows
# o
source .venv/bin/activate && pip install -r requirements.txt  # Linux/Mac
```

## Ejecución (CLI)
```
python -m app.cli --hw data/inputs/HardwareDefinition.aml --eng data/inputs/Engineering_Data.xml --station ST010 --excel --xml
```

## Próximos pasos
- Implementar funciones TODO en core/parsing, core/normalize y core/compare
- Completar KPIs y plantillas del informe en core/metrics y core/export