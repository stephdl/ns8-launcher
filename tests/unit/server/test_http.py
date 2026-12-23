#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

import json
import pathlib

import pytest

STATIC = pathlib.Path(__file__).resolve().parents[3] / "launcher-app" / "static"
CLEARED = "launcher_session=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax"
WRONG = {"username": "alice", "password": "wrong"}


def session_cookie(srv, remember=False, groups=("staff",)):
    return srv.session_cookie("alice", "Alice A", list(groups), remember).split(";")[0]


def get(web, path, cookie=None, headers=None):
    headers = dict(headers or {})
    if cookie:
        headers["Cookie"] = cookie
    return web.request("GET", path, headers=headers)


def login(web, body, headers=None):
    raw = body if isinstance(body, (str, bytes)) else json.dumps(body)
    return web.request("POST", "/api/login", body=raw, headers=headers)


def raw_request(method, path, headers, body=b""):
    lines = [f"{method} {path} HTTP/1.1", "Host: launcher"] + [f"{k}: {v}" for k, v in headers.items()]
    return ("\r\n".join(lines) + "\r\n\r\n").encode() + body


def write_apps(srv):
    with open(f"{srv.DATA_DIR}/apps.json", "w") as fp:
        json.dump({"apps": [{"id": "a", "name": "A", "host": "a.example.org", "url": "https://a.example.org/"}]}, fp)


@pytest.fixture
def people(directory):
    directory.add_user("alice", "alice-pw", display_name="Alice A")
    directory.add_group("dev", ["alice"])
    return directory


def test_apps_need_a_session(srv, web):
    answer = get(web, "/api/apps")
    assert answer.status == 401
    assert json.loads(answer.body) == {"error": "login_required"}


def test_apps_with_a_session(srv, web):
    write_apps(srv)
    answer = get(web, "/api/apps", session_cookie(srv))
    assert answer.status == 200
    assert [a["name"] for a in json.loads(answer.body)["apps"]] == ["A"]


def test_apps_with_an_expired_session(srv, web, clock):
    cookie = session_cookie(srv)
    clock.now += 8 * 3600 + 1
    assert get(web, "/api/apps", cookie).status == 401


def test_apps_with_a_changed_cookie(srv, web):
    cookie = session_cookie(srv)
    changed = cookie[:-1] + ("0" if cookie[-1] != "0" else "1")
    assert get(web, "/api/apps", changed).status == 401


def test_public_mode_needs_no_session(srv, web, monkeypatch):
    monkeypatch.setattr(srv, "AUTH_MODE", "public")
    write_apps(srv)
    answer = get(web, "/api/apps")
    assert answer.status == 200
    assert [a["name"] for a in json.loads(answer.body)["apps"]] == ["A"]


def test_public_mode_does_not_look_up_a_leftover_cookie(srv, web, clock, people, monkeypatch):
    monkeypatch.setattr(srv, "AUTH_MODE", "public")
    cookie = session_cookie(srv, remember=True)
    clock.now += 2 * 3600
    assert get(web, "/api/apps", cookie).status == 200
    assert people.calls == []


def test_good_login(srv, web, people):
    answer = login(web, {"username": "alice", "password": "alice-pw"})
    assert answer.status == 200
    assert json.loads(answer.body) == {"name": "alice", "display_name": "Alice A"}
    cookie = answer.headers["Set-Cookie"]
    assert cookie.startswith("launcher_session=")
    assert "Max-Age" not in cookie
    value = cookie.split(";")[0].split("=", 1)[1]
    assert srv.read_session(value)["g"] == ["dev"]
    assert srv.read_session(value)["r"] is False


def test_login_that_is_remembered(srv, web, people):
    answer = login(web, {"username": "alice", "password": "alice-pw", "remember": True})
    assert "; Max-Age=604800; " in answer.headers["Set-Cookie"]
    value = answer.headers["Set-Cookie"].split(";")[0].split("=", 1)[1]
    assert srv.read_session(value)["r"] is True


def test_only_true_is_remember(srv, web, people):
    answer = login(web, {"username": "alice", "password": "alice-pw", "remember": "yes"})
    assert answer.status == 200
    assert "Max-Age" not in answer.headers["Set-Cookie"]


