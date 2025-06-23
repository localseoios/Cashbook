#!/usr/bin/env python3
"""
Cashbook Complete Build Script
Cross-platform Python version
"""
import os
import sys
import shutil
import subprocess
import time
from datetime import datetime

def run_command(command, description=""):
    """Run a command and return success status"""
    if description:
        print(f"{description}...")
    
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        if description:
            print(f"{description} completed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error: {description} failed!")
        print(f"Command: {command}")
        print(f"Error output: {e.stderr}")
        return False

def check_package(package_name, import_name=None):
    """Check if a Python package is installed"""
    if import_name is None:
        import_name = package_name
    
    try:
        __import__(import_name)
        return True
    except ImportError:
        return False

def main():
    print("=" * 50)
    print("Cashbook Complete Build Script")
    print("=" * 50)
    print()
    
    # Get script directory and project root
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    
    print(f"Project root: {project_root}")
    print(f"Script directory: {script_dir}")
    print()
    
    # Change to script directory
    os.chdir(script_dir)
    
    # Clean previous builds
    print("Cleaning previous builds...")
    for dir_name in ["dist", "build"]:
        if os.path.exists(dir_name):
            shutil.rmtree(dir_name)
            print(f"Removed {dir_name}")
        
        project_dist = os.path.join(project_root, dir_name)
        if os.path.exists(project_dist):
            shutil.rmtree(project_dist)
            print(f"Removed {project_dist}")
    
    print("Previous builds cleaned.")
    print()
    
    # Check PyInstaller
    print("Checking PyInstaller installation...")
    if not check_package("PyInstaller"):
        print("PyInstaller not found. Installing...")
        if not run_command("pip install pyinstaller", "Installing PyInstaller"):
            print("Failed to install PyInstaller. Please install manually.")
            return False
    else:
        print("PyInstaller is installed.")
    print()
    
    # Check required packages
    print("Checking required packages...")
    required_packages = [
        ("ttkbootstrap", "ttkbootstrap"),
        ("pillow", "PIL"),
        ("matplotlib", "matplotlib"),
        ("reportlab", "reportlab")
    ]
    
    missing_packages = []
    for package_name, import_name in required_packages:
        if not check_package(package_name, import_name):
            missing_packages.append(package_name)
    
    if missing_packages:
        print(f"Missing packages: {', '.join(missing_packages)}")
        print("Installing missing packages...")
        install_cmd = f"pip install {' '.join(missing_packages)}"
        if not run_command(install_cmd, "Installing required packages"):
            print("Failed to install required packages. Please check your Python environment.")
            return False
    else:
        print("All required packages are installed.")
    print()
    
    # Build with PyInstaller
    print("Building executable with PyInstaller...")
    if not run_command("pyinstaller --clean cashbook.spec", "Building executable"):
        print("Build failed! Check the output above for errors.")
        return False
    print()
    
    # Copy additional files
    print("Copying additional files to dist folder...")
    
    # Create necessary directories
    dist_dir = "dist"
    dirs_to_create = [
        os.path.join(dist_dir, "resources"),
        os.path.join(dist_dir, "resources", "icons"),
        os.path.join(dist_dir, "reports"),
        os.path.join(dist_dir, "reports", "cache")
    ]
    
    for dir_path in dirs_to_create:
        os.makedirs(dir_path, exist_ok=True)
        print(f"Created directory: {dir_path}")
    
    # Copy resource files
    resources_src = os.path.join(project_root, "resources")
    resources_dst = os.path.join(dist_dir, "resources")
    
    if os.path.exists(resources_src):
        for item in os.listdir(resources_src):
            src_path = os.path.join(resources_src, item)
            dst_path = os.path.join(resources_dst, item)
            
            if os.path.isfile(src_path):
                shutil.copy2(src_path, dst_path)
                print(f"Copied: {item}")
            elif os.path.isdir(src_path):
                if os.path.exists(dst_path):
                    shutil.rmtree(dst_path)
                shutil.copytree(src_path, dst_path)
                print(f"Copied directory: {item}")
    
    # Copy database files if they exist
    db_files = ["users.db", "settings.db"]
    for db_file in db_files:
        src_db = os.path.join(project_root, db_file)
        if os.path.exists(src_db):
            dst_db = os.path.join(dist_dir, db_file)
            shutil.copy2(src_db, dst_db)
            print(f"Copied database: {db_file}")
    
    # Create README file
    readme_content = f"""Cashbook Software - Standalone Distribution
==========================================

This folder contains the complete Cashbook software.

To run the software:
1. Double-click on Cashbook.exe (Windows) or run ./Cashbook (Linux/Mac)
2. Use the default login: admin / admin

Files included:
- Cashbook.exe: Main application
- resources/: Application resources (icons, logos)
- reports/: Report output directory
- *.db: Database files (created automatically if missing)

For support, please refer to the documentation.

Build date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Platform: {sys.platform}
Python version: {sys.version}
"""
    
    with open(os.path.join(dist_dir, "README.txt"), "w") as f:
        f.write(readme_content)
    
    print("Additional files copied successfully!")
    print()
    
    # List created files
    print("=" * 50)
    print("Build Complete!")
    print("=" * 50)
    print()
    print("The executable and all required files are in the 'dist' folder.")
    print("You can now distribute the entire 'dist' folder.")
    print()
    print("Files created:")
    if os.path.exists(dist_dir):
        for item in os.listdir(dist_dir):
            print(f"  {item}")
    print()
    
    # Get executable name
    exe_name = "Cashbook.exe" if sys.platform == "win32" else "Cashbook"
    exe_path = os.path.join(dist_dir, exe_name)
    
    if os.path.exists(exe_path):
        print(f"To test the application, run: {exe_path}")
    else:
        print("Warning: Executable not found in expected location")
    
    return True

if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1)
    
    print("\nPress Enter to continue...")
    input()
