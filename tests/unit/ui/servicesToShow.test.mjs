//
// Copyright (C) 2026 Nethesis S.r.l.
// SPDX-License-Identifier: GPL-3.0-or-later
//

import test from "node:test";
import assert from "node:assert/strict";
import { servicesToShow } from "../../../ui/src/servicesToShow.js";

function service(name, active, failed = false) {
  return { name, active, enabled: false, failed };
}

function names(list) {
  return list.map((s) => s.name);
}

const HOST = "launcher.example.org";

test("a stopped launcher is shown when there is a host", () => {
  const services = [
    service("launcher", false),
    service("launcher-refresh", false),
  ];
  assert.deepEqual(names(servicesToShow(services, HOST)), ["launcher"]);
});

test("a healthy instance with an idle refresh shows nothing", () => {
  const services = [
    service("launcher", true),
    service("launcher-refresh", false),
  ];
  assert.deepEqual(servicesToShow(services, HOST), []);
});

test("a failed refresh is shown, with or without a host", () => {
  const services = [
    service("launcher", true),
    service("launcher-refresh", false, true),
  ];
  assert.deepEqual(names(servicesToShow(services, HOST)), ["launcher-refresh"]);
  assert.deepEqual(names(servicesToShow(services, "")), ["launcher-refresh"]);
});

test("a failed launcher is shown, with or without a host", () => {
  const services = [service("launcher", false, true)];
  assert.deepEqual(names(servicesToShow(services, HOST)), ["launcher"]);
  assert.deepEqual(names(servicesToShow(services, "")), ["launcher"]);
});

test("a never configured instance shows nothing when all are stopped", () => {
  const services = [
    service("launcher", false),
    service("launcher-refresh", false),
  ];
  assert.deepEqual(servicesToShow(services, ""), []);
});

test("a missing or empty list shows nothing", () => {
  assert.deepEqual(servicesToShow(undefined, HOST), []);
  assert.deepEqual(servicesToShow(null, HOST), []);
  assert.deepEqual(servicesToShow([], HOST), []);
});
