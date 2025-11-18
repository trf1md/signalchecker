# prueba_mejora/app/gui.py
from __future__ import annotations

import threading
import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
import traceback

# Import flexible:
try:
    # cuando ejecutas: python -m app.gui (recomendado)
    from ..main import run          # type: ignore
except ImportError:
    # fallback si ejecutas directamente el archivo (no recomendado)
    from main import run            # type: ignore


# -----------------------
# Helpers de interfaz
# -----------------------
def _browse_file(parent: tk.Tk | tk.Toplevel, entry: tk.Entry, title: str, filetypes):
    path = filedialog.askopenfilename(parent=parent, title=title, filetypes=filetypes)
    if path:
        entry.delete(0, tk.END)
        entry.insert(0, path)


def _set_controls_state(widgets: list[tk.Widget], state: str) -> None:
    for w in widgets:
        try:
            w.configure(state=state)
        except tk.TclError:
            # Algunos widgets podrían no soportar "state"
            pass


def _show_processing_dialog(parent: tk.Tk) -> tk.Toplevel:
    parent.update_idletasks()
    dlg = tk.Toplevel(parent)
    dlg.title("Procesando…")
    dlg.transient(parent)
    dlg.grab_set()  # modal
    dlg.resizable(False, False)
    frame = tk.Frame(dlg, padx=16, pady=12)
    frame.pack(fill="both", expand=True)
    tk.Label(frame, text="Procesando. Por favor, espera…").pack()
    dlg.update_idletasks()

    # Centrar sobre la ventana principal
    pw, ph = parent.winfo_width(), parent.winfo_height()
    px, py = parent.winfo_rootx(), parent.winfo_rooty()
    dw, dh = dlg.winfo_reqwidth(), dlg.winfo_reqheight()
    x = px + max(0, (pw - dw) // 2)
    y = py + max(0, (ph - dh) // 2)
    dlg.geometry(f"+{x}+{y}")
    return dlg


def _format_summary(result: dict, station: str, do_excel: bool, do_xml: bool) -> str:
    kpi = result.get("kpi", {}) or {}
    files = result.get("files", {}) or {}

    def pct(value):
        try:
            return f"{float(value):.2f}%"
        except Exception:
            return "0.00%"

    lines: list[str] = []
    lines.append(f"Estación: {station}")
    lines.append(f"Total señales: {kpi.get('total', 0)}")
    lines.append(f"OK: {kpi.get('ok_count', 0)} ({pct(kpi.get('ok_pct', 0))})")
    lines.append(f"Missing in EPLAN: {kpi.get('missing_in_eplan_count', 0)} ({pct(kpi.get('missing_in_eplan_pct', 0))})")
    lines.append(f"Missing in PLC: {kpi.get('missing_in_plc_count', 0)} ({pct(kpi.get('missing_in_plc_pct', 0))})")
    lines.append(f"Wrong module: {kpi.get('wrong_module_count', 0)} ({pct(kpi.get('wrong_module_pct', 0))})")
    lines.append(f"Wrong position: {kpi.get('wrong_position_count', 0)} ({pct(kpi.get('wrong_position_pct', 0))})")
    lines.append("")  # línea en blanco
    lines.append("Archivos generados:")

    if do_excel:
        lines.append(f"  Excel:   {files.get('excel')}")
    if do_xml:
        lines.append(f"  XML:     {files.get('xml')}")

    # Resto opcionales si existen
    if files.get("report"):
        lines.append(f"  Reporte: {files.get('report')}")
    if files.get("kpis"):
        lines.append(f"  KPIs:    {files.get('kpis')}")
    if files.get("pie"):
        lines.append(f"  Pie:     {files.get('pie')}")
    if files.get("bars"):
        lines.append(f"  Barras:  {files.get('bars')}")
    if files.get("eng_reformat"):
        lines.append(f"  ENG ref.:{files.get('eng_reformat')}")

    return "\n".join(lines)


def _validate_inputs(hw: str, eng: str, station: str, do_excel: bool, do_xml: bool) -> bool:
    if not hw:
        messagebox.showerror("Error", "Selecciona el archivo HardwareDefinition.aml")
        return False
    if not eng:
        messagebox.showerror("Error", "Selecciona el archivo Engineering_Data.xml")
        return False
    if not station:
        messagebox.showerror("Error", "Indica la estación (p. ej., ST010)")
        return False
    if not (do_excel or do_xml):
        messagebox.showerror("Error", "Selecciona al menos un formato de exportación (Excel y/o XML)")
        return False

    # Comprobación básica de existencia
    hw_path, eng_path = Path(hw), Path(eng)
    if not hw_path.exists():
        messagebox.showerror("Error", f"No se encuentra el archivo:\n{hw_path}")
        return False
    if not eng_path.exists():
        messagebox.showerror("Error", f"No se encuentra el archivo:\n{eng_path}")
        return False

    return True


# -----------------------
# UI principal
# -----------------------
def main() -> None:
    root = tk.Tk()
    root.title("Signal Checker")

    # --- Fila 1: HardwareDefinition.aml ---
    tk.Label(root, text="HardwareDefinition.aml:").grid(row=0, column=0, sticky="e", padx=8, pady=6)
    entry_hw = tk.Entry(root, width=70)
    entry_hw.grid(row=0, column=1, padx=6, pady=6, sticky="we")
    btn_hw = tk.Button(
        root,
        text="Browse…",
        command=lambda: _browse_file(root, entry_hw, "Selecciona HardwareDefinition.aml",
                                     [("AML files", "*.aml"), ("All files", "*.*")]),
    )
    btn_hw.grid(row=0, column=2, padx=6, pady=6)

    # --- Fila 2: Engineering_Data.xml ---
    tk.Label(root, text="Engineering_Data.xml:").grid(row=1, column=0, sticky="e", padx=8, pady=6)
    entry_eng = tk.Entry(root, width=70)
    entry_eng.grid(row=1, column=1, padx=6, pady=6, sticky="we")
    btn_eng = tk.Button(
        root,
        text="Browse…",
        command=lambda: _browse_file(root, entry_eng, "Selecciona Engineering_Data.xml",
                                     [("XML files", "*.xml"), ("All files", "*.*")]),
    )
    btn_eng.grid(row=1, column=2, padx=6, pady=6)

    # --- Fila 3: Station ---
    tk.Label(root, text="Estación:").grid(row=2, column=0, sticky="e", padx=8, pady=6)
    entry_station = tk.Entry(root, width=70)
    entry_station.grid(row=2, column=1, padx=6, pady=6, sticky="we")

    # --- Fila 4: opciones de export ---
    var_excel = tk.IntVar(value=1)
    var_xml = tk.IntVar(value=0)
    chk_excel = tk.Checkbutton(root, text="Exportar Excel", variable=var_excel)
    chk_xml = tk.Checkbutton(root, text="Exportar XML", variable=var_xml)
    chk_excel.grid(row=3, column=1, sticky="w", padx=6)
    chk_xml.grid(row=3, column=1, sticky="e", padx=6)

    # --- Botones ejecución ---
    btn_run = tk.Button(root, text="Ejecutar", width=14)
    btn_quit = tk.Button(root, text="Cerrar", width=10, command=root.destroy)
    btn_run.grid(row=4, column=0, columnspan=2, pady=12, sticky="e")
    btn_quit.grid(row=4, column=2, pady=12, sticky="w")

    # Para expandir entrada al estirar ventana
    root.grid_columnconfigure(1, weight=1)

    # Controles a deshabilitar durante el proceso
    all_controls: list[tk.Widget] = [
        entry_hw, entry_eng, entry_station,
        btn_hw, btn_eng, chk_excel, chk_xml,
        btn_run, btn_quit
    ]

    def ui_enable():
        _set_controls_state(all_controls, "normal")

    def ui_disable():
        _set_controls_state(all_controls, "disabled")

    def on_run_clicked():
        hw = entry_hw.get().strip()
        eng = entry_eng.get().strip()
        station = entry_station.get().strip()
        do_excel = var_excel.get() == 1
        do_xml = var_xml.get() == 1

        if not _validate_inputs(hw, eng, station, do_excel, do_xml):
            return

        # Deshabilitar controles + mostrar diálogo de “Procesando…”
        ui_disable()
        dlg = _show_processing_dialog(root)

        def worker():
            try:
                # Ejecutar lógica principal (bloqueante) en worker
                result = run(hw, eng, station, do_excel, do_xml)
            except Exception as exc:
                tb_text = traceback.format_exc()

                def ui_fail(err: Exception, tb: str):
                    try:
                        dlg.destroy()
                    except tk.TclError:
                        pass
                    ui_enable()
                    # Mostrar error y log en consola
                    messagebox.showerror("Error", f"{type(err).__name__}: {err}")
                    print(tb, flush=True)

                # Volver al hilo de Tk pasando la excepción capturada
                root.after(0, lambda e=exc, t=tb_text: ui_fail(e, t))
                return

            # Si todo OK, formatear resumen y notificar en UI
            summary = _format_summary(result, station, do_excel, do_xml)

            def ui_done():
                try:
                    dlg.destroy()
                except tk.TclError:
                    pass
                ui_enable()
                messagebox.showinfo("Proceso finalizado", summary)

            root.after(0, ui_done)

        threading.Thread(target=worker, daemon=True).start()

    btn_run.configure(command=on_run_clicked)

    # Tamaño inicial
    root.minsize(720, 240)
    root.mainloop()


if __name__ == "__main__":
    main()
