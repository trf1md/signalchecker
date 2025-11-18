# prueba_mejora/core/export/pdf_report.py
from __future__ import annotations

from pathlib import Path
from typing import List, Dict, Any, Optional

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, ListFlowable, ListItem
)
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from core.models import ComparisonResult  # r.eng, r.hw, r.status, r.note


def _pad_station(station: str) -> str:
    s = station.strip().lower().replace("st", "")
    try:
        n = int(s)
        return f"st{n:03d}"
    except Exception:
        return f"st{station}"


def _responsable_from_status(status: str) -> str:
    s = status.upper()
    if s == "MISSING_IN_PLC":
        return "PLC"
    if s == "MISSING_IN_EPLAN":
        return "EPLAN"
    if s in ("WRONG_MODULE", "WRONG_POSITION"):
        return "Ambos"
    return "—"


def _nl_metrics_paragraph(kpi: Dict[str, Any], station: str) -> Paragraph:
    total = kpi.get("total", 0)
    ok_c, ok_p   = kpi.get("ok_count", 0), kpi.get("ok_pct", 0.0)
    mi_plc_c, mi_plc_p = kpi.get("missing_in_plc_count", 0), kpi.get("missing_in_plc_pct", 0.0)
    mi_epl_c, mi_epl_p = kpi.get("missing_in_eplan_count", 0), kpi.get("missing_in_eplan_pct", 0.0)
    wm_c, wm_p   = kpi.get("wrong_module_count", 0), kpi.get("wrong_module_pct", 0.0)
    wp_c, wp_p   = kpi.get("wrong_position_count", 0), kpi.get("wrong_position_pct", 0.0)

    txt = (
        f"<b>{station.upper()}</b>: se han analizado <b>{total}</b> señales.<br/>"
        f"Coinciden correctamente <b>{ok_c}</b> (<b>{ok_p:.2f}%</b>).<br/>"
        f"Faltan en PLC <b>{mi_plc_c}</b> (<b>{mi_plc_p:.2f}%</b>).<br/>"
        f"Faltan en EPLAN <b>{mi_epl_c}</b> (<b>{mi_epl_p:.2f}%</b>).<br/>"
        f"Hay <b>{wm_c}</b> con módulo erróneo (<b>{wm_p:.2f}%</b>).<br/>"
        f"Y <b>{wp_c}</b> con posición errónea (<b>{wp_p:.2f}%</b>)."
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Justify", parent=styles["BodyText"], alignment=4, leading=14))
    return Paragraph(txt, styles["Justify"])


def _maybe_image(path: Optional[str], maxw: float) -> Optional[Image]:
    if not path:
        return None
    p = Path(path)
    if not p.exists():
        return None
    img = Image(str(p))
    if img.drawWidth > maxw:
        ratio = maxw / img.drawWidth
        img.drawWidth = maxw
        img.drawHeight *= ratio
    return img


# -------- To-Do como INSTRUCCIONES (no tabla ancha) --------
def _mk_instruction(r: ComparisonResult) -> str:
    """Genera la instrucción textual para un ítem del to-do."""
    status = str(r.status).upper()
    # Campos base
    bmk   = (r.hw.bmk if r.hw and r.hw.bmk else (r.eng.bmk if r.eng else "")) or "—"
    name  = (r.hw.name if r.hw and r.hw.name else (r.eng.name if r.eng else "")) or "—"
    typ   = (r.hw.typec if r.hw and r.hw.typec else (r.eng.typec if r.eng else "")) or "—"
    ch    = (r.hw.channel if r.hw and r.hw.channel else (r.eng.channel if r.eng else "")) or "—"
    note  = (r.note or "").strip()

    if status == "MISSING_IN_PLC":
        base = (f"<b>PLC:</b> Crear en PLC la señal <b>{bmk}</b> "
                f"({name}, tipo {typ}, canal {ch}) según EPLAN.")
    elif status == "MISSING_IN_EPLAN":
        base = (f"<b>EPLAN:</b> Añadir en EPLAN la señal <b>{bmk}</b> "
                f"({name}, tipo {typ}, canal {ch}) según PLC.")
    elif status == "WRONG_MODULE":
        base = (f"<b>Ambos:</b> Corregir <b>módulo</b> de la señal <b>{bmk}</b> "
                f"({name}). Verificar coherencia PLC ↔ EPLAN.")
    elif status == "WRONG_POSITION":
        base = (f"<b>Ambos:</b> Corregir <b>posición/canal</b> de la señal <b>{bmk}</b> "
                f"({name}). Verificar coherencia PLC ↔ EPLAN.")
    else:
        return ""  # OK u otros, no se listan en To-Do

    if note:
        base += f" <i>Nota:</i> {note}."
    return base


def _todo_instructions(results: List[ComparisonResult], styles: Dict[str, ParagraphStyle]) -> ListFlowable:
    """Devuelve una lista de instrucciones con checkbox a la izquierda (dos columnas estrechas)."""
    items: list[ListItem] = []
    body = ParagraphStyle(
        name="todo_body", parent=styles["BodyText"], fontSize=9, leading=12
    )

    # Construimos una lista de pequeñas tablas 2-col: [checkbox][instrucción]
    for r in results:
        if str(r.status).upper() == "OK":
            continue
        text = _mk_instruction(r)
        if not text:
            continue

        # Columna 1: casilla (celda vacía con borde)
        checkbox = Table(
            [[""]],
            colWidths=[0.6 * cm],
            rowHeights=[0.6 * cm]
        )
        checkbox.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#808080")),
            ("BACKGROUND", (0, 0), (-1, -1), colors.white)
        ]))

        paragraph = Paragraph(text, body)
        row = Table(
            [[checkbox, paragraph]],
            colWidths=[0.7 * cm, None]  # segunda columna ocupa el ancho restante
        )
        row.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))

        items.append(ListItem(row, leftIndent=0, spaceBefore=3, spaceAfter=3))

    return ListFlowable(items, bulletType="bullet", start="",
                        leftIndent=0, spaceBefore=4, spaceAfter=6)


