//
// Copyright (C) 2026 Nethesis S.r.l.
// SPDX-License-Identifier: GPL-3.0-or-later
//

// Returns a new "apps" with the override of one application, only its non default values.
// An override with no "groups" key keeps the stored groups.
export function withOverride(apps, discovered, id, override) {
  const app = discovered.find((a) => a.id === id) || {};
  const groups =
    "groups" in override ? override.groups : (apps[id] || {}).groups;
  const clean = {};
  // Saving false matters too: it shows a route that starts hidden
  if (!!override.hidden !== !!app.default_hidden) {
    clean.hidden = !!override.hidden;
  }
  if (override.name) clean.name = override.name;
  if (override.category) clean.category = override.category;
  if (groups && groups.length) clean.groups = groups;
  const result = { ...apps };
  if (Object.keys(clean).length) result[id] = clean;
  else delete result[id];
  return result;
}
