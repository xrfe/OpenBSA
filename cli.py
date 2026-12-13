#!/usr/bin/env python3
"""
Command Line Interface for OpenBSA
"""

import argparse
import sys
import os
from pathlib import Path

def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description="OpenBSA - Open Battery Simulation Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  openbsa --version              Show version information
  openbsa --server              Start the web server
  openbsa --port 8050           Start server on specific port
  openbsa --host 0.0.0.0        Start server on all interfaces
        """
    )
    
    parser.add_argument(
        "--version", "-v",
        action="version",
        version=f"OpenBSA {get_version()}"
    )
    
    parser.add_argument(
        "--server", "-s",
        action="store_true",
        help="Start the OpenBSA web server"
    )
    
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Host to bind the server to (default: 127.0.0.1)"
    )
    
    parser.add_argument(
        "--port", "-p",
        type=int,
        default=8050,
        help="Port to run the server on (default: 8050)"
    )
    
    parser.add_argument(
        "--debug", "-d",
        action="store_true",
        help="Run in debug mode"
    )
    
    parser.add_argument(
        "--config", "-c",
        type=str,
        help="Path to configuration file"
    )
    
    args = parser.parse_args()
    
    if args.server or len(sys.argv) == 1:
        # Default behavior: start the server
        start_server(args.host, args.port, args.debug, args.config)
    else:
        parser.print_help()


def get_version():
    from openbsa import __version__
    return __version__


def start_server(host="127.0.0.1", port=8050, debug=False, config_path=None):
    """Start the OpenBSA web server"""
    try:
        # Set up environment
        if config_path and os.path.exists(config_path):
            os.environ["OPENBSA_CONFIG"] = config_path
        
        from app import create_app
        app = create_app()
        print(f"OpenBSA is available at http://{host}:{port}")
        if debug:
            app.run(host=host, port=port, debug=True)
        else:
            from waitress import serve
            serve(app.server, host=host, port=port, threads=8)

    except ImportError as e:
        print(f"Error importing OpenBSA modules: {e}")
        print("Please make sure OpenBSA is properly installed.")
        sys.exit(1)
    except Exception as e:
        print(f"Error starting server: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()