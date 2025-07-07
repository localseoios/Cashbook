#!/usr/bin/env python3
"""
Cashbook REST API Server
Provides REST API endpoints for all major Cashbook functions
"""

import os
import sys
import json
import time
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from functools import wraps

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, request, jsonify, g
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.security import generate_password_hash, check_password_hash

# Optional JWT import
try:
    import jwt
    JWT_AVAILABLE = True
except ImportError:
    JWT_AVAILABLE = False
    print("⚠️  JWT features disabled: PyJWT not installed. Install with: pip install PyJWT")

from model.database import Database
from model.transaction import TransactionManager
from version_info import VersionInfo
from api.webhook_manager import webhook_manager, WEBHOOK_EVENTS

# Optional analytics import
try:
    from analytics.advanced_analytics import AdvancedAnalytics
    ANALYTICS_AVAILABLE = True
except ImportError:
    ANALYTICS_AVAILABLE = False
    print("⚠️  Analytics features disabled: advanced_analytics module not available")

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = secrets.token_hex(32)
CORS(app)

# Rate limiting
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"]
)
limiter.init_app(app)

# API Configuration
API_VERSION = "v1"
API_PREFIX = f"/api/{API_VERSION}"

# In-memory storage for API keys and rate limiting (in production, use Redis/database)
api_keys = {}
rate_limit_storage = {}

class APIAuth:
    """API Authentication and Authorization"""
    
    @staticmethod
    def generate_api_key(user_id: str, permissions: List[str] = None) -> str:
        """Generate a new API key for a user"""
        api_key = secrets.token_urlsafe(32)
        api_keys[api_key] = {
            'user_id': user_id,
            'permissions': permissions or ['read', 'write'],
            'created_at': datetime.now().isoformat(),
            'last_used': None,
            'usage_count': 0
        }
        return api_key
    
    @staticmethod
    def validate_api_key(api_key: str) -> Optional[Dict]:
        """Validate API key and return user info"""
        if api_key in api_keys:
            key_info = api_keys[api_key]
            key_info['last_used'] = datetime.now().isoformat()
            key_info['usage_count'] += 1
            return key_info
        return None
    
    @staticmethod
    def check_permission(api_key: str, required_permission: str) -> bool:
        """Check if API key has required permission"""
        key_info = APIAuth.validate_api_key(api_key)
        if not key_info:
            return False
        return required_permission in key_info.get('permissions', [])

