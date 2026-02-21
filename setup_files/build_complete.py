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
    
    # Directory-mode build outputs to dist/Cashbook/
    dist_dir = os.path.join("dist", "Cashbook")

    if not os.path.exists(dist_dir):
        print("ERROR: Build output directory dist/Cashbook/ not found!")
        print("The spec file uses directory mode (COLLECT). Check for build errors.")
        return False

    # Create reports directory for runtime output
    reports_dir = os.path.join(dist_dir, "reports")
    os.makedirs(os.path.join(reports_dir, "cache"), exist_ok=True)
    print(f"Created reports directory: {reports_dir}")
    
    print("Build post-processing completed!")
    print()

    # List created files
    print("=" * 50)
    print("Build Complete!")
    print("=" * 50)
    print()
    print("The executable and all required files are in 'dist/Cashbook/'.")
    print("You can distribute the entire 'dist/Cashbook/' folder.")
    print()

    # Get executable name
    exe_name = "Cashbook.exe" if sys.platform == "win32" else "Cashbook"
    exe_path = os.path.join(dist_dir, exe_name)

    if os.path.exists(exe_path):
        size_mb = os.path.getsize(exe_path) / (1024 * 1024)
        print(f"Executable: {exe_path} ({size_mb:.1f} MB)")
    else:
        print("Warning: Executable not found in expected location")
    
    return True

if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1)
    
    print("\nPress Enter to continue...")
    input()
