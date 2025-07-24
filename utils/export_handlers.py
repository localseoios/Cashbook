import csv
import datetime
import os
import tempfile

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)


class ExportHandler:
    def __init__(self, transaction_manager, company_name):
        self.transaction_manager = transaction_manager
        self.company_name = company_name
        
        # Create exports directory if it doesn't exist
        self.exports_dir = "exports"
        if not os.path.exists(self.exports_dir):
            os.makedirs(self.exports_dir)
    
    def export_to_csv(self, transactions=None, filename=None):
        """Export transactions to CSV file"""
        if transactions is None:
            transactions = self.transaction_manager.get_transactions()
        
        if filename is None:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{self.exports_dir}/{self.company_name}_{timestamp}.csv"
        
        with open(filename, 'w', newline='') as csvfile:
            # Updated fieldnames to match new transaction table structure
            fieldnames = ['id', 'date', 'type', 'description', 'amount', 'category', 'source']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

            writer.writeheader()
            for transaction in transactions:
                # Ensure type field contains QIF L field values (POS, DD, AP) not Income/Expense
                export_row = {
                    'id': transaction.get('id', ''),
                    'date': transaction.get('date', ''),
                    'type': transaction.get('type', ''),  # QIF L field values
                    'description': transaction.get('description', ''),
                    'amount': transaction.get('amount', 0),
                    'category': transaction.get('category', ''),
                    'source': transaction.get('source', 'Manual')
                }
                writer.writerow(export_row)
        
        return filename
    
    def export_to_pdf(self, report_type="summary", period=None, filename=None):
        """Export data to PDF file"""
        if filename is None:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{self.exports_dir}/{self.company_name}_{report_type}_{timestamp}.pdf"
        
        # Get all transactions
        transactions = self.transaction_manager.get_transactions()
        
        # Get summary data
        summary = self.transaction_manager.get_balance_summary()
        
        # Create PDF
        doc = SimpleDocTemplate(filename, pagesize=letter)
        styles = getSampleStyleSheet()
        elements = []
        
        # Title
        title = Paragraph(f"{self.company_name} - Financial Report", styles['Heading1'])
        elements.append(title)
        elements.append(Spacer(1, 12))
        
        # Date
        date_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        date_paragraph = Paragraph(f"Generated on: {date_str}", styles['Normal'])
        elements.append(date_paragraph)
        elements.append(Spacer(1, 12))
        
        # Summary section
        summary_title = Paragraph("Financial Summary", styles['Heading2'])
        elements.append(summary_title)
        elements.append(Spacer(1, 6))
        
        summary_data = [
            ["Total Income", f"${summary['income']:.2f}"],
            ["Total Expenses", f"${summary['expenses']:.2f}"],
            ["Balance", f"${summary['balance']:.2f}"]
        ]
        
        summary_table = Table(summary_data, colWidths=[200, 100])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        elements.append(summary_table)
        elements.append(Spacer(1, 12))
        
        # Transactions section (if not summary-only report)
        if report_type != "summary_only":
            transactions_title = Paragraph("Transactions", styles['Heading2'])
            elements.append(transactions_title)
            elements.append(Spacer(1, 6))
            
            # Table headers - updated order to match new structure
            transaction_data = [["Date", "Type", "Description", "Amount", "Category"]]

            # Add transaction rows
            for t in transactions:
                transaction_data.append([
                    t['date'],
                    t['type'],  # QIF L field values (POS, DD, AP) shown first
                    t['description'],
                    f"${t['amount']:.2f}",
                    t['category']
                ])
            
            # Create table
            transaction_table = Table(transaction_data, colWidths=[80, 180, 70, 100, 70])
            transaction_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('ALIGN', (2, 0), (2, -1), 'RIGHT')
            ]))
            
            elements.append(transaction_table)
        
        # Build PDF
        doc.build(elements)
        
        return filename
    
    def create_report(self, report_type, period=None):
        """Create a report and return the file path"""
        if report_type == "summary":
            return self.export_to_pdf(report_type="summary_only")
        elif report_type == "transactions":
            return self.export_to_pdf(report_type="transactions")
        elif report_type == "categories":
            # Implement category-based report
            pass
        
        # Default to full report
        return self.export_to_pdf()
    
    def share_report(self, file_path, share_method="local"):
        """
        Share a report file to an online location
        For simplicity, this just returns the local path
        In a real app, this would upload to Google Drive, Dropbox, etc.
        """
        if share_method == "local":
            return file_path
        elif share_method == "google_drive":
            # Would implement Google Drive API upload here
            return "https://drive.google.com/fake-link-to-uploaded-file"
        elif share_method == "dropbox":
            # Would implement Dropbox API upload here
            return "https://dropbox.com/fake-link-to-uploaded-file"
        
        return file_path