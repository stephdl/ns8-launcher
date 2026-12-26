#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

import importlib.machinery
import importlib.util
import pathlib
import socket
import subprocess
import sys
import urllib.request

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests/unit/stubs"))

import agent  # noqa: E402,F401  # a test file that runs alone still needs it in sys.modules


def not_faked(*args, **kwargs):
    pytest.fail(f"call not faked by this test: {args}")


@pytest.fixture(autouse=True)
def no_real_call(monkeypatch):
    """A test never runs a command, downloads a file or opens a socket."""
    monkeypatch.setattr(subprocess, "run", not_faked)
    monkeypatch.setattr(subprocess, "Popen", not_faked)
    monkeypatch.setattr(urllib.request, "urlopen", not_faked)
    for name in ("connect", "connect_ex", "sendto"):
        monkeypatch.setattr(socket.socket, name, not_faked)
    monkeypatch.setattr(socket, "getaddrinfo", not_faked)


@pytest.fixture
def state(tmp_path, monkeypatch):
    """An empty state directory, as the current directory like in a real action."""
    monkeypatch.chdir(tmp_path)
    return tmp_path


def load_script(name, relative_path):
    loader = importlib.machinery.SourceFileLoader(name, str(ROOT / relative_path))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(module)
    return module


@pytest.fixture
def refresh(state, monkeypatch):
    """The refresh-apps script, with its paths relative to the empty state directory."""
    module = load_script("refresh_apps", "imageroot/bin/refresh-apps")
    (state / "launcher/logos").mkdir(parents=True)
    monkeypatch.setenv("MODULE_ID", "launcher1")
    return module


@pytest.fixture
def health(state):
    """The get-health step, run from the empty state directory."""
    (state / "launcher").mkdir()
    return load_script("get_health", "imageroot/actions/get-health/20read")
