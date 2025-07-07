# Cashbook REST API & Advanced Analytics

## Overview

The Cashbook REST API provides comprehensive access to all financial management features through RESTful endpoints. Combined with the Advanced Analytics Engine, it offers powerful business intelligence capabilities for financial data analysis and prediction.

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Start API Server

```bash
python start_api_server.py
```

The API server will start on `http://localhost:5000` and display a default API key for testing.

### 3. Test API Connection

```bash
curl http://localhost:5000/api/v1/health
```

## 🔑 Authentication

All API endpoints require authentication using an API key in the `X-API-Key` header.

### Generate API Key

```bash
curl -X POST http://localhost:5000/api/v1/auth/generate-key \
  -H "Content-Type: application/json" \
  -d '{"user_id": "your_user_id", "permissions": ["read", "write"]}'
```

### Use API Key

```bash
curl -H "X-API-Key: your_api_key" \
  http://localhost:5000/api/v1/companies
```

## 📊 Advanced Analytics Features

### Real-time Dashboard

Get comprehensive financial dashboard with live metrics:

```bash
curl -H "X-API-Key: your_api_key" \
  http://localhost:5000/api/v1/companies/my-company/analytics/dashboard
```

**Returns:**
- Key financial metrics with trends
- Chart data for visualizations
- Cash flow analysis
- Category insights
- Account balances

### Predictive Analytics

Predict future cash flow using machine learning:

```bash
curl -H "X-API-Key: your_api_key" \
  "http://localhost:5000/api/v1/companies/my-company/analytics/predict-cash-flow?days=30"
```

**Features:**
- Linear regression predictions
- Confidence intervals
- Model accuracy metrics
- Trend analysis

### Spending Pattern Analysis

Analyze spending patterns and detect anomalies:

```bash
curl -H "X-API-Key: your_api_key" \
  http://localhost:5000/api/v1/companies/my-company/analytics/spending-patterns
```

**Includes:**
- Day-of-week patterns
- Monthly spending trends
- Category insights
- Anomaly detection

### Financial Forecasting

Generate 6-month financial forecasts:

```bash
curl -H "X-API-Key: your_api_key" \
  "http://localhost:5000/api/v1/companies/my-company/analytics/forecast?months=6"
```

### Performance Benchmarks

Get KPIs and performance scores:

```bash
curl -H "X-API-Key: your_api_key" \
  http://localhost:5000/api/v1/companies/my-company/analytics/benchmarks
```

## 🔔 Webhooks

### Create Webhook Subscription

```bash
curl -X POST http://localhost:5000/api/v1/webhooks \
  -H "X-API-Key: your_api_key" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://your-app.com/webhook",
    "events": ["transaction.created", "transaction.updated"]
  }'
```

### Available Events

- `transaction.created` - New transaction
- `transaction.updated` - Transaction modified
- `transaction.deleted` - Transaction deleted
- `account.created` - New account
- `report.generated` - Report created
- `*` - All events

## 🧪 Testing

### Run API Tests

```bash
python api/api_tester.py --base-url http://localhost:5000/api/v1
```

### Test with Generated API Key

```bash
python api/api_tester.py --api-key your_api_key --output test_results.json
```

## 📚 Documentation

- **Full API Documentation**: `api/api_documentation.md`
- **Analytics Engine**: `analytics/advanced_analytics.py`
- **Webhook System**: `api/webhook_manager.py`

## 🔧 Configuration

### Rate Limits

Default rate limits can be configured in `api/api_server.py`:

```python
limiter = Limiter(
    app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"]
)
```

### Database Paths

Company databases are stored in the `data/` directory:
- `data/company_name.db` - Company-specific database
- `data/webhooks.db` - Webhook subscriptions

## 🚀 Production Deployment

### Using Gunicorn

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 api.api_server:app
```

### Using Docker

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 5000

CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "api.api_server:app"]
```

## 📈 Analytics Examples

### Python SDK Example

```python
import requests
import json

class CashbookAPI:
    def __init__(self, base_url, api_key):
        self.base_url = base_url
        self.headers = {"X-API-Key": api_key}
    
    def get_dashboard(self, company_name):
        response = requests.get(
            f"{self.base_url}/companies/{company_name}/analytics/dashboard",
            headers=self.headers
        )
        return response.json()
    
    def predict_cash_flow(self, company_name, days=30):
        response = requests.get(
            f"{self.base_url}/companies/{company_name}/analytics/predict-cash-flow",
            headers=self.headers,
            params={"days": days}
        )
        return response.json()

# Usage
api = CashbookAPI("http://localhost:5000/api/v1", "your_api_key")
dashboard = api.get_dashboard("my-company")
predictions = api.predict_cash_flow("my-company", 30)
```

### JavaScript Example

```javascript
class CashbookAPI {
    constructor(baseUrl, apiKey) {
        this.baseUrl = baseUrl;
        this.headers = {
            'X-API-Key': apiKey,
            'Content-Type': 'application/json'
        };
    }
    
    async getDashboard(companyName) {
        const response = await fetch(
            `${this.baseUrl}/companies/${companyName}/analytics/dashboard`,
            { headers: this.headers }
        );
        return response.json();
    }
    
    async createTransaction(companyName, transaction) {
        const response = await fetch(
            `${this.baseUrl}/companies/${companyName}/transactions`,
            {
                method: 'POST',
                headers: this.headers,
                body: JSON.stringify(transaction)
            }
        );
        return response.json();
    }
}

// Usage
const api = new CashbookAPI('http://localhost:5000/api/v1', 'your_api_key');
const dashboard = await api.getDashboard('my-company');
```

## 🔍 Monitoring

### Health Check

```bash
curl http://localhost:5000/api/v1/health
```

### Webhook Statistics

```bash
curl -H "X-API-Key: your_api_key" \
  http://localhost:5000/api/v1/webhooks
```

## 🛠️ Troubleshooting

### Common Issues

1. **Missing Dependencies**: Run `pip install -r requirements.txt`
2. **Port Already in Use**: Change port in `api/api_server.py`
3. **Database Not Found**: Ensure company databases exist in `data/` directory
4. **Rate Limit Exceeded**: Wait or increase rate limits

### Debug Mode

Start server with debug logging:

```python
app.run(debug=True, host='0.0.0.0', port=5000)
```

## 📞 Support

For API support and documentation:
- Check `api/api_documentation.md` for detailed endpoint documentation
- Run `python api/api_tester.py` for comprehensive testing
- Review `analytics/advanced_analytics.py` for analytics capabilities

## 🎯 Next Steps

1. **Explore Analytics**: Try the predictive analytics endpoints
2. **Set Up Webhooks**: Configure real-time notifications
3. **Build Integrations**: Use the API to integrate with other systems
4. **Monitor Performance**: Use the benchmarking endpoints for insights
