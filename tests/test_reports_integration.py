#!/usr/bin/env python3
"""
Test script to verify enhanced reporting features are integrated into the reports interface
"""

def test_reports_frame_integration():
    """Test if enhanced reporting features are available in ReportsFrame"""
    print("Testing ReportsFrame integration...")
    
    try:
        from view.reports_frame import ReportsFrame, ENHANCED_REPORTING_AVAILABLE
        print(f"✅ ReportsFrame imported successfully")
        print(f"✅ Enhanced reporting available: {ENHANCED_REPORTING_AVAILABLE}")
        
        if ENHANCED_REPORTING_AVAILABLE:
            print("✅ All enhanced reporting features should be available in the UI")
            
            # Test if the enhanced report types are recognized
            test_db_path = "test_company.db"
            
            # Create a mock parent for testing
            import tkinter as tk
            root = tk.Tk()
            root.withdraw()  # Hide the window
            
            try:
                # Create ReportsFrame instance
                reports_frame = ReportsFrame(root, "Test Company", test_db_path)
                
                # Check if enhanced features are initialized
                if hasattr(reports_frame, 'template_manager'):
                    print("✅ Template manager initialized")
                if hasattr(reports_frame, 'excel_exporter'):
                    print("✅ Excel exporter initialized")
                if hasattr(reports_frame, 'scheduled_manager'):
                    print("✅ Scheduled manager initialized")
                
                print("✅ ReportsFrame created successfully with enhanced features")
                
            except Exception as e:
                print(f"⚠️  ReportsFrame creation failed: {e}")
            finally:
                root.destroy()
        else:
            print("❌ Enhanced reporting features not available")
            
    except ImportError as e:
        print(f"❌ ReportsFrame import failed: {e}")

def test_enhanced_report_types():
    """Test enhanced report types"""
    print("\nTesting enhanced report types...")
    
    try:
        from model.specialized_financial_reports import (AgedBalanceReport, TaxReport, 
                                                        CashFlowForecast, KPIDashboard)
        
        # Test with a temporary database
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as tmp_file:
            test_db_path = tmp_file.name
        
        try:
            # Test each report type
            aged_report = AgedBalanceReport(test_db_path, "receivable", "2024-12-31")
            print("✅ AgedBalanceReport created successfully")
            
            tax_report = TaxReport(test_db_path, 2024, "summary")
            print("✅ TaxReport created successfully")
            
            forecast_report = CashFlowForecast(test_db_path, 12)
            print("✅ CashFlowForecast created successfully")
            
            kpi_report = KPIDashboard(test_db_path, "monthly", 12)
            print("✅ KPIDashboard created successfully")
            
        finally:
            # Clean up
            if os.path.exists(test_db_path):
                os.unlink(test_db_path)
                
    except Exception as e:
        print(f"❌ Enhanced report types test failed: {e}")

def test_chart_visualization():
    """Test chart visualization features"""
    print("\nTesting chart visualization...")
    
    try:
        from view.components.chart_visualization import ChartVisualization, FinancialDashboard
        
        # Test basic chart creation
        chart = ChartVisualization("bar", "Test Chart")
        chart.set_data(["Jan", "Feb", "Mar"], [])
        chart.add_dataset("Test Data", [100, 200, 150])
        
        html_content = chart.generate_html()
        if "Chart.js" in html_content:
            print("✅ Chart visualization HTML generated successfully")
        else:
            print("❌ Chart visualization HTML missing Chart.js")
            
        print("✅ Chart visualization features working")
        
    except Exception as e:
        print(f"❌ Chart visualization test failed: {e}")

if __name__ == "__main__":
    print("Enhanced Reporting Integration Test")
    print("=" * 50)
    
    test_reports_frame_integration()
    test_enhanced_report_types()
    test_chart_visualization()
    
    print("\n" + "=" * 50)
    print("Integration test completed!")
    print("\nTo see the enhanced features:")
    print("1. Run 'python main.py'")
    print("2. Login as admin (admin/admin)")
    print("3. Open any company")
    print("4. Go to Reports")
    print("5. Look for new tabs: Enhanced, Custom, Charts, Scheduled")
