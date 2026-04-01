"""
Export service: generates PDF and Excel files from study plans.
"""
import io
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

DAY_NAMES_FR = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
DAY_NAMES_EN = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

SLOT_TYPE_COLORS = {
    "study": colors.HexColor("#4A90D9"),
    "review": colors.HexColor("#F5A623"),
    "break": colors.HexColor("#7ED321"),
}

SLOT_TYPE_FILLS = {
    "study": "4A90D9",
    "review": "F5A623",
    "break": "7ED321",
}


def export_pdf(plan_data: list[dict], plan_name: str, lang: str = "fr") -> bytes:
    """Generate a PDF from the study plan."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), topMargin=1 * cm, bottomMargin=1 * cm)
    styles = getSampleStyleSheet()
    elements = []

    # Title
    title = Paragraph(f"<b>{plan_name}</b>", styles["Title"])
    elements.append(title)
    elements.append(Spacer(1, 0.5 * cm))

    day_names = DAY_NAMES_FR if lang == "fr" else DAY_NAMES_EN

    # Group by day
    days_data: dict[int, list[dict]] = {}
    for slot in plan_data:
        day = slot["day_of_week"]
        days_data.setdefault(day, []).append(slot)

    # Build table
    header = ["Heure" if lang == "fr" else "Time", "Matière" if lang == "fr" else "Subject", "Type"]
    for day in sorted(days_data.keys()):
        elements.append(Paragraph(f"<b>{day_names[day]}</b>", styles["Heading2"]))
        elements.append(Spacer(1, 0.2 * cm))

        table_data = [header]
        row_colors = []
        for slot in sorted(days_data[day], key=lambda x: x["start_time"]):
            table_data.append([
                f"{slot['start_time']} - {slot['end_time']}",
                slot["subject"],
                slot["slot_type"],
            ])
            row_colors.append(SLOT_TYPE_COLORS.get(slot["slot_type"], colors.white))

        table = Table(table_data, colWidths=[5 * cm, 12 * cm, 4 * cm])
        style_commands = [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#333333")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F5F5F5"), colors.white]),
        ]
        for i, color in enumerate(row_colors, start=1):
            style_commands.append(("BACKGROUND", (2, i), (2, i), color))
            style_commands.append(("TEXTCOLOR", (2, i), (2, i), colors.white))

        table.setStyle(TableStyle(style_commands))
        elements.append(table)
        elements.append(Spacer(1, 0.5 * cm))

    doc.build(elements)
    return buffer.getvalue()


def export_excel(plan_data: list[dict], plan_name: str, lang: str = "fr") -> bytes:
    """Generate an Excel file from the study plan."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = plan_name[:31]  # Excel sheet name limit

    day_names = DAY_NAMES_FR if lang == "fr" else DAY_NAMES_EN
    header_font = Font(bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill(start_color="333333", end_color="333333", fill_type="solid")
    border = Border(
        left=Side(style="thin"), right=Side(style="thin"),
        top=Side(style="thin"), bottom=Side(style="thin"),
    )

    # Headers
    headers = [
        "Jour" if lang == "fr" else "Day",
        "Heure" if lang == "fr" else "Time",
        "Matière" if lang == "fr" else "Subject",
        "Type",
        "Difficulté" if lang == "fr" else "Difficulty",
    ]
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
        cell.border = border

    # Data
    row = 2
    for slot in sorted(plan_data, key=lambda x: (x["day_of_week"], x["start_time"])):
        ws.cell(row=row, column=1, value=day_names[slot["day_of_week"]]).border = border
        ws.cell(row=row, column=2, value=f"{slot['start_time']} - {slot['end_time']}").border = border
        ws.cell(row=row, column=3, value=slot["subject"]).border = border

        type_cell = ws.cell(row=row, column=4, value=slot["slot_type"])
        type_cell.border = border
        fill_color = SLOT_TYPE_FILLS.get(slot["slot_type"], "FFFFFF")
        type_cell.fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")
        type_cell.font = Font(color="FFFFFF")

        ws.cell(row=row, column=5, value=slot.get("difficulty", "")).border = border
        row += 1

    # Auto-fit columns
    for col in range(1, 6):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col)].width = 18

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
