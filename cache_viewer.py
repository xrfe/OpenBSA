# Copyright (c) 2025, Lang Xia
# All rights reserved.
#
# This file is part of the Open Battery Simulation Agent (OpenBSA) project.
# It is licensed under the BSD 3-Clause License;
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License in the LICENSE file in the project root.
#!/usr/bin/env python3
"""
Simple utility script to view cached input files
"""

import json
import sys
from pathlib import Path
from modules.cache_manager import cache_manager


def list_cache_files():
    """List all cached input files"""
    print("🗃️  Cached Input Files:")
    print("=" * 50)
    
    try:
        cached_files = cache_manager.list_cached_inputs(limit=20)
        
        if not cached_files:
            print("No cached files found.")
            return
        
        for i, file_info in enumerate(cached_files, 1):
            metadata = file_info.get('metadata', {})
            filename = file_info.get('filename', 'Unknown')
            created = file_info.get('created', 'Unknown')
            
            model_type = metadata.get('model_type', 'Unknown')
            protocol_type = metadata.get('protocol_type', 'Unknown')
            timestamp = metadata.get('timestamp', 'Unknown')
            
            print(f"{i:2d}. {filename}")
            print(f"    Model: {model_type} | Protocol: {protocol_type}")
            print(f"    Created: {created[:19]} | Cached: {timestamp[:19]}")
            print()
            
    except Exception as e:
        print(f"❌ Error listing cache files: {e}")


def view_cache_file(filepath_or_index):
    """View contents of a specific cached file"""
    try:
        # If it's a number, treat as index
        try:
            index = int(filepath_or_index) - 1
            cached_files = cache_manager.list_cached_inputs(limit=20)
            if 0 <= index < len(cached_files):
                filepath = cached_files[index]['filepath']
            else:
                print(f"❌ Invalid index. Choose between 1-{len(cached_files)}")
                return
        except ValueError:
            # It's a filepath
            filepath = filepath_or_index
        
        # Load and display the file
        data = cache_manager.load_ui_inputs(filepath)
        
        print(f"📄 Contents of: {Path(filepath).name}")
        print("=" * 60)
        
        # Display metadata
        metadata = data.get('metadata', {})
        print("📋 Metadata:")
        for key, value in metadata.items():
            print(f"  {key}: {value}")
        
        print("\n⚙️  UI Parameters:")
        ui_params = data.get('ui_parameters', {})
        
        # Display organized by sections
        for section, params in ui_params.items():
            if isinstance(params, dict) and any(v is not None for v in params.values()):
                print(f"\n  [{section.upper()}]")
                for param, value in params.items():
                    if value is not None:
                        print(f"    {param}: {value}")
        
    except Exception as e:
        print(f"❌ Error viewing cache file: {e}")


def cleanup_cache(days_old=30):
    """Clean up old cache files"""
    print(f"🧹 Cleaning up cache files older than {days_old} days...")
    try:
        cache_manager.cleanup_old_files(days_old)
        print("✅ Cache cleanup completed.")
    except Exception as e:
        print(f"❌ Error during cleanup: {e}")


def main():
    """Main function"""
    if len(sys.argv) < 2:
        print("📁 Cache Viewer - OpenBSA")
        print("=" * 30)
        print("Usage:")
        print("  python cache_viewer.py list                    - List all cached files")
        print("  python cache_viewer.py view <index_or_path>    - View specific file")
        print("  python cache_viewer.py cleanup [days]          - Clean up old files (default: 30 days)")
        print()
        list_cache_files()
        return
    
    command = sys.argv[1].lower()
    
    if command == "list":
        list_cache_files()
    elif command == "view":
        if len(sys.argv) < 3:
            print("❌ Please specify file index or path")
            return
        view_cache_file(sys.argv[2])
    elif command == "cleanup":
        days = int(sys.argv[2]) if len(sys.argv) > 2 else 30
        cleanup_cache(days)
    else:
        print(f"❌ Unknown command: {command}")


if __name__ == "__main__":
    main()
