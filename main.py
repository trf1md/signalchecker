# prueba_mejora/main.py
from __future__ import annotations

from pathlib import Path
from datetime import datetime
from typing import Dict

from core.models import Signal, ComparisonResult
from core.parsing.preprocess import reformat_xml
from core.parsing.engineering_parser import parse_engineering_data
from core.parsing.hardware_parser import parse_hardware_definition
from core.compare.engine import compare_sets
from core.metrics.kpis import compute_kpis, top_modules_by_errors
from core.export.excel_export import export_to_excel
from core.export.xml_export import export_to_xml
from core.export.md_report import write_text_report
from core.export.charts import save_errors_pie, save_top_modules_bars
from core.export.pdf_report import export_pdf_report  # <- PDF


def _ensure_exists(p: Path, label: str) -> None:
    if not p.exists() or not p.is_file():
        raise FileNotFoundError(f"{label} no encontrado: {p}")


def _detect_and_fix_roles(hw_path: Path, eng_path: Path) -> tuple[Path, Path]:
    """
    Alinea roles por extensión:
      - Engineering_Data: .xml (se preprocesa)
      - HardwareDefinition: .aml
    Si están cruzados, los intercambia de forma segura.
    """
    hw_is_aml = hw_path.suffix.lower() == ".aml"
    eng_is_xml = eng_path.suffix.lower() == ".xml"

    if hw_is_aml and eng_is_xml:
        return hw_path, eng_path  # OK

    # Caso común del proyecto antiguo: venían cruzados
    hw_is_xml = hw_path.suffix.lower() == ".xml"
    eng_is_aml = eng_path.suffix.lower() == ".aml"
    if hw_is_xml and eng_is_aml:
        # Intercambiamos silenciosamente a lo correcto
        return eng_path, hw_path

    # Si llegamos aquí, intenta deducir por nombre
    if "hardware" in hw_path.name.lower() and hw_is_xml and eng_is_aml:
        return eng_path, hw_path
    if "engineering" in eng_path.name.lower() and hw_is_aml and eng_is_xml:
        return hw_path, eng_path

    # Último recurso: no tocar, pero avisar con error más tarde si falla
    return hw_path, eng_path


def make_output_folders(base_dir: Path, station: str) -> Dict[str, Path]:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_root = base_dir / "data" / "outputs" / station / ts
    paths = {
        "run_root": run_root,
        "excel_dir": run_root / "excel",
        "xml_dir": run_root / "xml",
        "kpis_dir": run_root / "kpis",
        "reports_dir": run_root / "reports",
        "charts_dir": run_root / "charts",
        "tmp_dir": base_dir / "data" / "tmp",
        "logs_dir": base_dir / "logs",
    }
    for p in paths.values():
        p.mkdir(parents=True, exist_ok=True)
    return paths


