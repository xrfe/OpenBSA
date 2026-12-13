"""Public package entry point; importing metadata does not start the server."""
from constants import __version__


def create_app():
    from app import create_app as factory
    return factory()
