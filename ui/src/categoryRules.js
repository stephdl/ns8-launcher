//
// Copyright (C) 2026 Nethesis S.r.l.
// SPDX-License-Identifier: GPL-3.0-or-later
//

// Counted over the listed applications: an override can outlive its route
export function categoryUsage(settings, discovered, category) {
  return {
    apps: discovered.filter(
      (app) => (settings.apps[app.id] || {}).category === category
    ).length,
    links: settings.links.filter((link) => link.category === category).length,
  };
}

// The parts of the settings to save without the category
export function withoutCategory(settings, category) {
  const apps = {};
  for (const [id, override] of Object.entries(settings.apps)) {
    const kept = { ...override };
    if (kept.category === category) delete kept.category;
    apps[id] = kept;
  }
  return {
    categories: settings.categories.filter((c) => c !== category),
    apps,
    links: settings.links.map((link) =>
      link.category === category ? { ...link, category: "" } : link
    ),
  };
}
