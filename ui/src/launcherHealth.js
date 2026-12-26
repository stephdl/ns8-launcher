//
// Copyright (C) 2026 Nethesis S.r.l.
// SPDX-License-Identifier: GPL-3.0-or-later
//

export function isHidden(app, override) {
  return "hidden" in override ? override.hidden : !!app.default_hidden;
}

// Applications shown and links that are limited to some groups
export function countRestricted(settings, discovered) {
  const restricted = (groups) => !!groups && groups.length > 0;
  const apps = discovered.filter((app) => {
    const override = settings.apps[app.id] || {};
    return !isHidden(app, override) && restricted(override.groups);
  });
  const links = settings.links.filter((link) => restricted(link.groups));
  return apps.length + links.length;
}

// Names of the applications and links that no user of the domain can see.
// Same hidden rule and exact group comparison as launcher-app/server.py.
export function namesVisibleToNobody(settings, discovered, domainGroups) {
  const known = new Set(domainGroups.map((g) => g.group));
  const nobody = (groups) =>
    !!groups && groups.length > 0 && !groups.some((g) => known.has(g));
  const names = [];
  for (const app of discovered) {
    const override = settings.apps[app.id] || {};
    if (!isHidden(app, override) && nobody(override.groups)) {
      names.push(override.name || app.name);
    }
  }
  for (const link of settings.links) {
    if (nobody(link.groups)) {
      names.push(link.name);
    }
  }
  return [...new Set(names)];
}

// Translation key and plural count for the age of the application list
export function listAge(updated, now) {
  if (!updated) {
    return { key: "status.refresh_never", count: 0 };
  }
  // The node clock can be ahead of the browser clock
  const minutes = Math.max(0, Math.floor((now / 1000 - updated) / 60));
  if (minutes < 60) {
    return { key: "status.refresh_minutes_ago", count: minutes };
  }
  return { key: "status.refresh_hours_ago", count: Math.floor(minutes / 60) };
}

// "groups" stays null until list-groups answers
export function loginState({ authMode, domain, domainList, groups, noAnswer }) {
  if (authMode !== "ldap") {
    return "public";
  }
  if (!domainList.includes(domain)) {
    return "missing";
  }
  if (groups) {
    return "ok";
  }
  return noAnswer ? "down" : "checking";
}

export function healthWarnings({ health, login, nobody, waitingForPage }) {
  const warnings = [];
  const configured = !!health && health.configured;
  if (configured && !health.page_answers && !waitingForPage) {
    warnings.push({ id: "page_down" });
  }
  if (login === "missing") {
    warnings.push({ id: "domain_missing" });
  } else if (login === "down") {
    warnings.push({ id: "domain_down" });
  }
  if (nobody.length) {
    warnings.push({ id: "missing_groups" });
  }
  if (configured) {
    const { stale, timer_active, failed_nodes } = health.refresh;
    if (stale || !timer_active) {
      warnings.push({ id: "stale_list", timerStopped: !timer_active });
    }
    if (failed_nodes.length) {
      warnings.push({ id: "failed_nodes" });
    }
  }
  return warnings;
}
