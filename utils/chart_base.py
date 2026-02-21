"""Core ChartGenerator class — infrastructure + mixin inheritance."""

import os
import datetime
import matplotlib
# Set TkAgg backend BEFORE importing pyplot for proper Tkinter embedding
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import numpy as np
import tkinter as tk
from tkinter import filedialog
from utils.db_utils import get_db_connection
from utils.chart_income_expense import IncomeExpenseCharts
from utils.chart_analysis import AnalysisCharts


class ChartGenerator(IncomeExpenseCharts, AnalysisCharts):
    """Class for generating financial charts.

    Core infrastructure lives here.  Chart methods are provided by
    the mixin base classes IncomeExpenseCharts and AnalysisCharts.
    """

    def __init__(self, db_path):
        """Initialize chart generator with database path"""
        self.db_path = db_path
        self.figure = None
        self.canvas = None
        self.toolbar = None

    # ------------------------------------------------------------------
    # Diagnostic helpers
    # ------------------------------------------------------------------

    def diagnose_database(self):
        """Diagnose database state and return diagnostic info"""
        info = {
            'db_exists': os.path.exists(self.db_path),
            'db_path': self.db_path,
            'total_transactions': 0,
            'date_range': (None, None),
            'type_counts': {},
            'sample_dates': []
        }

        if not info['db_exists']:
            return info

        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Total transaction count
                cursor.execute("SELECT COUNT(*) FROM transactions")
                info['total_transactions'] = cursor.fetchone()[0]

                # Date range
                cursor.execute("SELECT MIN(date), MAX(date) FROM transactions")
                info['date_range'] = cursor.fetchone()

                # Transaction types
                cursor.execute("SELECT type, COUNT(*) FROM transactions GROUP BY type")
                info['type_counts'] = dict(cursor.fetchall())

                # Sample dates to check format
                cursor.execute("SELECT DISTINCT date FROM transactions ORDER BY date LIMIT 5")
                info['sample_dates'] = [row[0] for row in cursor.fetchall()]
        except Exception as e:
            info['error'] = str(e)

        return info

    # ------------------------------------------------------------------
    # Date helpers
    # ------------------------------------------------------------------

    def _normalize_date(self, date_str):
        """Normalize a date string to YYYY-MM-DD format"""
        if not date_str:
            return None

        # If already in YYYY-MM-DD format
        if len(date_str) == 10 and date_str[4] == '-' and date_str[7] == '-':
            return date_str

        # Try parsing various formats
        formats = [
            '%d/%m/%Y', '%m/%d/%Y', '%Y/%m/%d',
            '%d-%m-%Y', '%m-%d-%Y',
            '%d.%m.%Y',
        ]

        for fmt in formats:
            try:
                parsed = datetime.datetime.strptime(date_str, fmt)
                return parsed.strftime('%Y-%m-%d')
            except ValueError:
                continue

        return date_str  # Return as-is if no format matches

    def _get_normalized_date_query(self, cursor):
        """Check if dates need normalization and return appropriate SQL"""
        # Check a sample date to determine format
        cursor.execute("SELECT date FROM transactions LIMIT 1")
        sample = cursor.fetchone()

        if not sample or not sample[0]:
            return "date", False  # No normalization needed

        sample_date = sample[0]

        # Check if date is in YYYY-MM-DD format
        if len(sample_date) == 10 and sample_date[4] == '-' and sample_date[7] == '-':
            # Check if it's valid YYYY-MM-DD
            try:
                datetime.datetime.strptime(sample_date, '%Y-%m-%d')
                return "date", False  # Already normalized
            except ValueError:
                pass

        # Date might be in DD/MM/YYYY format - use SQLite date conversion
        # Check if it's DD/MM/YYYY
        if '/' in sample_date:
            # Use SQLite substr to convert DD/MM/YYYY to YYYY-MM-DD
            return """
                substr(date, 7, 4) || '-' || substr(date, 4, 2) || '-' || substr(date, 1, 2)
            """, True

        return "date", False

    def _convert_date_for_comparison(self, date_str):
        """Convert YYYY-MM-DD date to DD/MM/YYYY for comparison with DB dates"""
        if not date_str or '/' in date_str:
            return date_str
        try:
            # Convert YYYY-MM-DD to DD/MM/YYYY
            parts = date_str.split('-')
            if len(parts) == 3:
                return f"{parts[2]}/{parts[1]}/{parts[0]}"
        except Exception:
            pass
        return date_str

    def _get_date_column_sql(self, cursor):
        """Get the SQL expression for normalized date comparison"""
        # Check sample date format
        cursor.execute("SELECT date FROM transactions LIMIT 1")
        sample = cursor.fetchone()
        if not sample or not sample[0]:
            return "date"

        sample_date = sample[0]

        # If date contains '/', it's DD/MM/YYYY format - convert to YYYY-MM-DD for comparison
        if '/' in sample_date:
            # Convert DD/MM/YYYY to YYYY-MM-DD using SQLite substr
            return "substr(date, 7, 4) || '-' || substr(date, 4, 2) || '-' || substr(date, 1, 2)"

        return "date"

    def _parse_db_date(self, date_str):
        """Parse a date string from database (handles DD/MM/YYYY and YYYY-MM-DD)"""
        if not date_str:
            return None

        # Try DD/MM/YYYY format first (common in this database)
        if '/' in date_str:
            try:
                return datetime.datetime.strptime(date_str, '%d/%m/%Y').date()
            except ValueError:
                pass

        # Try YYYY-MM-DD format
        if '-' in date_str:
            try:
                return datetime.datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                pass

        return None

    # ------------------------------------------------------------------
    # Figure / canvas management
    # ------------------------------------------------------------------

    def create_figure(self, figsize=(10, 6), dpi=100):
        """Create a new figure for plotting"""
        self.figure = Figure(figsize=figsize, dpi=dpi)
        return self.figure

    def embed_chart(self, parent_widget):
        """Embed the current figure in a tkinter widget"""
        if self.figure is None:
            self.create_figure()

        # Create canvas
        self.canvas = FigureCanvasTkAgg(self.figure, master=parent_widget)

        # Draw the canvas to render the chart
        self.canvas.draw()

        canvas_widget = self.canvas.get_tk_widget()
        canvas_widget.pack(fill=tk.BOTH, expand=True)

        # Create toolbar
        self.toolbar = NavigationToolbar2Tk(self.canvas, parent_widget)
        self.toolbar.update()

        return canvas_widget

    def clear_chart(self):
        """Clear the current figure"""
        if self.figure:
            self.figure.clear()
            if self.canvas:
                self.canvas.draw()

    def save_chart(self, default_filename="chart.png"):
        """Save the current chart to a file"""
        if self.figure is None:
            return False

        file_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[
                ("PNG files", "*.png"),
                ("JPEG files", "*.jpg"),
                ("PDF files", "*.pdf"),
                ("SVG files", "*.svg")
            ],
            initialfile=default_filename
        )

        if file_path:
            self.figure.savefig(file_path, bbox_inches='tight')
            return True

        return False
