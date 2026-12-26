//
// Copyright (C) 2026 Nethesis S.r.l.
// SPDX-License-Identifier: GPL-3.0-or-later
//

import { isHidden } from "./launcherHealth.js";

// Same rule as visible_apps() in launcher-app/server.py, keep both in step
function judge(authMode, userGroups, hidden, allowed) {
  if (hidden) {
    return { visible: false, reason: "hidden", groups: [] };
  }
  if (authMode !== "ldap" || !allowed || !allowed.length) {
    return { visible: true, reason: "everyone", groups: [] };
  }
  const common = allowed.filter((group) => userGroups.includes(group));
  return common.length
    ? { visible: true, reason: "member", groups: common }
    : { visible: false, reason: "not_member", groups: [...allowed] };
}

// Every application and link with what this user gets, visible ones first
export function accessRows(authMode, userGroups, settings, discovered) {
  const apps = discovered.map((app) => {
    const override = settings.apps[app.id] || {};
    return {
      name: override.name || app.name,
      host: app.host,
      external: false,
      ...judge(authMode, userGroups, isHidden(app, override), override.groups),
    };
  });
  const links = settings.links.map((link) => ({
    name: link.name,
    host: link.url.replace(/^https?:\/\//, "").split("/")[0],
    external: true,
    ...judge(authMode, userGroups, false, link.groups),
  }));
  const rows = [...apps, ...links];
  return [
    ...rows.filter((row) => row.visible),
    ...rows.filter((row) => !row.visible),
  ];
}
