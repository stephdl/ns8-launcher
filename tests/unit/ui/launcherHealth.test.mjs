//
// Copyright (C) 2026 Nethesis S.r.l.
// SPDX-License-Identifier: GPL-3.0-or-later
//

import test from "node:test";
import assert from "node:assert/strict";
import {
  countRestricted,
  healthWarnings,
  listAge,
  loginState,
  namesVisibleToNobody,
} from "../../../ui/src/launcherHealth.js";

const GROUPS = [{ group: "staff" }, { group: "Admins" }];

function app(id, extra = {}) {
  return { id, name: id, default_hidden: false, ...extra };
}

function nobody(apps, overrides = {}, links = []) {
  return namesVisibleToNobody({ apps: overrides, links }, apps, GROUPS);
}

test("an app restricted to unknown groups is named", () => {
  assert.deepEqual(nobody([app("a")], { a: { groups: ["gone"] } }), ["a"]);
});

test("one known group is enough to be visible", () => {
  assert.deepEqual(
    nobody([app("a")], { a: { groups: ["gone", "staff"] } }),
    []
  );
});

test("an app without groups is visible", () => {
  assert.deepEqual(nobody([app("a")], { a: { groups: [] } }), []);
  assert.deepEqual(nobody([app("a")]), []);
});

test("a hidden app is not named", () => {
  const overrides = { a: { hidden: true, groups: ["gone"] } };
  assert.deepEqual(nobody([app("a")], overrides), []);
});

test("default_hidden applies when the admin did not choose", () => {
  const apps = [app("a", { default_hidden: true })];
  assert.deepEqual(nobody(apps, { a: { groups: ["gone"] } }), []);
  const shown = { a: { hidden: false, groups: ["gone"] } };
  assert.deepEqual(nobody(apps, shown), ["a"]);
});

test("a link is named after its groups", () => {
  const links = [
    { name: "wiki", groups: ["gone"] },
    { name: "open" },
    { name: "team", groups: ["staff"] },
  ];
  assert.deepEqual(nobody([], {}, links), ["wiki"]);
});

test("groups are compared with their case", () => {
  assert.deepEqual(nobody([app("a")], { a: { groups: ["admins"] } }), ["a"]);
});

test("the override name comes first and each name shows once", () => {
  const overrides = {
    a: { name: "Wiki", groups: ["gone"] },
    b: { name: "Wiki", groups: ["gone"] },
  };
  const links = [{ name: "Wiki", groups: ["gone"] }];
  assert.deepEqual(nobody([app("a"), app("b")], overrides, links), ["Wiki"]);
});

function count(apps, overrides = {}, links = []) {
  return countRestricted({ apps: overrides, links }, apps);
}

test("restricted apps and links are added", () => {
  const overrides = { a: { groups: ["staff"] }, b: { groups: ["gone"] } };
  const links = [{ name: "wiki", groups: ["staff"] }, { name: "open" }];
  assert.equal(count([app("a"), app("b")], overrides, links), 3);
});

test("a hidden app is not counted", () => {
  const groups = ["staff"];
  assert.equal(count([app("a")], { a: { hidden: true, groups } }), 0);
  const apps = [app("a", { default_hidden: true })];
  assert.equal(count(apps, { a: { groups } }), 0);
  assert.equal(count(apps, { a: { hidden: false, groups } }), 1);
});

test("an app is counted only with groups and while discovered", () => {
  assert.equal(count([app("a")], { a: { groups: [] } }), 0);
  assert.equal(count([app("a")]), 0);
  assert.equal(count([], { a: { groups: ["staff"] } }), 0);
});

const UPDATED = 1798300000;

function age(seconds) {
  return listAge(UPDATED, (UPDATED + seconds) * 1000);
}

test("age of the list", () => {
  const minutes = "status.refresh_minutes_ago";
  const hours = "status.refresh_hours_ago";
  assert.deepEqual(listAge(0, 1000), {
    key: "status.refresh_never",
    count: 0,
  });
  assert.deepEqual(age(59), { key: minutes, count: 0 });
  assert.deepEqual(age(60), { key: minutes, count: 1 });
  assert.deepEqual(age(59 * 60), { key: minutes, count: 59 });
  assert.deepEqual(age(3600), { key: hours, count: 1 });
  assert.deepEqual(age(5 * 3600 + 120), { key: hours, count: 5 });
  assert.deepEqual(age(-300), { key: minutes, count: 0 });
});

test("login state", () => {
  const base = {
    authMode: "ldap",
    domain: "a.test",
    domainList: ["a.test"],
    groups: null,
    noAnswer: false,
  };
  const state = (extra) => loginState({ ...base, ...extra });
  assert.equal(state({ authMode: "public" }), "public");
  assert.equal(state({ domainList: ["b.test"] }), "missing");
  assert.equal(state({ domainList: [], noAnswer: true }), "missing");
  assert.equal(state({}), "checking");
  assert.equal(state({ noAnswer: true }), "down");
  assert.equal(state({ groups: [] }), "ok");
  // A late answer replaces the timeout
  assert.equal(state({ groups: [], noAnswer: true }), "ok");
});

function health(refresh = {}, extra = {}) {
  return {
    configured: true,
    page_answers: true,
    refresh: {
      updated: UPDATED,
      stale: false,
      timer_active: true,
      failed_nodes: [],
      ...refresh,
    },
    ...extra,
  };
}

function warnings(extra) {
  return healthWarnings({
    health: health(),
    login: "ok",
    nobody: [],
    waitingForPage: false,
    ...extra,
  });
}

function ids(extra) {
  return warnings(extra).map((w) => w.id);
}

test("a healthy launcher has no warning", () => {
  assert.deepEqual(ids({}), []);
});

test("warnings come in a fixed order", () => {
  const broken = health(
    { stale: true, failed_nodes: [2] },
    { page_answers: false }
  );
  assert.deepEqual(ids({ health: broken, login: "down", nobody: ["Wiki"] }), [
    "page_down",
    "domain_down",
    "missing_groups",
    "stale_list",
    "failed_nodes",
  ]);
  assert.deepEqual(ids({ login: "missing" }), ["domain_missing"]);
});

test("a stopped timer and an old list give one warning", () => {
  const list = warnings({
    health: health({ stale: true, timer_active: false }),
  });
  assert.deepEqual(list, [{ id: "stale_list", timerStopped: true }]);
  assert.deepEqual(warnings({ health: health({ stale: true }) }), [
    { id: "stale_list", timerStopped: false },
  ]);
});

test("a list never refreshed gives no warning", () => {
  assert.deepEqual(ids({ health: health({ updated: 0 }) }), []);
});

test("the page warning waits for the end of the restart", () => {
  const down = health({}, { page_answers: false });
  assert.deepEqual(ids({ health: down, waitingForPage: true }), []);
  assert.deepEqual(ids({ health: down }), ["page_down"]);
});

test("without health only the login can warn", () => {
  assert.deepEqual(ids({ health: null }), []);
  assert.deepEqual(ids({ health: { configured: false } }), []);
  assert.deepEqual(ids({ health: null, login: "down" }), ["domain_down"]);
});
