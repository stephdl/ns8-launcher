//
// Copyright (C) 2026 Nethesis S.r.l.
// SPDX-License-Identifier: GPL-3.0-or-later
//

import test from "node:test";
import assert from "node:assert/strict";
import {
  groupOptions,
  linkIndex,
  linkToStore,
  mergeContacts,
  withLink,
  withoutLink,
} from "../../../ui/src/supportRules.js";

const A = { name: "A", url: "https://a.test", category: "", groups: ["staff"] };
const B = { name: "B", url: "https://b.test", category: "" };
const C = { name: "C", url: "https://c.test", category: "" };
const EMPTY = { url: "", email: "", phone: "" };
const STORED = {
  url: "https://s.test",
  email: "help@a.test",
  phone: "111",
};

test("a new link goes at the end", () => {
  assert.deepEqual(withLink([A, B], -1, C), [A, B, C]);
});

test("an edit replaces only the given link", () => {
  assert.deepEqual(withLink([A, B], 1, C), [A, C]);
});

test("an edit keeps the groups of the link", () => {
  const [edited] = withLink([A, B], 0, C);
  assert.deepEqual(edited, { ...C, groups: ["staff"] });
});

test("a retry on the same stored list gives one new link", () => {
  const stored = [A];
  withLink(stored, -1, B);
  assert.deepEqual(withLink(stored, -1, B), [A, B]);
});

test("a delete removes only the given index", () => {
  assert.deepEqual(withoutLink([A, B, C], 1), [A, C]);
  assert.deepEqual(withoutLink([B, A, B], 2), [B, A]);
});

test("the stored list never changes", () => {
  const stored = [{ ...A }, { ...B }];
  const before = structuredClone(stored);
  withLink(stored, -1, C);
  withLink(stored, 0, C);
  withoutLink(stored, 0);
  assert.deepEqual(stored, before);
});

test("a link at the same place keeps its index", () => {
  assert.equal(linkIndex(structuredClone([A, B]), 1, B), 1);
});

test("a link added before it gives the new index", () => {
  assert.equal(linkIndex([C, A, B], 0, A), 1);
});

test("a changed or deleted link is not found", () => {
  assert.equal(linkIndex([A, { ...B, url: "https://new.test" }], 1, B), -1);
  assert.equal(linkIndex([{ ...A, groups: [] }], 0, A), -1);
  assert.equal(linkIndex([A], 1, B), -1);
});

test("of two identical links, the clicked one is taken", () => {
  assert.equal(linkIndex([A, B, A], 2, A), 2);
});

test("the first load takes the stored contacts", () => {
  assert.deepEqual(mergeContacts(EMPTY, EMPTY, STORED), STORED);
});

test("a typed field stays, the others follow the server", () => {
  const typed = { ...STORED, phone: "999" };
  const stored = { ...STORED, email: "new@a.test", phone: "222" };
  assert.deepEqual(mergeContacts(typed, STORED, stored), {
    ...stored,
    phone: "999",
  });
});

test("an emptied field stays empty", () => {
  const typed = { ...STORED, email: "" };
  assert.equal(mergeContacts(typed, STORED, STORED).email, "");
});

test("after a contacts save the form shows the stored values", () => {
  const saved = { ...STORED, phone: "999" };
  assert.deepEqual(mergeContacts(saved, STORED, saved), saved);
});

const FORM = { name: "A", url: "https://a.test", category: "" };

test("a stored group that is not listed is an option, before the listed ones", () => {
  assert.deepEqual(groupOptions(["sales", "staff"], ["ghost"]), ["ghost", "sales", "staff"]);
});

test("a stored group that is listed appears once", () => {
  assert.deepEqual(groupOptions(["sales", "staff"], ["staff"]), ["sales", "staff"]);
});

test("groups differ by their case", () => {
  assert.deepEqual(groupOptions(["staff"], ["Staff"]), ["Staff", "staff"]);
});

test("with no list, the options are the stored groups", () => {
  assert.deepEqual(groupOptions(null, ["staff", "ghost"]), ["staff", "ghost"]);
});

test("with no list, the link keeps its groups", () => {
  const link = linkToStore({ ...FORM, groups: [] }, false);
  assert.deepEqual(withLink([A], 0, link), [A]);
});

test("an emptied field stores no group", () => {
  const link = linkToStore({ ...FORM, groups: [] }, true);
  assert.deepEqual(withLink([A], 0, link)[0].groups, []);
});

test("an edit that changes nothing gives the same link, in the same key order", () => {
  const link = linkToStore({ ...FORM, groups: [...A.groups] }, true);
  assert.equal(JSON.stringify(withLink([A], 0, link)), JSON.stringify([A]));
});

test("a link with no groups key gets an empty list", () => {
  const link = linkToStore({ ...B, groups: [] }, true);
  assert.equal(JSON.stringify(withLink([B], 0, link)), JSON.stringify([{ ...B, groups: [] }]));
});

test("the form and the stored list are not changed", () => {
  const form = { ...FORM, groups: ["sales"] };
  const stored = [structuredClone(A)];
  const listed = ["sales"];
  groupOptions(listed, form.groups);
  withLink(stored, 0, linkToStore(form, true));
  assert.deepEqual(form, { ...FORM, groups: ["sales"] });
  assert.deepEqual(stored, [A]);
  assert.deepEqual(listed, ["sales"]);
});
