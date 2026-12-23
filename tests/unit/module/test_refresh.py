#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

import io
import os
import urllib.request

import pytest

PNG = b"\x89PNG\r\n\x1a\nimage"
URL = "https://example.org/mail.png"


@pytest.mark.parametrize("instance,expected", [
    ("mail1", "mail1"),
    ("mail10", "mail10"),
    ("mail1-rspamd", "mail1"),
    ("mail10-rspamd", "mail10"),
    ("mail1_admin", "mail1"),
    ("mail10_admin", "mail10"),
    ("mail2", None),
    ("mail", None),
    ("mail1x", None),
    ("unknown", None),
])
def test_owner_module(refresh, instance, expected):
    assert refresh.owner_module(instance, ["mail1", "mail10"]) == expected


@pytest.mark.parametrize("instance", ["mail10", "mail10-rspamd", "mail10_admin", "mail12"])
def test_owner_module_other_number_is_not_the_same_instance(refresh, instance):
    assert refresh.owner_module(instance, ["mail1", "mail2"]) is None


def test_owner_module_longest_match(refresh):
    assert refresh.owner_module("mail1-rspamd-ui", ["mail1", "mail1-rspamd"]) == "mail1-rspamd"


def test_owner_module_without_modules(refresh):
    assert refresh.owner_module("mail1", []) is None


@pytest.mark.parametrize("url,expected", [
    ("ghcr.io/nethserver/mail:1.2.3", "mail"),
    ("ghcr.io/nethserver/mail", "mail"),
    ("ghcr.io/nethserver/mail@sha256:abcdef", "mail"),
    ("ghcr.io/nethserver/mail:1.2.3@sha256:abcdef", "mail"),
    ("localhost:5000/nethserver/mail:latest", "mail"),
    ("localhost:5000/mail", "mail"),
    ("mail:1.0", "mail"),
    ("", ""),
])
def test_image_name(refresh, url, expected):
    assert refresh.image_name(url) == expected


@pytest.mark.parametrize("path,expected", [
    ("/autodiscover/autodiscover.xml", True),
    ("/config/app.JSON", True),
    ("/static/logo.png", True),
    ("/fonts/x.woff2", True),
    ("/webmail/", False),
    ("/webmail", False),
    ("", False),
    ("/dir.png/", False),
    ("/archive.tar.gz", False),
    ("/index.html", False),
])
def test_is_asset(refresh, path, expected):
    assert refresh.is_asset(path) is expected


def fake_download(monkeypatch, data=PNG, error=None):
    calls = []

    def urlopen(url, timeout=None):
        calls.append((url, timeout))
        if error:
            raise error
        return io.BytesIO(data)

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    return calls


def test_fetch_logo_local_copy_wins(refresh, monkeypatch):
    # Even an address without HTTPS: the file is already there
    with open("launcher/logos/mail.png", "wb") as fp:
        fp.write(PNG)
    calls = fake_download(monkeypatch)
    assert refresh.fetch_logo("mail", "http://example.org/x.png") == "/logos/mail.png"
    assert calls == []


@pytest.mark.parametrize("url", ["http://example.org/mail.png", "ftp://example.org/mail.png", "file:///etc/passwd", ""])
def test_fetch_logo_refuses_without_https(refresh, monkeypatch, url):
    calls = fake_download(monkeypatch)
    assert refresh.fetch_logo("mail", url) == ""
    assert calls == []
    assert os.listdir(refresh.LOGOS_DIR) == []


def test_fetch_logo_downloads(refresh, monkeypatch):
    calls = fake_download(monkeypatch)
    assert refresh.fetch_logo("mail", URL) == "/logos/mail.png"
    assert calls == [(URL, 10)]
    assert open("launcher/logos/mail.png", "rb").read() == PNG
    assert os.listdir(refresh.LOGOS_DIR) == ["mail.png"]


def test_fetch_logo_failed_download_waits_one_day(refresh, monkeypatch, capsys):
    calls = fake_download(monkeypatch, error=OSError("offline"))
    assert refresh.fetch_logo("mail", URL) == ""
    assert len(calls) == 1
    assert os.listdir(refresh.LOGOS_DIR) == ["mail.png.failed"]
    assert "Cannot download logo" in capsys.readouterr().err
    # Same day: no new try
    assert refresh.fetch_logo("mail", URL) == ""
    assert len(calls) == 1


def test_fetch_logo_retries_after_one_day(refresh, monkeypatch):
    fake_download(monkeypatch, error=OSError("offline"))
    refresh.fetch_logo("mail", URL)
    failed = "launcher/logos/mail.png.failed"
    now = os.path.getmtime(failed)
    monkeypatch.setattr(refresh.time, "time", lambda: now + 86399)
    calls = fake_download(monkeypatch)
    assert refresh.fetch_logo("mail", URL) == ""
    assert calls == []
    monkeypatch.setattr(refresh.time, "time", lambda: now + 86401)
    assert refresh.fetch_logo("mail", URL) == "/logos/mail.png"
    assert len(calls) == 1


@pytest.mark.parametrize("image", ["../etc", "a/b", ".hidden", "", "x" * 130, "mail logo", "mail\n"])
def test_fetch_logo_unsafe_name(refresh, monkeypatch, image):
    calls = fake_download(monkeypatch)
    assert refresh.fetch_logo(image, URL) == ""
    assert calls == []
    assert os.listdir(refresh.LOGOS_DIR) == []


def test_fetch_logo_longest_safe_name(refresh, monkeypatch):
    fake_download(monkeypatch)
    image = "a" + "b" * 116
    assert refresh.fetch_logo(image, URL) == f"/logos/{image}.png"


def test_fetch_logo_not_a_png_is_not_kept(refresh, monkeypatch):
    fake_download(monkeypatch, data=b"<html>not an image</html>")
    assert refresh.fetch_logo("mail", URL) == ""
    assert not os.path.exists("launcher/logos/mail.png")


def test_fetch_logo_reads_at_most_one_mebibyte(refresh, monkeypatch):
    sizes = []

    class Response(io.BytesIO):
        def read(self, size=-1):
            sizes.append(size)
            return super().read(size)

    monkeypatch.setattr(urllib.request, "urlopen", lambda url, timeout=None: Response(PNG))
    refresh.fetch_logo("mail", URL)
    assert sizes == [1024 * 1024]