def run(hw_path: str, eng_path: str, station: str, do_excel: bool, do_xml: bool) -> dict:
    """
    Orquestador:
      1) Corrige roles si vienen cruzados (AML/XML)
      2) Preprocesa ENG (XML) -> *_reformat.xml en /tmp
      3) Parsea ENG/HW a dict[str, Signal]
      4) Compara -> List[ComparisonResult]
      5) KPIs + Top módulos Wrong Module
      6) Exporta Excel/XML (si procede), informe TXT y gráficos
      7) Genera PDF informe_stXXX.pdf con KPIs, gráficos y To-Do
    """
    base_dir = Path(__file__).resolve().parent
    paths = make_output_folders(base_dir, station)

    # Validación de rutas inicial
    _ensure_exists(Path(hw_path), "Ruta 1")
    _ensure_exists(Path(eng_path), "Ruta 2")

    # 1) Alinear roles por extensión
    hw_p = Path(hw_path)
    eng_p = Path(eng_path)
    hw_p, eng_p = _detect_and_fix_roles(hw_p, eng_p)

    # Comprobaciones finales de tipo
    if hw_p.suffix.lower() != ".aml":
        raise ValueError(f"La ruta de HardwareDefinition debe ser .aml y recibí: {hw_p}")
    if eng_p.suffix.lower() != ".xml":
        raise ValueError(f"La ruta de Engineering_Data debe ser .xml y recibí: {eng_p}")

    # 2) Preprocess (solo ENG XML). No borra el original.
    eng_refmt = reformat_xml(str(eng_p), out_dir=str(paths["tmp_dir"]))

    # 3) Parse
    eng: Dict[str, Signal] = parse_engineering_data(eng_refmt)       # dict[key, Signal]
    hw: Dict[str, Signal] = parse_hardware_definition(str(hw_p))     # dict[key, Signal]

    # DEBUG
    eng: Dict[str, Signal] = parse_engineering_data(eng_refmt)
    hw: Dict[str, Signal]  = parse_hardware_definition(str(hw_p))

    print("DEBUG BMKs PLC que contengan K016:")
    for k, sig in eng.items():
        if "K016" in k:
            print("ENG:", k, sig)

    print("DEBUG BMKs EPLAN que contengan K016:")
    for k, sig in hw.items():
        if "K016" in k:
            print("HW: ", k, sig)


    # 4) Compare
    results: list[ComparisonResult] = compare_sets(eng, hw)
    
    # 5) KPIs
    kpi = compute_kpis(results)
    top3 = top_modules_by_errors(results, n=3)

    # 6) Export
    excel_path = paths["excel_dir"] / f"SignalChecker_{station}.xlsx"
    xml_path = paths["xml_dir"] / f"SignalChecker_{station}.xml"
    report_txt_path = paths["reports_dir"] / f"report_{station}.txt"
    pie_path = paths["charts_dir"] / f"errors_pie_{station}.png"
    bars_path = paths["charts_dir"] / f"top_modules_{station}.png"
    kpis_txt_path = paths["kpis_dir"] / f"kpis_{station}.txt"

    if do_excel:
        export_to_excel(results, str(excel_path))
    if do_xml:
        export_to_xml(results, str(xml_path))

    # Informe en texto (solo incidencias)
    write_text_report(
        results,
        str(report_txt_path),
    )

    # Gráficos
    save_errors_pie(results, str(pie_path))
    save_top_modules_bars(results, str(bars_path))

    # KPIs (txt simple; puedes cambiar a JSON si lo prefieres)
    kpis_txt_path.write_text(
        (
            f"Total señales: {kpi['total']}\n"
            f"OK: {kpi['ok_count']} ({kpi['ok_pct']:.2f}%)\n"
            f"Missing in EPLAN: {kpi['missing_in_eplan_count']} ({kpi['missing_in_eplan_pct']:.2f}%)\n"
            f"Missing in PLC: {kpi['missing_in_plc_count']} ({kpi['missing_in_plc_pct']:.2f}%)\n"
            f"Wrong module: {kpi['wrong_module_count']} ({kpi['wrong_module_pct']:.2f}%)\n"
            f"Wrong position: {kpi['wrong_position_count']} ({kpi['wrong_position_pct']:.2f}%)\n"
            f"Top módulos (wrong_module): {top3}\n"
        ),
        encoding="utf-8",
    )

    # 7) PDF (informe_stXXX.pdf) con métricas NL + gráficas + To-Do + anexo report
    files_dict = {
        "excel": str(excel_path) if do_excel else None,
        "xml": str(xml_path) if do_xml else None,
        "report": str(report_txt_path),
        "kpis": str(kpis_txt_path),
        "pie": str(pie_path),
        "bars": str(bars_path),
        "eng_reformat": eng_refmt,
    }
    pdf_path = export_pdf_report(
        station=station,
        kpi=kpi,
        files=files_dict,
        results=results,
        out_dir=paths["reports_dir"],  # PDF dentro de /reports
    )
    files_dict["pdf"] = str(pdf_path)

    return {
        "paths": {k: str(v) for k, v in paths.items()},
        "kpi": kpi,
        "top3": top3,
        "files": files_dict,
    }


if __name__ == "__main__":
    # Se recomienda ejecutar por CLI:
    #   python -m app.cli --hw <HardwareDefinition.aml> --eng <Engineering_Data.xml> --station ST010 --excel --xml
    print("Use 'python -m app.cli --help' para ejecutar por CLI.")
