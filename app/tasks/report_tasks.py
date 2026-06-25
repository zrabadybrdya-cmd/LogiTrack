import os
import logging
from datetime import datetime
from app.celery_app import celery_app
from app.config import settings

logger = logging.getLogger(__name__)


@celery_app.task(
    name="app.tasks.report_tasks.generate_excel_report",
    bind=True,
    max_retries=2,
)
def generate_excel_report(self, report_data: dict) -> dict:
    """Generate Excel report in background"""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.utils import get_column_letter

        wb = openpyxl.Workbook()

        # Summary Sheet
        ws_summary = wb.active
        ws_summary.title = "خلاصه گزارش"

        header_font = Font(bold=True, size=12)
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")

        # Summary data
        summary_data = [
            ["شاخص", "مقدار"],
            ["تاریخ تولید گزارش", report_data.get("generated_at", "")],
            ["کل سفارشات", report_data.get("total_orders", 0)],
            ["سفارشات تحویل‌داده‌شده", report_data.get("delivered_orders", 0)],
            ["سفارشات در انتظار", report_data.get("pending_orders", 0)],
            ["درآمد کل (تومان)", report_data.get("total_revenue", 0)],
            ["اقلام کم‌موجودی", report_data.get("low_stock_count", 0)],
        ]

        for row_idx, row_data in enumerate(summary_data, 1):
            for col_idx, value in enumerate(row_data, 1):
                cell = ws_summary.cell(row=row_idx, column=col_idx, value=value)
                if row_idx == 1:
                    cell.font = header_font
                    cell.fill = header_fill
                    cell.alignment = Alignment(horizontal="center")

        ws_summary.column_dimensions['A'].width = 30
        ws_summary.column_dimensions['B'].width = 30

        # Orders Sheet
        ws_orders = wb.create_sheet("سفارشات")
        orders = report_data.get("orders", [])

        order_headers = [
            "شماره سفارش", "محصول", "تعداد", "وضعیت",
            "مقصد", "وزن (kg)", "تاریخ ایجاد"
        ]
        for col_idx, header in enumerate(order_headers, 1):
            cell = ws_orders.cell(row=1, column=col_idx, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center")

        for row_idx, order in enumerate(orders, 2):
            ws_orders.cell(row=row_idx, column=1, value=order.get("order_number"))
            ws_orders.cell(row=row_idx, column=2, value=order.get("product"))
            ws_orders.cell(row=row_idx, column=3, value=order.get("quantity"))
            ws_orders.cell(row=row_idx, column=4, value=order.get("status"))
            ws_orders.cell(row=row_idx, column=5, value=order.get("destination"))
            ws_orders.cell(row=row_idx, column=6, value=order.get("weight"))
            ws_orders.cell(row=row_idx, column=7, value=order.get("created_at"))

        for col_idx in range(1, len(order_headers) + 1):
            ws_orders.column_dimensions[get_column_letter(col_idx)].width = 20

        # Low Stock Sheet
        ws_stock = wb.create_sheet("موجودی بحرانی")
        low_stock = report_data.get("low_stock_items", [])

        stock_headers = ["محصول", "انبار", "موجودی فعلی", "نقطه سفارش‌دهی"]
        for col_idx, header in enumerate(stock_headers, 1):
            cell = ws_stock.cell(row=1, column=col_idx, value=header)
            cell.font = header_font
            cell.fill = PatternFill(
                start_color="FF0000", end_color="FF0000", fill_type="solid"
            )
            cell.alignment = Alignment(horizontal="center")

        for row_idx, item in enumerate(low_stock, 2):
            ws_stock.cell(row=row_idx, column=1, value=item.get("product"))
            ws_stock.cell(row=row_idx, column=2, value=item.get("warehouse"))
            ws_stock.cell(row=row_idx, column=3, value=item.get("quantity"))
            ws_stock.cell(row=row_idx, column=4, value=item.get("reorder_point"))

        # Save file
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = f"report_{timestamp}.xlsx"
        filepath = os.path.join(settings.REPORTS_DIR, filename)
        os.makedirs(settings.REPORTS_DIR, exist_ok=True)
        wb.save(filepath)

        logger.info(f"Excel report generated: {filepath}")
        return {"status": "completed", "file": filename, "path": filepath}

    except Exception as exc:
        logger.error(f"Excel report generation failed: {exc}")
        raise self.retry(exc=exc, countdown=30)


@celery_app.task(
    name="app.tasks.report_tasks.generate_pdf_report",
    bind=True,
    max_retries=2,
)
def generate_pdf_report(self, report_data: dict) -> dict:
    """Generate PDF report in background"""
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import (
            SimpleDocTemplate, Table, TableStyle,
            Paragraph, Spacer
        )
        from reportlab.lib.enums import TA_CENTER, TA_RIGHT

        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = f"report_{timestamp}.pdf"
        filepath = os.path.join(settings.REPORTS_DIR, filename)
        os.makedirs(settings.REPORTS_DIR, exist_ok=True)

        doc = SimpleDocTemplate(filepath, pagesize=A4)
        styles = getSampleStyleSheet()
        story = []

        # Title
        title_style = ParagraphStyle(
            name='Title',
            parent=styles['Title'],
            alignment=TA_CENTER,
            fontSize=18,
            spaceAfter=20,
        )
        story.append(Paragraph("گزارش لجیستیک LogiTrack", title_style))
        story.append(
            Paragraph(f"تاریخ: {report_data.get('generated_at', '')}", styles['Normal'])
        )
        story.append(Spacer(1, 0.3 * inch))

        # Summary Table
        summary_title = ParagraphStyle(
            name='SectionTitle', parent=styles['Heading2'], fontSize=14
        )
        story.append(Paragraph("خلاصه آماری", summary_title))

        summary_table_data = [
            ["شاخص", "مقدار"],
            ["کل سفارشات", str(report_data.get("total_orders", 0))],
            ["سفارشات تحویل‌داده‌شده", str(report_data.get("delivered_orders", 0))],
            ["سفارشات در انتظار", str(report_data.get("pending_orders", 0))],
            ["درآمد کل", f"{report_data.get('total_revenue', 0):,.0f}"],
            ["اقلام کم‌موجودی", str(report_data.get("low_stock_count", 0))],
        ]

        summary_table = Table(summary_table_data, colWidths=[3 * inch, 3 * inch])
        summary_table.setStyle(
            TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4472C4')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#D9E1F2')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#D9E1F2')]),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ])
        )
        story.append(summary_table)
        story.append(Spacer(1, 0.5 * inch))

        # Orders Table
        story.append(Paragraph("لیست سفارشات", summary_title))
        orders = report_data.get("orders", [])[:50]  # Limit for PDF

        if orders:
            order_table_data = [
                ["شماره سفارش", "محصول", "تعداد", "وضعیت", "وزن"]
            ] + [
                [
                    o.get("order_number", ""),
                    o.get("product", "")[:20],
                    str(o.get("quantity", "")),
                    o.get("status", ""),
                    f"{o.get('weight', 0):.1f}kg",
                ]
                for o in orders
            ]

            order_table = Table(
                order_table_data,
                colWidths=[1.5 * inch, 1.8 * inch, 0.8 * inch, 1 * inch, 0.9 * inch],
            )
            order_table.setStyle(
                TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4472C4')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, -1), 8),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#EBF3FB')]),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ])
            )
            story.append(order_table)

        doc.build(story)
        logger.info(f"PDF report generated: {filepath}")
        return {"status": "completed", "file": filename, "path": filepath}

    except Exception as exc:
        logger.error(f"PDF report generation failed: {exc}")
        raise self.retry(exc=exc, countdown=30)