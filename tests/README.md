# Cashbook Application Tests

This directory contains tests for the Cashbook application. The tests cover various aspects of the application, from database operations to UI components and their integration.

## Test Files

- `test_model.py`: Tests for the database and transaction manager
- `test_ui.py`: Tests for the UI components (AdminDashboard, ClientDashboard)
- `test_company.py`: Tests for the CompanyWindow
- `test_integration.py`: Integration tests between different components
- `test_controller.py`: Tests for the main application controller

## Running Tests

To run all tests, use the `run_tests.py` script:

```
python tests/run_tests.py
```

To run a specific test file:

```
python -m unittest tests/test_model.py
```

To run a specific test case:

```
python -m unittest tests.test_model.TestDatabase
```

To run a specific test method:

```
python -m unittest tests.test_model.TestDatabase.test_authenticate_user
```

## Test Cases and Results

### Database Tests (TestDatabase)

| Test Case                | Description                                                  | Status  |
| ------------------------ | ------------------------------------------------------------ | ------- |
| `test_init_users_db`     | Tests initialization of users database                       | ✅ PASS |
| `test_init_company_db`   | Tests creation of company database                           | ✅ PASS |
| `test_authenticate_user` | Tests user authentication with valid and invalid credentials | ✅ PASS |
| `test_get_all_users`     | Tests retrieving all users from the database                 | ✅ PASS |
| `test_add_user`          | Tests adding a new user to the database                      | ✅ PASS |
| `test_delete_user`       | Tests deleting a user from the database                      | ✅ PASS |

### Transaction Manager Tests (TestTransactionManager)

| Test Case                  | Description                           | Status                            |
| -------------------------- | ------------------------------------- | --------------------------------- |
| `test_add_transaction`     | Tests adding a new transaction        | ❌ ERROR (Foreign key constraint) |
| `test_edit_transaction`    | Tests editing an existing transaction | ❌ ERROR (Foreign key constraint) |
| `test_delete_transaction`  | Tests deleting a transaction          | ❌ ERROR (Foreign key constraint) |
| `test_get_balance_summary` | Tests retrieving balance summary      | ❌ ERROR (Foreign key constraint) |

### Admin Dashboard Tests (TestAdminDashboard)

| Test Case                       | Description                                    | Status                       |
| ------------------------------- | ---------------------------------------------- | ---------------------------- |
| `test_dashboard_initialization` | Tests that the dashboard initializes correctly | ❌ ERROR (Database access)   |
| `test_delete_user`              | Tests the delete_user method                   | ❌ ERROR (Unique constraint) |
| `test_delete_user_cancelled`    | Tests cancelling the delete_user operation     | ❌ ERROR (Database locked)   |

### Client Dashboard Tests (TestClientDashboard)

| Test Case                        | Description                                    | Status  |
| -------------------------------- | ---------------------------------------------- | ------- |
| `test_dashboard_initialization`  | Tests that the dashboard initializes correctly | ✅ PASS |
| `test_create_company`            | Tests the create_company method                | ✅ PASS |
| `test_open_company_no_selection` | Tests opening a company with no selection      | ✅ PASS |

### Company Window Tests (TestCompanyWindow)

| Test Case                    | Description                                               | Status                          |
| ---------------------------- | --------------------------------------------------------- | ------------------------------- |
| `test_window_initialization` | Tests that the window initializes correctly               | ✅ PASS                         |
| `test_summary_display`       | Tests that the summary information is displayed correctly | ❌ FAIL (Color format mismatch) |
| `test_add_transaction`       | Tests the add_transaction method                          | ✅ PASS                         |
| `test_edit_transaction`      | Tests the edit_transaction method                         | ✅ PASS                         |
| `test_delete_transaction`    | Tests the delete_transaction method                       | ✅ PASS                         |
| `test_filter_transactions`   | Tests the filter_transactions method                      | ✅ PASS                         |
| `test_import_file`           | Tests the import_file method                              | ✅ PASS                         |
| `test_generate_report`       | Tests the generate_report method                          | ✅ PASS                         |
| `test_share_data`            | Tests the share_data method                               | ✅ PASS                         |

### Integration Tests (TestIntegration)

| Test Case                                      | Description                                                    | Status                            |
| ---------------------------------------------- | -------------------------------------------------------------- | --------------------------------- |
| `test_admin_dashboard_with_database`           | Tests the integration of AdminDashboard with Database          | ❌ ERROR (Foreign key constraint) |
| `test_client_dashboard_with_company`           | Tests the integration of ClientDashboard with company creation | ❌ ERROR (Foreign key constraint) |
| `test_company_window_with_transaction_manager` | Tests the integration of CompanyWindow with TransactionManager | ❌ ERROR (Foreign key constraint) |

### Controller Tests (TestController)

| Test Case                        | Description                                   | Status                   |
| -------------------------------- | --------------------------------------------- | ------------------------ |
| `test_login_invalid_credentials` | Tests login with invalid credentials          | ❌ ERROR (Tkinter error) |
| `test_login_valid_credentials`   | Tests login with valid credentials            | ❌ ERROR (Tkinter error) |
| `test_logout`                    | Tests the logout method                       | ❌ ERROR (Tkinter error) |
| `test_create_company`            | Tests the create_company method               | ❌ ERROR (Tkinter error) |
| `test_create_company_cancelled`  | Tests cancelling the create_company operation | ❌ ERROR (Tkinter error) |
| `test_close_company`             | Tests the close_company method                | ❌ ERROR (Tkinter error) |

## Test Summary

- **Total Tests**: 34
- **Passed**: 15
- **Failed**: 1
- **Errors**: 18

## Known Issues

1. **Foreign Key Constraints**: The transaction tests fail due to foreign key constraints. This is because the test database doesn't have the required category and account records.

2. **Database Locking**: Some tests fail because the database is locked by another process. This is a common issue with SQLite when multiple tests try to access the same database file.

3. **Tkinter Errors**: The controller tests fail due to Tkinter-related errors. This is because Tkinter has limitations when running in a test environment, especially with multiple root windows.

## Recommendations for Improvement

1. **Mock Database**: Use an in-memory SQLite database for testing to avoid file locking issues.

2. **Setup Test Data**: Ensure all required data (categories, accounts) is created before testing transactions.

3. **Mock UI Components**: Use more mocking for UI components to avoid Tkinter-related errors.

4. **Separate Test Databases**: Use unique database filenames for each test to avoid conflicts.

5. **Transaction Isolation**: Run tests that modify the database in transactions that are rolled back after the test.

## Adding New Tests

When adding new functionality to the application, please add corresponding tests to maintain test coverage.

1. Add unit tests for new model classes or methods
2. Add UI tests for new UI components
3. Add integration tests for interactions between components
4. Update the `run_tests.py` script to include new test cases
