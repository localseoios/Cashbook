"""
Enhanced Export Handlers for Cashbook Application
Provides Excel export with formatting, scheduled reports, and email distribution
"""
import os
import json
import smtplib
import schedule
import time
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
import sqlite3

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
    from openpyxl.utils.dataframe import dataframe_to_rows
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False


class ExcelExporter:
    """Enhanced Excel export with formatting and styling"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        
        if not EXCEL_AVAILABLE:
            raise ImportError("openpyxl is required for Excel export. Install with: pip install openpyxl")
    
    def export_report_to_excel(self, report_data: List[Dict], filename: str, 
                              title: str = "Report", formatting_options: Dict = None) -> str:
        """Export report data to Excel with formatting"""
        formatting_options = formatting_options or {}
        
        # Create workbook and worksheet
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Report"
        
        if not report_data:
            ws['A1'] = "No data available"
            wb.save(filename)
            return filename
        
        # Add title
        if title:
            ws['A1'] = title
            ws['A1'].font = Font(size=16, bold=True)
            ws.merge_cells('A1:' + chr(ord('A') + len(report_data[0]) - 1) + '1')
            ws['A1'].alignment = Alignment(horizontal='center')
            
            # Add generation date
            ws['A2'] = f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            ws['A2'].font = Font(size=10, italic=True)
            ws.merge_cells('A2:' + chr(ord('A') + len(report_data[0]) - 1) + '2')
            
            start_row = 4
        else:
            start_row = 1
        
        # Add headers
        headers = list(report_data[0].keys())
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=start_row, column=col, value=header)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            cell.border = Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )
            cell.alignment = Alignment(horizontal='center')
        
        # Add data
        for row_idx, row_data in enumerate(report_data, start_row + 1):
            for col_idx, (key, value) in enumerate(row_data.items(), 1):
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                
                # Apply formatting based on data type
                if isinstance(value, (int, float)) and key.lower() not in ['id', 'count']:
                    cell.number_format = '#,##0.00'
                elif 'date' in key.lower() and value:
                    try:
                        if isinstance(value, str):
                            date_value = datetime.strptime(value, '%Y-%m-%d')
                            cell.value = date_value
                        cell.number_format = 'mm/dd/yyyy'
                    except Exception:
                        pass
                
                # Add borders
                cell.border = Border(
                    left=Side(style='thin'),
                    right=Side(style='thin'),
                    top=Side(style='thin'),
                    bottom=Side(style='thin')
                )
                
                # Alternate row colors
                if row_idx % 2 == 0:
                    cell.fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
        
        # Auto-adjust column widths
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except Exception:
                    pass
            
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        # Add totals row if numeric data exists
        if formatting_options.get('add_totals', True):
            self._add_totals_row(ws, report_data, start_row, headers)
        
        # Add charts if requested
        if formatting_options.get('add_charts', False):
            self._add_charts(ws, report_data, headers)
        
        # Save workbook
        wb.save(filename)
        return filename
    
    def _add_totals_row(self, ws, report_data, start_row, headers):
        """Add totals row for numeric columns"""
        if not report_data:
            return
        
        totals_row = len(report_data) + start_row + 1
        
        # Calculate totals for numeric columns
        for col_idx, header in enumerate(headers, 1):
            if col_idx == 1:
                cell = ws.cell(row=totals_row, column=col_idx, value="TOTAL")
                cell.font = Font(bold=True)
            else:
                # Check if column contains numeric data
                numeric_values = []
                for row_data in report_data:
                    value = row_data.get(header)
                    if isinstance(value, (int, float)):
                        numeric_values.append(value)
                
                if numeric_values and len(numeric_values) > len(report_data) * 0.5:
                    # More than 50% of values are numeric, add sum
                    total = sum(numeric_values)
                    cell = ws.cell(row=totals_row, column=col_idx, value=total)
                    cell.font = Font(bold=True)
                    cell.number_format = '#,##0.00'
                else:
                    cell = ws.cell(row=totals_row, column=col_idx, value="")
                
                # Style totals row
                cell.fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
                cell.border = Border(
                    left=Side(style='thin'),
                    right=Side(style='thin'),
                    top=Side(style='thick'),
                    bottom=Side(style='thin')
                )
    
    def _add_charts(self, ws, report_data, headers):
        """Add charts to the worksheet"""
        try:
            from openpyxl.chart import BarChart, PieChart, Reference
            
            # Find numeric columns for charting
            numeric_columns = []
            for col_idx, header in enumerate(headers):
                if any(isinstance(row.get(header), (int, float)) for row in report_data):
                    numeric_columns.append((col_idx + 1, header))
            
            if len(numeric_columns) >= 1 and len(report_data) <= 20:  # Limit chart data
                # Create bar chart
                chart = BarChart()
                chart.title = "Data Visualization"
                chart.x_axis.title = headers[0]
                chart.y_axis.title = numeric_columns[0][1]
                
                # Add data
                data = Reference(ws, min_col=numeric_columns[0][0], min_row=4, 
                               max_row=len(report_data) + 4, max_col=numeric_columns[0][0])
                categories = Reference(ws, min_col=1, min_row=5, max_row=len(report_data) + 4)
                
                chart.add_data(data, titles_from_data=True)
                chart.set_categories(categories)
                
                # Position chart
                ws.add_chart(chart, f"A{len(report_data) + 10}")
        
        except ImportError:
            pass  # Charts not available
    
    def export_multiple_sheets(self, reports_data: Dict[str, List[Dict]], 
                              filename: str, formatting_options: Dict = None) -> str:
        """Export multiple reports to different sheets in one Excel file"""
        wb = openpyxl.Workbook()
        
        # Remove default sheet
        wb.remove(wb.active)
        
        for sheet_name, report_data in reports_data.items():
            ws = wb.create_sheet(title=sheet_name[:31])  # Excel sheet name limit
            
            if report_data:
                # Add headers
                headers = list(report_data[0].keys())
                for col, header in enumerate(headers, 1):
                    cell = ws.cell(row=1, column=col, value=header)
                    cell.font = Font(bold=True)
                
                # Add data
                for row_idx, row_data in enumerate(report_data, 2):
                    for col_idx, (key, value) in enumerate(row_data.items(), 1):
                        ws.cell(row=row_idx, column=col_idx, value=value)
                
                # Auto-adjust column widths
                for column in ws.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except Exception:
                            pass
                    
                    adjusted_width = min(max_length + 2, 50)
                    ws.column_dimensions[column_letter].width = adjusted_width
        
        wb.save(filename)
        return filename


class ScheduledReportManager:
    """Manages scheduled report generation and distribution"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.schedules_file = os.path.join(os.path.dirname(db_path), "scheduled_reports.json")
        self.scheduled_reports = self._load_schedules()
        self.scheduler_thread = None
        self.running = False
    
    def _load_schedules(self) -> List[Dict]:
        """Load scheduled reports from file"""
        if os.path.exists(self.schedules_file):
            try:
                with open(self.schedules_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Error loading schedules: {e}")
        
        return []
    
    def _save_schedules(self):
        """Save scheduled reports to file"""
        try:
            with open(self.schedules_file, 'w') as f:
                json.dump(self.scheduled_reports, f, indent=2)
        except Exception as e:
            print(f"Error saving schedules: {e}")
    
    def add_scheduled_report(self, report_config: Dict[str, Any]) -> str:
        """Add a new scheduled report"""
        schedule_id = f"schedule_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        scheduled_report = {
            'id': schedule_id,
            'name': report_config['name'],
            'description': report_config.get('description', ''),
            'report_template': report_config['report_template'],
            'schedule_type': report_config['schedule_type'],  # daily, weekly, monthly
            'schedule_time': report_config['schedule_time'],  # HH:MM format
            'schedule_day': report_config.get('schedule_day'),  # For weekly/monthly
            'output_format': report_config.get('output_format', 'excel'),
            'output_path': report_config.get('output_path', ''),
            'email_recipients': report_config.get('email_recipients', []),
            'email_subject': report_config.get('email_subject', ''),
            'email_body': report_config.get('email_body', ''),
            'parameters': report_config.get('parameters', {}),
            'active': True,
            'created_date': datetime.now().isoformat(),
            'last_run': None,
            'next_run': self._calculate_next_run(report_config)
        }
        
        self.scheduled_reports.append(scheduled_report)
        self._save_schedules()
        
        return schedule_id
    
    def _calculate_next_run(self, config: Dict) -> str:
        """Calculate next run time for a scheduled report"""
        now = datetime.now()
        schedule_time = datetime.strptime(config['schedule_time'], '%H:%M').time()
        
        if config['schedule_type'] == 'daily':
            next_run = datetime.combine(now.date(), schedule_time)
            if next_run <= now:
                next_run += timedelta(days=1)
        
        elif config['schedule_type'] == 'weekly':
            # Find next occurrence of the specified day
            target_day = config.get('schedule_day', 0)  # 0 = Monday
            days_ahead = target_day - now.weekday()
            if days_ahead <= 0:  # Target day already happened this week
                days_ahead += 7
            
            next_run = datetime.combine(now.date() + timedelta(days=days_ahead), schedule_time)
        
        elif config['schedule_type'] == 'monthly':
            # Run on specified day of month
            target_day = config.get('schedule_day', 1)
            
            if now.day <= target_day:
                next_run = datetime.combine(now.replace(day=target_day).date(), schedule_time)
            else:
                # Next month
                if now.month == 12:
                    next_month = now.replace(year=now.year + 1, month=1, day=target_day)
                else:
                    next_month = now.replace(month=now.month + 1, day=target_day)
                next_run = datetime.combine(next_month.date(), schedule_time)
        
        else:
            next_run = now + timedelta(days=1)
        
        return next_run.isoformat()
    
    def update_scheduled_report(self, schedule_id: str, updates: Dict[str, Any]) -> bool:
        """Update a scheduled report"""
        for report in self.scheduled_reports:
            if report['id'] == schedule_id:
                report.update(updates)
                
                # Recalculate next run if schedule changed
                if any(key in updates for key in ['schedule_type', 'schedule_time', 'schedule_day']):
                    report['next_run'] = self._calculate_next_run(report)
                
                self._save_schedules()
                return True
        
        return False
    
    def delete_scheduled_report(self, schedule_id: str) -> bool:
        """Delete a scheduled report"""
        self.scheduled_reports = [r for r in self.scheduled_reports if r['id'] != schedule_id]
        self._save_schedules()
        return True
    
    def get_scheduled_reports(self) -> List[Dict]:
        """Get all scheduled reports"""
        return self.scheduled_reports.copy()
    
    def get_scheduled_report(self, schedule_id: str) -> Optional[Dict]:
        """Get a specific scheduled report"""
        return next((r for r in self.scheduled_reports if r['id'] == schedule_id), None)
    
    def start_scheduler(self):
        """Start the report scheduler"""
        if self.running:
            return
        
        self.running = True
        self.scheduler_thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self.scheduler_thread.start()
    
    def stop_scheduler(self):
        """Stop the report scheduler"""
        self.running = False
        if self.scheduler_thread:
            self.scheduler_thread.join(timeout=5)
    
    def _run_scheduler(self):
        """Run the scheduler loop"""
        while self.running:
            try:
                self._check_and_run_reports()
                time.sleep(60)  # Check every minute
            except Exception as e:
                print(f"Scheduler error: {e}")
                time.sleep(60)
    
    def _check_and_run_reports(self):
        """Check for reports that need to be run"""
        now = datetime.now()
        
        for report in self.scheduled_reports:
            if not report.get('active', True):
                continue
            
            next_run_str = report.get('next_run')
            if not next_run_str:
                continue
            
            try:
                next_run = datetime.fromisoformat(next_run_str)
                
                if now >= next_run:
                    self._execute_scheduled_report(report)
                    
                    # Update next run time
                    report['last_run'] = now.isoformat()
                    report['next_run'] = self._calculate_next_run(report)
                    self._save_schedules()
            
            except Exception as e:
                print(f"Error processing scheduled report {report['name']}: {e}")
    
    def _execute_scheduled_report(self, report_config: Dict):
        """Execute a scheduled report"""
        try:
            from model.report_templates import ReportTemplateManager
            from model.custom_report import CustomReport
            
            # Load template and create report
            template_manager = ReportTemplateManager(self.db_path)
            template = template_manager.get_template_by_name(report_config['report_template'])
            
            if not template:
                print(f"Template not found: {report_config['report_template']}")
                return
            
            # Create and generate report
            custom_report = CustomReport(self.db_path, template.config)
            
            # Apply parameters
            for key, value in report_config.get('parameters', {}).items():
                custom_report.set_parameter(key, value)
            
            # Generate report
            report_data = custom_report.generate()
            
            if not report_data:
                print(f"No data generated for report: {report_config['name']}")
                return
            
            # Export report
            output_format = report_config.get('output_format', 'excel')
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            if output_format == 'excel':
                filename = f"{report_config['name']}_{timestamp}.xlsx"
                output_path = report_config.get('output_path', os.path.dirname(self.db_path))
                full_path = os.path.join(output_path, filename)
                
                exporter = ExcelExporter(self.db_path)
                exporter.export_report_to_excel(report_data, full_path, report_config['name'])
            
            else:
                # CSV export
                filename = f"{report_config['name']}_{timestamp}.csv"
                output_path = report_config.get('output_path', os.path.dirname(self.db_path))
                full_path = os.path.join(output_path, filename)
                
                if PANDAS_AVAILABLE:
                    df = pd.DataFrame(report_data)
                    df.to_csv(full_path, index=False)
                else:
                    # Manual CSV export
                    import csv
                    with open(full_path, 'w', newline='', encoding='utf-8') as csvfile:
                        if report_data:
                            writer = csv.DictWriter(csvfile, fieldnames=report_data[0].keys())
                            writer.writeheader()
                            writer.writerows(report_data)
            
            # Send email if recipients specified
            if report_config.get('email_recipients'):
                self._send_report_email(report_config, full_path)
            
            print(f"Scheduled report '{report_config['name']}' executed successfully")
        
        except Exception as e:
            print(f"Error executing scheduled report '{report_config['name']}': {e}")
    
    def _send_report_email(self, report_config: Dict, attachment_path: str):
        """Send report via email"""
        try:
            # This would need email configuration
            # For now, just log that email would be sent
            recipients = report_config.get('email_recipients', [])
            subject = report_config.get('email_subject', f"Scheduled Report: {report_config['name']}")
            
            print(f"Would send email to {recipients} with subject '{subject}' and attachment {attachment_path}")
            
        except Exception as e:
            print(f"Error sending email for report '{report_config['name']}': {e}")