def require_api_key(permission: str = 'read'):
    """Decorator to require API key authentication"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            api_key = request.headers.get('X-API-Key')
            if not api_key:
                return jsonify({'error': 'API key required', 'code': 'MISSING_API_KEY'}), 401
            
            if not APIAuth.check_permission(api_key, permission):
                return jsonify({'error': 'Invalid API key or insufficient permissions', 'code': 'INVALID_API_KEY'}), 403
            
            g.api_key = api_key
            g.user_info = APIAuth.validate_api_key(api_key)
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def api_response(data: Any = None, message: str = None, status: int = 200, **kwargs) -> tuple:
    """Standardized API response format"""
    response = {
        'success': status < 400,
        'timestamp': datetime.now().isoformat(),
        'version': VersionInfo.get_version_string(),
        **kwargs
    }
    
    if data is not None:
        response['data'] = data
    if message:
        response['message'] = message
    if status >= 400:
        response['error'] = message or 'An error occurred'
    
    return jsonify(response), status

# Health Check Endpoint
@app.route(f'{API_PREFIX}/health', methods=['GET'])
def health_check():
    """API health check endpoint"""
    return api_response({
        'status': 'healthy',
        'uptime': time.time(),
        'version': VersionInfo.get_version_string(),
        'build_date': VersionInfo.get_build_info()['build_date']
    }, "API is running successfully")

# Authentication Endpoints
@app.route(f'{API_PREFIX}/auth/generate-key', methods=['POST'])
@limiter.limit("5 per minute")
def generate_api_key():
    """Generate a new API key"""
    data = request.get_json()
    if not data or 'user_id' not in data:
        return api_response(message="user_id is required", status=400)
    
    user_id = data['user_id']
    permissions = data.get('permissions', ['read', 'write'])
    
    api_key = APIAuth.generate_api_key(user_id, permissions)
    
    return api_response({
        'api_key': api_key,
        'user_id': user_id,
        'permissions': permissions,
        'expires': 'never'  # In production, implement expiration
    }, "API key generated successfully")

@app.route(f'{API_PREFIX}/auth/validate', methods=['GET'])
@require_api_key('read')
def validate_api_key():
    """Validate current API key"""
    return api_response(g.user_info, "API key is valid")

# Company Management Endpoints
@app.route(f'{API_PREFIX}/companies', methods=['GET'])
@require_api_key('read')
@limiter.limit("100 per hour")
def list_companies():
    """List all companies"""
    try:
        db = Database()
        companies = db.get_all_companies()
        return api_response(companies, f"Retrieved {len(companies)} companies")
    except Exception as e:
        return api_response(message=f"Error retrieving companies: {str(e)}", status=500)

@app.route(f'{API_PREFIX}/companies/<company_name>', methods=['GET'])
@require_api_key('read')
def get_company(company_name: str):
    """Get company details"""
    try:
        db = Database()
        company = db.get_company_by_name(company_name)
        if not company:
            return api_response(message="Company not found", status=404)
        return api_response(company, "Company retrieved successfully")
    except Exception as e:
        return api_response(message=f"Error retrieving company: {str(e)}", status=500)

@app.route(f'{API_PREFIX}/companies', methods=['POST'])
@require_api_key('write')
@limiter.limit("10 per hour")
def create_company():
    """Create a new company"""
    try:
        data = request.get_json()
        if not data or 'name' not in data:
            return api_response(message="Company name is required", status=400)
        
        db = Database()
        company_id = db.create_company(data['name'], data.get('description', ''))
        
        return api_response({
            'company_id': company_id,
            'name': data['name'],
            'description': data.get('description', '')
        }, "Company created successfully", status=201)
    except Exception as e:
        return api_response(message=f"Error creating company: {str(e)}", status=500)

# Transaction Endpoints
@app.route(f'{API_PREFIX}/companies/<company_name>/transactions', methods=['GET'])
@require_api_key('read')
@limiter.limit("200 per hour")
def get_transactions(company_name: str):
    """Get transactions for a company"""
    try:
        # Get query parameters
        limit = request.args.get('limit', 100, type=int)
        offset = request.args.get('offset', 0, type=int)
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        category = request.args.get('category')
        account = request.args.get('account')
        
        # Initialize transaction manager
        db_path = f"data/{company_name}.db"
        if not os.path.exists(db_path):
            return api_response(message="Company database not found", status=404)
        
        tm = TransactionManager(db_path)
        transactions = tm.get_transactions_filtered(
            limit=limit,
            offset=offset,
            start_date=start_date,
            end_date=end_date,
            category=category,
            account=account
        )
        
        return api_response({
            'transactions': transactions,
            'count': len(transactions),
            'limit': limit,
            'offset': offset
        }, f"Retrieved {len(transactions)} transactions")
        
    except Exception as e:
        return api_response(message=f"Error retrieving transactions: {str(e)}", status=500)

@app.route(f'{API_PREFIX}/companies/<company_name>/transactions', methods=['POST'])
@require_api_key('write')
@limiter.limit("50 per hour")
def create_transaction(company_name: str):
    """Create a new transaction"""
    try:
        data = request.get_json()
        required_fields = ['date', 'amount', 'description', 'account_id']
        
        if not data or not all(field in data for field in required_fields):
            return api_response(message=f"Required fields: {required_fields}", status=400)
        
        db_path = f"data/{company_name}.db"
        if not os.path.exists(db_path):
            return api_response(message="Company database not found", status=404)
        
        tm = TransactionManager(db_path)
        transaction_id = tm.add_transaction(
            date=data['date'],
            amount=data['amount'],
            description=data['description'],
            account_id=data['account_id'],
            category_id=data.get('category_id'),
            transaction_type=data.get('type', 'expense')
        )
        
        return api_response({
            'transaction_id': transaction_id,
            **data
        }, "Transaction created successfully", status=201)
        
    except Exception as e:
        return api_response(message=f"Error creating transaction: {str(e)}", status=500)

# Account Endpoints
@app.route(f'{API_PREFIX}/companies/<company_name>/accounts', methods=['GET'])
@require_api_key('read')
def get_accounts(company_name: str):
    """Get all accounts for a company"""
    try:
        db_path = f"data/{company_name}.db"
        if not os.path.exists(db_path):
            return api_response(message="Company database not found", status=404)

        tm = TransactionManager(db_path)
        accounts = tm.get_all_accounts()

        return api_response({
            'accounts': accounts,
            'count': len(accounts)
        }, f"Retrieved {len(accounts)} accounts")

    except Exception as e:
        return api_response(message=f"Error retrieving accounts: {str(e)}", status=500)

@app.route(f'{API_PREFIX}/companies/<company_name>/accounts', methods=['POST'])
@require_api_key('write')
def create_account(company_name: str):
    """Create a new account"""
    try:
        data = request.get_json()
        required_fields = ['name', 'type']

        if not data or not all(field in data for field in required_fields):
            return api_response(message=f"Required fields: {required_fields}", status=400)

        db_path = f"data/{company_name}.db"
        if not os.path.exists(db_path):
            return api_response(message="Company database not found", status=404)

        tm = TransactionManager(db_path)
        account_id = tm.add_account(
            name=data['name'],
            account_type=data['type'],
            opening_balance=data.get('opening_balance', 0.0),
            currency=data.get('currency', 'USD')
        )

        return api_response({
            'account_id': account_id,
            **data
        }, "Account created successfully", status=201)

    except Exception as e:
        return api_response(message=f"Error creating account: {str(e)}", status=500)

# Category Endpoints
@app.route(f'{API_PREFIX}/companies/<company_name>/categories', methods=['GET'])
@require_api_key('read')
def get_categories(company_name: str):
    """Get all categories for a company"""
    try:
        db_path = f"data/{company_name}.db"
        if not os.path.exists(db_path):
            return api_response(message="Company database not found", status=404)

        tm = TransactionManager(db_path)
        categories = tm.get_all_categories()

        return api_response({
            'categories': categories,
            'count': len(categories)
        }, f"Retrieved {len(categories)} categories")

    except Exception as e:
        return api_response(message=f"Error retrieving categories: {str(e)}", status=500)

@app.route(f'{API_PREFIX}/companies/<company_name>/categories', methods=['POST'])
@require_api_key('write')
def create_category(company_name: str):
    """Create a new category"""
    try:
        data = request.get_json()
        required_fields = ['name', 'type']

        if not data or not all(field in data for field in required_fields):
            return api_response(message=f"Required fields: {required_fields}", status=400)

        db_path = f"data/{company_name}.db"
        if not os.path.exists(db_path):
            return api_response(message="Company database not found", status=404)

        tm = TransactionManager(db_path)
        category_id = tm.add_category(
            name=data['name'],
            category_type=data['type'],
            description=data.get('description', '')
        )

        return api_response({
            'category_id': category_id,
            **data
        }, "Category created successfully", status=201)

    except Exception as e:
        return api_response(message=f"Error creating category: {str(e)}", status=500)

# Reports Endpoints
@app.route(f'{API_PREFIX}/companies/<company_name>/reports/summary', methods=['GET'])
@require_api_key('read')
def get_financial_summary(company_name: str):
    """Get financial summary for a company"""
    try:
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')

        db_path = f"data/{company_name}.db"
        if not os.path.exists(db_path):
            return api_response(message="Company database not found", status=404)

        tm = TransactionManager(db_path)
        summary = tm.get_financial_summary(start_date, end_date)

        return api_response(summary, "Financial summary retrieved successfully")

    except Exception as e:
        return api_response(message=f"Error generating summary: {str(e)}", status=500)

@app.route(f'{API_PREFIX}/companies/<company_name>/reports/cash-flow', methods=['GET'])
@require_api_key('read')
def get_cash_flow_report(company_name: str):
    """Get cash flow report for a company"""
    try:
        period = request.args.get('period', 'monthly')  # daily, weekly, monthly, yearly
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')

        db_path = f"data/{company_name}.db"
        if not os.path.exists(db_path):
            return api_response(message="Company database not found", status=404)

        tm = TransactionManager(db_path)
        cash_flow = tm.get_cash_flow_report(period, start_date, end_date)

        return api_response({
            'cash_flow': cash_flow,
            'period': period,
            'start_date': start_date,
            'end_date': end_date
        }, "Cash flow report generated successfully")

    except Exception as e:
        return api_response(message=f"Error generating cash flow report: {str(e)}", status=500)

# Webhook Endpoints
@app.route(f'{API_PREFIX}/webhooks', methods=['POST'])
@require_api_key('write')
@limiter.limit("10 per hour")
def create_webhook():
    """Create a new webhook subscription"""
    try:
        data = request.get_json()
        required_fields = ['url', 'events']

        if not data or not all(field in data for field in required_fields):
            return api_response(message=f"Required fields: {required_fields}", status=400)

        # Validate events
        valid_events = list(WEBHOOK_EVENTS.keys()) + ['*']
        invalid_events = [e for e in data['events'] if e not in valid_events]
        if invalid_events:
            return api_response(
                message=f"Invalid events: {invalid_events}. Valid events: {valid_events}",
                status=400
            )

        webhook_id = webhook_manager.subscribe(
            url=data['url'],
            events=data['events'],
            secret=data.get('secret')
        )

        return api_response({
            'webhook_id': webhook_id,
            'url': data['url'],
            'events': data['events'],
            'status': 'active'
        }, "Webhook subscription created successfully", status=201)

    except Exception as e:
        return api_response(message=f"Error creating webhook: {str(e)}", status=500)

@app.route(f'{API_PREFIX}/webhooks', methods=['GET'])
@require_api_key('read')
def list_webhooks():
    """List all webhook subscriptions"""
    try:
        subscriptions = webhook_manager.get_subscriptions()
        webhook_data = []

        for sub in subscriptions:
            stats = webhook_manager.get_delivery_stats(sub.id)
            webhook_data.append({
                'id': sub.id,
                'url': sub.url,
                'events': sub.events,
                'active': sub.active,
                'created_at': sub.created_at,
                'last_triggered': sub.last_triggered,
                'failure_count': sub.failure_count,
                'stats': stats
            })

        return api_response({
            'webhooks': webhook_data,
            'count': len(webhook_data)
        }, f"Retrieved {len(webhook_data)} webhook subscriptions")

    except Exception as e:
        return api_response(message=f"Error retrieving webhooks: {str(e)}", status=500)

@app.route(f'{API_PREFIX}/webhooks/<webhook_id>', methods=['DELETE'])
@require_api_key('write')
def delete_webhook(webhook_id: str):
    """Delete a webhook subscription"""
    try:
        success = webhook_manager.unsubscribe(webhook_id)
        if success:
            return api_response(message="Webhook subscription deleted successfully")
        else:
            return api_response(message="Webhook not found", status=404)

    except Exception as e:
        return api_response(message=f"Error deleting webhook: {str(e)}", status=500)

@app.route(f'{API_PREFIX}/webhooks/events', methods=['GET'])
@require_api_key('read')
def list_webhook_events():
    """List available webhook events"""
    return api_response({
        'events': WEBHOOK_EVENTS,
        'wildcard': '*'
    }, "Available webhook events retrieved successfully")

@app.route(f'{API_PREFIX}/webhooks/<webhook_id>/test', methods=['POST'])
@require_api_key('write')
@limiter.limit("5 per minute")
def test_webhook(webhook_id: str):
    """Test a webhook subscription"""
    try:
        # Trigger a test event
        event_id = webhook_manager.trigger_event(
            event_type='webhook.test',
            data={
                'message': 'This is a test webhook event',
                'timestamp': datetime.now().isoformat(),
                'test': True
            },
            company_name='test',
            user_id=g.user_info['user_id']
        )

        return api_response({
            'event_id': event_id,
            'webhook_id': webhook_id,
            'message': 'Test webhook event triggered'
        }, "Test webhook sent successfully")

    except Exception as e:
        return api_response(message=f"Error testing webhook: {str(e)}", status=500)

# Advanced Analytics Endpoints
@app.route(f'{API_PREFIX}/companies/<company_name>/analytics/dashboard', methods=['GET'])
@require_api_key('read')
@limiter.limit("50 per hour")
def get_analytics_dashboard(company_name: str):
    """Get real-time analytics dashboard"""
    if not ANALYTICS_AVAILABLE:
        return api_response(message="Analytics features not available. Install required packages: pandas, numpy, scikit-learn", status=503)

    try:
        db_path = f"data/{company_name}.db"
        if not os.path.exists(db_path):
            return api_response(message="Company database not found", status=404)

        analytics = AdvancedAnalytics(db_path)
        dashboard_data = analytics.get_real_time_dashboard()

        return api_response(dashboard_data, "Analytics dashboard generated successfully")

    except Exception as e:
        return api_response(message=f"Error generating dashboard: {str(e)}", status=500)

@app.route(f'{API_PREFIX}/companies/<company_name>/analytics/predict-cash-flow', methods=['GET'])
@require_api_key('read')
@limiter.limit("20 per hour")
def predict_cash_flow(company_name: str):
    """Predict future cash flow"""
    if not ANALYTICS_AVAILABLE:
        return api_response(message="Analytics features not available. Install required packages: pandas, numpy, scikit-learn", status=503)

    try:
        days_ahead = request.args.get('days', 30, type=int)

        db_path = f"data/{company_name}.db"
        if not os.path.exists(db_path):
            return api_response(message="Company database not found", status=404)

        analytics = AdvancedAnalytics(db_path)
        prediction = analytics.predict_cash_flow(days_ahead)

        if 'error' in prediction:
            return api_response(message=prediction['error'], status=400)

        return api_response(prediction, "Cash flow prediction generated successfully")

    except Exception as e:
        return api_response(message=f"Error predicting cash flow: {str(e)}", status=500)

@app.route(f'{API_PREFIX}/companies/<company_name>/analytics/spending-patterns', methods=['GET'])
@require_api_key('read')
def analyze_spending_patterns(company_name: str):
    """Analyze spending patterns and detect anomalies"""
    if not ANALYTICS_AVAILABLE:
        return api_response(message="Analytics features not available. Install required packages: pandas, numpy, scikit-learn", status=503)

    try:
        db_path = f"data/{company_name}.db"
        if not os.path.exists(db_path):
            return api_response(message="Company database not found", status=404)

        analytics = AdvancedAnalytics(db_path)
        patterns = analytics.analyze_spending_patterns()

        if 'error' in patterns:
            return api_response(message=patterns['error'], status=400)

        return api_response(patterns, "Spending patterns analyzed successfully")

    except Exception as e:
        return api_response(message=f"Error analyzing patterns: {str(e)}", status=500)

@app.route(f'{API_PREFIX}/companies/<company_name>/analytics/forecast', methods=['GET'])
@require_api_key('read')
@limiter.limit("10 per hour")
def generate_financial_forecast(company_name: str):
    """Generate financial forecast"""
    if not ANALYTICS_AVAILABLE:
        return api_response(message="Analytics features not available. Install required packages: pandas, numpy, scikit-learn", status=503)

    try:
        months_ahead = request.args.get('months', 6, type=int)

        db_path = f"data/{company_name}.db"
        if not os.path.exists(db_path):
            return api_response(message="Company database not found", status=404)

        analytics = AdvancedAnalytics(db_path)
        forecast = analytics.generate_financial_forecast(months_ahead)

        if 'error' in forecast:
            return api_response(message=forecast['error'], status=400)

        return api_response(forecast, "Financial forecast generated successfully")

    except Exception as e:
        return api_response(message=f"Error generating forecast: {str(e)}", status=500)

@app.route(f'{API_PREFIX}/companies/<company_name>/analytics/benchmarks', methods=['GET'])
@require_api_key('read')
def get_performance_benchmarks(company_name: str):
    """Get performance benchmarks and KPIs"""
    if not ANALYTICS_AVAILABLE:
        return api_response(message="Analytics features not available. Install required packages: pandas, numpy, scikit-learn", status=503)

    try:
        db_path = f"data/{company_name}.db"
        if not os.path.exists(db_path):
            return api_response(message="Company database not found", status=404)

        analytics = AdvancedAnalytics(db_path)
        benchmarks = analytics.get_performance_benchmarks()

        if 'error' in benchmarks:
            return api_response(message=benchmarks['error'], status=400)

        return api_response(benchmarks, "Performance benchmarks calculated successfully")

    except Exception as e:
        return api_response(message=f"Error calculating benchmarks: {str(e)}", status=500)

# Error Handlers
@app.errorhandler(404)
def not_found(error):
    return api_response(message="Endpoint not found", status=404)

@app.errorhandler(429)
def rate_limit_exceeded(error):
    return api_response(message="Rate limit exceeded", status=429)

@app.errorhandler(500)
def internal_error(error):
    return api_response(message="Internal server error", status=500)

if __name__ == '__main__':
    # Initialize default API key for testing
    default_key = APIAuth.generate_api_key('admin', ['read', 'write', 'admin'])
    print(f"Default API Key: {default_key}")
    print(f"API Server starting on http://localhost:5000{API_PREFIX}")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
