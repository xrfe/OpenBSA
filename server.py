# Copyright (c) 2025, Lang Xia
# All rights reserved.
#
# This file is part of the Open Battery Simulation Agent (OpenBSA) project.
# It is licensed under the BSD 3-Clause License;
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License in the LICENSE file in the project root.
#!/usr/bin/env python3
"""
WSGI entry point for deployment
Exposes app.server for gunicorn and other WSGI servers
"""

from app import create_app
from config import get_config

# Get configuration
config = get_config()

# Create the app instance
app = create_app()

# Expose server for WSGI (gunicorn, etc.)
server = app.server

def main():
    """Main entry point for openbsa-server command"""
    # For development and CLI usage - use config settings
    from waitress import serve
    serve(server, host=config.HOST, port=config.PORT, threads=8)


if __name__ == "__main__":
    main()
