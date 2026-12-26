//
// Copyright (C) 2026 Nethesis S.r.l.
// SPDX-License-Identifier: GPL-3.0-or-later
//

import test from "node:test";
import assert from "node:assert/strict";
import {
  isDomainMissing,
  loginNotice,
  needsConfirmation,
} from "../../../ui/src/settingsRules.js";

const HOST = "home.a.test";
const PUBLIC = { host: HOST, authMode: "public", domain: "" };
const LDAP = { host: HOST, authMode: "ldap", domain: "a.test" };

function form(authMode, domain = "") {
  return { authMode, domain };
}

test("no notice before the first configuration", () => {
  for (const saved of [PUBLIC, LDAP]) {
    const fresh = { ...saved, host: "" };
    assert.equal(loginNotice(fresh, form("public")), "");
    assert.equal(loginNotice(fresh, form("ldap", "b.test")), "");
    assert.equal(needsConfirmation(fresh, form("public")), false);
  }
});

test("nothing changed, no notice", () => {
  assert.equal(loginNotice(PUBLIC, form("public")), "");
  assert.equal(loginNotice(LDAP, form("ldap", "a.test")), "");
});

test("turning the login on", () => {
  assert.equal(loginNotice(PUBLIC, form("ldap")), "login_on");
  assert.equal(loginNotice(PUBLIC, form("ldap", "a.test")), "login_on");
});

test("changing the user domain", () => {
  assert.equal(loginNotice(LDAP, form("ldap", "b.test")), "domain_change");
  assert.equal(loginNotice(LDAP, form("ldap", "a.test")), "");
  assert.equal(loginNotice(LDAP, form("ldap")), "");
});

test("turning the login off warns and asks, also with a lost domain", () => {
  const lost = { ...LDAP, domain: "gone.test" };
  for (const saved of [LDAP, lost]) {
    assert.equal(loginNotice(saved, form("public")), "public");
    assert.equal(needsConfirmation(saved, form("public")), true);
  }
});

test("no other change asks to confirm", () => {
  assert.equal(needsConfirmation(PUBLIC, form("public")), false);
  assert.equal(needsConfirmation(PUBLIC, form("ldap", "a.test")), false);
  assert.equal(needsConfirmation(LDAP, form("ldap", "a.test")), false);
  assert.equal(needsConfirmation(LDAP, form("ldap", "b.test")), false);
  assert.equal(needsConfirmation(LDAP, form("ldap")), false);
});

test("a lost user domain", () => {
  const list = ["a.test"];
  assert.equal(isDomainMissing(form("ldap", "a.test"), list), false);
  assert.equal(isDomainMissing(form("ldap", "gone.test"), list), true);
  assert.equal(isDomainMissing(form("ldap", "gone.test"), []), true);
  assert.equal(isDomainMissing(form("ldap"), list), false);
  assert.equal(isDomainMissing(form("public", "gone.test"), list), false);
});
