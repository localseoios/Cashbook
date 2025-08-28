# Cashbook Application Build Guide

This comprehensive guide explains how to create a new build of the Cashbook application after implementing updates. This document is designed for developers to independently build and distribute the application.

## 📋 Prerequisites

### 1. Development Environment
- **Python 3.8+** with virtual environment activated
- **Git** for version control
- **Windows OS** (for .exe builds)

### 2. Required Python Packages
```bash
pip install pyinstaller pillow ttkbootstrap matplotlib reportlab
```

### 3. Optional Tools
- **Inno Setup 6+** for creating Windows installer (recommended)
- **UPX** for executable compression (optional)

## 🔄 Pre-Build Checklist

### 1. Update Version Information
Before building, update version numbers in these files:

**File: `setup_files/file_version_info.txt`**
```
filevers=(2, 2, 0, 0),        # Update version numbers
prodvers=(2, 2, 0, 0),        # Update version numbers
StringStruct(u'FileVersion', u'2.2.0'),      # Update version
StringStruct(u'ProductVersion', u'2.2.0'),   # Update version
StringStruct(u'LegalCopyright', u'© 2025 Cashbook Application'),  # Update year if needed
```

### 2. Update Changelog
Ensure `CHANGELOG.md` is updated with:
- Current date
- All new features and improvements
- Bug fixes and technical changes
- Breaking changes (if any)

### 3. Test Application
```bash
# Run the application to ensure it works
python main.py

# Test critical features:
# - Login/Authentication
# - Transaction management
# - Import/Export functionality
# - Report generation
# - Settings and configuration
```

## 🏗️ Build Process

### Step 1: Clean Previous Builds
```bash
# Remove old build artifacts
rmdir /s /q build
rmdir /s /q dist
rmdir /s /q exe_dist
```

### Step 2: Update Build Configuration (if needed)
**File: `setup_files/cashbook.spec`**
- Add new modules to `hiddenimports` if you've added new dependencies
- Include new data files in `datas` if you've added new resources
- Update icon path if changed

### Step 3: Build the Executable
```bash
# Navigate to project root
cd C:\path\to\Cashbook

# Run the build script
setup_files\build_complete.bat
```

**Alternative: Manual Build**
```bash
# Clean build
pyinstaller --clean setup_files/cashbook.spec

# Copy additional files
xcopy /E /I resources dist\resources
xcopy /E /I reports dist\reports
copy *.db dist\ 2>nul
```

### Step 4: Create Distribution Package
```bash
# Create exe_dist directory
mkdir exe_dist

# Copy built executable and resources
xcopy /E /I dist\* exe_dist\

# Copy additional distribution files
copy QUICK_START.txt exe_dist\
copy sample_data\*.* exe_dist\sample_data\
```

## 📦 Distribution Package Structure

Your `exe_dist` folder should contain:
```
exe_dist/
├── Cashbook.exe              # Main executable
├── Launch_Cashbook.bat       # Launcher script
├── QUICK_START.txt           # User guide
├── README.txt                # Distribution info
├── resources/                # Application resources
│   ├── icons/               # UI icons
│   ├── icon.ico            # Application icon
│   └── logo.png            # Application logo
├── reports/                 # Report output directory
├── sample_data/             # Sample files
├── *.db                     # Database files
└── settings.db              # Application settings
```

## 🧪 Testing the Build

### 1. Basic Functionality Test
```bash
# Test executable launch
exe_dist\Cashbook.exe

# Verify:
# ✓ Application starts without errors
# ✓ Login screen appears
# ✓ Default credentials work (admin/admin)
# ✓ Main interface loads correctly
```

### 2. Feature Testing
Test these critical features:
- [ ] User authentication
- [ ] Company creation/selection
- [ ] Transaction entry and editing
- [ ] Import bank statements (CSV/QIF)
- [ ] Export functionality
- [ ] Report generation
- [ ] Settings configuration
- [ ] Database operations

### 3. Performance Testing
- [ ] Application startup time < 10 seconds
- [ ] Responsive UI interactions
- [ ] Large dataset handling
- [ ] Memory usage reasonable

## 🚀 Release Process

### 1. Version Tagging
```bash
# Create version tag
git tag -a v2.2.0 -m "Release version 2.2.0 - Import Screen Redesign"
git push origin v2.2.0
```

### 2. Create Release Archive
```bash
# Create ZIP archive for distribution
powershell Compress-Archive -Path exe_dist\* -DestinationPath Cashbook_v2.2.0.zip
```

### 3. GitHub Release
1. Go to GitHub repository
2. Click "Releases" → "Create a new release"
3. Select the version tag
4. Upload `Cashbook_v2.2.0.zip`
5. Add release notes from CHANGELOG.md

## 🔧 Troubleshooting

### Common Build Issues

**Issue: Missing modules error**
```
Solution: Add missing modules to hiddenimports in cashbook.spec
```

**Issue: File not found errors**
```
Solution: Add missing files to datas section in cashbook.spec
```

**Issue: Large executable size**
```
Solution: 
- Enable UPX compression
- Remove unnecessary imports
- Exclude test modules
```

**Issue: Slow startup**
```
Solution:
- Use --onefile=False for faster startup
- Optimize imports in main.py
- Remove debug flags
```

### Build Script Errors

**Error: PyInstaller not found**
```bash
pip install pyinstaller
```

**Error: Permission denied**
```bash
# Run as administrator or check file permissions
```

**Error: Path not found**
```bash
# Ensure you're in the project root directory
# Check all file paths in cashbook.spec
```

## 📝 Post-Build Checklist

- [ ] Executable runs without errors
- [ ] All features work correctly
- [ ] File size is reasonable (< 100MB)
- [ ] Version information is correct
- [ ] Distribution package is complete
- [ ] Documentation is updated
- [ ] Release notes are prepared
- [ ] GitHub release is created
- [ ] Old builds are archived/removed

## 🔄 Automation Tips

### Create Build Script
Save this as `quick_build.bat`:
```batch
@echo off
echo Building Cashbook v2.2.0...
rmdir /s /q build dist exe_dist 2>nul
setup_files\build_complete.bat
echo Build complete! Check exe_dist folder.
pause
```

### Version Update Script
Create `update_version.py` to automatically update version numbers across all files.

## 📞 Support

If you encounter issues during the build process:
1. Check this guide first
2. Review error messages carefully
3. Test with a clean Python environment
4. Check PyInstaller documentation
5. Verify all dependencies are installed

---

**Last Updated:** July 7, 2025  
**Build System Version:** 2.2.0  
**Compatible Python Versions:** 3.8+
