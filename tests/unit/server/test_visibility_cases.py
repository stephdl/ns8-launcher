#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

import json
import pathlib

import pytest

# The admin UI tests read the same file, so both sides keep the same rule
CASES = json.loads((pathlib.Path(__file__).resolve().parents[1] / "visibility-cases.json").read_text())


def test_there_are_cases():
    # An empty list would only skip the test below
    assert CASES


@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_visible_apps(case, srv, monkeypatch):
    monkeypatch.setattr(srv, "AUTH_MODE", case["auth_mode"])
    for name, content in (("apps.json", {"apps": case["discovered"]}), ("settings.json", case["settings"])):
        (pathlib.Path(srv.DATA_DIR) / name).write_text(json.dumps(content))

    result = srv.visible_apps({"g": case["user_groups"]})

    assert [(a["name"], a["host"], a["external"]) for a in result["apps"]] == [
        (e["name"], e["host"], e["external"]) for e in case["expected"] if e["visible"]]
