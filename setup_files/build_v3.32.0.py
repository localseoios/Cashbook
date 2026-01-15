#!/usr/bin/env python3
"""
Cashbook v3.32.0 Build Script
Cross-platform build script for creating executable
"""

import os
import sys
import shutil
import subprocess
import platform
from datetime import datetime

# Build configuration
VERSION = "3.32.0"
BUILD_DATE = datetime.now().strftime("%Y-%m-%d")
APP_NAME = "Cashbook"

# Paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
SPEC_FILE = os.path.join(SCRIPT_DIR, "cashbook.spec")
DIST_DIR = os.path.join(SCRIPT_DIR, "dist")
BUILD_DIR = os.path.join(SCRIPT_DIR, "build")


def print_header():
    """Print build header"""
    print("=" * 60)
    print(f"  Cashbook v{VERSION} Build Script")
    print(f"  Build Date: {BUILD_DATE}")
    print(f"  Platform: {platform.system()} {platform.machine()}")
    print("=" * 60)
    print()


def check_requirements():
    """Check if required tools are installed"""
    print("[1/6] Checking requirements...")

    # Check Python version
    python_version = sys.version_info
    if python_version < (3, 8):
        print(f"  ERROR: Python 3.8+ required")
        return False
    print(f"  Python: {python_version.major}.{python_version.minor}")

    # Check PyInstaller
    try:
        import PyInstaller
        print(f"  PyInstaller: {PyInstaller.__version__}")
    except ImportError:
        print("  ERROR: PyInstaller not found")
        return False

    # Check PIL
    try:
        from PIL import Image
        print("  Pillow: Available")
    except ImportError:
        print("  WARNING: Pillow not found")

    print("  All core requirements satisfied!")
    return True


def clean_build_dirs():
    """Clean previous build directories"""
    print("\n[2/6] Cleaning previous build...")

    dirs_to_clean = [DIST_DIR, BUILD_DIR]
    for dir_path in dirs_to_clean:
        if os.path.exists(dir_path):
            shutil.rmtree(dir_path)
            print(f"  Removed: {dir_path}")

    print("  Build directories cleaned!")


def verify_resources():
    """Verify all required resources exist"""
    print("\n[3/6] Verifying resources...")

    required_files = [
        os.path.join(PROJECT_ROOT, "main.py"),
        os.path.join(PROJECT_ROOT, "version_info.py"),
        os.path.join(PROJECT_ROOT, "resources", "logo.ico"),
        os.path.join(PROJECT_ROOT, "users.db"),
    ]

    required_dirs = [
        os.path.join(PROJECT_ROOT, "resources"),
        os.path.join(PROJECT_ROOT, "resources", "admin"),
        os.path.join(PROJECT_ROOT, "model"),
        os.path.join(PROJECT_ROOT, "view"),
        os.path.join(PROJECT_ROOT, "controller"),
        os.path.join(PROJECT_ROOT, "utils"),
    ]

    missing = []

    for file_path in required_files:
        if os.path.exists(file_path):
            print(f"  Found: {os.path.basename(file_path)}")
        else:
            missing.append(file_path)
            print(f"  MISSING: {file_path}")

    for dir_path in required_dirs:
        if os.path.exists(dir_path):
            print(f"  Found: {os.path.basename(dir_path)}/")
        else:
            missing.append(dir_path)
            print(f"  MISSING: {dir_path}/")

    # Check admin icons
    admin_icons_dir = os.path.join(PROJECT_ROOT, "resources", "admin")
    if os.path.exists(admin_icons_dir):
        icons = [f for f in os.listdir(admin_icons_dir) if f.endswith('.png')]
        print(f"  Admin icons: {len(icons)} PNG files")

    if missing:
        print(f"\n  ERROR: {len(missing)} required items missing!")
        return False

    print("  All resources verified!")
    return True


