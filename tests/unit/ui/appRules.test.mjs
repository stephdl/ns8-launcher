//
// Copyright (C) 2026 Nethesis S.r.l.
// SPDX-License-Identifier: GPL-3.0-or-later
//
import assert from "node:assert/strict";
import { test } from "node:test";
import { withOverride } from "../../../ui/src/appRules.js";

const discovered = [{ id: "a" }, { id: "b", default_hidden: true }];
const apps = () => ({ a: { name: "A", groups: ["ghost"] }, c: { name: "C" } });

test("with no groups given, the stored groups stay", () => {
  const result = withOverride(apps(), discovered, "a", { name: "New" });
  assert.deepEqual(result.a, { name: "New", groups: ["ghost"] });
});

test("an emptied group list removes the stored groups", () => {
  const result = withOverride(apps(), discovered, "a", { name: "A", groups: [] });
  assert.deepEqual(result.a, { name: "A" });
});

test("a lost group is kept next to a new one", () => {
  const groups = ["ghost", "staff"];
  const result = withOverride(apps(), discovered, "a", { groups });
  assert.deepEqual(result.a, { groups: ["ghost", "staff"] });
});

test("an override with only default values is removed", () => {
  const override = { name: "", category: "", groups: [], hidden: false };
  const result = withOverride(apps(), discovered, "a", override);
  assert.equal("a" in result, false);
});

test("hidden false is stored for an application that starts hidden", () => {
  const result = withOverride(apps(), discovered, "b", { hidden: false });
  assert.deepEqual(result.b, { hidden: false });
});

test("the other applications and the given objects do not change", () => {
  const stored = apps();
  const override = { name: "New", groups: ["staff"], hidden: true };
  const result = withOverride(stored, discovered, "a", override);
  assert.deepEqual(result.c, { name: "C" });
  assert.deepEqual(stored, apps());
  assert.deepEqual(override, { name: "New", groups: ["staff"], hidden: true });
});
