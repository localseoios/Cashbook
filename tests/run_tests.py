import unittest
import sys
import os

# Add the parent directory to the path so we can import modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Import test modules
from tests.test_model import TestDatabase, TestTransactionManager
from tests.test_ui import TestAdminDashboard, TestClientDashboard
from tests.test_company import TestCompanyWindow
from tests.test_integration import TestIntegration
from tests.test_controller import TestController

if __name__ == '__main__':
    # Create a test suite
    test_suite = unittest.TestSuite()
    
    # Add test cases
    test_suite.addTest(unittest.makeSuite(TestDatabase))
    test_suite.addTest(unittest.makeSuite(TestTransactionManager))
    test_suite.addTest(unittest.makeSuite(TestAdminDashboard))
    test_suite.addTest(unittest.makeSuite(TestClientDashboard))
    test_suite.addTest(unittest.makeSuite(TestCompanyWindow))
    test_suite.addTest(unittest.makeSuite(TestIntegration))
    test_suite.addTest(unittest.makeSuite(TestController))
    
    # Run the tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Exit with non-zero code if tests failed
    sys.exit(not result.wasSuccessful())