def run_pyinstaller():
    """Run PyInstaller to create executable"""
    print("\n[4/6] Building executable with PyInstaller...")
    print("  This may take several minutes...")

    # Change to setup_files directory
    os.chdir(SCRIPT_DIR)

    # Build command
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--clean",
        "--noconfirm",
        SPEC_FILE
    ]

    print(f"  Command: pyinstaller --clean --noconfirm cashbook.spec")
    print()

    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True
        )

        # Stream output
        for line in process.stdout:
            print(f"  {line.rstrip()}")

        process.wait()

        if process.returncode == 0:
            print("\n  PyInstaller completed successfully!")
            return True
        else:
            print(f"\n  ERROR: PyInstaller failed (code {process.returncode})")
            return False
    except Exception as e:
        print(f"\n  ERROR: {str(e)}")
        return False


def verify_build():
    """Verify the build output"""
    print("\n[5/6] Verifying build output...")

    if platform.system() == "Windows":
        exe_name = f"{APP_NAME}.exe"
    else:
        exe_name = APP_NAME

    exe_path = os.path.join(DIST_DIR, exe_name)

    if os.path.exists(exe_path):
        size_mb = os.path.getsize(exe_path) / (1024 * 1024)
        print(f"  Executable: {exe_name}")
        print(f"  Size: {size_mb:.1f} MB")
        print(f"  Location: {exe_path}")
        return True
    else:
        print(f"  ERROR: Executable not found at {exe_path}")
        return False


def create_distribution_package():
    """Create distribution package with all necessary files"""
    print("\n[6/6] Creating distribution package...")

    dist_package_dir = os.path.join(DIST_DIR, f"Cashbook_v{VERSION}")
    os.makedirs(dist_package_dir, exist_ok=True)

    if platform.system() == "Windows":
        exe_name = f"{APP_NAME}.exe"
    else:
        exe_name = APP_NAME

    # Copy executable
    exe_src = os.path.join(DIST_DIR, exe_name)
    exe_dst = os.path.join(dist_package_dir, exe_name)
    if os.path.exists(exe_src):
        shutil.copy2(exe_src, exe_dst)
        print(f"  Copied: {exe_name}")

    # Copy release notes
    release_notes = os.path.join(SCRIPT_DIR, f"RELEASE_NOTES_v{VERSION}.md")
    if os.path.exists(release_notes):
        shutil.copy2(release_notes, os.path.join(dist_package_dir, "RELEASE_NOTES.md"))
        print("  Copied: RELEASE_NOTES.md")

    # Create README
    readme = f"""# Cashbook v{VERSION}

## Installation
1. Extract all files to your desired location
2. Run {exe_name} to start the application
3. Default login: admin / admin

## First Time Setup
1. Change the default admin password
2. Create your first company
3. Start managing your finances!

## Support
- Email: support@cashbook.app

(c) 2026 Cashbook Application
"""
    with open(os.path.join(dist_package_dir, "README.txt"), "w") as f:
        f.write(readme)
    print("  Created: README.txt")

    print(f"\n  Distribution package: {dist_package_dir}")
    return True


def main():
    """Main build function"""
    print_header()

    # Step 1: Check requirements
    if not check_requirements():
        print("\nBuild failed: Requirements not met")
        return 1

    # Step 2: Clean previous builds
    clean_build_dirs()

    # Step 3: Verify resources
    if not verify_resources():
        print("\nBuild failed: Missing resources")
        return 1

    # Step 4: Run PyInstaller
    if not run_pyinstaller():
        print("\nBuild failed: PyInstaller error")
        return 1

    # Step 5: Verify build
    if not verify_build():
        print("\nBuild failed: Verification error")
        return 1

    # Step 6: Create distribution package
    create_distribution_package()

    # Success
    print("\n" + "=" * 60)
    print("  BUILD SUCCESSFUL!")
    print(f"  Cashbook v{VERSION} is ready for distribution")
    print("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())
