#!/usr/bin/env python3
"""
Create a manual distribution by copying necessary files and creating a working directory
"""
import os
import shutil
import sys
from datetime import datetime

def create_manual_distribution():
    """Create a manual distribution folder with all necessary files"""
    print("Creating manual distribution...")
    
    # Create dist directory
    dist_dir = "dist"
    if os.path.exists(dist_dir):
        shutil.rmtree(dist_dir)
    os.makedirs(dist_dir)
    
    # Create subdirectories
    subdirs = [
        "resources",
        "resources/icons", 
        "reports",
        "reports/cache",
        "model",
        "view", 
        "controller",
        "utils"
    ]
    
    for subdir in subdirs:
        os.makedirs(os.path.join(dist_dir, subdir), exist_ok=True)
        print(f"Created directory: {subdir}")
    
    # Copy main application file
    shutil.copy2("main.py", dist_dir)
    print("Copied main.py")
    
    # Copy all Python modules
    modules = ["model", "view", "controller", "utils"]
    for module in modules:
        if os.path.exists(module):
            # Copy all Python files in the module
            for root, dirs, files in os.walk(module):
                # Skip __pycache__ directories
                dirs[:] = [d for d in dirs if d != '__pycache__']
                
                for file in files:
                    if file.endswith('.py'):
                        src_path = os.path.join(root, file)
                        rel_path = os.path.relpath(src_path, '.')
                        dst_path = os.path.join(dist_dir, rel_path)
                        
                        # Create directory if it doesn't exist
                        os.makedirs(os.path.dirname(dst_path), exist_ok=True)
                        shutil.copy2(src_path, dst_path)
                        print(f"Copied {rel_path}")
    
    # Copy resources
    if os.path.exists("resources"):
        for item in os.listdir("resources"):
            src_path = os.path.join("resources", item)
            dst_path = os.path.join(dist_dir, "resources", item)
            
            if os.path.isfile(src_path):
                shutil.copy2(src_path, dst_path)
                print(f"Copied resource: {item}")
            elif os.path.isdir(src_path):
                if os.path.exists(dst_path):
                    shutil.rmtree(dst_path)
                shutil.copytree(src_path, dst_path)
                print(f"Copied resource directory: {item}")
    
    # Copy essential database files. Never ship users.db - it contains
    # real password hashes from whatever machine builds this
    # distribution. The app creates it automatically on first run.
    db_files = ["settings.db"]
    for db_file in db_files:
        if os.path.exists(db_file):
            shutil.copy2(db_file, os.path.join(dist_dir, db_file))
            print(f"Copied database: {db_file}")
    
    # Copy requirements.txt for reference
    if os.path.exists("requirements.txt"):
        shutil.copy2("requirements.txt", dist_dir)
        print("Copied requirements.txt")
    
    # Create a run script for the application
    run_script_content = '''@echo off
echo Starting Cashbook Application...
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo Python is not installed or not in PATH.
    echo Please install Python 3.8 or later.
    pause
    exit /b 1
)

REM Check if required packages are installed
python -c "import ttkbootstrap, PIL, matplotlib, reportlab" 2>nul
if errorlevel 1 (
    echo Some required packages are missing.
    echo Installing required packages...
    pip install ttkbootstrap pillow matplotlib reportlab
    if errorlevel 1 (
        echo Failed to install required packages.
        echo Please install manually: pip install ttkbootstrap pillow matplotlib reportlab
        pause
        exit /b 1
    )
)

REM Run the application
echo Starting Cashbook...
python main.py

pause
'''
    
    with open(os.path.join(dist_dir, "run_cashbook.bat"), "w") as f:
        f.write(run_script_content)
    print("Created run_cashbook.bat")
    
    # Create a Python run script for cross-platform compatibility
    python_run_script = '''#!/usr/bin/env python3
"""
Cashbook Application Launcher
"""
import subprocess
import sys
import os

def check_and_install_packages():
    """Check if required packages are installed and install if missing"""
    required_packages = [
        ("ttkbootstrap", "ttkbootstrap"),
        ("pillow", "PIL"),
        ("matplotlib", "matplotlib"), 
        ("reportlab", "reportlab")
    ]
    
    missing_packages = []
    for package_name, import_name in required_packages:
        try:
            __import__(import_name)
        except ImportError:
            missing_packages.append(package_name)
    
    if missing_packages:
        print(f"Installing missing packages: {', '.join(missing_packages)}")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install"] + missing_packages)
            print("Packages installed successfully!")
        except subprocess.CalledProcessError:
            print("Failed to install packages. Please install manually:")
            print(f"pip install {' '.join(missing_packages)}")
            return False
    
    return True

def main():
    print("Cashbook Application Launcher")
    print("=" * 30)
    
    # Check and install packages
    if not check_and_install_packages():
        input("Press Enter to exit...")
        return
    
    # Run the main application
    print("Starting Cashbook...")
    try:
        import main
    except Exception as e:
        print(f"Error starting application: {e}")
        input("Press Enter to exit...")

if __name__ == "__main__":
    main()
'''
    
    with open(os.path.join(dist_dir, "run_cashbook.py"), "w") as f:
        f.write(python_run_script)
    print("Created run_cashbook.py")
    
    # Create README
    readme_content = f"""Cashbook Software - Manual Distribution
=======================================

This folder contains the complete Cashbook software in source form.

REQUIREMENTS:
- Python 3.8 or later
- Required packages: ttkbootstrap, pillow, matplotlib, reportlab

TO RUN THE SOFTWARE:

Option 1 - Windows (Automatic):
1. Double-click on "run_cashbook.bat"
2. The script will check and install required packages automatically
3. Use the default login: admin / admin

Option 2 - Cross-platform:
1. Run: python run_cashbook.py
2. Or manually install packages and run: python main.py

Option 3 - Manual:
1. Install required packages: pip install ttkbootstrap pillow matplotlib reportlab
2. Run: python main.py
3. Use the default login: admin / admin

FILES INCLUDED:
- main.py: Main application entry point
- model/: Database models and business logic
- view/: User interface components
- controller/: Application controllers
- utils/: Utility functions and helpers
- resources/: Application resources (icons, logos)
- reports/: Report output directory
- *.db: Database files with all required tables
- run_cashbook.bat: Windows launcher script
- run_cashbook.py: Cross-platform launcher script

FEATURES:
- Complete accounting system
- Bank statement import with templates
- Multi-currency support
- Financial reporting
- Invoice management
- Budget tracking
- And much more!

The bank import feature now includes pre-configured templates for:
- ANZ, ASB, Westpac, BNZ (New Zealand banks)
- Generic CSV and QIF formats

Build date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Platform: {sys.platform}
Python version: {sys.version}

For support and documentation, please refer to the included documentation files.
"""
    
    with open(os.path.join(dist_dir, "README.txt"), "w") as f:
        f.write(readme_content)
    print("Created README.txt")
    
    print(f"\nManual distribution created successfully in '{dist_dir}' folder!")
    print("\nTo test the application:")
    print(f"1. cd {dist_dir}")
    print("2. python run_cashbook.py")
    print("   OR")
    print("2. run_cashbook.bat (Windows)")
    
    return True

if __name__ == "__main__":
    if create_manual_distribution():
        print("\nDistribution creation completed successfully!")
    else:
        print("\nDistribution creation failed!")
    
    print("\nPress Enter to continue...")
    input()
