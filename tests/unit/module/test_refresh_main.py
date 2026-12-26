#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

import io
import json
import os
import urllib.request

import pytest

NOW = 1700000000
PNG = b"\x89PNG\r\n\x1a\nimage"

MODULE_NODE = {
    "launcher1": "1", "traefik1": "1", "mail1": "1", "mail10": "1",
    "traefik2": "2", "nextcloud1": "2",
}
IMAGE_URL = {
    "launcher1": "ghcr.io/stephdl/launcher:1.0.0",
    "traefik1": "ghcr.io/nethserver/traefik:1.2.3",
    "traefik2": "ghcr.io/nethserver/traefik:1.2.3",
    "mail1": "ghcr.io/nethserver/mail:1.0.0",
    "mail10": "ghcr.io/nethserver/mail:1.0.0",
    "nextcloud1": "ghcr.io/nethserver/nextcloud:2.0.0",
}
UI_NAME = {"mail10": "Company Mail"}
REPOSITORY = [
    {"id": "mail", "name": "Mail", "logo": "https://example.org/mail.png"},
    {"id": "nextcloud", "name": "Nextcloud", "logo": "http://example.org/nextcloud.png"},
]
ROUTES = {
    "traefik1": [
        {"host": "mail.example.org", "instance": "mail1", "path": "/webmail"},
        {"host": "mail10.example.org", "instance": "mail10-rspamd", "path": "/rspamd"},
        {"host": "mail.example.org", "instance": "mail1", "path": "/autodiscover/autodiscover.xml"},
        {"host": "", "instance": "mail1", "path": "/nohost"},
        {"host": "launcher.example.org", "instance": "launcher1", "path": ""},
        {"host": "ghost.example.org", "instance": "ghost3"},
    ],
    "traefik2": [
        {"host": "cloud.example.org", "instance": "nextcloud1", "path": "/"},
    ],
}


def done(output, exit_code=0):
    return {"exit_code": exit_code, "output": output}


class FakeRedis:
    def __init__(self, fail_on=None):
        self.fail_on = fail_on

    def check(self, name):
        if self.fail_on == name:
            raise ConnectionError("redis " + name)

    def hgetall(self, key):
        self.check("hgetall")
        assert key == "cluster/module_node"
        return dict(MODULE_NODE)

    def hget(self, key, field):
        self.check("hget")
        assert field == "IMAGE_URL"
        return IMAGE_URL[key.split("/")[1]]

    def get(self, key):
        self.check("get")
        return UI_NAME.get(key.split("/")[1])


class Cluster:
    """The faked agent calls of one run, and what the script asked for."""

    def __init__(self):
        self.modules = done(REPOSITORY)
        self.routes = {tid: done(routes) for tid, routes in ROUTES.items()}
        self.runp_error = None
        self.calls = []
        self.redis = FakeRedis()
        self.downloads = []


@pytest.fixture
def cluster(refresh, monkeypatch):
    c = Cluster()

    def run(agent_id, action, data=None, extra=None):
        c.calls.append(("run", agent_id, action, data, extra))
        if isinstance(c.modules, Exception):
            raise c.modules
        return c.modules

    def runp(tasks, extra=None):
        c.calls.append(("runp", tasks, extra))
        if c.runp_error:
            raise c.runp_error
        return [c.routes[t["agent_id"].split("/")[1]] for t in tasks]

    def urlopen(url, timeout=None):
        c.downloads.append(url)
        return io.BytesIO(PNG)

    monkeypatch.setattr(refresh.agent, "redis_connect", lambda: c.redis)
    monkeypatch.setattr(refresh.agent, "SD_WARNING", "<4>", raising=False)
    monkeypatch.setattr(refresh.agent.tasks, "run", run, raising=False)
    monkeypatch.setattr(refresh.agent.tasks, "runp", runp, raising=False)
    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(refresh.time, "time", lambda: NOW)
    return c


def app(**fields):
    entry = {"id": "x", "module": "", "name": "x", "host": "x.example.org", "url": "https://x.example.org",
             "logo": "", "traefik": "traefik1", "default_hidden": False}
    entry.update(fields)
    return entry


def write_previous(apps):
    with open("launcher/apps.json", "w") as fp:
        json.dump({"updated": 1, "apps": apps}, fp)


