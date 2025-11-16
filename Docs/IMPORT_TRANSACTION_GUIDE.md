# Transaction Import Guide

## ✅ Fixed Issues

### 1. **Account Selection Error - FIXED**
**Error:** `Invalid column index account_id`

**Root Cause:** The code was trying to set a column "account_id" in the treeview that didn't exist in the column definition.

**Solution:** Changed the implementation to use a dictionary mapping (`account_id_map`) to store account IDs instead of trying to add them as a treeview column.

**Files Modified:**
- `view/import_frame.py` (lines 1790-1825)

---

## 🔍 Duplicate Detection Features (Already Implemented)

Your Cashbook application **already has comprehensive duplicate detection** built-in! Here's what happens when you import transactions:

### **Automatic Duplicate Checking**

When you import a QIF file or CSV file, the system automatically:

1. **Generates Transaction Hash**
   - Creates a unique hash based on: date + amount + description + account_id
   - Uses SHA-256 encryption for security

2. **Checks Three Types of Duplicates:**

   **a) Exact Duplicates (Database)**
   - Compares transaction hash with existing transactions in database
   - If found: Transaction is marked as duplicate and skipped

   **b) Session Duplicates (Within Import File)**
   - Checks if the same transaction appears multiple times in the import file
   - Prevents importing the same transaction twice from one file

   **c) Fuzzy/Potential Duplicates**
   - Uses intelligent matching with configurable thresholds:
     - Date tolerance: ±2 days
     - Amount tolerance: 1%
     - Description similarity: 80% match
   - Warns you about potential duplicates for review

3. **Shows Duplicate Report**
   - Before importing, you see a summary:
     ```
     Total transactions in file: 50
     Exact duplicates (already in database): 10
     Duplicates within this file: 2
     New transactions to import: 38
     ```

4. **User Confirmation**
   - You can choose to proceed with only new transactions
   - Duplicates are automatically skipped
   - No risk of importing the same data twice

---

## 📥 Import Process Flow

### **Step-by-Step: What Happens When You Import**

1. **Select File**
   - Choose QIF, CSV, Excel, or CB format file
   - System detects file type automatically

2. **Preview Data**
   - See transactions before importing
   - Verify data looks correct

3. **Select Account** ← *This is where you were getting the error*
   - System shows all your bank accounts
   - You select which account to import into
   - Shows: Account Name, Type, Currency, Balance

4. **Duplicate Detection** (Automatic)
   - System checks all transactions
   - Identifies duplicates
   - Shows you the report

5. **Confirm Import**
   - Review summary
   - Confirm to proceed
   - Only new transactions are imported

6. **Auto-Categorization** (Optional)
   - If you have rules set up, transactions are auto-categorized
   - Based on description patterns
   - Can be configured in Settings

7. **Import Complete**
   - Success message with count
   - Transactions appear in your account
   - Import history is recorded

---

## 🎯 Import Features

### **Supported File Formats**
- ✅ **QIF** (Quicken Interchange Format)
- ✅ **CSV** (Comma-Separated Values)
- ✅ **Excel** (.xlsx, .xls)
- ✅ **CB** (Custom Cashbook format)

### **Smart Features**
- ✅ Duplicate detection (exact + fuzzy matching)
- ✅ Auto-categorization using rules
- ✅ Multi-currency support
- ✅ Bank template support
- ✅ Import history tracking
- ✅ Error handling and reporting
- ✅ Transaction validation

### **QIF-Specific Features**
- Intelligent QIF parser
- Handles all QIF transaction types
- Preserves bank references
- Maps QIF categories correctly
- Handles split transactions

---

## 🔧 Technical Details

### **Database Fields Used for Duplicate Detection**
```sql
import_hash TEXT        -- SHA-256 hash for exact duplicate detection
bank_reference TEXT     -- Bank reference number
import_source TEXT      -- Source: 'QIF Import', 'CSV Import', etc.
import_date TEXT        -- When transaction was imported
```

### **Duplicate Detection Algorithm**
```python
hash = SHA256(date + amount + description + account_id)
```

### **Import Statistics Tracked**
- Total transactions in file
- Successfully imported
- Duplicates found (exact + session)
- Errors encountered
- Template used (if any)
- Import timestamp

---

## 💡 Best Practices

1. **Always Preview First**
   - Check data before importing
   - Verify dates and amounts are correct

2. **Use Bank Templates**
   - Create templates for your banks
   - Saves time on future imports
   - Ensures consistent mapping

3. **Set Up Rules**
   - Create categorization rules
   - Transactions auto-categorize on import
   - Saves manual work

4. **Regular Imports**
   - Import frequently (weekly/monthly)
   - Easier to spot errors
   - Better duplicate detection

5. **Check Duplicate Reports**
   - Review potential duplicates
   - Verify they're actually duplicates
   - Adjust settings if needed

---

## 🐛 Troubleshooting

### **No Accounts Found**
- Create at least one account first
- Or system will offer to create a default account

### **All Transactions Marked as Duplicates**
- You may have already imported this file
- Check your transaction history
- Verify the date range

### **Wrong Account Selected**
- Cancel and restart import
- Double-check account selection dialog
- Verify account name and currency

### **Import Errors**
- Check file format is correct
- Verify dates are in valid format
- Ensure amounts are numeric
- Check for special characters in descriptions

---

## 📝 Summary

**Your import issue is now FIXED!** ✅

The "Invalid column index account_id" error has been resolved. You can now:
- Import QIF files successfully
- Select from multiple bank accounts
- Benefit from automatic duplicate detection
- Auto-categorize transactions with rules
- Track import history

**Next time you import:**
1. Go to Import Transactions
2. Select your QIF file
3. Choose the bank account
4. Review duplicate report
5. Confirm import
6. Done! 🎉

