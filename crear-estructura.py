# init_signal_checker_project.py
import sys
from pathlib import Path
from textwrap import dedent
from datetime import datetime

DEFAULT_PROJECT = "2es-signal-checker/prueba_mejora"

FILES = {
    ".gitignore": dedent("""
        __pycache__/
        .pytest_cache/
        .venv/
        .env
        *.pyc
        data/outputs/
        logs/
        *.xlsx
        *.xml
        *.png
        *.pdf
    """).strip(),

    "README.md": dedent("""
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
        .venv\\Scripts\\pip install -r requirements.txt   # Windows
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
    """).strip(),

    "requirements.txt": dedent("""
        lxml
        openpyxl
        matplotlib
    """).strip(),

    "main.py": dedent("""
        from pathlib import Path
        from datetime import datetime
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

        def make_output_folders(base_dir: Path, station: str) -> dict:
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
            base_dir = Path(__file__).resolve().parent
            paths = make_output_folders(base_dir, station)

            # 1) Preprocess (no borra archivos originales)
            eng_refmt = reformat_xml(eng_path, out_dir=paths["tmp_dir"])

            # 2) Parse
            eng = parse_engineering_data(eng_refmt)       # dict[str, Signal]
            hw  = parse_hardware_definition(hw_path)      # dict[str, Signal]

            # 3) Compare
            results = compare_sets(eng, hw)               # list[ComparisonResult]

            # 4) KPIs
            kpi = compute_kpis(results)
            top3 = top_modules_by_errors(results, n=3)

            # 5) Export
            if do_excel:
                export_to_excel(results, str(Path(paths["excel_dir"]) / f"SignalChecker_{station}.xlsx"))
            if do_xml:
                export_to_xml(results, str(Path(paths["xml_dir"]) / f"SignalChecker_{station}.xml"))

            # Informe en texto (solo incidencias)
            write_text_report(
                results,
                str(Path(paths["reports_dir"]) / f"report_{station}.txt")
            )

            # Gráficos
            save_errors_pie(results, str(Path(paths["charts_dir"]) / f"errors_pie_{station}.png"))
            save_top_modules_bars(results, str(Path(paths["charts_dir"]) / f"top_modules_{station}.png"))

            # Guardar KPIs como txt simple (puedes cambiar a JSON cuando quieras)
            (Path(paths["kpis_dir"]) / f"kpis_{station}.txt").write_text(
                f"Total señales: {kpi['total']}\\n"
                f"OK: {kpi['ok_count']} ({kpi['ok_pct']:.2f}%)\\n"
                f"Missing in EPLAN: {kpi['missing_in_eplan_count']} ({kpi['missing_in_eplan_pct']:.2f}%)\\n"
                f"Missing in PLC: {kpi['missing_in_plc_count']} ({kpi['missing_in_plc_pct']:.2f}%)\\n"
                f"Wrong module: {kpi['wrong_module_count']} ({kpi['wrong_module_pct']:.2f}%)\\n"
                f"Wrong position: {kpi['wrong_position_count']} ({kpi['wrong_position_pct']:.2f}%)\\n"
                f"Top módulos (wrong_module): {top3}\\n",
                encoding="utf-8"
            )

            return {"paths": paths, "kpi": kpi, "top3": top3}

        if __name__ == "__main__":
            # Ejemplo mínimo (modifica rutas a tus ficheros reales)
            # Se recomienda ejecutar desde app/cli.py con argumentos
            print("Use 'python -m app.cli --help' para ejecutar por CLI.")
    """).strip(),

    # app/
    "app/__init__.py": "",
    "app/gui.py": dedent("""
        import threading
        import tkinter as tk
        from tkinter import filedialog, messagebox
        from main import run
        from pathlib import Path

        def browse_file(entry):
            file_path = filedialog.askopenfilename()
            if file_path:
                entry.delete(0, tk.END)
                entry.insert(0, file_path)

        def execute():
            hw = entry_hw.get().strip()
            eng = entry_eng.get().strip()
            st  = entry_station.get().strip()
            do_excel = var_excel.get() == 1
            do_xml   = var_xml.get() == 1

            if not hw or not eng or not st:
                messagebox.showerror("Error", "Rellena HW, ENG y Station")
                return
            if not (do_excel or do_xml):
                messagebox.showerror("Error", "Selecciona al menos un formato (Excel/XML)")
                return

            def worker():
                try:
                    run(hw, eng, st, do_excel, do_xml)
                    messagebox.showinfo("OK", "Proceso finalizado.")
                except Exception as e:
                    messagebox.showerror("Error", str(e))

            threading.Thread(target=worker, daemon=True).start()

        root = tk.Tk()
        root.title("Signal Checker")

        tk.Label(root, text="HardwareDefinition.aml").grid(row=0, column=0, sticky="e", padx=6, pady=6)
        entry_hw = tk.Entry(root, width=60); entry_hw.grid(row=0, column=1, padx=6, pady=6)
        tk.Button(root, text="Browse", command=lambda: browse_file(entry_hw)).grid(row=0, column=2, padx=6, pady=6)

        tk.Label(root, text="Engineering_Data.xml").grid(row=1, column=0, sticky="e", padx=6, pady=6)
        entry_eng = tk.Entry(root, width=60); entry_eng.grid(row=1, column=1, padx=6, pady=6)
        tk.Button(root, text="Browse", command=lambda: browse_file(entry_eng)).grid(row=1, column=2, padx=6, pady=6)

        tk.Label(root, text="Station").grid(row=2, column=0, sticky="e", padx=6, pady=6)
        entry_station = tk.Entry(root, width=60); entry_station.grid(row=2, column=1, padx=6, pady=6)

        var_excel = tk.IntVar(value=1); var_xml = tk.IntVar(value=0)
        tk.Checkbutton(root, text="Export Excel", variable=var_excel).grid(row=3, column=1, sticky="w")
        tk.Checkbutton(root, text="Export XML", variable=var_xml).grid(row=3, column=1)

        tk.Button(root, text="Run", command=execute).grid(row=4, column=0, columnspan=3, pady=12)

        root.geometry("740x200")
        if __name__ == "__main__":
            root.mainloop()
    """).strip(),

    "app/cli.py": dedent("""
        import argparse
        from main import run

        def main():
            p = argparse.ArgumentParser(description="Signal Checker CLI")
            p.add_argument("--hw", required=True, help="Ruta a HardwareDefinition.aml")
            p.add_argument("--eng", required=True, help="Ruta a Engineering_Data.xml")
            p.add_argument("--station", required=True, help="Nombre de estación (p.ej. ST010)")
            p.add_argument("--excel", action="store_true", help="Exportar Excel")
            p.add_argument("--xml", action="store_true", help="Exportar XML")
            args = p.parse_args()
            run(args.hw, args.eng, args.station, args.excel, args.xml)

        if __name__ == "__main__":
            main()
    """).strip(),

    # core/
    "core/__init__.py": "",
    "core/models.py": dedent("""
        from dataclasses import dataclass
        from typing import Optional

        @dataclass(frozen=True)
        class Signal:
            name: str
            bmk: Optional[str]
            module: Optional[str]
            typec: Optional[str]
            channel: Optional[str]
            comment: Optional[str] = None
            source: str = ""  # "engineering" | "hardware"

        @dataclass(frozen=True)
        class ComparisonResult:
            key: str
            eng: Optional[Signal]
            hw: Optional[Signal]
            status: str       # "OK" | "MISSING_IN_EPLAN" | "MISSING_IN_PLC" | "WRONG_MODULE" | "WRONG_POSITION"
            note: Optional[str] = None
    """).strip(),

    # core/parsing
    "core/parsing/__init__.py": "",
    "core/parsing/preprocess.py": dedent("""
        from pathlib import Path

        def reformat_xml(xml_path: str, out_dir: str) -> str:
            \"\"\"Quita el namespace de <OpConData> y escribe *_reformat.xml en out_dir.
            Devuelve la ruta del archivo reformat.
            \"\"\"
            p = Path(xml_path)
            out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
            new_path = out / (p.stem + "_reformat.xml")

            txt = Path(xml_path).read_text(encoding="utf-8")
            txt = txt.replace('<OpConData xmlns="Bosch.OpCon.Data">', '<OpConData>')
            new_path.write_text(txt, encoding="utf-8")
            return str(new_path)
    """).strip(),

    "core/parsing/engineering_parser.py": dedent("""
        from typing import Dict
        from core.models import Signal

        def parse_engineering_data(xml_path: str) -> Dict[str, Signal]:
            \"\"\"Devuelve dict[key -> Signal] desde Engineering_Data (ya reformat).
            TODO: implementar parse real (lxml) + normalización vía core.normalize.*
            \"\"\"
            # Placeholder mínimo para que compile
            return {}
    """).strip(),

    "core/parsing/hardware_parser.py": dedent("""
        from typing import Dict
        from core.models import Signal

        def parse_hardware_definition(aml_path: str) -> Dict[str, Signal]:
            \"\"\"Devuelve dict[key -> Signal] desde HardwareDefinition.aml.
            TODO: implementar parse real (lxml) + normalización vía core.normalize.*
            \"\"\"
            # Placeholder mínimo para que compile
            return {}
    """).strip(),

    "core/parsing/indices.py": dedent("""
        # Utilidades opcionales para construir índices GUID/ID y acelerar búsquedas
        # TODO: implementar si lo necesitas
        pass
    """).strip(),

    # core/normalize
    "core/normalize/__init__.py": "",
    "core/normalize/bmk.py": dedent("""
        import re

        BMK_REPLACEMENTS = {
            "-IO_": "-I/O_",
            "_EXHAUST_TRUMPF": "-EXHAUST_TRUMPF",
            "_POWER_OK": "-POWER_OK",
            "_MARCK_ACTIVE": "-MARCK_ACTIVE",
            "_SYSTEM_READY": "-SYSTEM_READY",
        }

        def normalize_bmk(s: str) -> str:
            if not s:
                return s
            for k, v in BMK_REPLACEMENTS.items():
                if k in s:
                    s = s.replace(k, v)
            if " Channel " in s:
                # ejemplo: "... Channel 12" -> "-X12"
                s = re.sub(r"\\sChannel\\s(\\d+)", r"-X\\1", s)
            return s

        def parent_modification(module: str, bmk: str) -> str:
            if not module or not bmk:
                return bmk
            if module == "EtherCAT":
                parts = bmk.rsplit("-", 1)
                if len(parts) == 2:
                    return parts[0]
            return bmk
    """).strip(),

    "core/normalize/module_id.py": dedent("""
        MODULE_MAP = {
            "(AES-D-BC-ECAT Gen2)": "V000001B2_P000F9DDD",
            "32 Byte Valve Unit (0x7F)": "M0000007F",
            "(r/w head, 16 bytes I/O)": "M00002308",
            "EL2008": "EL2008-0015",
            "EL2809": "EL2809-0015",
            "V00000002_P24C23052": "EL9410",
        }

        def module_from_signal_text(signal_text: str, fallback: str | None = None) -> str | None:
            if not signal_text:
                return fallback
            for k, v in MODULE_MAP.items():
                if k in signal_text:
                    return v
            return fallback
    """).strip(),

    "core/normalize/channel.py": dedent("""
        import re

        VALVE_MAP = {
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

        def normalize_channel(s: str | None) -> str | None:
            if not s:
                return s
            if s in VALVE_MAP:
                return VALVE_MAP[s]
            m = re.search(r"Channel\\s(\\d+)\\sOutput", s)
            if m:
                return m.group(1).zfill(2)
            m = re.search(r"Channel\\s(\\d+)", s)
            if m:
                return m.group(1).zfill(2)
            m = re.search(r"(\\d+)$", s)
            if m:
                return m.group(1).zfill(2)
            return s

        def channel_mod_ep2316(channel: str | None) -> str | None:
            if not channel: return channel
            try:
                n = int(channel)
                if n >= 17:
                    return str(n - 16).zfill(2)
            except ValueError:
                return channel
            return channel
    """).strip(),

    "core/normalize/comments.py": dedent("""
        # Punto de extensión para tratar comentarios (idiomas, limpieza, etc.)
        def clean_comment(text: str | None) -> str | None:
            return text.strip() if text else text
    """).strip(),

    # core/compare
    "core/compare/__init__.py": "",
    "core/compare/engine.py": dedent("""
        from typing import Dict, List
        from core.models import Signal, ComparisonResult

        def compare_sets(eng: Dict[str, Signal], hw: Dict[str, Signal]) -> List[ComparisonResult]:
            results: List[ComparisonResult] = []
            keys = set(eng.keys()) | set(hw.keys())

            for k in keys:
                e = eng.get(k)
                h = hw.get(k)
                if e and h:
                    # Comparación simple placeholder: igual módulo y posición => OK
                    same_module = (e.module == h.module) and (e.bmk == h.bmk)
                    same_position = (e.channel == h.channel) and (e.typec == h.typec)
                    if same_module and same_position:
                        status = "OK"
                    elif not same_module:
                        status = "WRONG_MODULE"
                    elif not same_position:
                        status = "WRONG_POSITION"
                    else:
                        status = "OK"
                elif e and not h:
                    status = "MISSING_IN_EPLAN"
                else:
                    status = "MISSING_IN_PLC"

                results.append(ComparisonResult(key=k, eng=e, hw=h, status=status))
            return results
    """).strip(),

    # core/metrics
    "core/metrics/__init__.py": "",
    "core/metrics/kpis.py": dedent("""
        from typing import List, Dict
        from core.models import ComparisonResult

        def compute_kpis(results: List[ComparisonResult]) -> Dict[str, float]:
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

        def top_modules_by_errors(results: List[ComparisonResult], n: int = 3):
            # Cuenta módulos con estado WRONG_MODULE (por lado engineering/hardware)
            from collections import Counter
            c = Counter()
            for r in results:
                if r.status == "WRONG_MODULE":
                    mod_e = r.eng.module if r.eng else None
                    mod_h = r.hw.module if r.hw else None
                    # cuenta el módulo que “origina” el choque; aquí elegimos el del engineering si existe
                    if mod_e: c[mod_e] += 1
                    elif mod_h: c[mod_h] += 1
            return c.most_common(n)
    """).strip(),

    # core/export
    "core/export/__init__.py": "",
    "core/export/excel_export.py": dedent("""
        from openpyxl import Workbook
        from openpyxl.styles import PatternFill, Font, Alignment
        from typing import List
        from core.models import ComparisonResult

        def export_to_excel(results: List[ComparisonResult], out_path: str) -> None:
            wb = Workbook()
            sh = wb.active
            sh.title = "SignalChecker"

            bold = Font(bold=True)
            center = Alignment(horizontal="center", vertical="center")

            headers = ["EngName","EngBMK","EngModule","EngType","EngChannel",
                       "HwName","HwBMK","HwModule","HwType","HwChannel",
                       "Comments","Status","Notes"]
            for i, h in enumerate(headers, 1):
                c = sh.cell(row=1, column=i, value=h)
                c.font = bold
                c.alignment = center

            for r in results:
                e = r.eng; h = r.hw
                comment = (h.comment if h and h.comment else (e.comment if e and e.comment else ""))
                row = [
                    e.name if e else "", e.bmk if e else "", e.module if e else "", e.typec if e else "", e.channel if e else "",
                    h.name if h else "", h.bmk if h else "", h.module if h else "", h.typec if h else "", h.channel if h else "",
                    comment, r.status, r.note or ""
                ]
                sh.append(row)

                # color simple por estado
                fill = None
                if r.status == "OK": fill = PatternFill(start_color="5CD936", end_color="5CD936", fill_type="solid")
                elif r.status == "WRONG_POSITION": fill = PatternFill(start_color="439AB1", end_color="439AB1", fill_type="solid")
                elif r.status == "WRONG_MODULE": fill = PatternFill(start_color="BB81CF", end_color="BB81CF", fill_type="solid")
                elif r.status == "MISSING_IN_PLC": fill = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
                elif r.status == "MISSING_IN_EPLAN": fill = PatternFill(start_color="FF0000", end_color="FF0000", fill_type="solid")

                if fill:
                    last = sh.max_row
                    for col in range(1, len(headers)+1):
                        sh.cell(row=last, column=col).fill = fill

            wb.save(out_path)
    """).strip(),

    "core/export/xml_export.py": dedent("""
        import xml.etree.ElementTree as ET
        from xml.dom import minidom
        from typing import List
        from core.models import ComparisonResult

        def export_to_xml(results: List[ComparisonResult], out_path: str) -> None:
            root = ET.Element("Results")
            sec_match = ET.SubElement(root, "Match")
            sec_not = ET.SubElement(root, "NotMatch")
            sec_wrong_mod = ET.SubElement(root, "WrongModule")
            sec_wrong_pos = ET.SubElement(root, "WrongPosition")

            for r in results:
                if r.status == "OK":
                    parent = sec_match
                elif r.status == "WRONG_MODULE":
                    parent = sec_wrong_mod
                elif r.status == "WRONG_POSITION":
                    parent = sec_wrong_pos
                else:
                    parent = sec_not

                data = ET.SubElement(parent, "Data")
                if r.eng:
                    ET.SubElement(data, "EngName").text = r.eng.name or ""
                    ET.SubElement(data, "EngBMK").text = r.eng.bmk or ""
                    ET.SubElement(data, "EngModule").text = r.eng.module or ""
                    ET.SubElement(data, "EngType").text = r.eng.typec or ""
                    ET.SubElement(data, "EngChannel").text = r.eng.channel or ""
                if r.hw:
                    ET.SubElement(data, "EplanName").text = r.hw.name or ""
                    ET.SubElement(data, "EplanBMK").text = r.hw.bmk or ""
                    ET.SubElement(data, "EplanModule").text = r.hw.module or ""
                    ET.SubElement(data, "EplanType").text = r.hw.typec or ""
                    ET.SubElement(data, "EplanChannel").text = r.hw.channel or ""
                ET.SubElement(data, "Status").text = r.status
                if r.note:
                    ET.SubElement(data, "Note").text = r.note

            xml_str = ET.tostring(root, encoding='utf-8', method='xml')
            pretty = minidom.parseString(xml_str).toprettyxml(indent="  ")
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(pretty)
    """).strip(),

    "core/export/md_report.py": dedent("""
        from typing import List
        from core.models import ComparisonResult

        TEMPLATES = {
            "MISSING_IN_PLC":    "PLC: Añadir la señal '{name}' en el lugar '{bmk}' (BMK '{bmk}').",
            "MISSING_IN_EPLAN":  "EPLAN: Añadir la señal '{name}' en el lugar '{bmk}' (BMK '{bmk}').",
            "WRONG_MODULE":      "EPLAN: Cambiar la señal '{name}' del módulo '{mod_i}' al módulo '{mod_m}' (BMK '{bmk}').",
            "WRONG_POSITION":    "PLC/EPLAN: Revisar canal/tipo de '{name}' (BMK '{bmk}'), posible desalineación de posición.",
        }

        def write_text_report(results: List[ComparisonResult], out_path: str) -> None:
            lines = []
            for r in results:
                if r.status == "OK":
                    continue
                name = (r.eng.name if r.eng and r.eng.name else (r.hw.name if r.hw else ""))
                bmk  = (r.eng.bmk if r.eng and r.eng.bmk else (r.hw.bmk if r.hw else ""))
                mod_i = (r.eng.module if r.eng else "")
                mod_m = (r.hw.module if r.hw else "")

                tpl = TEMPLATES.get(r.status)
                if not tpl:
                    continue
                msg = tpl.format(name=name, bmk=bmk, mod_i=mod_i, mod_m=mod_m)
                lines.append(msg)

            header = "INFORME DE INCIDENCIAS (una línea por fallo)\\n\\n"
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(header + "\\n".join(lines) + ("\\n" if lines else "Sin incidencias.\\n"))
    """).strip(),

    "core/export/charts.py": dedent("""
        from typing import List
        from collections import Counter
        import matplotlib.pyplot as plt
        from core.models import ComparisonResult

        def save_errors_pie(results: List[ComparisonResult], out_path: str) -> None:
            counts = Counter(r.status for r in results if r.status != "OK")
            if not counts:
                # crear un gráfico vacío amistoso
                plt.figure()
                plt.title("No hay fallos")
                plt.savefig(out_path, bbox_inches="tight")
                plt.close()
                return

            labels = list(counts.keys())
            sizes = [counts[k] for k in labels]

            plt.figure()
            plt.title("Distribución de fallos (%)")
            plt.pie(sizes, labels=labels, autopct="%1.1f%%")
            plt.savefig(out_path, bbox_inches="tight")
            plt.close()

        def save_top_modules_bars(results: List[ComparisonResult], out_path: str, top_n: int = 10) -> None:
            c = Counter()
            for r in results:
                if r.status != "OK":
                    # cuenta por módulo de engineering si existe, si no, del hw
                    mod = r.eng.module if (r.eng and r.eng.module) else (r.hw.module if r.hw else None)
                    if mod:
                        c[mod] += 1
            most = c.most_common(top_n)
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
    """).strip(),

    # tests
    "tests/__init__.py": "",
    "tests/test_smoke.py": dedent("""
        from core.models import Signal, ComparisonResult

        def test_models():
            s = Signal(name="X", bmk="B1", module="M1", typec="DI", channel="01")
            assert s.name == "X"
    """).strip(),

    # data and logs placeholders
    "data/inputs/.gitkeep": "",
    "data/outputs/.gitkeep": "",
    "data/tmp/.gitkeep": "",
    "logs/.gitkeep": "",
}

def write_file(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

def create_project(base_dir: Path, project_name: str):
    root = base_dir / project_name
    root.mkdir(parents=True, exist_ok=True)
    for rel, content in FILES.items():
        write_file(root / rel, content)
    return root

if __name__ == "__main__":
    if len(sys.argv) == 3:
        base = Path(sys.argv[1]).resolve()
        name = sys.argv[2]
    elif len(sys.argv) == 2:
        base = Path(sys.argv[1]).resolve()
        name = DEFAULT_PROJECT
    else:
        base = Path(".").resolve()
        name = DEFAULT_PROJECT

    proj_root = create_project(base, name)
    print(f"Proyecto creado en: {proj_root}")
    print("Siguiente paso recomendado:")
    print("  python -m venv .venv && (activar venv) && pip install -r requirements.txt")
    print("  python -m app.cli --help")
