#!/usr/bin/env python3
"""
Cashbook API Server Startup Script
Starts the REST API server with proper configuration
"""

import os
import sys
import time
import subprocess
from pathlib import Path

def check_dependencies():
    """Check if required dependencies are installed"""
    # Core required packages
    core_packages = [
        'flask', 'flask-cors', 'flask-limiter', 'requests'
    ]

    # Optional packages for analytics and advanced features
    optional_packages = [
        'pandas', 'numpy', 'scikit-learn', 'PyJWT'
    ]

    missing_core = []
    missing_optional = []

    # Check core packages
    for package in core_packages:
        try:
            if package == 'flask-cors':
                __import__('flask_cors')
            elif package == 'flask-limiter':
                __import__('flask_limiter')
            else:
                __import__(package)
        except ImportError:
            missing_core.append(package)

    # Check optional packages
    for package in optional_packages:
        try:
            if package == 'scikit-learn':
                __import__('sklearn')
            else:
                __import__(package)
        except ImportError:
            missing_optional.append(package)

    if missing_core:
        print("[ERROR] Missing REQUIRED packages:")
        for package in missing_core:
            print(f"   - {package}")
        print("\n[INFO] Install required packages with:")
        print(f"   pip install {' '.join(missing_core)}")
        return False

    if missing_optional:
        print("[WARNING] Missing OPTIONAL packages (analytics features will be limited):")
        for package in missing_optional:
            print(f"   - {package}")
        print("\n[INFO] Install optional packages with:")
        print(f"   pip install {' '.join(missing_optional)}")
        print("   (Analytics features will work with reduced functionality)")

    return True

def create_directories():
    """Create necessary directories"""
    directories = ['data', 'api', 'analytics']
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"[OK] Directory '{directory}' ready")

def start_api_server():
    """Start the API server"""
    print("Starting Cashbook API Server...")
    print("=" * 50)
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    # Create directories
    create_directories()
    
    # Start the server
    try:
        print("[SERVER] API Server starting on http://localhost:5000")
        print("[DOCS] API Documentation: http://localhost:5000/api/v1/health")
        print("[AUTH] Default API key will be displayed on startup")
        print("\n[INFO] Press Ctrl+C to stop the server")
        print("=" * 50)
        
        # Import and run the server
        from api.api_server import app
        app.run(debug=True, host='0.0.0.0', port=5000)
        
    except KeyboardInterrupt:
        print("\n\n[STOP] API Server stopped by user")
    except Exception as e:
        print(f"\n[ERROR] Error starting API server: {e}")
        sys.exit(1)

if __name__ == "__main__":
    start_api_server()
