#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

import json

import pytest


def write(srv, name, content):
    with open(f"{srv.DATA_DIR}/{name}", "w") as fp:
        fp.write(content if isinstance(content, str) else json.dumps(content))


def app(app_id, **extra):
    return {"id": app_id, "name": app_id.title(), "host": f"{app_id}.example.org",
            "url": f"https://{app_id}.example.org/", **extra}


def names(result):
    return [a["name"] for a in result["apps"]]


def session(*groups):
    return {"u": "alice", "g": list(groups)}


def test_discovered_app_is_shown(srv):
    write(srv, "apps.json", {"apps": [app("nextcloud", logo="nc.png")]})
    assert srv.visible_apps(session()) == {"categories": [], "apps": [{
        "name": "Nextcloud", "host": "nextcloud.example.org", "url": "https://nextcloud.example.org/",
        "logo": "nc.png", "category": "", "external": False,
    }]}


def test_missing_logo_is_empty(srv):
    write(srv, "apps.json", {"apps": [app("a")]})
    assert srv.visible_apps(session())["apps"][0]["logo"] == ""


def test_hidden_by_default(srv):
    write(srv, "apps.json", {"apps": [app("a", default_hidden=True), app("b")]})
    assert names(srv.visible_apps(session())) == ["B"]


def test_shown_by_override(srv):
    write(srv, "apps.json", {"apps": [app("a", default_hidden=True)]})
    write(srv, "settings.json", {"apps": {"a": {"hidden": False}}})
    assert names(srv.visible_apps(session())) == ["A"]


def test_hidden_by_override(srv):
    write(srv, "apps.json", {"apps": [app("a"), app("b")]})
    write(srv, "settings.json", {"apps": {"a": {"hidden": True}}})
    assert names(srv.visible_apps(session())) == ["B"]


def test_new_name(srv):
    write(srv, "apps.json", {"apps": [app("a")]})
    write(srv, "settings.json", {"apps": {"a": {"name": "Files"}}})
    assert names(srv.visible_apps(session())) == ["Files"]


def test_empty_new_name_keeps_the_original(srv):
    write(srv, "apps.json", {"apps": [app("a")]})
    write(srv, "settings.json", {"apps": {"a": {"name": ""}}})
    assert names(srv.visible_apps(session())) == ["A"]


def test_category_and_category_list(srv):
    write(srv, "apps.json", {"apps": [app("a")]})
    write(srv, "settings.json", {"categories": ["Work"], "apps": {"a": {"category": "Work"}}})
    result = srv.visible_apps(session())
    assert result["categories"] == ["Work"]
    assert result["apps"][0]["category"] == "Work"


def test_override_of_an_unknown_app_is_ignored(srv):
    write(srv, "apps.json", {"apps": [app("a")]})
    write(srv, "settings.json", {"apps": {"gone": {"hidden": False}}})
    assert names(srv.visible_apps(session())) == ["A"]


def test_group_match_shows_the_app(srv):
    write(srv, "apps.json", {"apps": [app("a")]})
    write(srv, "settings.json", {"apps": {"a": {"groups": ["staff", "dev"]}}})
    assert names(srv.visible_apps(session("dev", "other"))) == ["A"]


def test_no_group_match_hides_the_app(srv):
    write(srv, "apps.json", {"apps": [app("a")]})
    write(srv, "settings.json", {"apps": {"a": {"groups": ["staff"]}}})
    assert names(srv.visible_apps(session("other"))) == []
    assert names(srv.visible_apps(session())) == []


def test_no_session_sees_only_apps_without_groups(srv):
    write(srv, "apps.json", {"apps": [app("a"), app("b")]})
    write(srv, "settings.json", {"apps": {"b": {"groups": ["staff"]}}})
    assert names(srv.visible_apps(None)) == ["A"]


def test_empty_group_list_is_open_to_all(srv):
    write(srv, "apps.json", {"apps": [app("a")]})
    write(srv, "settings.json", {"apps": {"a": {"groups": []}}})
    assert names(srv.visible_apps(session("other"))) == ["A"]


def test_groups_are_ignored_in_public_mode(srv, monkeypatch):
    monkeypatch.setattr(srv, "AUTH_MODE", "public")
    write(srv, "apps.json", {"apps": [app("a")]})
    write(srv, "settings.json", {"apps": {"a": {"groups": ["staff"]}},
                                 "links": [{"name": "L", "url": "https://l.example.org", "groups": ["staff"]}]})
    assert names(srv.visible_apps(None)) == ["A", "L"]


def test_hidden_app_stays_hidden_in_public_mode(srv, monkeypatch):
    monkeypatch.setattr(srv, "AUTH_MODE", "public")
    write(srv, "apps.json", {"apps": [app("a")]})
    write(srv, "settings.json", {"apps": {"a": {"hidden": True}}})
    assert names(srv.visible_apps(None)) == []


def test_link(srv):
    write(srv, "settings.json", {"links": [{"name": "Docs", "url": "https://docs.example.org/guide/1", "category": "Help"}]})
    assert srv.visible_apps(session())["apps"] == [{
        "name": "Docs", "host": "docs.example.org", "url": "https://docs.example.org/guide/1",
        "logo": "", "category": "Help", "external": True,
    }]


def test_link_host(srv):
    write(srv, "settings.json", {"links": [
        {"name": "A", "url": "http://a.example.org:8080/x"},
        {"name": "B", "url": "https://b.example.org"},
        {"name": "C", "url": "c.example.org/path"},
    ]})
    assert [a["host"] for a in srv.visible_apps(session())["apps"]] == [
        "a.example.org:8080", "b.example.org", "c.example.org"]


def test_link_with_groups(srv):
    write(srv, "settings.json", {"links": [
        {"name": "Open", "url": "https://o.example.org"},
        {"name": "Staff", "url": "https://s.example.org", "groups": ["staff"]},
    ]})
    assert names(srv.visible_apps(session("staff"))) == ["Open", "Staff"]
    assert names(srv.visible_apps(session("other"))) == ["Open"]
    assert names(srv.visible_apps(None)) == ["Open"]


def test_apps_come_before_links(srv):
    write(srv, "apps.json", {"apps": [app("a")]})
    write(srv, "settings.json", {"links": [{"name": "L", "url": "https://l.example.org"}]})
    assert names(srv.visible_apps(session())) == ["A", "L"]


def test_no_files(srv):
    assert srv.visible_apps(session()) == {"categories": [], "apps": []}


@pytest.mark.parametrize("content", ["", "{not json", "[]x"])
def test_broken_files(srv, content):
    write(srv, "apps.json", content)
    write(srv, "settings.json", content)
    assert srv.visible_apps(session()) == {"categories": [], "apps": []}
