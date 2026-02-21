#!/bin/bash
# Copy directory-mode build output to exe_dist for distribution

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
BUILD_DIR="$SCRIPT_DIR/dist/Cashbook"
TARGET_DIR="$PROJECT_ROOT/exe_dist"

if [ ! -d "$BUILD_DIR" ]; then
    echo "ERROR: Build output not found at $BUILD_DIR"
    echo "Run the build first: python build_complete.py"
    exit 1
fi

echo "Copying build output to $TARGET_DIR..."

# Clean and recreate target
rm -rf "$TARGET_DIR"
mkdir -p "$TARGET_DIR"

# Copy entire directory-mode build
cp -r "$BUILD_DIR/"* "$TARGET_DIR/"

# Create reports directory for runtime output
mkdir -p "$TARGET_DIR/reports/cache"

echo "Build copied to $TARGET_DIR successfully!"
ls -lh "$TARGET_DIR/Cashbook"* 2>/dev/null || ls -lh "$TARGET_DIR/Cashbook.exe" 2>/dev/null
