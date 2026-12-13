#!/usr/bin/env python3
"""
OpenBSA Documentation Generator
Automated documentation generation script for the OpenBSA project.
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path

def run_command(cmd, cwd=None):
    """Run a command and handle errors."""
    print(f"Running: {cmd}")
    try:
        result = subprocess.run(cmd, shell=True, cwd=cwd, check=True, 
                              capture_output=True, text=True)
        print(f"✅ Success: {cmd}")
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"❌ Error running: {cmd}")
        print(f"Exit code: {e.returncode}")
        print(f"Error output: {e.stderr}")
        return None

def setup_docs_environment():
    """Set up the documentation environment."""
    print("📚 Setting up documentation environment...")
    
    # Install documentation requirements
    docs_req = Path("docs/requirements.txt")
    if docs_req.exists():
        run_command("pip install -r docs/requirements.txt")
    else:
        # Install basic requirements
        packages = [
            "sphinx>=5.0.0",
            "sphinx-rtd-theme>=1.0.0", 
            "sphinx-autoapi>=2.0.0",
            "myst-parser>=0.18.0"
        ]
        for package in packages:
            run_command(f"pip install {package}")

def generate_api_docs():
    """Generate API documentation from docstrings."""
    print("🔧 Generating API documentation...")
    
    # Create docs directory if it doesn't exist
    docs_dir = Path("docs")
    docs_dir.mkdir(exist_ok=True)
    
    # Generate API documentation using sphinx-apidoc
    api_dir = docs_dir / "api"
    if api_dir.exists():
        run_command("rm -rf docs/api")
    
    cmd = "sphinx-apidoc -o docs/api modules --force --separate --module-first"
    run_command(cmd)
    
    return api_dir.exists()

def build_html_docs():
    """Build HTML documentation."""
    print("🌐 Building HTML documentation...")
    
    docs_dir = Path("docs")
    if not docs_dir.exists():
        print("❌ docs/ directory not found")
        return False
    
    # Build HTML docs
    cmd = "sphinx-build -b html docs docs/_build/html"
    result = run_command(cmd)
    
    build_dir = docs_dir / "_build" / "html"
    if build_dir.exists():
        print(f"✅ HTML documentation built successfully!")
        print(f"📁 Location: {build_dir.absolute()}")
        print(f"🌐 Open: file://{build_dir.absolute()}/index.html")
        return True
    
    return False

def extract_docstrings():
    """Extract and analyze docstrings from the codebase."""
    print("📝 Analyzing codebase docstrings...")
    
    modules_dir = Path("modules")
    if not modules_dir.exists():
        print("❌ modules/ directory not found")
        return
    
    docstring_stats = {
        "total_files": 0,
        "files_with_docstrings": 0,
        "total_functions": 0,
        "functions_with_docstrings": 0,
        "total_classes": 0,
        "classes_with_docstrings": 0
    }
    
    for py_file in modules_dir.rglob("*.py"):
        if py_file.name == "__init__.py":
            continue
            
        docstring_stats["total_files"] += 1
        
        try:
            with open(py_file, 'r', encoding='utf-8') as f:
                content = f.read()
                
            # Simple analysis (could be improved with AST)
            if '"""' in content or "'''" in content:
                docstring_stats["files_with_docstrings"] += 1
                
            # Count functions and classes (simple heuristic)
            lines = content.split('\n')
            for line in lines:
                line = line.strip()
                if line.startswith('def ') and ':' in line:
                    docstring_stats["total_functions"] += 1
                elif line.startswith('class ') and ':' in line:
                    docstring_stats["total_classes"] += 1
                    
        except Exception as e:
            print(f"⚠️ Error analyzing {py_file}: {e}")
    
    # Print statistics
    print(f"📊 Documentation Coverage Statistics:")
    print(f"   Files analyzed: {docstring_stats['total_files']}")
    print(f"   Files with docstrings: {docstring_stats['files_with_docstrings']}")
    print(f"   Functions found: {docstring_stats['total_functions']}")
    print(f"   Classes found: {docstring_stats['total_classes']}")
    
    coverage = docstring_stats['files_with_docstrings'] / docstring_stats['total_files'] * 100
    print(f"   Documentation coverage: {coverage:.1f}%")

def create_changelog():
    """Generate changelog from git history."""
    print("📋 Generating changelog...")
    
    try:
        # Get git log
        cmd = 'git log --oneline --decorate --graph -20'
        output = run_command(cmd)
        
        if output:
            changelog_path = Path("docs/changelog.md")
            with open(changelog_path, 'w') as f:
                f.write("# Changelog\n\n")
                f.write("Recent development history:\n\n")
                f.write("```\n")
                f.write(output)
                f.write("\n```\n")
            
            print(f"✅ Changelog created: {changelog_path}")
    except Exception as e:
        print(f"⚠️ Could not generate changelog: {e}")

def serve_docs():
    """Serve documentation locally for development."""
    print("🚀 Starting documentation server...")
    
    build_dir = Path("docs/_build/html")
    if not build_dir.exists():
        print("❌ Documentation not built. Run with --build first.")
        return
    
    try:
        import http.server
        import socketserver
        import webbrowser
        
        os.chdir(build_dir)
        PORT = 8080
        
        Handler = http.server.SimpleHTTPRequestHandler
        with socketserver.TCPServer(("", PORT), Handler) as httpd:
            print(f"📡 Serving documentation at http://localhost:{PORT}")
            print("Press Ctrl+C to stop")
            
            # Open browser
            webbrowser.open(f"http://localhost:{PORT}")
            httpd.serve_forever()
            
    except KeyboardInterrupt:
        print("\n👋 Documentation server stopped")
    except ImportError:
        print("⚠️ Could not start server. Install required packages.")

def main():
    """Main documentation generation function."""
    parser = argparse.ArgumentParser(description="OpenBSA Documentation Generator")
    parser.add_argument("--setup", action="store_true", help="Setup documentation environment")
    parser.add_argument("--api", action="store_true", help="Generate API documentation")
    parser.add_argument("--build", action="store_true", help="Build HTML documentation")
    parser.add_argument("--serve", action="store_true", help="Serve documentation locally")
    parser.add_argument("--analyze", action="store_true", help="Analyze docstring coverage")
    parser.add_argument("--changelog", action="store_true", help="Generate changelog")
    parser.add_argument("--all", action="store_true", help="Run all documentation tasks")
    
    args = parser.parse_args()
    
    if args.all:
        setup_docs_environment()
        generate_api_docs()
        build_html_docs()
        extract_docstrings()
        create_changelog()
        print("\n✅ All documentation tasks completed!")
        
    elif args.setup:
        setup_docs_environment()
        
    elif args.api:
        generate_api_docs()
        
    elif args.build:
        if generate_api_docs():
            build_html_docs()
        
    elif args.serve:
        serve_docs()
        
    elif args.analyze:
        extract_docstrings()
        
    elif args.changelog:
        create_changelog()
        
    else:
        # Default: setup and build
        print("🚀 Running default documentation generation...")
        setup_docs_environment()
        if generate_api_docs():
            build_html_docs()
            extract_docstrings()
        print("\n✅ Documentation generation completed!")
        print("📖 Run 'python generate_docs.py --serve' to view locally")

if __name__ == "__main__":
    main()