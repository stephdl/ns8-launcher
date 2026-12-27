//
// Copyright (C) 2026 Nethesis S.r.l.
// SPDX-License-Identifier: GPL-3.0-or-later
//

// Index -1 adds the link. An edit keeps the keys the window does not show.
export function withLink(links, index, link) {
  if (index < 0) {
    return [...links, link];
  }
  return links.map((old, i) => (i === index ? { ...old, ...link } : old));
}

export function withoutLink(links, index) {
  return links.filter((link, i) => i !== index);
}

// Stored groups the domain does not list go first: the field shows only 100 options
export function groupOptions(listed, stored) {
  const known = listed || [];
  const unlisted = stored.filter((group) => !known.includes(group));
  return [...new Set([...unlisted, ...known])];
}

// With no group list the key is left out, so withLink keeps the stored groups
export function linkToStore({ name, url, category, groups }, groupsRead) {
  const link = { name, url, category };
  return groupsRead ? { ...link, groups } : link;
}

// A read can move or change a link: find the one with the same content, or -1
export function linkIndex(links, index, link) {
  const wanted = JSON.stringify(link);
  const isWanted = (other) => JSON.stringify(other) === wanted;
  return isWanted(links[index]) ? index : links.findIndex(isWanted);
}

// A field the admin did not touch follows the server, a typed one stays
export function mergeContacts(typed, previous, stored) {
  const contacts = {};
  for (const key of Object.keys(stored)) {
    contacts[key] = typed[key] === previous[key] ? stored[key] : typed[key];
  }
  return contacts;
}
