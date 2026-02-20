"""
Interactive Data Visualization Components for Cashbook Application
Provides Chart.js integration with interactive dashboards and drill-down capabilities
"""
import tkinter as tk
from tkinter import ttk as tkinter_ttk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
import json
import os
import webbrowser
import tempfile
from typing import Dict, List, Any, Optional
from datetime import datetime


class ChartVisualization:
    """Base class for chart visualizations using Chart.js"""
    
    def __init__(self, chart_type: str = "bar", title: str = "Chart", width: int = 800, height: int = 400):
        self.chart_type = chart_type
        self.title = title
        self.width = width
        self.height = height
        self.data = {}
        self.options = {}
        self.plugins = []
        
        # Default Chart.js options
        self.options = {
            'responsive': True,
            'maintainAspectRatio': False,
            'plugins': {
                'title': {
                    'display': True,
                    'text': self.title,
                    'font': {'size': 16}
                },
                'legend': {
                    'display': True,
                    'position': 'top'
                }
            },
            'scales': {
                'y': {
                    'beginAtZero': True
                }
            }
        }
    
    def set_data(self, labels: List[str], datasets: List[Dict[str, Any]]):
        """Set chart data"""
        self.data = {
            'labels': labels,
            'datasets': datasets
        }
    
    def add_dataset(self, label: str, data: List[float], background_color: str = None, 
                   border_color: str = None, **kwargs):
        """Add a dataset to the chart"""
        if 'datasets' not in self.data:
            self.data['datasets'] = []
        
        dataset = {
            'label': label,
            'data': data,
            **kwargs
        }
        
        if background_color:
            dataset['backgroundColor'] = background_color
        if border_color:
            dataset['borderColor'] = border_color
        
        self.data['datasets'].append(dataset)
    
    def set_options(self, options: Dict[str, Any]):
        """Set chart options"""
        self.options.update(options)
    
    def generate_html(self) -> str:
        """Generate HTML with Chart.js visualization"""
        chart_config = {
            'type': self.chart_type,
            'data': self.data,
            'options': self.options
        }
        
        html_template = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>{self.title}</title>
            <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
            <style>
                body {{
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    margin: 20px;
                    background-color: #f5f5f5;
                }}
                .chart-container {{
                    background-color: white;
                    border-radius: 8px;
                    padding: 20px;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                    margin-bottom: 20px;
                }}
                .controls {{
                    background-color: white;
                    border-radius: 8px;
                    padding: 15px;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                    margin-bottom: 20px;
                }}
                .control-group {{
                    display: inline-block;
                    margin-right: 20px;
                }}
                button {{
                    background-color: #007bff;
                    color: white;
                    border: none;
                    padding: 8px 16px;
                    border-radius: 4px;
                    cursor: pointer;
                    margin-right: 5px;
                }}
                button:hover {{
                    background-color: #0056b3;
                }}
                select {{
                    padding: 6px 12px;
                    border: 1px solid #ddd;
                    border-radius: 4px;
                    margin-right: 10px;
                }}
                .stats {{
                    background-color: white;
                    border-radius: 8px;
                    padding: 15px;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                    gap: 15px;
                }}
                .stat-item {{
                    text-align: center;
                    padding: 10px;
                    border-left: 4px solid #007bff;
                }}
                .stat-value {{
                    font-size: 24px;
                    font-weight: bold;
                    color: #333;
                }}
                .stat-label {{
                    font-size: 14px;
                    color: #666;
                    margin-top: 5px;
                }}
            </style>
        </head>
        <body>
            <div class="controls">
                <div class="control-group">
                    <label>Chart Type:</label>
                    <select id="chartType" onchange="changeChartType()">
                        <option value="bar" {'selected' if self.chart_type == 'bar' else ''}>Bar Chart</option>
                        <option value="line" {'selected' if self.chart_type == 'line' else ''}>Line Chart</option>
                        <option value="pie" {'selected' if self.chart_type == 'pie' else ''}>Pie Chart</option>
                        <option value="doughnut" {'selected' if self.chart_type == 'doughnut' else ''}>Doughnut Chart</option>
                        <option value="radar" {'selected' if self.chart_type == 'radar' else ''}>Radar Chart</option>
                    </select>
                </div>
                <div class="control-group">
                    <button onclick="exportChart()">Export PNG</button>
                    <button onclick="exportData()">Export Data</button>
                    <button onclick="toggleAnimation()">Toggle Animation</button>
                </div>
            </div>
            
            <div class="chart-container">
                <canvas id="myChart" width="{self.width}" height="{self.height}"></canvas>
            </div>
            
            <div class="stats" id="statsContainer">
                <!-- Statistics will be populated by JavaScript -->
            </div>
            
            <script>
                let chart;
                let chartConfig = {json.dumps(chart_config, indent=2)};
                let animationEnabled = true;
                
                function initChart() {{
                    const ctx = document.getElementById('myChart').getContext('2d');
                    chart = new Chart(ctx, chartConfig);
                    
                    // Add click event for drill-down
                    chart.options.onClick = function(event, elements) {{
                        if (elements.length > 0) {{
                            const element = elements[0];
                            const datasetIndex = element.datasetIndex;
                            const index = element.index;
                            const label = chart.data.labels[index];
                            const value = chart.data.datasets[datasetIndex].data[index];
                            
                            alert(`Clicked on: ${{label}}\\nValue: ${{value}}\\n\\nDrill-down functionality would be implemented here.`);
                        }}
                    }};
                    
                    updateStats();
                }}
                
                function changeChartType() {{
                    const newType = document.getElementById('chartType').value;
                    chart.config.type = newType;
                    
                    // Adjust options based on chart type
                    if (newType === 'pie' || newType === 'doughnut') {{
                        chart.options.scales = {{}};
                    }} else {{
                        chart.options.scales = {{
                            y: {{
                                beginAtZero: true
                            }}
                        }};
                    }}
                    
                    chart.update();
                }}
                
                function exportChart() {{
                    const url = chart.toBase64Image();
                    const link = document.createElement('a');
                    link.download = '{self.title.replace(" ", "_")}.png';
                    link.href = url;
                    link.click();
                }}
                
                function exportData() {{
                    const data = {{
                        labels: chart.data.labels,
                        datasets: chart.data.datasets.map(dataset => ({{
                            label: dataset.label,
                            data: dataset.data
                        }}))
                    }};
                    
                    const dataStr = JSON.stringify(data, null, 2);
                    const blob = new Blob([dataStr], {{type: 'application/json'}});
                    const url = URL.createObjectURL(blob);
                    
                    const link = document.createElement('a');
                    link.download = '{self.title.replace(" ", "_")}_data.json';
                    link.href = url;
                    link.click();
                    
                    URL.revokeObjectURL(url);
                }}
                
                function toggleAnimation() {{
                    animationEnabled = !animationEnabled;
                    chart.options.animation = animationEnabled;
                    chart.update();
                }}
                
                function updateStats() {{
                    const statsContainer = document.getElementById('statsContainer');
                    let statsHtml = '';
                    
                    chart.data.datasets.forEach((dataset, index) => {{
                        const data = dataset.data;
                        const total = data.reduce((sum, value) => sum + value, 0);
                        const average = total / data.length;
                        const max = Math.max(...data);
                        const min = Math.min(...data);
                        
                        statsHtml += `
                            <div class="stat-item">
                                <div class="stat-value">${{total.toLocaleString()}}</div>
                                <div class="stat-label">Total - ${{dataset.label}}</div>
                            </div>
                            <div class="stat-item">
                                <div class="stat-value">${{average.toFixed(2)}}</div>
                                <div class="stat-label">Average - ${{dataset.label}}</div>
                            </div>
                            <div class="stat-item">
                                <div class="stat-value">${{max.toLocaleString()}}</div>
                                <div class="stat-label">Maximum - ${{dataset.label}}</div>
                            </div>
                            <div class="stat-item">
                                <div class="stat-value">${{min.toLocaleString()}}</div>
                                <div class="stat-label">Minimum - ${{dataset.label}}</div>
                            </div>
                        `;
                    }});
                    
                    statsContainer.innerHTML = statsHtml;
                }}
                
                // Initialize chart when page loads
                document.addEventListener('DOMContentLoaded', initChart);
            </script>
        </body>
        </html>
        """
        
        return html_template
    
    def save_and_open(self, filename: str = None) -> str:
        """Save chart as HTML file and open in browser"""
        if not filename:
            filename = f"{self.title.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        
        html_content = self.generate_html()
        
        # Save to temp directory
        temp_dir = tempfile.gettempdir()
        filepath = os.path.join(temp_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        # Open in browser
        webbrowser.open(f'file://{filepath}')
        
        return filepath

    def _get_income_expense_data(self, period: str) -> List[Dict]:
        """Get income and expense data from database"""
        import sqlite3

        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            if period == "monthly":
                date_format = '%Y-%m'
                date_filter = "date >= date('now', '-12 months')"
            elif period == "quarterly":
                date_format = '%Y-Q%q'
                date_filter = "date >= date('now', '-2 years')"
            else:  # yearly
                date_format = '%Y'
                date_filter = "date >= date('now', '-5 years')"

            query = f"""
            SELECT
                strftime('{date_format}', date) as period,
                SUM(CASE WHEN type = 'Income' THEN amount ELSE 0 END) as income,
                SUM(CASE WHEN type = 'Expense' THEN amount ELSE 0 END) as expenses
            FROM transactions
            WHERE {date_filter}
            GROUP BY strftime('{date_format}', date)
            ORDER BY period
            """

            cursor.execute(query)
            results = []

            for row in cursor.fetchall():
                results.append({
                    'period': row['period'],
                    'income': float(row['income']),
                    'expenses': float(row['expenses'])
                })

            conn.close()
            return results

        except Exception as e:
            print(f"Error getting income/expense data: {e}")
            return []

    def _get_category_breakdown_data(self, transaction_type: str) -> List[Dict]:
        """Get category breakdown data from database"""
        import sqlite3

        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            query = """
            SELECT
                c.name as category,
                SUM(t.amount) as amount
            FROM transactions t
            JOIN categories c ON t.category_id = c.id
            WHERE t.type = ? AND t.date >= date('now', '-12 months')
            GROUP BY c.id, c.name
            ORDER BY amount DESC
            LIMIT 10
            """

            cursor.execute(query, (transaction_type,))
            results = []

            for row in cursor.fetchall():
                results.append({
                    'category': row['category'],
                    'amount': float(row['amount'])
                })

            conn.close()
            return results

        except Exception as e:
            print(f"Error getting category breakdown data: {e}")
            return []

    def _get_cash_flow_trend_data(self) -> List[Dict]:
        """Get cash flow trend data from database"""
        import sqlite3

        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            query = """
            SELECT
                strftime('%Y-%m', date) as period,
                SUM(CASE WHEN type = 'Income' THEN amount ELSE -amount END) as net_cash_flow
            FROM transactions
            WHERE date >= date('now', '-12 months')
            GROUP BY strftime('%Y-%m', date)
            ORDER BY period
            """

            cursor.execute(query)
            results = []

            for row in cursor.fetchall():
                results.append({
                    'period': row['period'],
                    'net_cash_flow': float(row['net_cash_flow'])
                })

            conn.close()
            return results

        except Exception as e:
            print(f"Error getting cash flow trend data: {e}")
            return []

    def _get_kpi_data(self) -> Dict[str, Dict]:
        """Get KPI data for radar chart"""
        import sqlite3

        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            # Get current month data
            cursor.execute("""
                SELECT
                    SUM(CASE WHEN type = 'Income' THEN amount ELSE 0 END) as income,
                    SUM(CASE WHEN type = 'Expense' THEN amount ELSE 0 END) as expenses
                FROM transactions
                WHERE strftime('%Y-%m', date) = strftime('%Y-%m', 'now')
            """)

            current_data = cursor.fetchone()
            income = float(current_data['income']) if current_data['income'] else 0
            expenses = float(current_data['expenses']) if current_data['expenses'] else 0

            # Calculate KPIs (normalized to 0-100 scale)
            profit_margin = ((income - expenses) / income * 100) if income > 0 else 0
            expense_ratio = (expenses / income * 100) if income > 0 else 100

            # Get client satisfaction (mock data)
            client_satisfaction = 85  # This would come from actual client feedback

            # Get collection efficiency
            cursor.execute("""
                SELECT
                    COUNT(*) as total_invoices,
                    SUM(CASE WHEN status = 'Paid' THEN 1 ELSE 0 END) as paid_invoices
                FROM invoices
                WHERE strftime('%Y-%m', date) = strftime('%Y-%m', 'now')
            """)

            invoice_data = cursor.fetchone()
            collection_rate = 0
            if invoice_data and invoice_data['total_invoices'] > 0:
                collection_rate = (invoice_data['paid_invoices'] / invoice_data['total_invoices']) * 100

            conn.close()

            return {
                'Profit Margin': {'current': min(max(profit_margin, 0), 100), 'target': 80},
                'Cost Control': {'current': min(max(100 - expense_ratio, 0), 100), 'target': 75},
                'Client Satisfaction': {'current': client_satisfaction, 'target': 90},
                'Collection Rate': {'current': collection_rate, 'target': 95},
                'Growth Rate': {'current': 70, 'target': 85}  # Mock data
            }

        except Exception as e:
            print(f"Error getting KPI data: {e}")
            return {}

    def _generate_colors(self, count: int) -> List[str]:
        """Generate a list of colors for charts"""
        base_colors = [
            '#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF',
            '#FF9F40', '#FF6384', '#C9CBCF', '#4BC0C0', '#FF6384'
        ]

        colors = []
        for i in range(count):
            colors.append(base_colors[i % len(base_colors)])

        return colors


class ChartWidget(ttk.Frame):
    """Tkinter widget for displaying charts"""

    def __init__(self, parent, db_path: str, **kwargs):
        super().__init__(parent, **kwargs)
        self.db_path = db_path
        self.dashboard = FinancialDashboard(db_path)

        self.setup_ui()

    def setup_ui(self):
        """Setup the chart widget UI"""
        # Header
        header_frame = ttk.Frame(self)
        header_frame.pack(fill="x", pady=(0, 10))

        title_label = ttk.Label(
            header_frame,
            text="📊 Interactive Charts & Analytics",
            font=("TkDefaultFont", 14, "bold")
        )
        title_label.pack(side="left")

        # Chart type selection
        chart_frame = ttk.Labelframe(self, text="Chart Options", padding=10)
        chart_frame.pack(fill="x", pady=(0, 10))

        # Chart type buttons
        buttons_frame = ttk.Frame(chart_frame)
        buttons_frame.pack(fill="x")

        ttk.Button(
            buttons_frame,
            text="📊 Income vs Expenses",
            command=self.show_income_expense_chart,
            bootstyle="primary"
        ).pack(side="left", padx=2)

        ttk.Button(
            buttons_frame,
            text="🥧 Category Breakdown",
            command=self.show_category_breakdown,
            bootstyle="info"
        ).pack(side="left", padx=2)

        ttk.Button(
            buttons_frame,
            text="📈 Cash Flow Trend",
            command=self.show_cash_flow_trend,
            bootstyle="success"
        ).pack(side="left", padx=2)

        ttk.Button(
            buttons_frame,
            text="🎯 KPI Dashboard",
            command=self.show_kpi_dashboard,
            bootstyle="warning"
        ).pack(side="left", padx=2)

        ttk.Button(
            buttons_frame,
            text="📋 Full Dashboard",
            command=self.show_full_dashboard,
            bootstyle="secondary"
        ).pack(side="right", padx=2)

        # Chart preview area
        preview_frame = ttk.Labelframe(self, text="Chart Preview", padding=10)
        preview_frame.pack(fill="both", expand=True)

        self.preview_text = tk.Text(
            preview_frame,
            height=15,
            wrap="word",
            font=("Consolas", 9),
            state="disabled"
        )
        self.preview_text.pack(fill="both", expand=True)

        # Status bar
        self.status_var = tk.StringVar(value="Ready to generate charts")
        status_bar = ttk.Label(self, textvariable=self.status_var, relief="sunken")
        status_bar.pack(fill="x", pady=(5, 0))

    def show_income_expense_chart(self):
        """Show income vs expense chart"""
        try:
            self.status_var.set("Generating income vs expense chart...")
            self.update()

            chart = self.dashboard.create_income_expense_chart("monthly")
            filepath = chart.save_and_open()

            self.update_preview(f"Income vs Expense Chart generated and opened in browser.\nFile saved to: {filepath}")
            self.status_var.set("Income vs expense chart generated successfully")

        except Exception as e:
            self.status_var.set(f"Error generating chart: {str(e)}")

    def show_category_breakdown(self):
        """Show category breakdown chart"""
        try:
            self.status_var.set("Generating category breakdown chart...")
            self.update()

            chart = self.dashboard.create_category_breakdown_chart("Expense")
            filepath = chart.save_and_open()

            self.update_preview(f"Category Breakdown Chart generated and opened in browser.\nFile saved to: {filepath}")
            self.status_var.set("Category breakdown chart generated successfully")

        except Exception as e:
            self.status_var.set(f"Error generating chart: {str(e)}")

    def show_cash_flow_trend(self):
        """Show cash flow trend chart"""
        try:
            self.status_var.set("Generating cash flow trend chart...")
            self.update()

            chart = self.dashboard.create_cash_flow_trend_chart()
            filepath = chart.save_and_open()

            self.update_preview(f"Cash Flow Trend Chart generated and opened in browser.\nFile saved to: {filepath}")
            self.status_var.set("Cash flow trend chart generated successfully")

        except Exception as e:
            self.status_var.set(f"Error generating chart: {str(e)}")

    def show_kpi_dashboard(self):
        """Show KPI dashboard chart"""
        try:
            self.status_var.set("Generating KPI dashboard...")
            self.update()

            chart = self.dashboard.create_kpi_dashboard_chart()
            filepath = chart.save_and_open()

            self.update_preview(f"KPI Dashboard generated and opened in browser.\nFile saved to: {filepath}")
            self.status_var.set("KPI dashboard generated successfully")

        except Exception as e:
            self.status_var.set(f"Error generating chart: {str(e)}")

    def show_full_dashboard(self):
        """Show full dashboard with all charts"""
        try:
            self.status_var.set("Generating full dashboard...")
            self.update()

            # Create all charts
            self.dashboard.create_income_expense_chart("monthly")
            self.dashboard.create_category_breakdown_chart("Expense")
            self.dashboard.create_cash_flow_trend_chart()
            self.dashboard.create_kpi_dashboard_chart()

            filepath = self.dashboard.save_dashboard()

            self.update_preview(f"Full Financial Dashboard generated and opened in browser.\nFile saved to: {filepath}")
            self.status_var.set("Full dashboard generated successfully")

        except Exception as e:
            self.status_var.set(f"Error generating dashboard: {str(e)}")

    def update_preview(self, message: str):
        """Update the preview text area"""
        self.preview_text.config(state="normal")
        self.preview_text.delete(1.0, tk.END)
        self.preview_text.insert(1.0, message)
        self.preview_text.config(state="disabled")


class FinancialDashboard:
    """Interactive financial dashboard with multiple charts"""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self.charts = {}
        self.dashboard_data = {}

        # Try to use advanced analytics if available
        try:
            import sys
            import os
            sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
            from analytics.advanced_analytics import AdvancedAnalytics
            self.analytics = AdvancedAnalytics(db_path)
            self.use_advanced_analytics = True
            print("✅ Advanced Analytics enabled for dashboard")
        except ImportError as e:
            print(f"⚠️  Advanced Analytics not available: {e}")
            self.analytics = None
            self.use_advanced_analytics = False
    
    def create_income_expense_chart(self, period: str = "monthly") -> ChartVisualization:
        """Create income vs expense chart"""
        chart = ChartVisualization("bar", f"Income vs Expenses - {period.title()}")
        
        # Get data from database
        data = self._get_income_expense_data(period)
        
        labels = [item['period'] for item in data]
        income_data = [item['income'] for item in data]
        expense_data = [item['expenses'] for item in data]
        
        chart.set_data(labels, [])
        chart.add_dataset("Income", income_data, "#28a745", "#28a745")
        chart.add_dataset("Expenses", expense_data, "#dc3545", "#dc3545")
        
        # Customize options
        chart.set_options({
            'plugins': {
                'title': {
                    'display': True,
                    'text': f'Income vs Expenses - {period.title()}',
                    'font': {'size': 18}
                }
            },
            'scales': {
                'y': {
                    'beginAtZero': True,
                    'ticks': {
                        'callback': 'function(value) { return "$" + value.toLocaleString(); }'
                    }
                }
            }
        })
        
        self.charts['income_expense'] = chart
        return chart
    
    def create_category_breakdown_chart(self, transaction_type: str = "Expense") -> ChartVisualization:
        """Create category breakdown pie chart"""
        chart = ChartVisualization("doughnut", f"{transaction_type} Breakdown by Category")
        
        # Get data from database
        data = self._get_category_breakdown_data(transaction_type)
        
        labels = [item['category'] for item in data]
        amounts = [item['amount'] for item in data]
        
        # Generate colors
        colors = self._generate_colors(len(labels))
        
        chart.set_data(labels, [])
        chart.add_dataset(
            f"{transaction_type} by Category",
            amounts,
            colors,
            colors
        )
        
        self.charts['category_breakdown'] = chart
        return chart
    
    def create_cash_flow_trend_chart(self) -> ChartVisualization:
        """Create cash flow trend line chart"""
        chart = ChartVisualization("line", "Cash Flow Trend")
        
        # Get data from database
        data = self._get_cash_flow_trend_data()
        
        labels = [item['period'] for item in data]
        cash_flow_data = [item['net_cash_flow'] for item in data]
        cumulative_data = []
        
        # Calculate cumulative cash flow
        cumulative = 0
        for flow in cash_flow_data:
            cumulative += flow
            cumulative_data.append(cumulative)
        
        chart.set_data(labels, [])
        chart.add_dataset("Net Cash Flow", cash_flow_data, "#17a2b8", "#17a2b8", fill=False)
        chart.add_dataset("Cumulative Cash Flow", cumulative_data, "#ffc107", "#ffc107", fill=False)
        
        # Customize for line chart
        chart.set_options({
            'plugins': {
                'title': {
                    'display': True,
                    'text': 'Cash Flow Trend Analysis',
                    'font': {'size': 18}
                }
            },
            'scales': {
                'y': {
                    'beginAtZero': False,
                    'ticks': {
                        'callback': 'function(value) { return "$" + value.toLocaleString(); }'
                    }
                }
            }
        })
        
        self.charts['cash_flow_trend'] = chart
        return chart
    
    def create_kpi_dashboard_chart(self) -> ChartVisualization:
        """Create KPI dashboard with multiple metrics"""
        chart = ChartVisualization("radar", "Key Performance Indicators")
        
        # Get KPI data
        kpi_data = self._get_kpi_data()
        
        labels = list(kpi_data.keys())
        current_values = [kpi_data[label]['current'] for label in labels]
        target_values = [kpi_data[label]['target'] for label in labels]
        
        chart.set_data(labels, [])
        chart.add_dataset("Current", current_values, "rgba(54, 162, 235, 0.2)", "#36a2eb")
        chart.add_dataset("Target", target_values, "rgba(255, 99, 132, 0.2)", "#ff6384")
        
        # Customize for radar chart
        chart.set_options({
            'plugins': {
                'title': {
                    'display': True,
                    'text': 'Key Performance Indicators',
                    'font': {'size': 18}
                }
            },
            'scales': {
                'r': {
                    'beginAtZero': True,
                    'max': 100
                }
            }
        })
        
        self.charts['kpi_dashboard'] = chart
        return chart
    
    def generate_dashboard_html(self) -> str:
        """Generate complete dashboard HTML with multiple charts"""
        dashboard_html = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Financial Dashboard</title>
            <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
            <style>
                body {
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    margin: 0;
                    padding: 20px;
                    background-color: #f5f5f5;
                }
                .dashboard-header {
                    text-align: center;
                    margin-bottom: 30px;
                    background-color: white;
                    padding: 20px;
                    border-radius: 8px;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                }
                .dashboard-grid {
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
                    gap: 20px;
                    margin-bottom: 20px;
                }
                .chart-container {
                    background-color: white;
                    border-radius: 8px;
                    padding: 20px;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                }
                .chart-container canvas {
                    max-height: 400px;
                }
                .full-width {
                    grid-column: 1 / -1;
                }
                .controls {
                    background-color: white;
                    border-radius: 8px;
                    padding: 15px;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                    margin-bottom: 20px;
                    text-align: center;
                }
                button {
                    background-color: #007bff;
                    color: white;
                    border: none;
                    padding: 10px 20px;
                    border-radius: 4px;
                    cursor: pointer;
                    margin: 5px;
                    font-size: 14px;
                }
                button:hover {
                    background-color: #0056b3;
                }
            </style>
        </head>
        <body>
            <div class="dashboard-header">
                <h1>📊 Financial Dashboard</h1>
                <p>Interactive financial analytics and key performance indicators</p>
                <p><strong>Generated on:</strong> """ + datetime.now().strftime('%Y-%m-%d %H:%M:%S') + """</p>
            </div>
            
            <div class="controls">
                <button onclick="refreshAllCharts()">🔄 Refresh All</button>
                <button onclick="exportDashboard()">📤 Export Dashboard</button>
                <button onclick="printDashboard()">🖨️ Print</button>
                <button onclick="toggleFullscreen()">⛶ Fullscreen</button>
            </div>
            
            <div class="dashboard-grid">
        """
        
        # Add each chart
        chart_configs = {}
        chart_index = 0
        
        for chart_name, chart in self.charts.items():
            chart_id = f"chart{chart_index}"
            chart_configs[chart_id] = {
                'type': chart.chart_type,
                'data': chart.data,
                'options': chart.options
            }
            
            dashboard_html += f"""
                <div class="chart-container">
                    <canvas id="{chart_id}"></canvas>
                </div>
            """
            chart_index += 1
        
        dashboard_html += """
            </div>
            
            <script>
                let charts = {};
                let chartConfigs = """ + json.dumps(chart_configs, indent=2) + """;
                
                function initDashboard() {
                    Object.keys(chartConfigs).forEach(chartId => {
                        const ctx = document.getElementById(chartId).getContext('2d');
                        charts[chartId] = new Chart(ctx, chartConfigs[chartId]);
                    });
                }
                
                function refreshAllCharts() {
                    Object.values(charts).forEach(chart => {
                        chart.update();
                    });
                }
                
                function exportDashboard() {
                    // Create a combined image of all charts
                    alert('Dashboard export functionality would be implemented here.');
                }
                
                function printDashboard() {
                    window.print();
                }
                
                function toggleFullscreen() {
                    if (!document.fullscreenElement) {
                        document.documentElement.requestFullscreen();
                    } else {
                        document.exitFullscreen();
                    }
                }
                
                // Initialize dashboard when page loads
                document.addEventListener('DOMContentLoaded', initDashboard);
            </script>
        </body>
        </html>
        """
        
        return dashboard_html
    
    def save_dashboard(self, filename: str = None) -> str:
        """Save dashboard as HTML file and open in browser"""
        if not filename:
            filename = f"financial_dashboard_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        
        html_content = self.generate_dashboard_html()
        
        # Save to temp directory
        temp_dir = tempfile.gettempdir()
        filepath = os.path.join(temp_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        # Open in browser
        webbrowser.open(f'file://{filepath}')

        return filepath

    def _get_income_expense_data(self, period: str = "monthly"):
        """Get income and expense data for the specified period"""
        try:
            # Use advanced analytics if available
            if self.use_advanced_analytics and self.analytics:
                dashboard_data = self.analytics.get_real_time_dashboard()
                if 'charts' in dashboard_data and 'income_expense_trend' in dashboard_data['charts']:
                    chart_data = dashboard_data['charts']['income_expense_trend']
                    return [
                        {
                            'period': item['period'],
                            'income': float(item['income']),
                            'expenses': float(item['expenses'])
                        }
                        for item in chart_data.get('data', [])
                    ]

            # Fallback to basic SQL query
            import sqlite3
            from datetime import datetime, timedelta

            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Determine date grouping based on period
            if period == "monthly":
                date_format = '%Y-%m'
                date_trunc = "strftime('%Y-%m', date)"
            elif period == "weekly":
                date_format = '%Y-W%W'
                date_trunc = "strftime('%Y-W%W', date)"
            else:  # daily
                date_format = '%Y-%m-%d'
                date_trunc = "date"

            # Get income and expense data
            query = f"""
            SELECT
                {date_trunc} as period,
                SUM(CASE WHEN amount > 0 THEN amount ELSE 0 END) as income,
                SUM(CASE WHEN amount < 0 THEN ABS(amount) ELSE 0 END) as expenses
            FROM transactions
            WHERE date >= date('now', '-12 months')
            GROUP BY {date_trunc}
            ORDER BY period
            """

            cursor.execute(query)
            results = cursor.fetchall()
            conn.close()

            return [
                {
                    'period': row[0],
                    'income': float(row[1] or 0),
                    'expenses': float(row[2] or 0)
                }
                for row in results
            ]

        except Exception as e:
            print(f"Error getting income/expense data: {e}")
            return []

    def _get_category_breakdown_data(self, transaction_type: str = "expense"):
        """Get category breakdown data"""
        try:
            # Use advanced analytics if available
            if self.use_advanced_analytics and self.analytics:
                dashboard_data = self.analytics.get_real_time_dashboard()
                if 'category_analysis' in dashboard_data:
                    category_data = dashboard_data['category_analysis']

                    # Filter by transaction type
                    if transaction_type.lower() == "expense":
                        categories = category_data.get('expense_categories', [])
                    else:
                        categories = category_data.get('income_categories', [])

                    return [
                        {
                            'category': item['name'],
                            'amount': float(item['total']),
                            'count': int(item.get('count', 0))
                        }
                        for item in categories[:10]  # Top 10
                    ]

            # Fallback to basic SQL query
            import sqlite3

            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Determine amount condition based on transaction type
            amount_condition = "amount < 0" if transaction_type.lower() == "expense" else "amount > 0"

            query = f"""
            SELECT
                COALESCE(c.name, 'Uncategorized') as category,
                SUM(ABS(t.amount)) as total_amount,
                COUNT(t.id) as transaction_count
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE {amount_condition}
            AND t.date >= date('now', '-12 months')
            GROUP BY t.category_id, c.name
            ORDER BY total_amount DESC
            LIMIT 10
            """

            cursor.execute(query)
            results = cursor.fetchall()
            conn.close()

            return [
                {
                    'category': row[0],
                    'amount': float(row[1] or 0),
                    'count': int(row[2] or 0)
                }
                for row in results
            ]

        except Exception as e:
            print(f"Error getting category breakdown data: {e}")
            return []

    def _get_cash_flow_data(self):
        """Get cash flow trend data"""
        try:
            import sqlite3
            from datetime import datetime, timedelta

            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Get daily cash flow for last 30 days
            query = """
            SELECT
                date,
                SUM(amount) as daily_flow,
                SUM(SUM(amount)) OVER (ORDER BY date) as cumulative_flow
            FROM transactions
            WHERE date >= date('now', '-30 days')
            GROUP BY date
            ORDER BY date
            """

            cursor.execute(query)
            results = cursor.fetchall()
            conn.close()

            return [
                {
                    'date': row[0],
                    'daily_flow': float(row[1] or 0),
                    'cumulative_flow': float(row[2] or 0)
                }
                for row in results
            ]

        except Exception as e:
            print(f"Error getting cash flow data: {e}")
            return []

    def _get_kpi_data(self):
        """Get KPI data for dashboard"""
        try:
            # Use advanced analytics if available
            if self.use_advanced_analytics and self.analytics:
                benchmarks = self.analytics.get_performance_benchmarks()
                if 'financial_kpis' in benchmarks:
                    kpis = benchmarks['financial_kpis']
                    efficiency = benchmarks.get('efficiency_ratios', {})

                    return {
                        'Total Income': {
                            'current': kpis.get('total_income', 0),
                            'target': kpis.get('total_income', 0) * 1.1,
                            'previous': kpis.get('total_income', 0) * 0.9
                        },
                        'Total Expenses': {
                            'current': kpis.get('total_expenses', 0),
                            'target': kpis.get('total_expenses', 0) * 0.95,
                            'previous': kpis.get('total_expenses', 0) * 1.05
                        },
                        'Net Income': {
                            'current': kpis.get('net_income', 0),
                            'target': kpis.get('net_income', 0) * 1.15,
                            'previous': kpis.get('net_income', 0) * 0.85
                        },
                        'Savings Rate': {
                            'current': efficiency.get('savings_rate', 0),
                            'target': 20.0,  # 20% target
                            'previous': efficiency.get('savings_rate', 0) * 0.9
                        },
                        'Expense Ratio': {
                            'current': efficiency.get('expense_ratio', 0),
                            'target': 70.0,  # 70% target
                            'previous': efficiency.get('expense_ratio', 0) * 1.1
                        }
                    }

            # Fallback to basic SQL query
            import sqlite3
            from datetime import datetime, timedelta

            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Get current month data
            current_month_query = """
            SELECT
                SUM(CASE WHEN amount > 0 THEN amount ELSE 0 END) as income,
                SUM(CASE WHEN amount < 0 THEN ABS(amount) ELSE 0 END) as expenses,
                COUNT(*) as transaction_count,
                AVG(ABS(amount)) as avg_transaction
            FROM transactions
            WHERE strftime('%Y-%m', date) = strftime('%Y-%m', 'now')
            """

            cursor.execute(current_month_query)
            current_data = cursor.fetchone()

            # Get previous month data for comparison
            previous_month_query = """
            SELECT
                SUM(CASE WHEN amount > 0 THEN amount ELSE 0 END) as income,
                SUM(CASE WHEN amount < 0 THEN ABS(amount) ELSE 0 END) as expenses,
                COUNT(*) as transaction_count,
                AVG(ABS(amount)) as avg_transaction
            FROM transactions
            WHERE strftime('%Y-%m', date) = strftime('%Y-%m', date('now', '-1 month'))
            """

            cursor.execute(previous_month_query)
            previous_data = cursor.fetchone()
            conn.close()

            # Calculate KPIs
            current_income = float(current_data[0] or 0)
            current_expenses = float(current_data[1] or 0)
            current_net = current_income - current_expenses
            current_transactions = int(current_data[2] or 0)
            current_avg = float(current_data[3] or 0)

            previous_income = float(previous_data[0] or 0)
            previous_expenses = float(previous_data[1] or 0)
            previous_net = previous_income - previous_expenses

            # Calculate targets (simple targets for demo)
            income_target = previous_income * 1.1  # 10% growth target
            expense_target = previous_expenses * 0.95  # 5% reduction target
            net_target = income_target - expense_target

            return {
                'Income': {
                    'current': current_income,
                    'target': income_target,
                    'previous': previous_income
                },
                'Expenses': {
                    'current': current_expenses,
                    'target': expense_target,
                    'previous': previous_expenses
                },
                'Net Income': {
                    'current': current_net,
                    'target': net_target,
                    'previous': previous_net
                },
                'Transactions': {
                    'current': current_transactions,
                    'target': current_transactions * 1.05,  # 5% increase target
                    'previous': current_transactions
                },
                'Avg Transaction': {
                    'current': current_avg,
                    'target': current_avg * 1.02,  # 2% increase target
                    'previous': current_avg
                }
            }

        except Exception as e:
            print(f"Error getting KPI data: {e}")
            return {}
