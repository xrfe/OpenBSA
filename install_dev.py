#!/usr/bin/env python3
"""
Development installation script for OpenBSA
"""

import subprocess
import sys
import os
from pathlib import Path

def run_command(cmd, description):
    """Run a shell command and handle errors"""
    print(f"➤ {description}")
    print(f"  Running: {cmd}")
    
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"  ✓ Success")
            if result.stdout.strip():
                print(f"  Output: {result.stdout.strip()}")
        else:
            print(f"  ✗ Failed with return code {result.returncode}")
            if result.stderr.strip():
                print(f"  Error: {result.stderr.strip()}")
            return False
    except Exception as e:
        print(f"  ✗ Exception: {e}")
        return False
    
    return True

def main():
    """Main installation process"""
    print("🔧 OpenBSA Development Installation")
    print("=" * 50)
    
    # Check if we're in the right directory
    if not Path("setup.py").exists():
        print("❌ Error: setup.py not found. Please run this script from the OpenBSA root directory.")
        sys.exit(1)
    
    # Upgrade pip and setuptools
    if not run_command(f"{sys.executable} -m pip install --upgrade pip setuptools wheel", 
                      "Upgrading pip, setuptools, and wheel"):
        print("⚠️  Warning: Could not upgrade pip/setuptools, continuing anyway...")
    
    # Install in development mode
    if not run_command(f'"{sys.executable}" -m pip install -r requirements.txt',
                      "Installing OpenBSA and development dependencies"):
        print("❌ Failed to install OpenBSA")
        sys.exit(1)
    
    if not run_command(f'"{sys.executable}" -m pip check', "Checking dependency compatibility"):
        sys.exit(1)
    
    print("\n🎉 Installation completed!")
    print("\nYou can now use:")
    print("  • openbsa              - Start the web interface")
    print("  • openbsa-server       - Start the production server")  
    print("  • python app.py        - Direct app execution")
    print("  • python -m openbsa    - Module execution")
    
    print("\nTo verify installation, run:")
    print("  openbsa --version")

if __name__ == "__main__":
    main()
