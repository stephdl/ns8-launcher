//
// Copyright (C) 2026 Nethesis S.r.l.
// SPDX-License-Identifier: GPL-3.0-or-later
//

import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { accessRows } from "../../../ui/src/accessCheck.js";

// Shared with the Python tests of server.py
const cases = JSON.parse(
  readFileSync(new URL("../visibility-cases.json", import.meta.url), "utf8")
);

test("the shared case file has cases", () => {
  assert.ok(cases.length > 0);
});

for (const c of cases) {
  test(c.name, () => {
    const rows = accessRows(
      c.auth_mode,
      c.user_groups,
      c.settings,
      c.discovered
    );
    assert.deepEqual(rows, c.expected);
  });
}

test("the input is not modified", () => {
  for (const c of cases) {
    const copy = structuredClone(c);
    accessRows(c.auth_mode, c.user_groups, c.settings, c.discovered);
    assert.deepEqual(c, copy);
  }
});
