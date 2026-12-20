"""Readable, typed Excel output shared by Cashbook reports."""

from datetime import date, datetime

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


BLUE = '24558C'
PALE_BLUE = 'EAF3FF'
STRIPE = 'F5F8FC'
MONEY_FORMAT = '#,##0.00;[Red](#,##0.00);0.00'


def _title(sheet, title, subtitle, column_count):
    sheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=column_count)
    cell = sheet.cell(1, 1, title)
    cell.font = Font(name='Aptos Display', size=16, bold=True, color='FFFFFF')
    cell.fill = PatternFill('solid', fgColor=BLUE)
    cell.alignment = Alignment(vertical='center')
    sheet.row_dimensions[1].height = 32
    sheet.merge_cells(start_row=2, start_column=1, end_row=2, end_column=column_count)
    sheet.cell(2, 1, subtitle).font = Font(name='Aptos', size=10, color='52677D')
    sheet.row_dimensions[2].height = 24


def _table(sheet, rows, start_row=4):
    headers = list(rows[0])
    for col, key in enumerate(headers, 1):
        cell = sheet.cell(start_row, col, key.replace('_', ' ').title())
        cell.fill = PatternFill('solid', fgColor=BLUE)
        cell.font = Font(name='Aptos', bold=True, color='FFFFFF')
        cell.alignment = Alignment(vertical='center', wrap_text=True)
        sheet.column_dimensions[get_column_letter(col)].width = min(
            48, max(15, len(key) + 5, max(len(str(row.get(key) or '')) for row in rows) + 2))
    sheet.row_dimensions[start_row].height = 25

    for row_number, row in enumerate(rows, start_row + 1):
        is_total = any(
            str(row.get(key, '')).casefold().startswith(('total', 'net ', 'closing balance', 'summary'))
            for key in ('section', 'category', 'name', 'label')
        )
        for col, key in enumerate(headers, 1):
            value = row.get(key)
            cell = sheet.cell(row_number, col, value)
            cell.font = Font(name='Aptos', size=10, bold=is_total, color='263342')
            cell.alignment = Alignment(vertical='center', wrap_text=True,
                                       horizontal='right' if isinstance(value, (float, int))
                                       and not isinstance(value, bool) else 'left')
            if isinstance(value, (float, int)) and not isinstance(value, bool):
                cell.number_format = MONEY_FORMAT if key not in ('id', 'count', 'transaction_count', 'gst_percentage') else '#,##0.##'
            elif isinstance(value, (date, datetime)):
                cell.number_format = 'dd/mm/yyyy'
            if is_total or row_number % 2 == 0:
                cell.fill = PatternFill('solid', fgColor=PALE_BLUE if is_total else STRIPE)
        sheet.row_dimensions[row_number].height = 21

    sheet.freeze_panes = f'A{start_row + 1}'
    sheet.auto_filter.ref = f'A{start_row}:{get_column_letter(len(headers))}{start_row + len(rows)}'
    sheet.sheet_view.showGridLines = False
    sheet.print_options.horizontalCentered = True
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    sheet.page_setup.fitToWidth = 1
    sheet.print_title_rows = f'1:{start_row}'


def export_report(report, file_path):
    """Write styled detail rows and, for GST returns, the actual return boxes."""
    rows = report.get_export_rows()
    if not rows:
        return False

    workbook = Workbook()
    result = report.results if isinstance(report.results, dict) else {}
    period = result.get('period', {}) if isinstance(result.get('period'), dict) else {}
    date_from = period.get('from') or result.get('date_from') or getattr(report, 'date_from', '')
    date_to = period.get('to') or result.get('date_to') or getattr(report, 'date_to', '')
    subtitle = (f'{date_from} to {date_to}' if date_from and date_to
                else getattr(report, 'description', ''))
    boxes = (result.get('summary') or {}).get('boxes') if isinstance(result.get('summary'), dict) else None
    if boxes:
        summary_sheet = workbook.active
        summary_sheet.title = 'GST Return'
        _title(summary_sheet, 'GST Return', subtitle, 2)
        summary_rows = [
            {'box': f'Box {number}', 'amount': boxes.get(f'box_{number}', 0)}
            for number in range(5, 16)
        ]
        _table(summary_sheet, summary_rows)
        summary_sheet.column_dimensions['A'].width = 22
        summary_sheet.column_dimensions['B'].width = 24
        summary_sheet.cell(15, 1).font = Font(name='Aptos', bold=True, color=BLUE)
        detail_sheet = workbook.create_sheet('Transactions')
    else:
        detail_sheet = workbook.active
        detail_sheet.title = 'Report'

    _title(detail_sheet, getattr(report, 'report_name', 'Cashbook Report'), subtitle,
           len(rows[0]))
    _table(detail_sheet, rows)
    workbook.save(file_path)
    return True
