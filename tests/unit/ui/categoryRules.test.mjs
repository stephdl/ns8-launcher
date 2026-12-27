//
// Copyright (C) 2026 Nethesis S.r.l.
// SPDX-License-Identifier: GPL-3.0-or-later
//

import test from "node:test";
import assert from "node:assert/strict";
import {
  categoryUsage,
  withoutCategory,
} from "../../../ui/src/categoryRules.js";

const DISCOVERED = [
  { id: "mail1" },
  { id: "files1" },
  { id: "static1", default_hidden: true },
  { id: "wiki1" },
];

const SETTINGS = {
  categories: ["Work", "Other", "Empty"],
  apps: {
    mail1: { category: "Work", name: "Webmail", groups: ["staff"] },
    files1: { category: "Work", hidden: true },
    static1: { category: "Work" },
    wiki1: { category: "Other", hidden: false },
    gone1: { category: "Work" },
  },
  links: [
    { name: "A", url: "https://a.test", category: "Work", groups: ["staff"] },
    { name: "B", url: "https://b.test", category: "Other" },
  ],
};

// Taken before any test runs: a removal that edits its input shows up here
const UNTOUCHED = structuredClone(SETTINGS);

function usage(category, settings = SETTINGS) {
  return categoryUsage(settings, DISCOVERED, category);
}

test("applications and links are counted apart", () => {
  assert.deepEqual(usage("Other"), { apps: 1, links: 1 });
  const links = [SETTINGS.links[1], SETTINGS.links[1]];
  assert.deepEqual(usage("Other", { ...SETTINGS, links }), {
    apps: 1,
    links: 2,
  });
});

test("a hidden application counts, by override or by default", () => {
  assert.equal(usage("Work").apps, 3);
});

test("an override of an unlisted application does not count", () => {
  const apps = { gone1: { category: "Work" } };
  assert.equal(usage("Work", { ...SETTINGS, apps }).apps, 0);
});

test("an unused category gives 0 and 0", () => {
  assert.deepEqual(usage("Empty"), { apps: 0, links: 0 });
});

test("a removal clears the category everywhere, unlisted apps included", () => {
  const { categories, apps, links } = withoutCategory(SETTINGS, "Work");
  assert.deepEqual(categories, ["Other", "Empty"]);
  for (const id of ["mail1", "files1", "static1", "gone1"]) {
    assert.equal("category" in apps[id], false, id);
  }
  assert.equal(links[0].category, "");
});

test("a removal keeps everything else", () => {
  const { apps, links } = withoutCategory(SETTINGS, "Work");
  assert.deepEqual(apps.mail1, { name: "Webmail", groups: ["staff"] });
  assert.deepEqual(apps.files1, { hidden: true });
  assert.deepEqual(apps.wiki1, SETTINGS.apps.wiki1);
  assert.deepEqual(links, [
    { ...SETTINGS.links[0], category: "" },
    SETTINGS.links[1],
  ]);
});

test("a removal does not change the settings it receives", () => {
  const settings = structuredClone(UNTOUCHED);
  withoutCategory(settings, "Work");
  assert.deepEqual(settings, UNTOUCHED);
});
