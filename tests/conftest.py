"""Shared test setup: a fresh studio server per test."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest

from multicam.app import create_app


@pytest.fixture()
def studio():
    app, socketio = create_app()
    app.config["TESTING"] = True
    return app, socketio


@pytest.fixture()
def client(studio):
    app, _socketio = studio
    return app.test_client()


@pytest.fixture()
def socketio_client(studio):
    """Factory for SocketIO test clients sharing one server."""
    app, socketio = studio
    clients = []

    def make():
        c = socketio.test_client(app)
        clients.append(c)
        return c

    yield make
    for c in clients:
        try:
            c.disconnect()
        except Exception:
            pass
