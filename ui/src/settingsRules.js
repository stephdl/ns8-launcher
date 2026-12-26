//
// Copyright (C) 2026 Nethesis S.r.l.
// SPDX-License-Identifier: GPL-3.0-or-later
//

// "saved" is the stored configuration, "form" what the admin is about to save.
// Before the first configuration nobody can be logged out: no notice.
export function loginNotice(saved, form) {
  if (!saved.host) {
    return "";
  }
  if (form.authMode !== "ldap") {
    return saved.authMode === "ldap" ? "public" : "";
  }
  if (saved.authMode !== "ldap") {
    return "login_on";
  }
  return form.domain && form.domain !== saved.domain ? "domain_change" : "";
}

export function needsConfirmation(saved, form) {
  return loginNotice(saved, form) === "public";
}

export function isDomainMissing({ authMode, domain }, domainList) {
  return authMode === "ldap" && !!domain && !domainList.includes(domain);
}
