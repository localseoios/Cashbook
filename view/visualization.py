import tkinter as tk
from datetime import datetime, timedelta
from tkinter import ttk

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


class VisualizationManager:
    """
    Class to handle data visualization components for the dashboard
    """
    def __init__(self, transaction_manager=None):
        self.transaction_manager = transaction_manager
        
        # Define colors based on style guide
        self.colors = {
            'primary': '#0078D4',  # Windows Blue
            'secondary': '#EFF6FC',  # Light Blue
            'accent': '#0072B2',  # Blue (colorblind-safe for income/positive)
            'destructive': '#D55E00',  # Orange (colorblind-safe for expenses/negative)
            'warning': '#FFB900',  # Yellow
            'text_primary': '#1C1C1C',  # Near Black
            'text_secondary': '#5E5E5E',  # Dark Gray
            'background_main': '#FFFFFF',  # White
            'background_subtle': '#F3F3F3',  # Light Gray
            'border': '#D1D1D1'  # Medium Gray
        }
        
        # Set Matplotlib style to match application
        plt.rcParams['font.family'] = 'sans-serif'
        plt.rcParams['font.size'] = 10
        plt.rcParams['axes.labelsize'] = 11
        plt.rcParams['axes.titlesize'] = 14
        plt.rcParams['axes.titleweight'] = 'bold'
        plt.rcParams['axes.labelcolor'] = self.colors['text_primary']
        plt.rcParams['axes.edgecolor'] = self.colors['border']
        plt.rcParams['xtick.color'] = self.colors['text_secondary']
        plt.rcParams['ytick.color'] = self.colors['text_secondary']
        plt.rcParams['grid.color'] = self.colors['border']
        plt.rcParams['grid.linestyle'] = '--'
        plt.rcParams['grid.alpha'] = 0.3
        
    def create_income_expense_chart(self, parent, width=400, height=300, days=30):
        """
        Create a bar chart comparing income vs expenses
        
        Args:
            parent: Parent widget
            width: Chart width
            height: Chart height
            days: Number of days to include in the chart
        
        Returns:
            Frame containing the chart
        """
        frame = ttk.Frame(parent)
        
        # Create figure and axis
        fig, ax = plt.subplots(figsize=(width/100, height/100), dpi=100)
        
        # Sample data (replace with actual data from transaction_manager)
        if self.transaction_manager:
            # Get data from transaction manager
            end_date = datetime.now().strftime("%Y-%m-%d")
            start_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
            
            # Get income and expense totals
            income_data = self.transaction_manager.get_transactions(
                date_from=start_date, 
                date_to=end_date,
                type_name="income"
            )
            
            expense_data = self.transaction_manager.get_transactions(
                date_from=start_date, 
                date_to=end_date,
                type_name="expense"
            )
            
            income_total = sum(transaction['amount'] for transaction in income_data)
            expense_total = sum(transaction['amount'] for transaction in expense_data)
        else:
            # Sample data if no transaction manager
            income_total = 5000
            expense_total = 3500
        
        # Create bar chart
        categories = ['Income', 'Expenses']
        values = [income_total, expense_total]
        colors = [self.colors['accent'], self.colors['destructive']]
        
        bars = ax.bar(categories, values, color=colors, width=0.5)
        
        # Add data labels on top of bars
        for bar in bars:
            height = bar.get_height()
            ax.annotate(f'${height:.2f}',
                        xy=(bar.get_x() + bar.get_width() / 2, height),
                        xytext=(0, 3),  # 3 points vertical offset
                        textcoords="offset points",
                        ha='center', va='bottom',
                        fontweight='bold')
        
        # Customize chart
        ax.set_title('Income vs Expenses')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis='y', alpha=0.3)
        
        # Create canvas
        canvas = FigureCanvasTkAgg(fig, master=frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        return frame
    
    def create_category_pie_chart(self, parent, width=400, height=300, chart_type="expense"):
        """
        Create a pie chart showing category breakdown
        
        Args:
            parent: Parent widget
            width: Chart width
            height: Chart height
            chart_type: 'expense' or 'income'
        
        Returns:
            Frame containing the chart
        """
        frame = ttk.Frame(parent)
        
        # Create figure and axis
        fig, ax = plt.subplots(figsize=(width/100, height/100), dpi=100)
        
        # Sample data (replace with actual data from transaction_manager)
        if self.transaction_manager:
            # Get category summary from transaction manager
            category_data = self.transaction_manager.get_transactions_by_category()
            
            # Filter by type
            filtered_data = [item for item in category_data if item['category_type'] == chart_type]
            
            # Sort by total amount
            filtered_data.sort(key=lambda x: x['total'], reverse=True)
            
            # Take top 5 categories and group the rest as "Other"
            if len(filtered_data) > 5:
                top_categories = filtered_data[:5]
                other_total = sum(item['total'] for item in filtered_data[5:])
                
                labels = [item['name'] for item in top_categories] + ['Other']
                values = [item['total'] for item in top_categories] + [other_total]
            else:
                labels = [item['name'] for item in filtered_data]
                values = [item['total'] for item in filtered_data]
        else:
            # Sample data if no transaction manager
            if chart_type == "expense":
                labels = ['Food', 'Rent', 'Transportation', 'Utilities', 'Entertainment']
                values = [500, 1200, 300, 400, 200]
            else:
                labels = ['Salary', 'Interest', 'Dividends', 'Sales']
                values = [4500, 100, 200, 300]
        
        # Create pie chart
        # Colorblind-safe Okabe-Ito palette for pie/multi-category charts
        COLORBLIND_PALETTE = [
            '#0072B2',  # blue
            '#D55E00',  # vermillion/orange
            '#009E73',  # bluish green
            '#F0E442',  # yellow
            '#56B4E9',  # sky blue
            '#E69F00',  # orange
            '#CC79A7',  # reddish purple
            '#000000',  # black
        ]

        if chart_type == "expense":
            title = "Expense Categories"
        else:
            title = "Income Categories"

        # Only create pie chart if we have data
        if sum(values) > 0:
            pie_colors = [COLORBLIND_PALETTE[i % len(COLORBLIND_PALETTE)] for i in range(len(values))]
            wedges, texts, autotexts = ax.pie(
                values,
                labels=None,  # We'll add a legend instead
                autopct='%1.1f%%',
                startangle=90,
                shadow=False,
                colors=pie_colors,
                wedgeprops={'edgecolor': 'white', 'linewidth': 1}
            )
            
            # Customize text properties
            for autotext in autotexts:
                autotext.set_color('white')
                autotext.set_fontsize(9)
                autotext.set_fontweight('bold')
                
            # Add legend
            ax.legend(wedges, labels, title=title, loc="center left", bbox_to_anchor=(1, 0, 0.5, 1))
        else:
            ax.text(0.5, 0.5, f"No {chart_type} data available", 
                   horizontalalignment='center', verticalalignment='center',
                   transform=ax.transAxes, fontsize=12)
            
        # Set aspect ratio to be equal so pie is circular
        ax.set_aspect('equal')
        
        # Create canvas
        canvas = FigureCanvasTkAgg(fig, master=frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        return frame
    
    def create_balance_trend_chart(self, parent, width=800, height=300, days=90):
        """
        Create a line chart showing balance trend over time
        
        Args:
            parent: Parent widget
            width: Chart width
            height: Chart height
            days: Number of days to include in the chart
        
        Returns:
            Frame containing the chart
        """
        frame = ttk.Frame(parent)
        
        # Create figure and axis
        fig, ax = plt.subplots(figsize=(width/100, height/100), dpi=100)
        
        # Sample data (replace with actual data from transaction_manager)
        if self.transaction_manager:
            # Get data from transaction manager
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)
            
            # Get all transactions in date range
            transactions = self.transaction_manager.get_transactions(
                date_from=start_date.strftime("%Y-%m-%d"), 
                date_to=end_date.strftime("%Y-%m-%d")
            )
            
            # Sort transactions by date
            transactions.sort(key=lambda x: datetime.strptime(x['date'], "%Y-%m-%d"))
            
            # Calculate running balance
            dates = []
            balances = []
            running_balance = 0
            
            for transaction in transactions:
                transaction_date = datetime.strptime(transaction['date'], "%Y-%m-%d")
                amount = transaction['amount']
                
                if transaction['type'] == 'income':
                    running_balance += amount
                elif transaction['type'] == 'expense':
                    running_balance -= amount
                
                dates.append(transaction_date)
                balances.append(running_balance)
        else:
            # Sample data if no transaction manager
            dates = [datetime.now() - timedelta(days=i) for i in range(days, 0, -1)]
            balances = [3000]
            
            # Generate some random balance changes
            for i in range(1, days):
                change = np.random.normal(0, 100)  # Random change with normal distribution
                new_balance = balances[-1] + change
                balances.append(new_balance)
        
        # Create line chart
        ax.plot(dates, balances, color=self.colors['primary'], linewidth=2)
        
        # Add horizontal line at zero
        ax.axhline(y=0, color=self.colors['border'], linestyle='-', alpha=0.3)
        
        # Fill area under curve based on whether balance is positive or negative
        ax.fill_between(dates, balances, 0, where=[b > 0 for b in balances], 
                        color=self.colors['accent'], alpha=0.3)
        ax.fill_between(dates, balances, 0, where=[b <= 0 for b in balances], 
                        color=self.colors['destructive'], alpha=0.3)
        
        # Customize chart
        ax.set_title('Balance History')
        ax.set_xlabel('Date')
        ax.set_ylabel('Balance')
        
        # Format x-axis to show dates nicely
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %d'))
        ax.xaxis.set_major_locator(mdates.WeekdayLocator(interval=2))
        plt.xticks(rotation=45)
        
        # Format y-axis to show currency
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f'${x:,.2f}'))
        
        # Customize appearance
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(alpha=0.3)
        
        # Adjust layout
        plt.tight_layout()
        
        # Create canvas
        canvas = FigureCanvasTkAgg(fig, master=frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        return frame
    
    def create_monthly_comparison_chart(self, parent, width=800, height=300, months=6):
        """
        Create a bar chart comparing income and expenses by month
        
        Args:
            parent: Parent widget
            width: Chart width
            height: Chart height
            months: Number of months to include
        
        Returns:
            Frame containing the chart
        """
        frame = ttk.Frame(parent)
        
        # Create figure and axis
        fig, ax = plt.subplots(figsize=(width/100, height/100), dpi=100)
        
        # Sample data (replace with actual data from transaction_manager)
        if self.transaction_manager:
            # Get data from transaction manager
            end_date = datetime.now()
            start_date = datetime(end_date.year, end_date.month, 1) - timedelta(days=1)
            start_date = start_date.replace(day=1)
            
            for _ in range(months - 1):
                start_date = (start_date - timedelta(days=1)).replace(day=1)
            
            # Get all transactions in date range
            transactions = self.transaction_manager.get_transactions(
                date_from=start_date.strftime("%Y-%m-%d"), 
                date_to=end_date.strftime("%Y-%m-%d")
            )
            
            # Group transactions by month and type
            monthly_data = {}
            
            for transaction in transactions:
                transaction_date = datetime.strptime(transaction['date'], "%Y-%m-%d")
                month_key = transaction_date.strftime("%Y-%m")
                month_name = transaction_date.strftime("%b %Y")
                
                if month_key not in monthly_data:
                    monthly_data[month_key] = {
                        'month_name': month_name,
                        'income': 0,
                        'expense': 0
                    }
                
                if transaction['type'] == 'income':
                    monthly_data[month_key]['income'] += transaction['amount']
                elif transaction['type'] == 'expense':
                    monthly_data[month_key]['expense'] += transaction['amount']
            
            # Sort by month
            sorted_months = sorted(monthly_data.keys())
            month_names = [monthly_data[m]['month_name'] for m in sorted_months]
            income_values = [monthly_data[m]['income'] for m in sorted_months]
            expense_values = [monthly_data[m]['expense'] for m in sorted_months]
        else:
            # Sample data if no transaction manager
            current_month = datetime.now().month
            current_year = datetime.now().year
            
            month_names = []
            income_values = []
            expense_values = []
            
            for i in range(months):
                month = (current_month - i - 1) % 12 + 1
                year = current_year if month <= current_month else current_year - 1
                
                month_date = datetime(year, month, 1)
                month_name = month_date.strftime("%b %Y")
                
                month_names.insert(0, month_name)
                income_values.insert(0, np.random.randint(3000, 6000))
                expense_values.insert(0, np.random.randint(2000, 4500))
        
        # Create bar chart
        x = np.arange(len(month_names))
        width = 0.35
        
        income_bars = ax.bar(x - width/2, income_values, width, label='Income', color=self.colors['accent'])
        expense_bars = ax.bar(x + width/2, expense_values, width, label='Expenses', color=self.colors['destructive'])
        
        # Add data labels on top of bars
        for bars in [income_bars, expense_bars]:
            for bar in bars:
                height = bar.get_height()
                ax.annotate(f'${height:.0f}',
                            xy=(bar.get_x() + bar.get_width() / 2, height),
                            xytext=(0, 3),  # 3 points vertical offset
                            textcoords="offset points",
                            ha='center', va='bottom',
                            fontsize=8)
        
        # Customize chart
        ax.set_title('Monthly Income vs Expenses')
        ax.set_xlabel('Month')
        ax.set_ylabel('Amount')
        ax.set_xticks(x)
        ax.set_xticklabels(month_names, rotation=45, ha='right')
        ax.legend()
        
        # Customize appearance
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis='y', alpha=0.3)
        
        # Format y-axis to show currency
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f'${x:,.0f}'))
        
        # Adjust layout
        plt.tight_layout()
        
        # Create canvas
        canvas = FigureCanvasTkAgg(fig, master=frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        return frame
