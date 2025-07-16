#\!/bin/bash

# Create necessary directories
mkdir -p exe_dist/resources
mkdir -p exe_dist/reports
mkdir -p exe_dist/sample_data

# Copy resources
cp -r resources/* exe_dist/resources/

# Copy sample data files
cp tests/test_bank_statement.csv exe_dist/sample_data/
cp tests/test_bank_statement.qif exe_dist/sample_data/

# Copy user database files (empty ones for distribution)
cp users.db exe_dist/
cp settings.db exe_dist/
cp test.db exe_dist/
cp company.db exe_dist/

# Create documentation files
cat > exe_dist/README.txt << 'EOFREADME'
Cashbook - Financial Management Application
==========================================

To run the application:
- Double-click on Cashbook.exe
- Or run Launch_Cashbook.bat

First time setup:
1. Create a new user account
2. Set up your company details
3. Start managing your finances\!

For support, please visit our documentation.
EOFREADME

cat > exe_dist/QUICK_START.txt << 'EOFQUICK'
Cashbook Quick Start Guide
=========================

1. Launch the application by double-clicking Cashbook.exe
2. Create your first user account
3. Set up your company information
4. Start by adding accounts and categories
5. Begin recording transactions

Features:
- Transaction management
- Invoice generation
- Financial reports
- Bank reconciliation
- Multi-currency support
- And much more\!
EOFQUICK

cat > exe_dist/Launch_Cashbook.bat << 'EOFBAT'
@echo off
echo Starting Cashbook...
start Cashbook.exe
EOFBAT

chmod +x copy_to_exe_dist.sh
EOF < /dev/null