def test_cookie_of_a_login_opens_the_apps(srv, web, people):
    write_apps(srv)
    answer = login(web, {"username": "alice", "password": "alice-pw"})
    cookie = answer.headers["Set-Cookie"].split(";")[0]
    assert get(web, "/api/apps", cookie).status == 200


def test_good_login_forgets_the_failures(srv, web, people):
    for _ in range(5):
        srv.record_failure("127.0.0.1")
    login(web, {"username": "alice", "password": "alice-pw"})
    assert srv.failures == {}


@pytest.mark.parametrize("body", [
    "not json", "", "[]", '"text"', "null", '{"username": "alice"}', '{"password": "x"}',
    '{"username": 1, "password": "x"}', '{"username": "alice", "password": null}',
])
def test_bad_login_body(srv, web, people, body):
    answer = login(web, body)
    assert answer.status == 400
    assert json.loads(answer.body) == {"error": "bad_request"}
    # A malformed request is not a failed password
    assert srv.failures == {}
    assert people.calls == []


def test_wrong_password(srv, web, people):
    answer = login(web, WRONG)
    assert answer.status == 401
    assert json.loads(answer.body) == {"error": "invalid_credentials"}
    assert "Set-Cookie" not in answer.headers
    assert list(srv.failures) == ["127.0.0.1"]


def test_empty_password(srv, web, people):
    assert login(web, {"username": "alice", "password": ""}).status == 401
    assert people.calls == []


def test_unknown_user(srv, web, people):
    assert login(web, {"username": "nobody", "password": "x"}).status == 401


def test_locked_account(srv, web, directory):
    directory.add_user("alice", "alice-pw", locked=True)
    assert login(web, {"username": "alice", "password": "alice-pw"}).status == 401


def test_the_eleventh_failure_is_refused(srv, web, people):
    for _ in range(10):
        assert login(web, WRONG).status == 401
    answer = login(web, WRONG)
    assert answer.status == 429
    assert answer.headers["Retry-After"] == "900"
    assert json.loads(answer.body) == {"error": "too_many_attempts"}


def test_blocked_address_is_refused_even_with_the_good_password(srv, web, people):
    for _ in range(10):
        login(web, WRONG)
    asked = len(people.calls)
    assert login(web, {"username": "alice", "password": "alice-pw"}).status == 429
    # A body that is not valid gets the same answer, and no directory call
    assert login(web, "not json").status == 429
    assert len(people.calls) == asked


def test_block_is_for_one_address(srv, web, people):
    for _ in range(10):
        login(web, WRONG)
    assert login(web, WRONG, {"X-Real-Ip": "203.0.113.9"}).status == 401


def test_block_ends_with_the_window(srv, web, people, clock):
    for _ in range(10):
        login(web, WRONG)
    clock.now += 899
    assert login(web, WRONG).status == 429
    clock.now += 1
    assert login(web, {"username": "alice", "password": "alice-pw"}).status == 200


def test_directory_down(srv, web, people):
    people.down = True
    answer = login(web, {"username": "alice", "password": "alice-pw"})
    assert answer.status == 503
    assert json.loads(answer.body) == {"error": "ldap_unavailable"}
    assert "Set-Cookie" not in answer.headers
    # Not the fault of the visitor: no failure is counted
    assert srv.failures == {}


def test_directory_lost_after_the_lookup(srv, web, people):
    people.down_after = 1
    answer = login(web, {"username": "alice", "password": "alice-pw"})
    assert answer.status == 503
    assert "Set-Cookie" not in answer.headers
    assert srv.failures == {}


def test_login_does_not_exist_in_public_mode(srv, web, monkeypatch):
    monkeypatch.setattr(srv, "AUTH_MODE", "public")
    answer = login(web, WRONG)
    assert answer.status == 404
    assert json.loads(answer.body) == {"error": "not_found"}


def test_logout_clears_the_cookie(srv, web):
    answer = web.request("POST", "/api/logout")
    assert answer.status == 204
    assert answer.headers["Set-Cookie"] == CLEARED
    assert answer.body == b""


def test_logout_with_a_session(srv, web):
    answer = web.request("POST", "/api/logout", headers={"Cookie": session_cookie(srv)})
    assert answer.status == 204
    assert answer.headers["Set-Cookie"] == CLEARED


def test_unknown_post(srv, web):
    assert web.request("POST", "/api/other", body="{}").status == 404


