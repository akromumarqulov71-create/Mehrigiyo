import base64
import io

import qrcode
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from io import BytesIO


def generate_qr_code(data):
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(str(data))
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    img_base64 = base64.b64encode(buffer.getvalue()).decode()
    return f"data:image/png;base64,{img_base64}"


def generate_receipt_pdf(patient_data, queue_data, payment_data, branding_data=None):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        topMargin=1 * cm,
        bottomMargin=1 * cm,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
    )
    styles = getSampleStyleSheet()
    elements = []

    clinic_name = "Mehrigiyo Denov"
    if branding_data:
        clinic_name = branding_data.get("clinic_name", clinic_name)

    title_style = ParagraphStyle("Title", parent=styles["Title"], fontSize=16, alignment=1)
    elements.append(Paragraph(clinic_name, title_style))
    elements.append(Spacer(1, 5 * mm))

    normal_style = styles["Normal"]

    if branding_data:
        elements.append(Paragraph(f"Tel: {branding_data.get('phone', '')}", normal_style))
        elements.append(Paragraph(f"Manzil: {branding_data.get('address', '')}", normal_style))
    elements.append(Spacer(1, 5 * mm))

    data = [
        ["Chek raqami:", payment_data.get("receipt_number", "N/A")],
        ["Sana:", payment_data.get("date", "")],
        ["Bemor ID:", patient_data.get("patient_id", "")],
        ["F.I.O:", patient_data.get("full_name", "")],
        ["Telefon:", patient_data.get("phone", "")],
        ["Navbat:", queue_data.get("queue_number", "")],
        ["Shifokor:", queue_data.get("doctor_name", "")],
        ["Xizmat:", queue_data.get("service_name", "")],
        ["To'lov usuli:", payment_data.get("payment_method", "")],
        ["Summa:", f"{payment_data.get('amount', 0):,.0f} so'm"],
    ]

    table = Table(data, colWidths=[120, 280])
    table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 11),
        ("ALIGN", (0, 0), (0, -1), "RIGHT"),
        ("ALIGN", (1, 0), (1, -1), "LEFT"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("LINEBELOW", (0, -1), (-1, -1), 1, colors.black),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 10 * mm))

    qr_data = generate_qr_code(patient_data.get("patient_id", ""))
    if qr_data.startswith("data:"):
        qr_b64 = qr_data.split(",")[1]
        qr_img = Image(BytesIO(base64.b64decode(qr_b64)), width=40 * mm, height=40 * mm)
        elements.append(qr_img)

    elements.append(Spacer(1, 5 * mm))
    elements.append(Paragraph("Rahmat! Sog'ligingiz bizning ustuvorligimiz.", normal_style))

    doc.build(elements)
    buffer.seek(0)
    return buffer


def generate_lab_result_pdf(order_data, patient_data, results, branding_data=None):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
    )
    styles = getSampleStyleSheet()
    elements = []

    clinic_name = "Mehrigiyo Denov"
    if branding_data:
        clinic_name = branding_data.get("clinic_name", clinic_name)

    title_style = ParagraphStyle("Title", parent=styles["Title"], fontSize=16, alignment=1)
    elements.append(Paragraph(f"{clinic_name} — Laboratoriya natijalari", title_style))
    elements.append(Spacer(1, 5 * mm))

    normal_style = styles["Normal"]
    elements.append(Paragraph(f"Bemor: {patient_data.get('full_name', '')} (ID: {patient_data.get('patient_id', '')})", normal_style))
    elements.append(Paragraph(f"Sana: {order_data.get('created_at', '')[:10]}", normal_style))
    elements.append(Spacer(1, 5 * mm))

    table_data = [["Tahlil", "Natija", "Birlik", "Normal", "Holat"]]
    for r in results:
        test = r.get("test", {})
        status = "✓" if r.get("is_normal", True) else "⚠"
        table_data.append([
            test.get("name", ""),
            r.get("value", ""),
            test.get("unit", ""),
            test.get("normal_range", ""),
            status,
        ])

    table = Table(table_data, colWidths=[100, 80, 60, 80, 40])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0d6efd")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(table)

    doc.build(elements)
    buffer.seek(0)
    return buffer


def generate_prescription_pdf(patient_data, doctor_data, prescription_text, medications, branding_data=None):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        topMargin=1 * cm,
        bottomMargin=1 * cm,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
    )
    styles = getSampleStyleSheet()
    elements = []

    clinic_name = "Mehrigiyo Denov"
    if branding_data:
        clinic_name = branding_data.get("clinic_name", clinic_name)

    title_style = ParagraphStyle("Title", parent=styles["Title"], fontSize=16, alignment=1)
    elements.append(Paragraph(f"{clinic_name} — Retsept", title_style))
    elements.append(Spacer(1, 5 * mm))

    normal_style = styles["Normal"]
    elements.append(Paragraph(f"Bemor: {patient_data.get('full_name', '')} (ID: {patient_data.get('patient_id', '')})", normal_style))
    elements.append(Paragraph(f"Shifokor: {doctor_data.get('full_name', '')} — {doctor_data.get('specialization', '')}", normal_style))
    elements.append(Spacer(1, 5 * mm))
    elements.append(Paragraph("Davolash:", styles["Heading2"]))
    elements.append(Paragraph(prescription_text, normal_style))
    elements.append(Spacer(1, 5 * mm))

    if medications:
        elements.append(Paragraph("Dorilar:", styles["Heading2"]))
        med_data = [["Dori nomi", "Doza", "Kuniga", "Muddati"]]
        for med in medications:
            med_data.append([med.get("name", ""), med.get("dosage", ""), med.get("frequency", ""), med.get("duration", "")])
        table = Table(med_data, colWidths=[150, 80, 80, 80])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#198754")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
        ]))
        elements.append(table)

    doc.build(elements)
    buffer.seek(0)
    return buffer
