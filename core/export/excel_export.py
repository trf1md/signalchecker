# prueba_mejora/core/export/excel_export.py
from __future__ import annotations

from typing import List
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment
from openpyxl.utils import get_column_letter
from core.models import ComparisonResult


def export_to_excel(results: List[ComparisonResult], out_path: str) -> None:
    wb = Workbook()
    sh = wb.active
    sh.title = "SignalChecker"

    bold = Font(bold=True)
    center = Alignment(horizontal="center", vertical="center")
    wrap = Alignment(wrap_text=True, vertical="top")

    # Fila 1: cabeceras agrupadas PLC / EPLAN
    sh.merge_cells(start_row=1, start_column=1, end_row=1, end_column=5)
    c1 = sh.cell(row=1, column=1, value="PLC data (EngineeringData)")
    c1.font, c1.alignment = bold, center

    sh.merge_cells(start_row=1, start_column=6, end_row=1, end_column=10)
    c2 = sh.cell(row=1, column=6, value="Eplan data (HardwareDefinition)")
    c2.font, c2.alignment = bold, center

    # Fila 2: cabeceras detalladas
    headers = [
        "EngName", "EngBMK", "EngModule", "EngType", "EngChannel",
        "HwName",  "HwBMK",  "HwModule",  "HwType",  "HwChannel",
        "Comments", "Status", "Notes",
    ]
    for i, h in enumerate(headers, 1):
        cell = sh.cell(row=2, column=i, value=h)
        cell.font = bold
        cell.alignment = center

    # Congelar encabezados y activar filtro
    sh.freeze_panes = "A3"
    sh.auto_filter.ref = f"A2:{get_column_letter(len(headers))}2"

    # Utilidad local para forzar texto (evitar cambios de formato de Excel)
    def _text(v: str | None) -> str:
        if not v:
            return ""
        return f"'{str(v)}"

    # Escribir filas
    for r in results:
        e = r.eng
        h = r.hw
        comment = (h.comment if h and h.comment else (e.comment if e and e.comment else ""))

        row = [
            _text(e.name) if e else "",
            _text(e.bmk) if e else "",
            e.module if e else "",
            e.typec if e else "",
            e.channel if e else "",
            _text(h.name) if h else "",
            _text(h.bmk) if h else "",
            h.module if h else "",
            h.typec if h else "",
            h.channel if h else "",
            comment or "",
            r.status,
            r.note or "",
        ]
        sh.append(row)

        # Colorear fila según estado
        fill = None
        if r.status == "OK":
            fill = PatternFill(start_color="5CD936", end_color="5CD936", fill_type="solid")
        elif r.status == "WRONG_POSITION":
            fill = PatternFill(start_color="439AB1", end_color="439AB1", fill_type="solid")
        elif r.status == "Módulo incorrecto":
            fill = PatternFill(start_color="BB81CF", end_color="BB81CF", fill_type="solid")
        elif r.status == "Señal no existente en PLC":
            fill = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
        elif r.status == "Señal no existente en EPLAN":
            fill = PatternFill(start_color="FF0000", end_color="FF0000", fill_type="solid")

        last = sh.max_row
        # Wrap en comentarios + aplicar relleno en toda la fila si procede
        sh.cell(row=last, column=11).alignment = wrap
        if fill:
            for col in range(1, len(headers) + 1):
                sh.cell(row=last, column=col).fill = fill

    # Autoancho de columnas
    col_widths: dict[int, int] = {}
    for row in sh.iter_rows(min_row=1, max_row=sh.max_row, max_col=len(headers)):
        for cell in row:
            v = "" if cell.value is None else str(cell.value)
            col_widths[cell.column] = max(col_widths.get(cell.column, 0), len(v))

    # Ajustar con límites razonables
    for col_idx, width in col_widths.items():
        adj = max(10, min(width + 2, 45))
        col_letter = get_column_letter(col_idx)  # <- evita MergedCell.column_letter
        sh.column_dimensions[col_letter].width = adj

    wb.save(out_path)
