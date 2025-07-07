# Cashbook REST API Documentation

## Overview

The Cashbook REST API provides comprehensive access to all financial management features through RESTful endpoints. The API supports authentication, rate limiting, webhooks, and advanced analytics.

**Base URL**: `http://localhost:5000/api/v1`  
**Version**: 2.1.0  
**Authentication**: API Key (X-API-Key header)

## Authentication

All API endpoints require authentication using an API key passed in the `X-API-Key` header.

### Generate API Key

```http
POST /api/v1/auth/generate-key
Content-Type: application/json

{
  "user_id": "your_user_id",
  "permissions": ["read", "write"]
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "api_key": "your_generated_api_key",
    "user_id": "your_user_id",
    "permissions": ["read", "write"],
    "expires": "never"
  },
  "message": "API key generated successfully"
}
```

### Validate API Key

```http
GET /api/v1/auth/validate
X-API-Key: your_api_key
```

## Rate Limiting

- **Default**: 200 requests per day, 50 per hour
- **Authentication**: 5 requests per minute for key generation
- **Webhooks**: 10 requests per hour for creation
- **Analytics**: 50 requests per hour for dashboard, 20 for predictions

## Company Management

### List Companies

```http
GET /api/v1/companies
X-API-Key: your_api_key
```

### Get Company Details

```http
GET /api/v1/companies/{company_name}
X-API-Key: your_api_key
```

### Create Company

```http
POST /api/v1/companies
X-API-Key: your_api_key
Content-Type: application/json

{
  "name": "My Company",
  "description": "Company description"
}
```

## Transaction Management

### Get Transactions

```http
GET /api/v1/companies/{company_name}/transactions
X-API-Key: your_api_key

Query Parameters:
- limit: Number of transactions (default: 100)
- offset: Pagination offset (default: 0)
- start_date: Filter start date (YYYY-MM-DD)
- end_date: Filter end date (YYYY-MM-DD)
- category: Filter by category ID
- account: Filter by account ID
```

### Create Transaction

```http
POST /api/v1/companies/{company_name}/transactions
X-API-Key: your_api_key
Content-Type: application/json

{
  "date": "2025-06-27",
  "amount": -50.00,
  "description": "Grocery shopping",
  "account_id": 1,
  "category_id": 2,
  "type": "expense"
}
```

## Account Management

### Get Accounts

```http
GET /api/v1/companies/{company_name}/accounts
X-API-Key: your_api_key
```

### Create Account

```http
POST /api/v1/companies/{company_name}/accounts
X-API-Key: your_api_key
Content-Type: application/json

{
  "name": "Checking Account",
  "type": "checking",
  "opening_balance": 1000.00,
  "currency": "USD"
}
```

## Category Management

### Get Categories

```http
GET /api/v1/companies/{company_name}/categories
X-API-Key: your_api_key
```

### Create Category

```http
POST /api/v1/companies/{company_name}/categories
X-API-Key: your_api_key
Content-Type: application/json

{
  "name": "Groceries",
  "type": "expense",
  "description": "Food and household items"
}
```

## Reports

### Financial Summary

```http
GET /api/v1/companies/{company_name}/reports/summary
X-API-Key: your_api_key

Query Parameters:
- start_date: Report start date (YYYY-MM-DD)
- end_date: Report end date (YYYY-MM-DD)
```

### Cash Flow Report

```http
GET /api/v1/companies/{company_name}/reports/cash-flow
X-API-Key: your_api_key

Query Parameters:
- period: daily, weekly, monthly, yearly (default: monthly)
- start_date: Report start date (YYYY-MM-DD)
- end_date: Report end date (YYYY-MM-DD)
```

## Advanced Analytics

### Real-time Dashboard

```http
GET /api/v1/companies/{company_name}/analytics/dashboard
X-API-Key: your_api_key
```

**Response includes:**
- Key financial metrics with trends
- Chart data for visualizations
- Cash flow analysis
- Category analysis
- Account balances
- Financial trends

### Cash Flow Prediction

```http
GET /api/v1/companies/{company_name}/analytics/predict-cash-flow
X-API-Key: your_api_key

Query Parameters:
- days: Number of days to predict (default: 30)
```

**Response includes:**
- Daily predictions with confidence intervals
- Model accuracy metrics
- Summary statistics

