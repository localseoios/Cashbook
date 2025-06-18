import os
import unittest
import sqlite3
from datetime import datetime

import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from model.currency import Currency
from model.transaction import TransactionManager
from model.account import Account

class TestCurrency(unittest.TestCase):
    """Test cases for the Currency model"""

    def setUp(self):
        """Set up test environment"""
        self.db_path = os.path.abspath('tests/test_company.db')
        
        # Initialize models
        self.currency = Currency(self.db_path)
        self.transaction_manager = TransactionManager(self.db_path)
        self.account = Account(self.db_path)
        
        # Create test data
        self._setup_test_data()

    def tearDown(self):
        """Tear down test environment"""
        if os.path.exists(self.db_path):
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Clean up test data but keep the main currencies
            cursor.execute("DELETE FROM exchange_rates WHERE rate_date >= '2025-06-01'")
            cursor.execute("DELETE FROM currencies WHERE code NOT IN ('USD', 'EUR', 'GBP', 'JPY')")
            
            conn.commit()
            conn.close()

    def _setup_test_data(self):
        """Create test data for tests"""
        # Get or create test accounts
        cursor = sqlite3.connect(self.db_path).cursor()
        cursor.execute("SELECT id FROM accounts WHERE name = 'USD Account'")
        result = cursor.fetchone()
        if result:
            self.usd_account_id = result[0]
        else:
            self.usd_account_id = self.account.create({
                'name': 'USD Account',
                'type': 'checking',
                'balance': 1000.00,
                'currency_code': 'USD',
                'is_active': 1
            })
        
        cursor.execute("SELECT id FROM accounts WHERE name = 'EUR Account'")
        result = cursor.fetchone()
        if result:
            self.eur_account_id = result[0]
        else:
            self.eur_account_id = self.account.create({
                'name': 'EUR Account',
                'type': 'checking',
                'balance': 500.00,
                'currency_code': 'EUR',
                'is_active': 1
            })
        
        # Get or create test category
        cursor.execute("SELECT id FROM categories WHERE name = 'General'")
        result = cursor.fetchone()
        if result:
            self.category_id = result[0]
        else:
            cursor.execute("INSERT INTO categories (name, type) VALUES (?, ?)", ('General', 'expense'))
            self.category_id = cursor.lastrowid
        
        cursor.connection.commit()
        cursor.connection.close()
        
        # Create base currencies if not exist
        self._ensure_base_currencies()
        
        # Add exchange rates for testing
        self._add_test_exchange_rates()

    def _ensure_base_currencies(self):
        """Ensure base currencies exist in the database"""
        # Check and create USD
        usd = self.currency.get_currency_by_code('USD')
        if not usd:
            self.currency.add_currency({
                'code': 'USD',
                'name': 'US Dollar',
                'symbol': '$',
                'decimal_places': 2,
                'is_base_currency': 1,
                'is_active': 1
            })
        
        # Check and create EUR
        eur = self.currency.get_currency_by_code('EUR')
        if not eur:
            self.currency.add_currency({
                'code': 'EUR',
                'name': 'Euro',
                'symbol': '€',
                'decimal_places': 2,
                'is_base_currency': 0,
                'is_active': 1
            })
        
        # Check and create GBP
        gbp = self.currency.get_currency_by_code('GBP')
        if not gbp:
            self.currency.add_currency({
                'code': 'GBP',
                'name': 'British Pound',
                'symbol': '£',
                'decimal_places': 2,
                'is_base_currency': 0,
                'is_active': 1
            })
        
        # Check and create JPY
        jpy = self.currency.get_currency_by_code('JPY')
        if not jpy:
            self.currency.add_currency({
                'code': 'JPY',
                'name': 'Japanese Yen',
                'symbol': '¥',
                'decimal_places': 0,
                'is_base_currency': 0,
                'is_active': 1
            })

    def _add_test_exchange_rates(self):
        """Add test exchange rates"""
        # Add EUR rates
        self.currency.add_exchange_rate({
            'from_currency': 'EUR',
            'to_currency': 'USD',
            'rate': 1.1,
            'rate_date': '2025-06-01',
            'source': 'test',
            'notes': 'Test rate'
        })
        
        # Add GBP rates
        self.currency.add_exchange_rate({
            'from_currency': 'GBP',
            'to_currency': 'USD',
            'rate': 1.3,
            'rate_date': '2025-06-01',
            'source': 'test',
            'notes': 'Test rate'
        })
        
        # Add JPY rates
        self.currency.add_exchange_rate({
            'from_currency': 'JPY',
            'to_currency': 'USD',
            'rate': 0.0091,
            'rate_date': '2025-06-01',
            'source': 'test',
            'notes': 'Test rate'
        })

    def test_add_currency(self):
        """Test adding a new currency"""
        # Add a new currency
        currency_data = {
            'code': 'CAD',
            'name': 'Canadian Dollar',
            'symbol': 'C$',
            'decimal_places': 2,
            'is_base_currency': 0,
            'is_active': 1
        }
        
        currency_id = self.currency.add_currency(currency_data)
        self.assertIsNotNone(currency_id)
        
        # Verify the currency was added
        currency = self.currency.get_currency_by_code('CAD')
        self.assertEqual(currency['name'], 'Canadian Dollar')
        self.assertEqual(currency['symbol'], 'C$')
        self.assertEqual(currency['decimal_places'], 2)
        self.assertEqual(currency['is_active'], 1)

    def test_update_currency(self):
        """Test updating a currency"""
        # Add a new currency
        currency_data = {
            'code': 'AUD',
            'name': 'Australian Dollar',
            'symbol': 'A$',
            'decimal_places': 2,
            'is_base_currency': 0,
            'is_active': 1
        }
        
        currency_id = self.currency.add_currency(currency_data)
        
        # Update the currency
        update_data = {
            'name': 'Updated AUD Name',
            'symbol': '$A',
            'is_active': 0
        }
        
        self.currency.update_currency('AUD', update_data)
        
        # Verify the update
        currency = self.currency.get_currency_by_code('AUD')
        self.assertEqual(currency['name'], 'Updated AUD Name')
        self.assertEqual(currency['symbol'], '$A')
        self.assertEqual(currency['is_active'], 0)

    def test_delete_currency(self):
        """Test deleting a currency"""
        # Add a currency to delete
        currency_data = {
            'code': 'NZD',
            'name': 'New Zealand Dollar',
            'symbol': 'NZ$',
            'decimal_places': 2,
            'is_base_currency': 0,
            'is_active': 1
        }
        
        currency_id = self.currency.add_currency(currency_data)
        
        # Verify it exists
        currency = self.currency.get_currency_by_code('NZD')
        self.assertIsNotNone(currency)
        
        # Delete the currency
        result = self.currency.delete_currency('NZD')
        self.assertTrue(result)
        
        # Verify it's gone
        currency = self.currency.get_currency_by_code('NZD')
        self.assertIsNone(currency)

    def test_get_all_currencies(self):
        """Test retrieving all currencies"""
        # Get all currencies
        currencies = self.currency.get_all_currencies()
        
        # Should have at least the base currencies
        self.assertGreaterEqual(len(currencies), 4)
        
        # Check for required currency codes
        currency_codes = [c['code'] for c in currencies]
        self.assertIn('USD', currency_codes)
        self.assertIn('EUR', currency_codes)
        self.assertIn('GBP', currency_codes)
        self.assertIn('JPY', currency_codes)

    def test_add_exchange_rate(self):
        """Test adding an exchange rate"""
        # Add an exchange rate
        rate_data = {
            'from_currency': 'EUR',
            'to_currency': 'USD',
            'rate': 1.12,
            'rate_date': '2025-06-02',
            'source': 'manual',
            'notes': 'Test exchange rate'
        }
        
        rate_id = self.currency.add_exchange_rate(rate_data)
        self.assertIsNotNone(rate_id)
        
        # Verify the rate was added
        rate = self.currency.get_exchange_rate('EUR', 'USD', '2025-06-02')
        self.assertEqual(float(rate['rate']), 1.12)
        self.assertEqual(rate['source'], 'manual')

    def test_update_exchange_rate(self):
        """Test updating an exchange rate"""
        # Add an exchange rate
        rate_data = {
            'from_currency': 'GBP',
            'to_currency': 'USD',
            'rate': 1.31,
            'rate_date': '2025-06-02',
            'source': 'manual',
            'notes': 'Initial rate'
        }
        
        rate_id = self.currency.add_exchange_rate(rate_data)
        
        # Update the rate
        update_data = {
            'rate': 1.32,
            'source': 'updated',
            'notes': 'Updated rate'
        }
        
        self.currency.update_exchange_rate(rate_id, update_data)
        
        # Verify the update
        rate = self.currency.get_exchange_rate('GBP', 'USD', '2025-06-02')
        self.assertEqual(float(rate['rate']), 1.32)
        self.assertEqual(rate['source'], 'updated')
        self.assertEqual(rate['notes'], 'Updated rate')

    def test_delete_exchange_rate(self):
        """Test deleting an exchange rate"""
        # Add an exchange rate to delete
        rate_data = {
            'from_currency': 'JPY',
            'to_currency': 'USD',
            'rate': 0.0092,
            'rate_date': '2025-06-02',
            'source': 'manual',
            'notes': 'Rate to delete'
        }
        
        rate_id = self.currency.add_exchange_rate(rate_data)
        
        # Verify it exists
        rate = self.currency.get_exchange_rate('JPY', 'USD', '2025-06-02')
        self.assertIsNotNone(rate)
        
        # Delete the rate
        result = self.currency.delete_exchange_rate(rate_id)
        self.assertTrue(result)
        
        # Verify it's gone
        rate = self.currency.get_exchange_rate('JPY', 'USD', '2025-06-02')
        self.assertIsNone(rate)

    def test_get_latest_exchange_rate(self):
        """Test getting the latest exchange rate"""
        # Add multiple rates for the same currency pair
        rate_data1 = {
            'from_currency': 'EUR',
            'to_currency': 'USD',
            'rate': 1.13,
            'rate_date': '2025-06-03',
            'source': 'manual',
            'notes': 'Older rate'
        }
        
        rate_data2 = {
            'from_currency': 'EUR',
            'to_currency': 'USD',
            'rate': 1.14,
            'rate_date': '2025-06-04',
            'source': 'manual',
            'notes': 'Newer rate'
        }
        
        self.currency.add_exchange_rate(rate_data1)
        self.currency.add_exchange_rate(rate_data2)
        
        # Get the latest rate
        latest_rate = self.currency.get_latest_exchange_rate('EUR', 'USD')
        
        # Should be the newer rate
        self.assertEqual(float(latest_rate['rate']), 1.14)
        self.assertEqual(latest_rate['rate_date'], '2025-06-04')

    def test_convert_amount(self):
        """Test currency conversion"""
        # Convert EUR to USD
        eur_amount = 100.00
        usd_amount = self.currency.convert_amount(eur_amount, 'EUR', 'USD', '2025-06-01')
        
        # EUR to USD rate is 1.1
        self.assertEqual(float(usd_amount), 110.00)
        
        # Convert USD to EUR
        usd_amount = 110.00
        eur_amount = self.currency.convert_amount(usd_amount, 'USD', 'EUR', '2025-06-01')
        
        # USD to EUR rate is 1/1.1 = 0.9090...
        self.assertAlmostEqual(float(eur_amount), 100.00, places=2)
        
        # Convert GBP to USD
        gbp_amount = 100.00
        usd_amount = self.currency.convert_amount(gbp_amount, 'GBP', 'USD', '2025-06-01')
        
        # GBP to USD rate is 1.3
        self.assertEqual(float(usd_amount), 130.00)
        
        # Convert JPY to USD
        jpy_amount = 10000
        usd_amount = self.currency.convert_amount(jpy_amount, 'JPY', 'USD', '2025-06-01')
        
        # JPY to USD rate is 0.0091
        self.assertEqual(float(usd_amount), 91.00)
    
    def test_multi_currency_transaction(self):
        """Test creating a transaction with foreign currency"""
        # Create a transaction in EUR
        eur_amount = 100.00
        transaction_id = self.transaction_manager.add_transaction(
            date="2025-06-01",
            amount=eur_amount,
            description="Euro Transaction",
            category_id=self.category_id,
            account_id=self.eur_account_id,
            type_name="expense",
            currency_code="EUR",
            exchange_rate=1.1,
            base_amount=110.00  # EUR 100 * 1.1 = USD 110
        )
        
        # Verify the transaction
        transaction = self.transaction_manager.get_transaction(transaction_id)
        self.assertEqual(transaction['amount'], eur_amount)
        self.assertEqual(transaction['currency_code'], 'EUR')
        self.assertEqual(float(transaction['exchange_rate']), 1.1)
        self.assertEqual(float(transaction['base_amount']), 110.00)

    def test_get_currencies_by_status(self):
        """Test getting currencies by active status"""
        # Add an inactive currency
        currency_data = {
            'code': 'INR',
            'name': 'Indian Rupee',
            'symbol': '₹',
            'decimal_places': 2,
            'is_base_currency': 0,
            'is_active': 0
        }
        
        self.currency.add_currency(currency_data)
        
        # Get active currencies
        active_currencies = self.currency.get_currencies_by_status(True)
        active_codes = [c['code'] for c in active_currencies]
        
        # Check that active currencies are included
        self.assertIn('USD', active_codes)
        self.assertIn('EUR', active_codes)
        self.assertNotIn('INR', active_codes)
        
        # Get inactive currencies
        inactive_currencies = self.currency.get_currencies_by_status(False)
        inactive_codes = [c['code'] for c in inactive_currencies]
        
        # Check that inactive currencies are included
        self.assertIn('INR', inactive_codes)
        self.assertNotIn('USD', inactive_codes)

    def test_get_exchange_rates_for_period(self):
        """Test getting exchange rates for a period"""
        # Add rates for different dates
        rate_data1 = {
            'from_currency': 'EUR',
            'to_currency': 'USD',
            'rate': 1.15,
            'rate_date': '2025-06-05',
            'source': 'manual',
            'notes': 'Day 1'
        }
        
        rate_data2 = {
            'from_currency': 'EUR',
            'to_currency': 'USD',
            'rate': 1.16,
            'rate_date': '2025-06-06',
            'source': 'manual',
            'notes': 'Day 2'
        }
        
        rate_data3 = {
            'from_currency': 'EUR',
            'to_currency': 'USD',
            'rate': 1.17,
            'rate_date': '2025-06-07',
            'source': 'manual',
            'notes': 'Day 3'
        }
        
        self.currency.add_exchange_rate(rate_data1)
        self.currency.add_exchange_rate(rate_data2)
        self.currency.add_exchange_rate(rate_data3)
        
        # Get rates for the period
        rates = self.currency.get_exchange_rates_for_period('EUR', 'USD', '2025-06-05', '2025-06-07')
        
        # Should have 3 rates
        self.assertEqual(len(rates), 3)
        
        # Rates should be in date order
        self.assertEqual(float(rates[0]['rate']), 1.15)
        self.assertEqual(float(rates[1]['rate']), 1.16)
        self.assertEqual(float(rates[2]['rate']), 1.17)
        
        # Dates should match
        self.assertEqual(rates[0]['rate_date'], '2025-06-05')
        self.assertEqual(rates[1]['rate_date'], '2025-06-06')
        self.assertEqual(rates[2]['rate_date'], '2025-06-07')

if __name__ == '__main__':
    unittest.main()
