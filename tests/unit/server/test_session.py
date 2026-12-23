#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

import base64
import hashlib
import hmac
import json

NOW = 1_700_000_000
# The secret of the srv fixture
SECRET = b"test-secret"


def signature(data, key=SECRET):
    return hmac.new(key, data.encode(), hashlib.sha256).hexdigest()


def forge(payload, key=SECRET):
    """A cookie value with a correct signature, built without make_session or sign."""
    data = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    return data + "." + signature(data, key)


def test_valid_session(srv, clock):
    value = srv.make_session("alice", "Alice A", ["staff", "dev"], False)
    assert srv.read_session(value) == {
        "u": "alice", "n": "Alice A", "g": ["staff", "dev"], "r": False, "c": NOW, "e": NOW + 8 * 3600,
    }


def test_remembered_session_lasts_seven_days(srv, clock):
    session = srv.read_session(srv.make_session("alice", "Alice A", [], True))
    assert session["r"] is True
    assert session["e"] == NOW + 7 * 24 * 3600


def test_expired_session(srv, clock):
    value = srv.make_session("alice", "Alice A", [], False)
    clock.now = NOW + 8 * 3600 + 1
    assert srv.read_session(value) is None


def test_last_second_of_a_session(srv, clock):
    value = srv.make_session("alice", "Alice A", [], False)
    clock.now = NOW + 8 * 3600
    assert srv.read_session(value) is not None


def test_expired_remembered_session(srv, clock):
    value = srv.make_session("alice", "Alice A", [], True)
    clock.now = NOW + 7 * 24 * 3600 + 1
    assert srv.read_session(value) is None


def test_session_without_expiry(srv, clock):
    assert srv.read_session(forge({"u": "alice", "g": []})) is None


def test_changed_payload(srv, clock):
    value = srv.make_session("alice", "Alice A", ["staff"], False)
    signature = value.rsplit(".", 1)[1]
    evil = base64.urlsafe_b64encode(json.dumps(
        {"u": "alice", "n": "Alice A", "g": ["admins"], "r": False, "c": NOW, "e": NOW + 8 * 3600}
    ).encode()).decode().rstrip("=")
    assert srv.read_session(evil + "." + signature) is None


def test_changed_signature(srv, clock):
    value = srv.make_session("alice", "Alice A", [], False)
    data, signature = value.rsplit(".", 1)
    flipped = ("0" if signature[0] != "0" else "1") + signature[1:]
    assert srv.read_session(data + "." + flipped) is None
    assert srv.read_session(data + "." + signature[:-1]) is None
    assert srv.read_session(data + ".") is None


def test_signed_with_another_secret(srv, clock, monkeypatch):
    value = srv.make_session("alice", "Alice A", ["staff"], False)
    monkeypatch.setattr(srv, "SESSION_SECRET", b"another-secret")
    assert srv.read_session(value) is None


def test_no_secret_accepts_nothing(srv, clock, monkeypatch):
    value = srv.make_session("alice", "Alice A", [], False)
    monkeypatch.setattr(srv, "SESSION_SECRET", b"")
    assert srv.read_session(value) is None
    # Even a value signed with an empty key is refused
    assert srv.read_session(forge({"u": "alice", "e": NOW + 60}, key=b"")) is None


def test_empty_and_malformed_text(srv):
    assert srv.read_session("") is None
    assert srv.read_session(None) is None
    assert srv.read_session("nodot") is None
    assert srv.read_session(".") is None
    assert srv.read_session("abc.def") is None


def test_signed_text_that_is_not_json(srv):
    data = base64.urlsafe_b64encode(b"not json").decode().rstrip("=")
    assert srv.read_session(data + "." + signature(data)) is None


def test_cookie_without_remember(srv, clock):
    cookie = srv.session_cookie("alice", "Alice A", [], False)
    assert cookie.startswith("launcher_session=")
    # No Max-Age: the cookie dies with the browser
    assert "Max-Age" not in cookie
    assert cookie.endswith("; Path=/; HttpOnly; Secure; SameSite=Lax")


def test_cookie_with_remember(srv, clock):
    cookie = srv.session_cookie("alice", "Alice A", [], True)
    assert "; Max-Age=604800; " in cookie
    assert cookie.endswith("HttpOnly; Secure; SameSite=Lax")


def test_cookie_value_reads_back(srv, clock):
    cookie = srv.session_cookie("alice", "Alice A", ["staff"], True)
    value = cookie.split(";")[0].split("=", 1)[1]
    assert srv.read_session(value)["g"] == ["staff"]
