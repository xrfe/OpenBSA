"""Minimal public status codes for the workstation process and job store."""
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryFile

from flask import jsonify


def register_health_routes(server, jobs):
    @server.get("/health/live")
    def health_live():
        return jsonify(status="live")

    @server.get("/health/ready")
    def health_ready():
        if not jobs.is_monitoring:
            return jsonify(status="unavailable", code="job_supervisor_stopped"), 503
        cache = Path(jobs.database).parent
        try:
            # Check the actual volume, including when it has become full or read-only.
            with TemporaryFile(dir=cache) as probe:
                probe.write(b"OpenBSA")
                probe.flush()
                os.fsync(probe.fileno())
            jobs.check_store()
        except (OSError, sqlite3.Error):
            return jsonify(status="unavailable", code="job_store_unavailable"), 503
        return jsonify(status="ready")