def read_result():
    with open("launcher/apps.json") as fp:
        return json.load(fp)


def test_full_cluster(refresh, cluster, capsys):
    refresh.main()
    assert read_result() == {"updated": NOW, "failed_nodes": [], "apps": [
        app(id="mail10-rspamd", module="mail10", name="Company Mail", host="mail10.example.org",
            url="https://mail10.example.org/rspamd", logo="/logos/mail.png", traefik="traefik1"),
        app(id="ghost3", module="", name="ghost.example.org", host="ghost.example.org",
            url="https://ghost.example.org", logo="", traefik="traefik1"),
        app(id="mail1", module="mail1", name="Mail", host="mail.example.org",
            url="https://mail.example.org/webmail", logo="/logos/mail.png", traefik="traefik1"),
        app(id="mail1", module="mail1", name="Mail", host="mail.example.org",
            url="https://mail.example.org/autodiscover/autodiscover.xml", logo="/logos/mail.png",
            traefik="traefik1", default_hidden=True),
        app(id="nextcloud1", module="nextcloud1", name="Nextcloud", host="cloud.example.org",
            url="https://cloud.example.org/", logo="", traefik="traefik2"),
    ]}
    assert capsys.readouterr().err.endswith("5 apps found on 2 traefik instances\n")
    assert sorted(os.listdir("launcher")) == ["apps.json", "logos"]
    # One download: the second mail app finds the local copy
    assert cluster.downloads == ["https://example.org/mail.png"]


def test_asks_the_cluster(refresh, cluster):
    refresh.main()
    hidden = {"isNotificationHidden": True}
    route_task = {"action": "list-routes", "data": {"expand_list": True}}
    assert cluster.calls == [
        ("run", "cluster", "list-modules", None, hidden),
        ("runp", [dict(route_task, agent_id="module/traefik1"), dict(route_task, agent_id="module/traefik2")], hidden),
    ]


def test_own_route_and_route_without_host_are_skipped(refresh, cluster):
    refresh.main()
    ids = [(a["id"], a["url"]) for a in read_result()["apps"]]
    assert "launcher1" not in [i for i, _ in ids]
    assert not any(url.endswith("/nohost") for _, url in ids)


def test_traefik_that_fails_keeps_its_previous_apps(refresh, cluster, capsys):
    old1 = app(id="old1", name="Old one", traefik="traefik1")
    old2 = app(id="old2", name="Old two", traefik="traefik2")
    write_previous([old1, old2])
    cluster.routes["traefik2"] = done([], exit_code=1)
    refresh.main()
    apps = read_result()["apps"]
    assert old2 in apps
    assert old1 not in apps
    assert [a["id"] for a in apps] == ["mail10-rspamd", "ghost3", "mail1", "mail1", "old2"]
    assert "list-routes failed on traefik2" in capsys.readouterr().err
    assert read_result()["failed_nodes"] == [2]


def test_traefik_that_raises_keeps_its_previous_apps(refresh, cluster):
    old2 = app(id="old2", name="Old two", traefik="traefik2")
    write_previous([old2])
    cluster.routes["traefik2"] = ConnectionError("down")
    refresh.main()
    assert old2 in read_result()["apps"]
    assert read_result()["failed_nodes"] == [2]


def test_every_traefik_fails(refresh, cluster):
    old1 = app(id="old1", name="Old one", traefik="traefik1")
    old2 = app(id="old2", name="Old two", traefik="traefik2")
    lost = app(id="lost", name="Lost", traefik="traefik9")
    write_previous([old2, lost, old1])
    cluster.routes = {"traefik1": done([], 1), "traefik2": done([], 1)}
    refresh.main()
    assert read_result()["apps"] == [old1, old2]
    assert read_result()["failed_nodes"] == [1, 2]


def test_previous_apps_without_traefik_are_dropped(refresh, cluster):
    stale = app(id="stale", name="Stale")
    del stale["traefik"]
    write_previous([stale])
    cluster.routes["traefik1"] = done([], 1)
    refresh.main()
    assert "stale" not in [a["id"] for a in read_result()["apps"]]


