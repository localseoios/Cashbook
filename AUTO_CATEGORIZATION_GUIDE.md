# 🤖 Smart Auto-Categorization System

## Overview

The Smart Auto-Categorization System is an intelligent feature that automatically detects similar transactions and helps users categorize them with minimal effort. The system is designed for non-technical users and provides a seamless experience for transaction management.

## ✨ Key Features

### 1. **Intelligent Similarity Detection**
- **Exact Matching**: Finds transactions with identical descriptions or types
- **Partial Matching**: Detects transactions with similar text patterns
- **Pattern-Based Matching**: Uses advanced algorithms to identify related transactions
- **Smart Scoring**: Assigns similarity scores based on description, type, and amount

### 2. **Automatic Rule Creation**
- **Pattern Generation**: Automatically creates effective categorization patterns
- **Wildcard Support**: Generates rules with wildcards for flexible matching
- **Quality Scoring**: Ranks patterns by effectiveness and reliability
- **Conflict Avoidance**: Prevents duplicate or conflicting rules

### 3. **User-Friendly Interface**
- **Non-Technical Design**: Simple, intuitive dialogs for easy interaction
- **Visual Similarity**: Shows similar transactions with similarity percentages
- **One-Click Categorization**: Apply categories to multiple transactions at once
- **Optional Rule Creation**: Choose whether to create automatic rules

### 4. **Enhanced Rule Management**
- **Visual Distinction**: Auto-generated rules are clearly marked with 🤖 icon
- **Effectiveness Tracking**: Shows how many transactions each rule matches
- **Easy Enable/Disable**: Toggle rules on/off with double-click or context menu
- **Rule Statistics**: Detailed performance metrics for each rule

## 🚀 How It Works

### When Adding New Transactions

1. **Automatic Detection**: When you add a new transaction, the system automatically searches for similar existing transactions
2. **Background Analysis**: The system analyzes patterns in transaction descriptions, types, and amounts
3. **Smart Suggestions**: If similar transactions are found, a friendly dialog appears with suggestions
4. **Easy Categorization**: You can categorize the new transaction and all similar ones with just a few clicks
5. **Rule Creation**: Optionally create automatic rules so future similar transactions are categorized automatically

### When Importing Transactions

1. **Batch Processing**: The system processes all imported transactions together
2. **Group Detection**: Similar transactions are grouped automatically
3. **Efficient Categorization**: Categorize entire groups of similar transactions at once
4. **Bulk Rule Creation**: Create rules that apply to multiple transaction patterns

### Smart Pattern Recognition

The system recognizes various patterns:
- **Company Names**: "VILLA FONTAINE KOBE", "VILLA FONTAINE TOKYO" → "VILLA FONTAINE*"
- **Transaction Types**: "POS", "BP", "DD" → Exact type matching
- **Common Prefixes**: "AUTO ADVANCE HR", "AUTO ADVANCE LTD" → "AUTO ADVANCE*"
- **Keywords**: Transactions containing specific words like "CHANEZ", "JR EAST"

## 📋 User Guide

### Using the Categorization Assistant

When the Smart Categorization Assistant appears:

1. **Review the New Transaction**: Check the transaction details on the left
2. **Examine Similar Transactions**: See matching transactions on the right with similarity scores
3. **Select Transactions**: Choose which similar transactions to categorize (all selected by default)
4. **Choose Category**: Pick the appropriate category from the dropdown
5. **Create Rule Option**: Decide if you want to create an automatic rule for future transactions
6. **Apply**: Click "Apply Categorization" to categorize all selected transactions

### Managing Auto-Generated Rules

In the Transaction Rules Management screen:

- **🤖 Icon**: Auto-generated rules are marked with a robot icon
- **👤 Icon**: Manual rules are marked with a person icon
- **Double-Click**: Toggle rule on/off by double-clicking
- **Right-Click Menu**: Access additional options:
  - Enable/Disable rule
  - View rule statistics
  - Test rule with custom input
  - Delete rule

