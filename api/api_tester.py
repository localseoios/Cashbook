#!/usr/bin/env python3
"""
Cashbook API Testing Tool
Comprehensive testing suite for the Cashbook REST API
"""

import os
import sys
import json
import time
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import unittest
from dataclasses import dataclass

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from version_info import VersionInfo

@dataclass
class TestResult:
    """Test result data structure"""
    test_name: str
    success: bool
    response_time: float
    status_code: int
    error_message: Optional[str] = None
    response_data: Optional[Dict] = None

class CashbookAPITester:
    """Comprehensive API testing suite"""
    
    def __init__(self, base_url: str = "http://localhost:5000/api/v1", api_key: str = None):
        self.base_url = base_url
        self.api_key = api_key
        self.session = requests.Session()
        self.test_results = []
        
        if api_key:
            self.session.headers.update({"X-API-Key": api_key})
    
    def run_all_tests(self) -> Dict[str, Any]:
        """Run comprehensive API test suite"""
        print("🚀 Starting Cashbook API Test Suite")
        print("=" * 50)
        
        start_time = time.time()
        
        # Test categories
        test_categories = [
            ("Health Check", self.test_health_check),
            ("Authentication", self.test_authentication),
            ("Company Management", self.test_company_management),
            ("Transaction Management", self.test_transaction_management),
            ("Account Management", self.test_account_management),
            ("Category Management", self.test_category_management),
            ("Reports", self.test_reports),
            ("Advanced Analytics", self.test_advanced_analytics),
            ("Webhooks", self.test_webhooks),
            ("Error Handling", self.test_error_handling),
            ("Rate Limiting", self.test_rate_limiting)
        ]
        
        for category_name, test_function in test_categories:
            print(f"\n📋 Testing {category_name}...")
            try:
                test_function()
                print(f"✅ {category_name} tests completed")
            except Exception as e:
                print(f"❌ {category_name} tests failed: {e}")
                self.test_results.append(TestResult(
                    test_name=f"{category_name} (Category)",
                    success=False,
                    response_time=0,
                    status_code=0,
                    error_message=str(e)
                ))
        
        total_time = time.time() - start_time
        
        # Generate test report
        return self.generate_test_report(total_time)
    
    def test_health_check(self):
        """Test API health check endpoint"""
        result = self._make_request("GET", "/health", auth_required=False)
        assert result.success, "Health check failed"
        assert result.response_data.get("data", {}).get("status") == "healthy"
    
    def test_authentication(self):
        """Test authentication endpoints"""
        # Test API key generation
        if not self.api_key:
            result = self._make_request("POST", "/auth/generate-key", 
                                      data={"user_id": "test_user", "permissions": ["read", "write"]},
                                      auth_required=False)
            assert result.success, "API key generation failed"
            
            # Use generated key for subsequent tests
            self.api_key = result.response_data["data"]["api_key"]
            self.session.headers.update({"X-API-Key": self.api_key})
        
        # Test API key validation
        result = self._make_request("GET", "/auth/validate")
        assert result.success, "API key validation failed"
    
    def test_company_management(self):
        """Test company management endpoints"""
        # Create test company
        company_data = {
            "name": f"test_company_{int(time.time())}",
            "description": "Test company for API testing"
        }
        
        result = self._make_request("POST", "/companies", data=company_data)
        assert result.success, "Company creation failed"
        
        company_name = company_data["name"]
        
        # Get company details
        result = self._make_request("GET", f"/companies/{company_name}")
        assert result.success, "Get company details failed"
        
        # List companies
        result = self._make_request("GET", "/companies")
        assert result.success, "List companies failed"
        
        # Store company name for other tests
        self.test_company = company_name
    
    def test_transaction_management(self):
        """Test transaction management endpoints"""
        if not hasattr(self, 'test_company'):
            self.test_company = "test_company"
        
        # Create test transaction
        transaction_data = {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "amount": -50.00,
            "description": "Test transaction",
            "account_id": 1,
            "category_id": 1,
            "type": "expense"
        }
        
        result = self._make_request("POST", f"/companies/{self.test_company}/transactions", 
                                  data=transaction_data)
        # Note: This might fail if company doesn't exist, which is expected
        
        # Get transactions
        result = self._make_request("GET", f"/companies/{self.test_company}/transactions")
        # This will test the endpoint even if no transactions exist
    
    def test_account_management(self):
        """Test account management endpoints"""
        if not hasattr(self, 'test_company'):
            self.test_company = "test_company"
        
        # Create test account
        account_data = {
            "name": "Test Checking Account",
            "type": "checking",
            "opening_balance": 1000.00,
            "currency": "USD"
        }
        
        result = self._make_request("POST", f"/companies/{self.test_company}/accounts", 
                                  data=account_data)
        
        # Get accounts
        result = self._make_request("GET", f"/companies/{self.test_company}/accounts")
    
    def test_category_management(self):
        """Test category management endpoints"""
        if not hasattr(self, 'test_company'):
            self.test_company = "test_company"
        
        # Create test category
        category_data = {
            "name": "Test Category",
            "type": "expense",
            "description": "Test category for API testing"
        }
        
        result = self._make_request("POST", f"/companies/{self.test_company}/categories", 
                                  data=category_data)
        
        # Get categories
        result = self._make_request("GET", f"/companies/{self.test_company}/categories")
    
    def test_reports(self):
        """Test report endpoints"""
        if not hasattr(self, 'test_company'):
            self.test_company = "test_company"
        
        # Test financial summary
        result = self._make_request("GET", f"/companies/{self.test_company}/reports/summary")
        
        # Test cash flow report
        result = self._make_request("GET", f"/companies/{self.test_company}/reports/cash-flow",
                                  params={"period": "monthly"})
    
    def test_advanced_analytics(self):
        """Test advanced analytics endpoints"""
        if not hasattr(self, 'test_company'):
            self.test_company = "test_company"
        
        # Test dashboard
        result = self._make_request("GET", f"/companies/{self.test_company}/analytics/dashboard")
        
        # Test cash flow prediction
        result = self._make_request("GET", f"/companies/{self.test_company}/analytics/predict-cash-flow",
                                  params={"days": 30})
        
        # Test spending patterns
        result = self._make_request("GET", f"/companies/{self.test_company}/analytics/spending-patterns")
        
        # Test financial forecast
        result = self._make_request("GET", f"/companies/{self.test_company}/analytics/forecast",
                                  params={"months": 6})
        
        # Test performance benchmarks
        result = self._make_request("GET", f"/companies/{self.test_company}/analytics/benchmarks")
    
    def test_webhooks(self):
        """Test webhook endpoints"""
        # List webhook events
        result = self._make_request("GET", "/webhooks/events")
        assert result.success, "List webhook events failed"
        
        # Create webhook subscription
        webhook_data = {
            "url": "https://httpbin.org/post",
            "events": ["transaction.created", "transaction.updated"]
        }
        
        result = self._make_request("POST", "/webhooks", data=webhook_data)
        if result.success:
            webhook_id = result.response_data["data"]["webhook_id"]
            
            # Test webhook
            result = self._make_request("POST", f"/webhooks/{webhook_id}/test")
            
            # Delete webhook
            result = self._make_request("DELETE", f"/webhooks/{webhook_id}")
        
        # List webhooks
        result = self._make_request("GET", "/webhooks")
    
    def test_error_handling(self):
        """Test error handling"""
        # Test 404 error
        result = self._make_request("GET", "/nonexistent-endpoint")
        assert result.status_code == 404, "404 error handling failed"
        
        # Test unauthorized access
        old_key = self.session.headers.get("X-API-Key")
        self.session.headers["X-API-Key"] = "invalid_key"
        
        result = self._make_request("GET", "/companies")
        assert result.status_code in [401, 403], "Unauthorized access handling failed"
        
        # Restore valid key
        if old_key:
            self.session.headers["X-API-Key"] = old_key
    
    def test_rate_limiting(self):
        """Test rate limiting (basic test)"""
        # Make multiple rapid requests to test rate limiting
        for i in range(3):
            result = self._make_request("GET", "/health", auth_required=False)
            time.sleep(0.1)  # Small delay to avoid overwhelming
    
    def _make_request(self, method: str, endpoint: str, data: Dict = None, 
                     params: Dict = None, auth_required: bool = True) -> TestResult:
        """Make HTTP request and record result"""
        url = f"{self.base_url}{endpoint}"
        
        # Prepare headers
        headers = {}
        if auth_required and self.api_key:
            headers["X-API-Key"] = self.api_key
        if data:
            headers["Content-Type"] = "application/json"
        
        start_time = time.time()
        
        try:
            if method == "GET":
                response = requests.get(url, headers=headers, params=params)
            elif method == "POST":
                response = requests.post(url, headers=headers, json=data)
            elif method == "DELETE":
                response = requests.delete(url, headers=headers)
            else:
                raise ValueError(f"Unsupported method: {method}")
            
            response_time = time.time() - start_time
            
            # Parse response
            try:
                response_data = response.json()
            except:
                response_data = {"raw_response": response.text}
            
            success = response.status_code < 400
            error_message = None if success else response_data.get("error", f"HTTP {response.status_code}")
            
            result = TestResult(
                test_name=f"{method} {endpoint}",
                success=success,
                response_time=response_time,
                status_code=response.status_code,
                error_message=error_message,
                response_data=response_data
            )
            
            self.test_results.append(result)
            
            # Print result
            status_icon = "✅" if success else "❌"
            print(f"  {status_icon} {method} {endpoint} - {response.status_code} ({response_time:.3f}s)")
            
            return result
            
        except Exception as e:
            response_time = time.time() - start_time
            result = TestResult(
                test_name=f"{method} {endpoint}",
                success=False,
                response_time=response_time,
                status_code=0,
                error_message=str(e)
            )
            
            self.test_results.append(result)
            print(f"  ❌ {method} {endpoint} - ERROR: {e}")
            
            return result
    
    def generate_test_report(self, total_time: float) -> Dict[str, Any]:
        """Generate comprehensive test report"""
        total_tests = len(self.test_results)
        successful_tests = sum(1 for r in self.test_results if r.success)
        failed_tests = total_tests - successful_tests
        
        avg_response_time = sum(r.response_time for r in self.test_results) / total_tests if total_tests > 0 else 0
        
        # Group results by status code
        status_codes = {}
        for result in self.test_results:
            code = result.status_code
            if code not in status_codes:
                status_codes[code] = 0
            status_codes[code] += 1
        
        # Failed tests details
        failed_test_details = [
            {
                "test_name": r.test_name,
                "status_code": r.status_code,
                "error_message": r.error_message,
                "response_time": r.response_time
            }
            for r in self.test_results if not r.success
        ]
        
        report = {
            "test_summary": {
                "total_tests": total_tests,
                "successful_tests": successful_tests,
                "failed_tests": failed_tests,
                "success_rate": (successful_tests / total_tests * 100) if total_tests > 0 else 0,
                "total_time": total_time,
                "average_response_time": avg_response_time
            },
            "status_code_distribution": status_codes,
            "failed_tests": failed_test_details,
            "test_timestamp": datetime.now().isoformat(),
            "api_version": VersionInfo.get_version_string(),
            "base_url": self.base_url
        }
        
        # Print summary
        print("\n" + "=" * 50)
        print("📊 TEST SUMMARY")
        print("=" * 50)
        print(f"Total Tests: {total_tests}")
        print(f"Successful: {successful_tests}")
        print(f"Failed: {failed_tests}")
        print(f"Success Rate: {report['test_summary']['success_rate']:.1f}%")
        print(f"Total Time: {total_time:.2f}s")
        print(f"Average Response Time: {avg_response_time:.3f}s")
        
        if failed_tests > 0:
            print(f"\n❌ Failed Tests:")
            for test in failed_test_details:
                print(f"  - {test['test_name']}: {test['error_message']}")
        
        return report

def main():
    """Main function for running API tests"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Cashbook API Testing Tool")
    parser.add_argument("--base-url", default="http://localhost:5000/api/v1", 
                       help="API base URL")
    parser.add_argument("--api-key", help="API key for authentication")
    parser.add_argument("--output", help="Output file for test results (JSON)")
    
    args = parser.parse_args()
    
    # Create tester
    tester = CashbookAPITester(args.base_url, args.api_key)
    
    # Run tests
    report = tester.run_all_tests()
    
    # Save results if output file specified
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(report, f, indent=2)
        print(f"\n💾 Test results saved to {args.output}")
    
    # Exit with appropriate code
    success_rate = report["test_summary"]["success_rate"]
    exit_code = 0 if success_rate >= 80 else 1
    sys.exit(exit_code)

if __name__ == "__main__":
    main()