@pytest.mark.parametrize("content", [None, "", "{not json", '{"updated": 1}'])
def test_unusable_previous_file_gives_no_previous_apps(refresh, cluster, content):
    if content is not None:
        with open("launcher/apps.json", "w") as fp:
            fp.write(content)
    cluster.routes["traefik2"] = done([], 1)
    refresh.main()
    assert [a["id"] for a in read_result()["apps"]] == ["mail10-rspamd", "ghost3", "mail1", "mail1"]


def test_single_traefik_that_raises_keeps_its_previous_apps(refresh, cluster, monkeypatch):
    # runp raises instead of returning the exception when there is one task
    for key in ("traefik2", "nextcloud1"):
        monkeypatch.delitem(MODULE_NODE, key)
    old1 = app(id="old1", name="Old one", traefik="traefik1")
    write_previous([old1])
    cluster.runp_error = RuntimeError("task failed")
    refresh.main()
    assert read_result()["apps"] == [old1]
    assert read_result()["failed_nodes"] == [1]


def test_single_traefik_that_answers(refresh, cluster, monkeypatch):
    for key in ("traefik2", "nextcloud1"):
        monkeypatch.delitem(MODULE_NODE, key)
    refresh.main()
    assert [a["id"] for a in read_result()["apps"]] == ["mail10-rspamd", "ghost3", "mail1", "mail1"]


def test_no_traefik_writes_an_empty_list(refresh, cluster, monkeypatch):
    # runp is not faked to answer an empty list: the script must not call it
    for key in ("traefik1", "traefik2"):
        monkeypatch.delitem(MODULE_NODE, key)
    write_previous([app(id="old1")])
    refresh.main()
    assert read_result() == {"updated": NOW, "failed_nodes": [], "apps": []}
    assert [c[0] for c in cluster.calls] == ["run"]


def test_list_modules_failure_falls_back_to_module_ids(refresh, cluster, capsys):
    cluster.modules = done([], exit_code=1)
    refresh.main()
    apps = read_result()["apps"]
    assert [(a["name"], a["logo"]) for a in apps] == [
        ("Company Mail", ""), ("ghost.example.org", ""), ("mail1", ""), ("mail1", ""), ("nextcloud1", ""),
    ]
    assert "list-modules failed" in capsys.readouterr().err
    assert cluster.downloads == []


def test_list_modules_failure_still_serves_local_logos(refresh, cluster):
    with open("launcher/logos/nextcloud.png", "wb") as fp:
        fp.write(PNG)
    cluster.modules = done([], exit_code=1)
    refresh.main()
    logos = {a["id"]: a["logo"] for a in read_result()["apps"]}
    assert logos["nextcloud1"] == "/logos/nextcloud.png"


def test_list_modules_that_raises_changes_nothing(refresh, cluster):
    old = app(id="old1")
    write_previous([old])
    cluster.modules = RuntimeError("no answer")
    with pytest.raises(RuntimeError):
        refresh.main()
    assert read_result()["apps"] == [old]


@pytest.mark.parametrize("call", ["hgetall", "hget", "get"])
def test_redis_failure_changes_nothing(refresh, cluster, call):
    old = app(id="old1")
    write_previous([old])
    cluster.redis = FakeRedis(fail_on=call)
    with pytest.raises(ConnectionError):
        refresh.main()
    assert read_result() == {"updated": 1, "apps": [old]}
    assert not os.path.exists("launcher/apps.json.tmp")


def test_failed_logo_download_keeps_the_app(refresh, cluster, monkeypatch):
    def offline(url, timeout=None):
        raise OSError("offline")

    monkeypatch.setattr(urllib.request, "urlopen", offline)
    refresh.main()
    apps = read_result()["apps"]
    assert len(apps) == 5
    assert {a["logo"] for a in apps} == {""}
    assert os.listdir("launcher/logos") == ["mail.png.failed"]


def test_two_traefik_on_one_node_name_it_once(refresh, cluster, monkeypatch):
    monkeypatch.setitem(MODULE_NODE, "traefik2", "1")
    cluster.routes = {"traefik1": done([], 1), "traefik2": done([], 1)}
    refresh.main()
    assert read_result()["failed_nodes"] == [1]


def test_failed_nodes_are_cleared_when_all_answer(refresh, cluster):
    with open("launcher/apps.json", "w") as fp:
        json.dump({"updated": 1, "failed_nodes": [2], "apps": []}, fp)
    refresh.main()
    assert read_result()["failed_nodes"] == []
