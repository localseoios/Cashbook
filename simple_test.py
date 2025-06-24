#!/usr/bin/env python3
"""
Simple test to check specific imports
"""

print("Testing individual imports...")

try:
    import ttkbootstrap
    print("✅ ttkbootstrap imported successfully")
except ImportError as e:
    print(f"❌ ttkbootstrap import failed: {e}")

try:
    import schedule
    print("✅ schedule imported successfully")
except ImportError as e:
    print(f"❌ schedule import failed: {e}")

try:
    from view.components.custom_report_builder import CustomReportBuilder
    print("✅ CustomReportBuilder imported successfully")
except ImportError as e:
    print(f"❌ CustomReportBuilder import failed: {e}")

try:
    from view.components.chart_visualization import ChartWidget
    print("✅ ChartWidget imported successfully")
except ImportError as e:
    print(f"❌ ChartWidget import failed: {e}")

print("Test completed!")
