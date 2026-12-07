"""Server-generated session identity and shared signing key for local workers."""
import os
from pathlib import Path
import secrets
import uuid
from flask import has_request_context, request, session


def configure_sessions(server):
    key = os.getenv("SECRET_KEY")
    if not key:
        path = Path("cache/session.secret")
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            pass
        else:
            with os.fdopen(fd, "w") as stream:
                stream.write(secrets.token_hex(32))
        key = path.read_text().strip()
    server.secret_key = key
    server.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")

    @server.before_request
    def initialize_session():
        if request.endpoint in {"health_live", "health_ready"}:
            return
        if "openbsa_session" not in session:
            session["openbsa_session"] = uuid.uuid4().hex


def session_id():
    if has_request_context():
        return session["openbsa_session"]
    return "local"


def session_cache():
    return Path(os.getenv("OPENBSA_SESSION_CACHE", str(Path("cache/sessions") / session_id())))
