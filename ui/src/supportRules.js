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