def test_body_of_the_limit_is_read(srv, web, people):
    # Exactly 4096 bytes of valid JSON
    prefix = '{"username": "alice", "password": "wrong", "pad": "'
    body = prefix + "a" * (4096 - len(prefix) - 2) + '"}'
    assert len(body) == 4096
    assert login(web, body).status == 401


def test_body_too_long_closes_the_connection(srv, web):
    # The rest of a body that is not read would be taken for the next request
    smuggled = raw_request("GET", "/api/config", {})
    body = smuggled + b" " * (4097 - len(smuggled))
    answered, closed = web.raw(raw_request("POST", "/api/login", {"Content-Length": "4097"}, body))
    assert closed
    assert answered.count(b"HTTP/1.1 ") == 1
    assert answered.startswith(b"HTTP/1.1 400 ")


def test_get_with_a_body_too_long_closes_the_connection(srv, web):
    smuggled = raw_request("GET", "/api/config", {})
    body = smuggled + b" " * (4097 - len(smuggled))
    answered, closed = web.raw(raw_request("GET", "/api/config", {"Content-Length": "4097"}, body))
    assert closed
    assert answered.count(b"HTTP/1.1 ") == 1


@pytest.mark.parametrize("length", ["abc", "-1", "1.5"])
def test_bad_length_closes_the_connection(srv, web, length):
    answered, closed = web.raw(raw_request("POST", "/api/login", {"Content-Length": length}))
    assert closed
    assert answered.startswith(b"HTTP/1.1 400 ")


def test_chunked_body_closes_the_connection(srv, web):
    smuggled = raw_request("GET", "/api/config", {})
    chunked = f"{len(smuggled):x}\r\n".encode() + smuggled + b"\r\n0\r\n\r\n"
    answered, closed = web.raw(raw_request("POST", "/api/login", {"Transfer-Encoding": "chunked"}, chunked))
    assert closed
    assert answered.count(b"HTTP/1.1 ") == 1
    assert answered.startswith(b"HTTP/1.1 400 ")


def test_a_good_request_keeps_the_connection(srv, web):
    twice = raw_request("GET", "/api/config", {}) + raw_request("GET", "/api/config", {"Connection": "close"})
    answered, closed = web.raw(twice)
    assert closed
    assert answered.count(b"HTTP/1.1 200 ") == 2


def failed_address(srv, web, headers):
    srv.failures.clear()
    # An empty password is refused before any directory call
    login(web, {"username": "alice", "password": ""}, headers)
    return list(srv.failures)


@pytest.mark.parametrize("headers, expected", [
    ({}, "127.0.0.1"),
    ({"X-Real-Ip": "203.0.113.7"}, "203.0.113.7"),
    # X-Real-Ip comes first
    ({"X-Real-Ip": "203.0.113.7", "X-Forwarded-For": "198.51.100.1"}, "203.0.113.7"),
    ({"X-Forwarded-For": "203.0.113.5"}, "203.0.113.5"),
    # The proxy adds the address it saw at the end of the list
    ({"X-Forwarded-For": "198.51.100.1, 203.0.113.9"}, "203.0.113.9"),
    ({"X-Forwarded-For": " 192.0.2.1 ,  198.51.100.1 , 203.0.113.3 "}, "203.0.113.3"),
    ({"X-Real-Ip": "   ", "X-Forwarded-For": "198.51.100.1, 203.0.113.9"}, "203.0.113.9"),
    ({"X-Real-Ip": "", "X-Forwarded-For": ""}, "127.0.0.1"),
])
def test_client_address(srv, web, headers, expected):
    assert failed_address(srv, web, headers) == [expected]


def test_cookie_with_a_json_value_before_ours(srv, web):
    cookie = 'prefs={"a":1,"b":[2,3]}; ' + session_cookie(srv)
    assert get(web, "/api/apps", cookie).status == 200


def test_stale_cookie_before_ours(srv, web):
    cookie = "launcher_session=stale.value; " + session_cookie(srv)
    assert get(web, "/api/apps", cookie).status == 200


def test_stale_cookie_after_ours(srv, web):
    cookie = session_cookie(srv) + "; launcher_session=stale.value"
    assert get(web, "/api/apps", cookie).status == 200


