#!/usr/bin/env python3
"""
Test script to verify enhanced reporting features are available
"""

def test_imports():
    """Test if all enhanced reporting modules can be imported"""
    print("Testing enhanced reporting imports...")
    
    try:
        from view.components.custom_report_builder import CustomReportBuilder
        print("✅ CustomReportBuilder imported successfully")
    except ImportError as e:
        print(f"❌ CustomReportBuilder import failed: {e}")
    
    try:
        from model.custom_report import CustomReport
        print("✅ CustomReport imported successfully")
    except ImportError as e:
        print(f"❌ CustomReport import failed: {e}")
    
    try:
        from model.report_templates import ReportTemplateManager
        print("✅ ReportTemplateManager imported successfully")
    except ImportError as e:
        print(f"❌ ReportTemplateManager import failed: {e}")
    
    try:
        from model.specialized_financial_reports import (AgedBalanceReport, TaxReport, 
                                                        CashFlowForecast, KPIDashboard)
        print("✅ Specialized financial reports imported successfully")
    except ImportError as e:
        print(f"❌ Specialized financial reports import failed: {e}")
    
    try:
        from view.components.chart_visualization import ChartWidget
        print("✅ ChartWidget imported successfully")
    except ImportError as e:
        print(f"❌ ChartWidget import failed: {e}")
    
    try:
        from utils.enhanced_export_handlers import ExcelExporter, ScheduledReportManager
        print("✅ Enhanced export handlers imported successfully")
    except ImportError as e:
        print(f"❌ Enhanced export handlers import failed: {e}")

def test_database_connection():
    """Test database connection with enhanced features"""
    print("\nTesting database connection...")
    
    try:
        import sqlite3
        import os
        
        # Test with a sample database
        test_db = "test_company.db"
        if os.path.exists(test_db):
            conn = sqlite3.connect(test_db)
            cursor = conn.cursor()
            
            # Check if basic tables exist
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            
            print(f"✅ Database connection successful. Found {len(tables)} tables.")
            
            # Check for required tables
            required_tables = ['transactions', 'accounts', 'categories']
            missing_tables = [table for table in required_tables if table not in tables]
            
            if missing_tables:
                print(f"⚠️  Missing required tables: {missing_tables}")
            else:
                print("✅ All required tables present")
            
            conn.close()
        else:
            print("⚠️  No test database found")
            
    except Exception as e:
        print(f"❌ Database connection failed: {e}")

def test_enhanced_features():
    """Test enhanced reporting features"""
    print("\nTesting enhanced reporting features...")
    
    try:
        # Test report template creation
        from model.report_templates import ReportTemplateManager
        
        # Create a temporary database for testing
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as tmp_file:
            test_db_path = tmp_file.name
        
        try:
            template_manager = ReportTemplateManager(test_db_path)
            templates = template_manager.get_all_templates()
            print(f"✅ Report templates loaded: {len(templates)} templates available")
            
            # Test specialized reports
            from model.specialized_financial_reports import KPIDashboard
            kpi_report = KPIDashboard(test_db_path, "monthly", 6)
            print("✅ KPI Dashboard created successfully")
            
        finally:
            # Clean up
            if os.path.exists(test_db_path):
                os.unlink(test_db_path)
                
    except Exception as e:
        print(f"❌ Enhanced features test failed: {e}")

if __name__ == "__main__":
    print("Enhanced Reporting Features Test")
    print("=" * 40)
    
    test_imports()
    test_database_connection()
    test_enhanced_features()
    
    print("\n" + "=" * 40)
    print("Test completed!")
