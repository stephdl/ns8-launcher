#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

import json

import pytest

NOW = 1_700_000_000
SERVICE = ("cn=svc,dc=example,dc=org", "svc-password")
CLEARED = "launcher_session=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax"


@pytest.fixture
def people(srv, directory):
    directory.add_user("alice", "alice-pw", display_name="Alice A")
    directory.add_group("staff", ["alice"])
    directory.add_group("dev", ["alice"])
    # One app for everybody and one for the dev group
    with open(f"{srv.DATA_DIR}/apps.json", "w") as fp:
        json.dump({"apps": [
            {"id": "open", "name": "Open", "host": "o.example.org", "url": "https://o.example.org/"},
            {"id": "devapp", "name": "Dev", "host": "d.example.org", "url": "https://d.example.org/"},
        ]}, fp)
    with open(f"{srv.DATA_DIR}/settings.json", "w") as fp:
        json.dump({"apps": {"devapp": {"groups": ["dev"]}}}, fp)
    return directory


def remembered(srv, groups=("dev", "staff")):
    return srv.session_cookie("alice", "Alice A", list(groups), True).split(";")[0]


def apps(web, cookie):
    return web.request("GET", "/api/apps", headers={"Cookie": cookie})


def names(answer):
    return [a["name"] for a in json.loads(answer.body)["apps"]]


def renewed(srv, answer):
    value = answer.headers["Set-Cookie"].split(";")[0].split("=", 1)[1]
    return srv.read_session(value)


def test_young_session_is_not_checked(srv, web, clock, people):
    cookie = remembered(srv)
    clock.now = NOW + 3599
    answer = apps(web, cookie)
    assert answer.status == 200
    assert "Set-Cookie" not in answer.headers
    assert people.calls == []


def test_one_hour_old_session_is_checked(srv, web, clock, people):
    cookie = remembered(srv)
    clock.now = NOW + 3600
    answer = apps(web, cookie)
    assert answer.status == 200
    assert people.calls == [SERVICE]
    assert "Set-Cookie" in answer.headers


def test_session_is_renewed_with_its_new_groups(srv, web, clock, people):
    cookie = remembered(srv, groups=["staff"])
    assert names(apps(web, cookie)) == ["Open"]
    people.set_attribute("alice", "displayName", "Alice B")
    clock.now = NOW + 3601
    answer = apps(web, cookie)
    assert names(answer) == ["Open", "Dev"]
    assert renewed(srv, answer) == {
        "u": "alice", "n": "Alice B", "g": ["dev", "staff"], "r": True,
        "c": NOW + 3601, "e": NOW + 3601 + 7 * 24 * 3600,
    }
    assert "; Max-Age=604800; " in answer.headers["Set-Cookie"]


def test_session_loses_a_group_that_was_removed(srv, web, clock, people):
    cookie = remembered(srv)
    assert names(apps(web, cookie)) == ["Open", "Dev"]
    people.delete_group("dev")
    clock.now = NOW + 3601
    answer = apps(web, cookie)
    assert names(answer) == ["Open"]
    assert renewed(srv, answer)["g"] == ["staff"]


def test_renewed_cookie_is_checked_again_after_another_hour(srv, web, clock, people):
    old = remembered(srv)
    clock.now = NOW + 3601
    cookie = apps(web, old).headers["Set-Cookie"].split(";")[0]
    assert len(people.calls) == 1
    clock.now = NOW + 3601 + 3599
    assert "Set-Cookie" not in apps(web, cookie).headers
    assert len(people.calls) == 1
    clock.now = NOW + 3601 + 3600
    assert "Set-Cookie" in apps(web, cookie).headers
    assert len(people.calls) == 2


def test_locked_account_is_closed(srv, web, clock, people):
    cookie = remembered(srv)
    people.set_attribute("alice", "pwdAccountLockedTime", "20260101000000Z")
    clock.now = NOW + 3601
    answer = apps(web, cookie)
    assert answer.status == 401
    assert answer.headers["Set-Cookie"] == CLEARED


def test_removed_account_is_closed(srv, web, clock, people):
    cookie = remembered(srv)
    people.delete_user("alice")
    clock.now = NOW + 3601
    answer = apps(web, cookie)
    assert answer.status == 401
    assert answer.headers["Set-Cookie"] == CLEARED


def test_locked_account_is_shown_as_logged_out_by_the_config(srv, web, clock, people):
    cookie = remembered(srv)
    people.set_attribute("alice", "pwdAccountLockedTime", "20260101000000Z")
    clock.now = NOW + 3601
    answer = web.request("GET", "/api/config", headers={"Cookie": cookie})
    assert json.loads(answer.body)["user"] is None
    assert answer.headers["Set-Cookie"] == CLEARED


def test_locked_account_stays_in_during_the_first_hour(srv, web, clock, people):
    cookie = remembered(srv)
    people.set_attribute("alice", "pwdAccountLockedTime", "20260101000000Z")
    clock.now = NOW + 3599
    assert apps(web, cookie).status == 200


def test_session_is_kept_when_the_directory_is_down(srv, web, clock, people):
    cookie = remembered(srv)
    people.down = True
    clock.now = NOW + 3601
    answer = apps(web, cookie)
    assert answer.status == 200
    assert names(answer) == ["Open", "Dev"]
    assert "Set-Cookie" not in answer.headers
    assert len(people.calls) == 1
    # Tried again at the next visit, and renewed once the directory is back
    people.down = False
    answer = apps(web, cookie)
    assert len(people.calls) == 2
    assert "Set-Cookie" in answer.headers


def test_session_is_kept_when_the_service_password_is_refused(srv, web, clock, people, monkeypatch):
    cookie = remembered(srv)
    monkeypatch.setattr(srv, "LDAP_BIND_PASSWORD", "wrong")
    clock.now = NOW + 3601
    assert apps(web, cookie).status == 200


def test_session_that_is_not_remembered_is_never_checked(srv, web, clock, people):
    cookie = srv.session_cookie("alice", "Alice A", ["dev"], False).split(";")[0]
    people.set_attribute("alice", "pwdAccountLockedTime", "20260101000000Z")
    clock.now = NOW + 7 * 3600
    answer = apps(web, cookie)
    assert answer.status == 200
    assert "Set-Cookie" not in answer.headers
    assert people.calls == []


def test_remembered_session_after_its_end_is_refused_without_a_check(srv, web, clock, people):
    cookie = remembered(srv)
    clock.now = NOW + 7 * 24 * 3600 + 1
    assert apps(web, cookie).status == 401
    assert people.calls == []
