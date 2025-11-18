# prueba_mejora/app/cli.py
import argparse
from pathlib import Path
from main import run

def main():
    p = argparse.ArgumentParser(
        description="Signal Checker CLI (HW=HardwareDefinition.aml, ENG=Engineering_Data.xml)"
    )
    p.add_argument("--hw", required=True, help="Ruta a HardwareDefinition.aml")
    p.add_argument("--eng", required=True, help="Ruta a Engineering_Data.xml")
    p.add_argument("--station", required=True, help="Nombre de estación (p.ej. ST010)")
    p.add_argument("--excel", action="store_true", help="Exportar Excel")
    p.add_argument("--xml", action="store_true", help="Exportar XML")

    args = p.parse_args()

    # Validaciones mínimas (mantenemos el comportamiento de exigir al menos un formato)
    if not args.excel and not args.xml:
        p.error("Debes seleccionar al menos un formato de exportación: --excel y/o --xml")

    # Normalizar rutas (por si vienen con ~ o relativas)
    hw_path = str(Path(args.hw).expanduser().resolve())
    eng_path = str(Path(args.eng).expanduser().resolve())

    # Ejecutar pipeline
    result = run(hw_path, eng_path, args.station, args.excel, args.xml)

    # Resumen de resultados
    kpi = result.get("kpi", {})
    files = result.get("files", {})

    print("\n=== RESUMEN DE EJECUCIÓN ===")
    print(f"Estación: {args.station}")
    print(f"Total señales: {kpi.get('total', 0)}")
    print(f"OK: {kpi.get('ok_count', 0)} ({kpi.get('ok_pct', 0):.2f}%)")
    print(f"Missing in EPLAN: {kpi.get('missing_in_eplan_count', 0)} ({kpi.get('missing_in_eplan_pct', 0):.2f}%)")
    print(f"Missing in PLC: {kpi.get('missing_in_plc_count', 0)} ({kpi.get('missing_in_plc_pct', 0):.2f}%)")
    print(f"Wrong module: {kpi.get('wrong_module_count', 0)} ({kpi.get('wrong_module_pct', 0):.2f}%)")
    print(f"Wrong position: {kpi.get('wrong_position_count', 0)} ({kpi.get('wrong_position_pct', 0):.2f}%)")

    print("\nArchivos generados:")
    if args.excel:
        print(f"  Excel:   {files.get('excel')}")
    if args.xml:
        print(f"  XML:     {files.get('xml')}")
    print(f"  Reporte: {files.get('report')}")
    print(f"  KPIs:    {files.get('kpis')}")
    print(f"  Pie:     {files.get('pie')}")
    print(f"  Barras:  {files.get('bars')}")
    print(f"  ENG ref.:{files.get('eng_reformat')}")
    print("============================\n")

if __name__ == "__main__":
    main()