# -------- Anexo (opcional) --------
def _append_report_text(elements: list, report_path: Optional[str]) -> None:
    if not report_path:
        return
    p = Path(report_path)
    if not p.exists():
        return
    styles = getSampleStyleSheet()
    mono = ParagraphStyle(name="mono", parent=styles["Code"], fontName="Courier", fontSize=8, leading=10)
    elements.append(Paragraph("<b>Anexo: Detalle textual</b>", styles["Heading3"]))
    elements.append(Spacer(1, 0.2 * cm))
    for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        elements.append(Paragraph(line.replace("  ", "&nbsp;&nbsp;"), mono))
    elements.append(Spacer(1, 0.4 * cm))


# -------- Export principal --------
def export_pdf_report(
    station: str,
    kpi: Dict[str, Any],
    files: Dict[str, str],
    results: List[ComparisonResult],
    out_dir: str | Path,
) -> Path:
    """PDF: título → métricas NL → gráficas → To-Do (instrucciones) → anexo opcional."""
    st = _pad_station(station)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"informe_{st}.pdf"

    styles = getSampleStyleSheet()
    title = Paragraph(f"SignalChecker – Informe {st.upper()}", styles["Title"])

    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        rightMargin=1.6 * cm, leftMargin=1.6 * cm,
        topMargin=1.6 * cm, bottomMargin=1.6 * cm,
        title=f"Informe {st.upper()}",
        author="SignalChecker",
    )

    elements: list = [title, Spacer(1, 0.4 * cm)]
    elements.append(_nl_metrics_paragraph(kpi, st))
    elements.append(Spacer(1, 0.6 * cm))

    # Gráficas (ajustadas al ancho disponible)
    maxw = doc.width  # ancho disponible tras márgenes
    bars = _maybe_image(files.get("bars"), maxw=maxw)
    pie  = _maybe_image(files.get("pie"),  maxw=maxw)
    if bars:
        elements.append(Paragraph("<b>Gráfico de barras</b>", styles["Heading3"]))
        elements.append(Spacer(1, 0.2 * cm))
        elements.append(bars)
        elements.append(Spacer(1, 0.4 * cm))
    if pie:
        elements.append(Paragraph("<b>Gráfico de distribución</b>", styles["Heading3"]))
        elements.append(Spacer(1, 0.2 * cm))
        elements.append(pie)
        elements.append(Spacer(1, 0.6 * cm))

    # To-Do como instrucciones
    elements.append(Paragraph("<b>Trabajo pendiente (To-Do)</b>", styles["Heading2"]))
    elements.append(Spacer(1, 0.1 * cm))
    elements.append(Paragraph(
        "Cada elemento muestra una instrucción clara para el responsable indicado; marca la casilla al completar.",
        styles["BodyText"])
    )
    elements.append(Spacer(1, 0.2 * cm))
    elements.append(_todo_instructions(results, styles))
    elements.append(Spacer(1, 0.4 * cm))

    # Anexo (opcional)
    _append_report_text(elements, files.get("report"))

    doc.build(elements)
    return out_path
