#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

import http.client
import json
import subprocess

import pytest

NOW = 1700000000


def write(name, content):
    with open(f"launcher/{name}", "w") as fp:
        fp.write(content if isinstance(content, str) else json.dumps(content))


class FakePage:
    """http.client.HTTPConnection with one answer: a status, or an error to raise."""

    def __init__(self, answer):
        self.answer = answer
        self.calls = []

    def __call__(self, host, port, timeout=None):
        self.calls.append((host, port, timeout))
        return self

    def request(self, method, path):
        self.calls.append((method, path))
        if isinstance(self.answer, Exception):
            raise self.answer

    def getresponse(self):
        return type("Response", (), {"status": self.answer})()

    def close(self):
        self.calls.append("close")


@pytest.fixture
def node(health, monkeypatch):
    """A configured instance whose page answers and whose timer runs."""
    page = FakePage(200)
    commands = []

    def run(command):
        commands.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setenv("TRAEFIK_HOST", "home.example.org")
    monkeypatch.setenv("TCP_PORT", "20009")
    monkeypatch.setattr(http.client, "HTTPConnection", page)
    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(health.time, "time", lambda: NOW)
    return page, commands


def test_configured(health, node):
    write("apps.json", {"updated": NOW - 60, "failed_nodes": [2], "apps": [{"id": "a"}, {"id": "b"}]})
    write("settings.json", {"apps": {"a": {"groups": ["secretgroup"]}},
                            "links": [{"groups": ["secretgroup"]}, {}]})
    result = health.health()
    assert result == {
        "configured": True,
        "page_answers": True,
        "apps": {"total": 2, "hidden": 0, "restricted": 1},
        "links": {"total": 2, "restricted": 1},
        "refresh": {"updated": NOW - 60, "stale": False, "timer_active": True, "failed_nodes": [2]},
    }
    assert "secretgroup" not in json.dumps(result)


def test_not_configured_makes_no_call(health, monkeypatch):
    # Every command and socket fails the test unless faked
    monkeypatch.delenv("TRAEFIK_HOST", raising=False)
    assert health.health() == {"configured": False}
    monkeypatch.setenv("TRAEFIK_HOST", "")
    assert health.health() == {"configured": False}


@pytest.mark.parametrize("default_hidden, override, hidden", [
    (False, {}, 0),
    (True, {}, 1),
    (True, {"hidden": False}, 0),
    (False, {"hidden": True}, 1),
])
def test_hidden_override_wins(health, default_hidden, override, hidden):
    apps = [{"id": "a", "default_hidden": default_hidden}]
    assert health.count_apps(apps, {"a": override})["hidden"] == hidden


def test_hidden_app_with_groups_is_not_restricted(health):
    counts = health.count_apps([{"id": "a"}], {"a": {"hidden": True, "groups": ["staff"]}})
    assert counts == {"total": 1, "hidden": 1, "restricted": 0}


def test_empty_groups_do_not_restrict(health):
    assert health.count_apps([{"id": "a"}], {"a": {"groups": []}})["restricted"] == 0
    assert health.count_links([{"groups": []}, {}, {"groups": ["staff"]}]) == {"total": 3, "restricted": 1}


@pytest.mark.parametrize("age, stale", [(7199, False), (7200, False), (7201, True)])
def test_stale_after_two_hours(health, age, stale):
    assert health.refresh_state({"updated": NOW - age}, NOW)["stale"] is stale


def test_never_refreshed_is_not_stale(health):
    assert health.refresh_state({"updated": 0}, NOW)["stale"] is False


@pytest.mark.parametrize("content", [None, "", "{not json"])
def test_missing_or_broken_files(health, node, content):
    if content is not None:
        write("apps.json", content)
        write("settings.json", content)
    result = health.health()
    assert result["apps"] == {"total": 0, "hidden": 0, "restricted": 0}
    assert result["links"] == {"total": 0, "restricted": 0}
    assert result["refresh"] == {"updated": 0, "stale": False, "timer_active": True, "failed_nodes": []}


def test_file_of_an_older_version_has_no_failed_node(health, node):
    write("apps.json", {"updated": NOW, "apps": []})
    assert health.health()["refresh"]["failed_nodes"] == []


@pytest.mark.parametrize("answer, answers", [
    (200, True),
    (404, False),
    (ConnectionRefusedError(), False),
    (TimeoutError(), False),
])
def test_page(health, monkeypatch, answer, answers):
    page = FakePage(answer)
    monkeypatch.setattr(http.client, "HTTPConnection", page)
    assert health.page_answers("20009") is answers
    assert page.calls == [("127.0.0.1", 20009, 5), ("HEAD", "/"), "close"]


@pytest.mark.parametrize("code, active", [(0, True), (3, False)])
def test_timer(health, monkeypatch, code, active):
    commands = []

    def run(command):
        commands.append(command)
        return subprocess.CompletedProcess(command, code)

    monkeypatch.setattr(subprocess, "run", run)
    assert health.timer_active() is active
    assert commands == [["systemctl", "--user", "is-active", "--quiet", "launcher-refresh.timer"]]
