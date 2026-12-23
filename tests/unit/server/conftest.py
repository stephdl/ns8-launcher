#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

import pathlib
import socket
import sys
import types

import ldap3
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "launcher-app"))

import server  # noqa: E402

SECRET = b"test-secret"


@pytest.fixture(autouse=True)
def no_real_connection(monkeypatch):
    """A test never talks to a real directory or network."""
    def not_faked(*args, **kwargs):
        pytest.fail(f"connection not faked by this test: {args}")

    monkeypatch.setattr(ldap3, "Connection", not_faked)
    monkeypatch.setattr(socket.socket, "connect", not_faked)


@pytest.fixture
def srv(tmp_path, monkeypatch):
    """server.py in LDAP mode, with a session secret, an empty data directory and no failures."""
    # The settings are read from the environment at import, so patch the module globals
    monkeypatch.setattr(server, "AUTH_MODE", "ldap")
    monkeypatch.setattr(server, "SESSION_SECRET", SECRET)
    monkeypatch.setattr(server, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(server, "failures", {})
    return server


@pytest.fixture
def clock(srv, monkeypatch):
    """A fake time for server.py. Set clock.now to move it; nothing sleeps."""
    fake = types.SimpleNamespace(now=1_700_000_000)
    # Replace the name in server.py only, so pytest keeps the real time
    monkeypatch.setattr(srv, "time", types.SimpleNamespace(time=lambda: fake.now))
    return fake