def test_ours_in_the_second_cookie_header(srv, web):
    request = raw_request("GET", "/api/apps", {"Cookie": "launcher_session=stale.value"})
    request = request.replace(b"\r\n\r\n", f"\r\nCookie: {session_cookie(srv)}\r\n\r\n".encode(), 1)
    assert web.raw(request.replace(b"Host: launcher", b"Connection: close\r\nHost: launcher"))[0].startswith(b"HTTP/1.1 200 ")


def test_quoted_cookie_value(srv, web):
    name, value = session_cookie(srv).split("=", 1)
    assert get(web, "/api/apps", f'{name}="{value}"').status == 200


def test_cookie_with_a_similar_name(srv, web):
    assert get(web, "/api/apps", "x" + session_cookie(srv)).status == 401


def test_only_a_stale_cookie(srv, web):
    assert get(web, "/api/apps", "launcher_session=stale.value").status == 401


@pytest.mark.parametrize("path, folder, content_type", [
    ("/static/app.js", STATIC, "text/javascript; charset=utf-8"),
    ("/static/style.css", STATIC, "text/css; charset=utf-8"),
    ("/static/ns8-logo.png", STATIC, "image/png"),
    ("/i18n/en.json", STATIC / "i18n", "application/json; charset=utf-8"),
    ("/static/app.js?v=3", STATIC, "text/javascript; charset=utf-8"),
])
def test_static_files(web, path, folder, content_type):
    answer = get(web, path)
    assert answer.status == 200
    assert answer.headers["Content-Type"] == content_type
    assert answer.body == (folder / path.split("?")[0].rsplit("/", 1)[1]).read_bytes()


def test_index(web):
    answer = get(web, "/")
    assert answer.status == 200
    assert answer.headers["Content-Type"] == "text/html; charset=utf-8"
    assert answer.body == (STATIC / "index.html").read_bytes()


def test_head_has_no_body(web):
    answer = web.request("HEAD", "/")
    assert answer.status == 200
    assert answer.body == b""
    assert answer.headers["Content-Length"] == str(len((STATIC / "index.html").read_bytes()))


def test_logo_files_come_from_the_data_directory(srv, web):
    (pathlib.Path(srv.DATA_DIR) / "logos").mkdir()
    (pathlib.Path(srv.DATA_DIR) / "logos" / "nc.svg").write_bytes(b"<svg/>")
    answer = get(web, "/logos/nc.svg")
    assert answer.status == 200
    assert answer.headers["Content-Type"] == "image/svg+xml"
    assert answer.body == b"<svg/>"


def test_default_brand_logo(web):
    answer = get(web, "/brand/logo")
    assert answer.headers["Content-Type"] == "image/png"
    assert answer.body == (STATIC / "ns8-logo.png").read_bytes()


def test_custom_brand_logo_comes_first(srv, web):
    brand = pathlib.Path(srv.DATA_DIR) / "brand"
    brand.mkdir()
    (brand / "logo.jpg").write_bytes(b"jpg")
    assert get(web, "/brand/logo").body == b"jpg"
    (brand / "logo.png").write_bytes(b"png")
    assert get(web, "/brand/logo").body == b"png"


@pytest.mark.parametrize("path", [
    "/static/../server.py", "/static/%2e%2e/server.py", "/static/..%2fserver.py", "/i18n/../app.js",
    "/logos/../apps.json", "/logos/..", "/static/..", "/static/", "/static/a/b", "/static/.hidden",
    "/static/missing.js", "/static/app.js/", "/other/app.js", "/etc/passwd", "/api/unknown", "/api/apps/x",
])
def test_path_outside_the_folders_is_not_found(srv, web, path):
    (pathlib.Path(srv.DATA_DIR) / "apps.json").write_text("{}")
    answer = get(web, path)
    assert answer.status == 404
    assert json.loads(answer.body) == {"error": "not_found"}


def test_file_of_an_unknown_type_is_not_found(srv, web):
    (pathlib.Path(srv.DATA_DIR) / "logos").mkdir()
    (pathlib.Path(srv.DATA_DIR) / "logos" / "notes.txt").write_text("text")
    assert get(web, "/logos/notes.txt").status == 404


def test_hidden_file_is_not_served(srv, web):
    (pathlib.Path(srv.DATA_DIR) / "logos").mkdir()
    (pathlib.Path(srv.DATA_DIR) / "logos" / ".secret.png").write_bytes(b"png")
    assert get(web, "/logos/.secret.png").status == 404
