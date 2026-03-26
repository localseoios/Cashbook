#!/usr/bin/env python3
"""
Advanced Analytics Engine for Cashbook
Provides real-time dashboards, predictive analytics, and business intelligence
"""

import logging
import os
import sys
import json
import numpy as np

logger = logging.getLogger(__name__)
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
import sqlite3
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error
import warnings
warnings.filterwarnings('ignore')

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from model.transaction import TransactionManager
from version_info import VersionInfo

@dataclass
class AnalyticsMetric:
    """Analytics metric data structure"""
    name: str
    value: float
    change: float
    change_percentage: float
    trend: str  # 'up', 'down', 'stable'
    period: str
    timestamp: str

@dataclass
class PredictionResult:
    """Prediction result data structure"""
    metric: str
    predicted_value: float
    confidence_interval: Tuple[float, float]
    accuracy_score: float
    prediction_date: str
    model_type: str

class AdvancedAnalytics:
    """Advanced analytics engine for financial data"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.tm = TransactionManager(db_path)
        
    def get_real_time_dashboard(self) -> Dict[str, Any]:
        """Generate real-time financial dashboard data"""
        try:
            # Get current date ranges
            today = datetime.now().date()
            this_month_start = today.replace(day=1)
            last_month_start = (this_month_start - timedelta(days=1)).replace(day=1)
            # Use fiscal year start from admin settings
            try:
                from model.application_settings import SettingsManager
                _fy = SettingsManager().get_fiscal_year_start()  # e.g. "04-01"
                _fy_month, _fy_day = int(_fy.split('-')[0]), int(_fy.split('-')[1])
                this_year_start = today.replace(month=_fy_month, day=_fy_day)
                if this_year_start > today:
                    this_year_start = this_year_start.replace(year=today.year - 1)
            except Exception as e:
                logger.debug(f"Suppressed: {e}")
                this_year_start = today.replace(month=1, day=1)
            
            # Get transaction data
            transactions = self.tm.get_all_transactions()
            df = pd.DataFrame(transactions)
            
            if df.empty:
                return self._empty_dashboard()
            
            # Convert date column
            df['date'] = pd.to_datetime(df['date'])
            df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
            
            # Calculate key metrics
            metrics = self._calculate_key_metrics(df, today)
            
            # Generate charts data
            charts = self._generate_chart_data(df)
            
            # Get cash flow analysis
            cash_flow = self._analyze_cash_flow(df)
            
            # Get category analysis
            category_analysis = self._analyze_categories(df)
            
            # Get account balances
            account_balances = self._get_account_balances()
            
            # Get trends
            trends = self._calculate_trends(df)
            
            return {
                'timestamp': datetime.now().isoformat(),
                'metrics': metrics,
                'charts': charts,
                'cash_flow': cash_flow,
                'category_analysis': category_analysis,
                'account_balances': account_balances,
                'trends': trends,
                'summary': {
                    'total_transactions': len(df),
                    'date_range': {
                        'start': df['date'].min().isoformat() if not df.empty else None,
                        'end': df['date'].max().isoformat() if not df.empty else None
                    }
                }
            }
            
        except Exception as e:
            logger.error(f"Error generating dashboard: {e}")
            return self._empty_dashboard()
    
    def _empty_dashboard(self) -> Dict[str, Any]:
        """Return empty dashboard structure"""
        return {
            'timestamp': datetime.now().isoformat(),
            'metrics': {},
            'charts': {},
            'cash_flow': {},
            'category_analysis': {},
            'account_balances': [],
            'trends': {},
            'summary': {
                'total_transactions': 0,
                'date_range': {'start': None, 'end': None}
            }
        }
    
    def _calculate_key_metrics(self, df: pd.DataFrame, today: datetime.date) -> Dict[str, AnalyticsMetric]:
        """Calculate key financial metrics"""
        metrics = {}
        
        # Current month data
        current_month = df[df['date'].dt.to_period('M') == pd.Period(today, 'M')]
        previous_month = df[df['date'].dt.to_period('M') == pd.Period(today - timedelta(days=30), 'M')]
        
        # Total Income
        current_income = current_month[current_month['amount'] > 0]['amount'].sum()
        previous_income = previous_month[previous_month['amount'] > 0]['amount'].sum()
        income_change = current_income - previous_income
        income_change_pct = (income_change / previous_income * 100) if previous_income != 0 else 0
        
        metrics['total_income'] = AnalyticsMetric(
            name='Total Income',
            value=float(current_income),
            change=float(income_change),
            change_percentage=float(income_change_pct),
            trend='up' if income_change > 0 else 'down' if income_change < 0 else 'stable',
            period='monthly',
            timestamp=datetime.now().isoformat()
        )
        
        # Total Expenses
        current_expenses = abs(current_month[current_month['amount'] < 0]['amount'].sum())
        previous_expenses = abs(previous_month[previous_month['amount'] < 0]['amount'].sum())
        expense_change = current_expenses - previous_expenses
        expense_change_pct = (expense_change / previous_expenses * 100) if previous_expenses != 0 else 0
        
        metrics['total_expenses'] = AnalyticsMetric(
            name='Total Expenses',
            value=float(current_expenses),
            change=float(expense_change),
            change_percentage=float(expense_change_pct),
            trend='up' if expense_change > 0 else 'down' if expense_change < 0 else 'stable',
            period='monthly',
            timestamp=datetime.now().isoformat()
        )
        
        # Net Income
        current_net = current_income - current_expenses
        previous_net = previous_income - previous_expenses
        net_change = current_net - previous_net
        net_change_pct = (net_change / abs(previous_net) * 100) if previous_net != 0 else 0
        
        metrics['net_income'] = AnalyticsMetric(
            name='Net Income',
            value=float(current_net),
            change=float(net_change),
            change_percentage=float(net_change_pct),
            trend='up' if net_change > 0 else 'down' if net_change < 0 else 'stable',
            period='monthly',
            timestamp=datetime.now().isoformat()
        )
        
        # Average Transaction Value
        current_avg = current_month['amount'].abs().mean()
        previous_avg = previous_month['amount'].abs().mean()
        avg_change = current_avg - previous_avg
        avg_change_pct = (avg_change / previous_avg * 100) if previous_avg != 0 else 0
        
        metrics['avg_transaction'] = AnalyticsMetric(
            name='Average Transaction',
            value=float(current_avg) if not pd.isna(current_avg) else 0.0,
            change=float(avg_change) if not pd.isna(avg_change) else 0.0,
            change_percentage=float(avg_change_pct) if not pd.isna(avg_change_pct) else 0.0,
            trend='up' if avg_change > 0 else 'down' if avg_change < 0 else 'stable',
            period='monthly',
            timestamp=datetime.now().isoformat()
        )
        
        return metrics
    
    def _generate_chart_data(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Generate data for various charts"""
        charts = {}
        
        # Monthly trend chart
        monthly_data = df.groupby(df['date'].dt.to_period('M')).agg({
            'amount': ['sum', 'count']
        }).round(2)
        
        charts['monthly_trend'] = {
            'labels': [str(period) for period in monthly_data.index],
            'income': [float(amount) if amount > 0 else 0 for amount in monthly_data[('amount', 'sum')]],
            'expenses': [float(abs(amount)) if amount < 0 else 0 for amount in monthly_data[('amount', 'sum')]],
            'transaction_count': [int(count) for count in monthly_data[('amount', 'count')]]
        }
        
        # Daily trend for last 30 days
        last_30_days = df[df['date'] >= (datetime.now() - timedelta(days=30))]
        daily_data = last_30_days.groupby(last_30_days['date'].dt.date)['amount'].sum()
        
        charts['daily_trend'] = {
            'labels': [date.isoformat() for date in daily_data.index],
            'values': [float(amount) for amount in daily_data.values]
        }
        
        # Category distribution
        category_data = df.groupby('category_id')['amount'].sum().abs().sort_values(ascending=False)
        
        charts['category_distribution'] = {
            'labels': [str(cat) for cat in category_data.index[:10]],  # Top 10
            'values': [float(amount) for amount in category_data.values[:10]]
        }
        
        return charts
    
    def _analyze_cash_flow(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze cash flow patterns"""
        # Weekly cash flow
        weekly_flow = df.groupby(df['date'].dt.to_period('W'))['amount'].sum()
        
        # Calculate cash flow metrics
        positive_weeks = (weekly_flow > 0).sum()
        negative_weeks = (weekly_flow < 0).sum()
        
        return {
            'weekly_flow': {
                'labels': [str(week) for week in weekly_flow.index],
                'values': [float(flow) for flow in weekly_flow.values]
            },
            'metrics': {
                'positive_weeks': int(positive_weeks),
                'negative_weeks': int(negative_weeks),
                'average_weekly_flow': float(weekly_flow.mean()),
                'volatility': float(weekly_flow.std())
            }
        }
    
    def _analyze_categories(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze spending by categories"""
        # Get category spending
        category_spending = df[df['amount'] < 0].groupby('category_id')['amount'].sum().abs()
        category_income = df[df['amount'] > 0].groupby('category_id')['amount'].sum()
        
        # Calculate category metrics
        top_spending_categories = category_spending.sort_values(ascending=False).head(5)
        top_income_categories = category_income.sort_values(ascending=False).head(5)
        
        return {
            'top_spending': {
                'categories': [str(cat) for cat in top_spending_categories.index],
                'amounts': [float(amount) for amount in top_spending_categories.values]
            },
            'top_income': {
                'categories': [str(cat) for cat in top_income_categories.index],
                'amounts': [float(amount) for amount in top_income_categories.values]
            },
            'total_categories': len(df['category_id'].unique())
        }
    
    def _get_account_balances(self) -> List[Dict[str, Any]]:
        """Get current account balances"""
        try:
            accounts = self.tm.get_all_accounts()
            balances = []
            
            for account in accounts:
                # Calculate current balance
                account_transactions = self.tm.get_transactions_by_account(account['id'])
                current_balance = account.get('opening_balance', 0)
                
                for transaction in account_transactions:
                    current_balance += transaction['amount']
                
                balances.append({
                    'account_id': account['id'],
                    'account_name': account['name'],
                    'account_type': account['type'],
                    'current_balance': float(current_balance),
                    'opening_balance': float(account.get('opening_balance', 0)),
                    'transaction_count': len(account_transactions)
                })
            
            return balances
            
        except Exception as e:
            logger.error(f"Error getting account balances: {e}")
            return []
    
    def _calculate_trends(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate financial trends"""
        # Monthly growth rates
        monthly_totals = df.groupby(df['date'].dt.to_period('M'))['amount'].sum()
        monthly_growth = monthly_totals.pct_change().fillna(0)
        
        # Spending velocity (transactions per day)
        daily_transactions = df.groupby(df['date'].dt.date).size()
        avg_daily_transactions = daily_transactions.mean()
        
        return {
            'monthly_growth_rate': float(monthly_growth.mean()),
            'growth_volatility': float(monthly_growth.std()),
            'average_daily_transactions': float(avg_daily_transactions),
            'trend_direction': 'positive' if monthly_growth.mean() > 0 else 'negative'
        }

    def predict_cash_flow(self, days_ahead: int = 30) -> Dict[str, Any]:
        """Predict future cash flow using machine learning"""
        try:
            transactions = self.tm.get_all_transactions()
            df = pd.DataFrame(transactions)

            if df.empty or len(df) < 10:
                return {'error': 'Insufficient data for prediction'}

            # Prepare data
            df['date'] = pd.to_datetime(df['date'])
            df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
            df = df.dropna()

            # Create daily aggregates
            daily_data = df.groupby(df['date'].dt.date)['amount'].sum().reset_index()
            daily_data['date_ordinal'] = pd.to_datetime(daily_data['date']).map(datetime.toordinal)

            if len(daily_data) < 7:
                return {'error': 'Need at least 7 days of data for prediction'}

            # Prepare features
            X = daily_data[['date_ordinal']].values
            y = daily_data['amount'].values

            # Train model
            model = LinearRegression()
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X)
            model.fit(X_scaled, y)

            # Generate predictions
            last_date = daily_data['date'].max()
            future_dates = [last_date + timedelta(days=i) for i in range(1, days_ahead + 1)]
            future_ordinals = [[pd.to_datetime(date).toordinal()] for date in future_dates]
            future_scaled = scaler.transform(future_ordinals)

            predictions = model.predict(future_scaled)

            # Calculate confidence intervals (simple approach)
            residuals = y - model.predict(X_scaled)
            std_error = np.std(residuals)
            confidence_interval = 1.96 * std_error  # 95% confidence

            # Calculate accuracy metrics
            y_pred = model.predict(X_scaled)
            mae = mean_absolute_error(y, y_pred)
            rmse = np.sqrt(mean_squared_error(y, y_pred))

            return {
                'predictions': [
                    {
                        'date': date.isoformat(),
                        'predicted_amount': float(pred),
                        'confidence_lower': float(pred - confidence_interval),
                        'confidence_upper': float(pred + confidence_interval)
                    }
                    for date, pred in zip(future_dates, predictions)
                ],
                'model_metrics': {
                    'mean_absolute_error': float(mae),
                    'root_mean_square_error': float(rmse),
                    'r_squared': float(model.score(X_scaled, y))
                },
                'summary': {
                    'total_predicted': float(np.sum(predictions)),
                    'average_daily': float(np.mean(predictions)),
                    'trend': 'positive' if np.mean(predictions) > 0 else 'negative'
                }
            }

        except Exception as e:
            return {'error': f'Prediction failed: {str(e)}'}

    def analyze_spending_patterns(self) -> Dict[str, Any]:
        """Analyze spending patterns and identify anomalies"""
        try:
            transactions = self.tm.get_all_transactions()
            df = pd.DataFrame(transactions)

            if df.empty:
                return {'error': 'No transaction data available'}

            df['date'] = pd.to_datetime(df['date'])
            df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
            df = df.dropna()

            # Analyze spending patterns
            expenses = df[df['amount'] < 0].copy()
            expenses['amount'] = expenses['amount'].abs()

            # Day of week patterns
            expenses['day_of_week'] = expenses['date'].dt.day_name()
            dow_spending = expenses.groupby('day_of_week')['amount'].mean()

            # Monthly patterns
            expenses['month'] = expenses['date'].dt.month_name()
            monthly_spending = expenses.groupby('month')['amount'].mean()

            # Category patterns
            category_patterns = expenses.groupby('category_id').agg({
                'amount': ['mean', 'std', 'count']
            }).round(2)

            # Detect anomalies (transactions > 2 standard deviations from mean)
            mean_amount = expenses['amount'].mean()
            std_amount = expenses['amount'].std()
            threshold = mean_amount + (2 * std_amount)

            anomalies = expenses[expenses['amount'] > threshold]

            return {
                'day_of_week_patterns': {
                    'labels': dow_spending.index.tolist(),
                    'values': dow_spending.values.tolist()
                },
                'monthly_patterns': {
                    'labels': monthly_spending.index.tolist(),
                    'values': monthly_spending.values.tolist()
                },
                'category_insights': {
                    cat: {
                        'average_amount': float(row[('amount', 'mean')]),
                        'volatility': float(row[('amount', 'std')]),
                        'frequency': int(row[('amount', 'count')])
                    }
                    for cat, row in category_patterns.iterrows()
                },
                'anomalies': {
                    'count': len(anomalies),
                    'threshold': float(threshold),
                    'transactions': [
                        {
                            'date': row['date'].isoformat(),
                            'amount': float(row['amount']),
                            'description': row.get('description', ''),
                            'category': row.get('category_id', '')
                        }
                        for _, row in anomalies.head(10).iterrows()
                    ]
                },
                'summary': {
                    'average_expense': float(mean_amount),
                    'expense_volatility': float(std_amount),
                    'total_expenses': float(expenses['amount'].sum()),
                    'transaction_count': len(expenses)
                }
            }

        except Exception as e:
            return {'error': f'Pattern analysis failed: {str(e)}'}

    def generate_financial_forecast(self, months_ahead: int = 6) -> Dict[str, Any]:
        """Generate comprehensive financial forecast"""
        try:
            # Get historical data
            transactions = self.tm.get_all_transactions()
            df = pd.DataFrame(transactions)

            if df.empty:
                return {'error': 'No transaction data available'}

            df['date'] = pd.to_datetime(df['date'])
            df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
            df = df.dropna()

            # Monthly aggregates
            monthly_data = df.groupby(df['date'].dt.to_period('M')).agg({
                'amount': 'sum'
            }).reset_index()

            if len(monthly_data) < 3:
                return {'error': 'Need at least 3 months of data for forecasting'}

            # Separate income and expenses
            monthly_income = df[df['amount'] > 0].groupby(df['date'].dt.to_period('M'))['amount'].sum()
            monthly_expenses = df[df['amount'] < 0].groupby(df['date'].dt.to_period('M'))['amount'].sum().abs()

            # Calculate trends
            income_trend = np.polyfit(range(len(monthly_income)), monthly_income.values, 1)[0]
            expense_trend = np.polyfit(range(len(monthly_expenses)), monthly_expenses.values, 1)[0]

            # Generate forecasts
            forecast_periods = []
            forecast_income = []
            forecast_expenses = []
            forecast_net = []

            last_period = monthly_data['date'].max()
            last_income = monthly_income.iloc[-1] if len(monthly_income) > 0 else 0
            last_expense = monthly_expenses.iloc[-1] if len(monthly_expenses) > 0 else 0

            for i in range(1, months_ahead + 1):
                future_period = last_period + i

                # Simple linear projection with seasonal adjustment
                projected_income = last_income + (income_trend * i)
                projected_expense = last_expense + (expense_trend * i)
                projected_net = projected_income - projected_expense

                forecast_periods.append(str(future_period))
                forecast_income.append(float(max(0, projected_income)))
                forecast_expenses.append(float(max(0, projected_expense)))
                forecast_net.append(float(projected_net))

            # Calculate forecast confidence
            income_volatility = monthly_income.std() if len(monthly_income) > 1 else 0
            expense_volatility = monthly_expenses.std() if len(monthly_expenses) > 1 else 0

            return {
                'forecast': {
                    'periods': forecast_periods,
                    'income': forecast_income,
                    'expenses': forecast_expenses,
                    'net_income': forecast_net
                },
                'trends': {
                    'income_trend': float(income_trend),
                    'expense_trend': float(expense_trend),
                    'income_volatility': float(income_volatility),
                    'expense_volatility': float(expense_volatility)
                },
                'insights': {
                    'projected_total_income': float(sum(forecast_income)),
                    'projected_total_expenses': float(sum(forecast_expenses)),
                    'projected_net_income': float(sum(forecast_net)),
                    'average_monthly_net': float(np.mean(forecast_net)),
                    'forecast_confidence': 'high' if income_volatility < last_income * 0.2 else 'medium' if income_volatility < last_income * 0.5 else 'low'
                }
            }

        except Exception as e:
            return {'error': f'Forecast generation failed: {str(e)}'}

    def get_performance_benchmarks(self) -> Dict[str, Any]:
        """Calculate performance benchmarks and KPIs"""
        try:
            transactions = self.tm.get_all_transactions()
            df = pd.DataFrame(transactions)

            if df.empty:
                return {'error': 'No transaction data available'}

            df['date'] = pd.to_datetime(df['date'])
            df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
            df = df.dropna()

            # Calculate KPIs
            total_income = df[df['amount'] > 0]['amount'].sum()
            total_expenses = abs(df[df['amount'] < 0]['amount'].sum())
            net_income = total_income - total_expenses

            # Monthly averages
            months_span = (df['date'].max() - df['date'].min()).days / 30.44
            monthly_income = total_income / months_span if months_span > 0 else 0
            monthly_expenses = total_expenses / months_span if months_span > 0 else 0

            # Efficiency ratios
            expense_ratio = (total_expenses / total_income * 100) if total_income > 0 else 0
            savings_rate = ((total_income - total_expenses) / total_income * 100) if total_income > 0 else 0

            # Transaction efficiency
            avg_transaction_size = df['amount'].abs().mean()
            transaction_frequency = len(df) / months_span if months_span > 0 else 0

            return {
                'financial_kpis': {
                    'total_income': float(total_income),
                    'total_expenses': float(total_expenses),
                    'net_income': float(net_income),
                    'monthly_income': float(monthly_income),
                    'monthly_expenses': float(monthly_expenses)
                },
                'efficiency_ratios': {
                    'expense_ratio': float(expense_ratio),
                    'savings_rate': float(savings_rate),
                    'profit_margin': float((net_income / total_income * 100) if total_income > 0 else 0)
                },
                'operational_metrics': {
                    'average_transaction_size': float(avg_transaction_size),
                    'transaction_frequency': float(transaction_frequency),
                    'data_span_months': float(months_span)
                },
                'benchmarks': {
                    'expense_ratio_benchmark': 70.0,  # Industry standard
                    'savings_rate_benchmark': 20.0,  # Recommended savings rate
                    'performance_score': self._calculate_performance_score(expense_ratio, savings_rate)
                }
            }

        except Exception as e:
            return {'error': f'Benchmark calculation failed: {str(e)}'}

    def _calculate_performance_score(self, expense_ratio: float, savings_rate: float) -> float:
        """Calculate overall financial performance score (0-100)"""
        # Score based on expense ratio (lower is better)
        expense_score = max(0, 100 - expense_ratio) if expense_ratio <= 100 else 0

        # Score based on savings rate (higher is better, cap at 50%)
        savings_score = min(100, savings_rate * 2) if savings_rate >= 0 else 0

        # Weighted average
        performance_score = (expense_score * 0.6) + (savings_score * 0.4)

        return float(round(performance_score, 1))