### Spending Pattern Analysis

```http
GET /api/v1/companies/{company_name}/analytics/spending-patterns
X-API-Key: your_api_key
```

**Response includes:**
- Day of week spending patterns
- Monthly spending patterns
- Category insights
- Anomaly detection
- Summary statistics

### Financial Forecast

```http
GET /api/v1/companies/{company_name}/analytics/forecast
X-API-Key: your_api_key

Query Parameters:
- months: Number of months to forecast (default: 6)
```

**Response includes:**
- Monthly income/expense forecasts
- Trend analysis
- Forecast insights and confidence

### Performance Benchmarks

```http
GET /api/v1/companies/{company_name}/analytics/benchmarks
X-API-Key: your_api_key
```

**Response includes:**
- Financial KPIs
- Efficiency ratios
- Operational metrics
- Industry benchmarks
- Performance score

## Webhooks

### Create Webhook Subscription

```http
POST /api/v1/webhooks
X-API-Key: your_api_key
Content-Type: application/json

{
  "url": "https://your-app.com/webhook",
  "events": ["transaction.created", "transaction.updated"],
  "secret": "optional_webhook_secret"
}
```

### List Webhook Subscriptions

```http
GET /api/v1/webhooks
X-API-Key: your_api_key
```

### Delete Webhook Subscription

```http
DELETE /api/v1/webhooks/{webhook_id}
X-API-Key: your_api_key
```

### Test Webhook

```http
POST /api/v1/webhooks/{webhook_id}/test
X-API-Key: your_api_key
```

### Available Webhook Events

```http
GET /api/v1/webhooks/events
X-API-Key: your_api_key
```

**Available Events:**
- `transaction.created` - New transaction created
- `transaction.updated` - Transaction modified
- `transaction.deleted` - Transaction deleted
- `account.created` - New account created
- `account.updated` - Account modified
- `category.created` - New category created
- `company.created` - New company created
- `report.generated` - Report generated
- `import.completed` - Data import completed
- `export.completed` - Data export completed
- `*` - All events (wildcard)

## Webhook Payload Format

```json
{
  "event_type": "transaction.created",
  "data": {
    "transaction_id": 123,
    "amount": -50.00,
    "description": "Grocery shopping",
    "date": "2025-06-27"
  },
  "timestamp": "2025-06-27T10:30:00Z",
  "company_name": "My Company",
  "user_id": "user123",
  "event_id": "evt_abc123",
  "webhook_id": "wh_def456"
}
```

## Error Handling

All API responses follow a consistent format:

**Success Response:**
```json
{
  "success": true,
  "data": { ... },
  "message": "Operation completed successfully",
  "timestamp": "2025-06-27T10:30:00Z",
  "version": "2.1.0"
}
```

**Error Response:**
```json
{
  "success": false,
  "error": "Error description",
  "timestamp": "2025-06-27T10:30:00Z",
  "version": "2.1.0"
}
```

## HTTP Status Codes

- `200` - Success
- `201` - Created
- `400` - Bad Request
- `401` - Unauthorized (missing API key)
- `403` - Forbidden (invalid API key or insufficient permissions)
- `404` - Not Found
- `429` - Rate Limit Exceeded
- `500` - Internal Server Error

## SDK and Examples

### Python Example

```python
import requests

API_BASE = "http://localhost:5000/api/v1"
API_KEY = "your_api_key"

headers = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json"
}

# Get dashboard data
response = requests.get(
    f"{API_BASE}/companies/my-company/analytics/dashboard",
    headers=headers
)

dashboard = response.json()
print(f"Total Income: ${dashboard['data']['metrics']['total_income']['value']}")
```

### JavaScript Example

```javascript
const API_BASE = "http://localhost:5000/api/v1";
const API_KEY = "your_api_key";

const headers = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json"
};

// Create transaction
fetch(`${API_BASE}/companies/my-company/transactions`, {
    method: "POST",
    headers: headers,
    body: JSON.stringify({
        date: "2025-06-27",
        amount: -50.00,
        description: "Grocery shopping",
        account_id: 1,
        category_id: 2
    })
})
.then(response => response.json())
.then(data => console.log(data));
```

## Testing

Use the health check endpoint to verify API connectivity:

```http
GET /api/v1/health
```

This endpoint does not require authentication and returns API status information.
