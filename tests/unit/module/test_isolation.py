#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

"""A call that a test did not fake must fail it, even where the script catches every Exception."""

import socket
import subprocess
import urllib.request

import pytest


def swallow(call):
    try:
        call()
    except Exception:
        pass


def test_agent_call_not_faked(refresh):
    with pytest.raises(pytest.fail.Exception, match="agent call not faked"):
        swallow(refresh.agent.redis_connect)


def test_unknown_agent_name_not_faked(refresh):
    with pytest.raises(pytest.fail.Exception, match="agent call not faked"):
        swallow(lambda: refresh.agent.set_status("x"))
    with pytest.raises(pytest.fail.Exception, match="agent call not faked"):
        swallow(lambda: refresh.agent.tasks.run("cluster", "list-modules"))
    with pytest.raises(pytest.fail.Exception, match="agent call not faked"):
        swallow(lambda: refresh.agent.tasks.runp([]))


def test_dunder_names_stay_attribute_errors(refresh):
    assert not hasattr(refresh.agent, "__wrapped__")
    assert not hasattr(refresh.agent.tasks, "__wrapped__")


def test_download_not_faked(refresh):
    with pytest.raises(pytest.fail.Exception, match="call not faked"):
        swallow(lambda: urllib.request.urlopen("https://example.org/logo.png"))


def test_command_not_faked(refresh):
    with pytest.raises(pytest.fail.Exception, match="call not faked"):
        swallow(lambda: subprocess.run(["true"]))
    with pytest.raises(pytest.fail.Exception, match="call not faked"):
        swallow(lambda: subprocess.Popen(["true"]))


def test_socket_not_faked(refresh):
    with pytest.raises(pytest.fail.Exception, match="call not faked"):
        swallow(lambda: socket.socket().connect(("127.0.0.1", 9)))
    with pytest.raises(pytest.fail.Exception, match="call not faked"):
        swallow(lambda: socket.getaddrinfo("example.org", 443))