### Rule Effectiveness

Each rule shows its effectiveness:
- **Match Count**: Number of transactions the rule matches
- **Percentage**: How often the rule is used
- **Recent Matches**: Examples of recent transactions that matched

## ⚙️ Configuration

### Auto-Categorization Settings

The system can be configured through the service manager:

```python
from model.service_manager import get_service_manager

service_manager = get_service_manager()

# Enable/disable auto-categorization
service_manager.enable_auto_categorization(True)

# Check if enabled
is_enabled = service_manager.is_auto_categorization_enabled()

# Get statistics
stats = service_manager.get_auto_categorization_stats()
```

### Similarity Thresholds

Default similarity thresholds:
- **Exact Match**: 1.0 (100% similarity)
- **Partial Match**: 0.8 (80% similarity)
- **Pattern Match**: 0.7 (70% similarity)
- **Minimum Threshold**: 0.6 (60% similarity)

## 🔧 Technical Details

### System Architecture

1. **SimilarityDetectionEngine**: Core engine for finding similar transactions
2. **AutoCategorizationService**: Background service that orchestrates the process
3. **CategorizationSuggestionDialog**: User interface for categorization choices
4. **ServiceManager**: Global service coordinator
5. **Enhanced RulesEngine**: Improved rule management with auto-generation

### Integration Points

- **TransactionManager**: Hooks into transaction addition process
- **BankStatementImporter**: Batch processing for imported transactions
- **CompanyFrame**: UI integration for suggestion dialogs
- **TransactionRulesFrame**: Enhanced rule management interface

### Database Schema

New fields added to support auto-categorization:
- `import_rules.is_active`: Enable/disable rules
- Enhanced pattern matching capabilities
- Rule effectiveness tracking

## 🎯 Benefits

### For Users
- **Time Saving**: Categorize multiple similar transactions at once
- **Consistency**: Automatic rules ensure consistent categorization
- **Learning System**: Gets smarter as you use it more
- **Non-Technical**: No complex setup or configuration required

### For Businesses
- **Efficiency**: Faster transaction processing
- **Accuracy**: Reduced manual categorization errors
- **Scalability**: Handles large volumes of transactions
- **Insights**: Better financial reporting through consistent categorization

## 🔍 Examples

### Example 1: Hotel Transactions
```
New Transaction: "VILLA FONTAINE NAGOYA - $47.50"
Similar Found:
- VILLA FONTAINE KOBE - $45.67 (89% similar)
- VILLA FONTAINE TOKYO - $52.34 (87% similar)
- VILLA FONTAINE OSAKA - $38.90 (85% similar)

Suggested Rule: "VILLA FONTAINE*" → Travel/Accommodation
```

### Example 2: Gas Station Transactions
```
New Transaction: "AUTO ADVANCE STATION - $125.00"
Similar Found:
- AUTO ADVANCE HR - $120.00 (92% similar)
- AUTO ADVANCE HR - $125.50 (95% similar)

Suggested Rule: "AUTO ADVANCE*" → Transportation/Fuel
```

## 🛠️ Troubleshooting

### Common Issues

1. **No Similar Transactions Found**
   - This is normal for unique transactions
   - The system will learn as more transactions are added

2. **Too Many Suggestions**
   - Adjust similarity thresholds if needed
   - Use more specific patterns in rules

3. **Rules Not Working**
   - Check if rules are enabled (not disabled)
   - Verify pattern syntax in rule management

### Performance Tips

- The system works best with at least 10-20 transactions
- Regular use improves pattern recognition
- Review and clean up unused rules periodically

## 📈 Future Enhancements

Planned improvements:
- Machine learning integration for better pattern recognition
- Category suggestions based on transaction amounts
- Integration with external transaction categorization services
- Advanced reporting on categorization effectiveness

---

*The Smart Auto-Categorization System makes transaction management effortless while learning from your preferences to provide increasingly accurate suggestions.*
