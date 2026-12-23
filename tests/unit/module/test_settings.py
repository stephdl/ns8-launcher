#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

import base64
import io
import json
import os
import runpy
import sys

import pytest

from conftest import ROOT

SCRIPT = str(ROOT / "imageroot/actions/set-settings/20write")
PNG = b"\x89PNG\r\n\x1a\nimage"
JPEG = b"\xff\xd8\xff\xe0jpeg"
SETTINGS = {"welcome": "Hello", "support": {}, "categories": ["Mail"], "apps": {}, "links": []}
LIMIT = 512 * 1024


def b64(data):
    return base64.b64encode(data).decode()


@pytest.fixture
def action(state, monkeypatch, capsys):
    """Run the action with this input. Returns the exit code, the JSON on stdout and the status set."""
    statuses = []
    monkeypatch.setattr(sys.modules["agent"], "set_status", statuses.append, raising=False)

    def run(**fields):
        monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(dict(SETTINGS, **fields))))
        code = 0
        try:
            runpy.run_path(SCRIPT, run_name="__main__")
        except SystemExit as ex:
            code = ex.code
        out = capsys.readouterr().out
        return code, json.loads(out) if out else None, statuses

    return run


def files():
    found = []
    for root, _, names in os.walk("launcher"):
        found += [os.path.join(root, name) for name in names]
    return sorted(found)


def saved_settings():
    with open("launcher/settings.json") as fp:
        return json.load(fp)


def put(name, data):
    os.makedirs("launcher/brand", exist_ok=True)
    with open("launcher/brand/" + name, "wb") as fp:
        fp.write(data)


def read(name):
    with open("launcher/brand/" + name, "rb") as fp:
        return fp.read()


def test_settings_without_logo(action):
    assert action() == (0, None, [])
    assert saved_settings() == SETTINGS
    assert files() == ["launcher/settings.json"]


def test_png_logo(action):
    assert action(logo=b64(PNG)) == (0, None, [])
    assert read("logo.png") == PNG
    # The logo is a file of its own, not a field of the settings
    assert saved_settings() == SETTINGS
    assert files() == ["launcher/brand/logo.png", "launcher/settings.json"]


def test_jpeg_logo(action):
    assert action(logo=b64(JPEG))[0] == 0
    assert read("logo.jpg") == JPEG
    assert files() == ["launcher/brand/logo.jpg", "launcher/settings.json"]


def test_png_replaces_jpeg(action):
    put("logo.jpg", JPEG)
    action(logo=b64(PNG))
    assert files() == ["launcher/brand/logo.png", "launcher/settings.json"]


def test_jpeg_replaces_png(action):
    put("logo.png", PNG)
    action(logo=b64(JPEG))
    assert files() == ["launcher/brand/logo.jpg", "launcher/settings.json"]


def test_empty_text_removes_the_logo(action):
    put("logo.png", PNG)
    put("logo.jpg", JPEG)
    assert action(logo="")[0] == 0
    assert files() == ["launcher/settings.json"]


def test_empty_text_without_logo(action):
    assert action(logo="")[0] == 0
    assert files() == ["launcher/settings.json"]


def test_no_logo_field_keeps_the_logo(action):
    put("logo.png", PNG)
    action(welcome="Changed")
    assert read("logo.png") == PNG
    assert saved_settings()["welcome"] == "Changed"


def test_settings_replace_the_old_ones(action):
    action(welcome="One", categories=["A", "B"])
    action(welcome="Two", categories=[])
    assert saved_settings() == dict(SETTINGS, welcome="Two", categories=[])


def test_logo_at_the_limit(action):
    image = PNG + b"x" * (LIMIT - len(PNG))
    assert len(image) == LIMIT
    assert action(logo=b64(image))[0] == 0
    assert read("logo.png") == image


def refused(action, logo):
    # An old logo and old settings must survive a refused request
    put("logo.png", PNG)
    os.makedirs("launcher", exist_ok=True)
    with open("launcher/settings.json", "w") as fp:
        json.dump({"welcome": "Old"}, fp)
    before = {path: open(path, "rb").read() for path in files()}
    code, out, statuses = action(welcome="New", logo=logo)
    assert code == 2
    assert out == [{"field": "logo", "parameter": "logo", "value": "", "error": "logo_invalid"}]
    assert statuses == ["validation-failed"]
    assert {path: open(path, "rb").read() for path in files()} == before


@pytest.mark.parametrize("data", [
    pytest.param(PNG + b"x" * (LIMIT - len(PNG) + 1), id="one byte over the limit"),
    pytest.param(JPEG + b"x" * LIMIT, id="big jpeg"),
    pytest.param(b"GIF89a" + b"x" * 20, id="gif"),
    pytest.param(b"<svg xmlns='http://www.w3.org/2000/svg'/>", id="svg"),
    pytest.param(b"RIFF\x00\x00\x00\x00WEBPVP8 ", id="webp"),
    pytest.param(b"hello", id="text"),
    pytest.param(b"x" + PNG, id="png signature not at the start"),
])
def test_refused_format_or_size(action, data):
    refused(action, b64(data))


@pytest.mark.parametrize("logo", ["not base64!", "iVBOR", b64(PNG) + "\n", " " + b64(PNG)], ids=["chars", "short", "newline", "space"])
def test_refused_bad_base64(action, logo):
    refused(action, logo)
