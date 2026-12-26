//
// Copyright (C) 2026 Nethesis S.r.l.
// SPDX-License-Identifier: GPL-3.0-or-later
//

// Runs once an hour and is inactive the rest of the time, so idle is not a problem
const IDLE_WHEN_STOPPED = ["launcher-refresh"];

// Services the Status page lists. Without a host the instance was never
// configured and its services are stopped on purpose, so only failures count.
export function servicesToShow(services, host) {
  return (services || []).filter((service) => {
    if (service.failed) {
      return true;
    }
    return (
      !!host && !service.active && !IDLE_WHEN_STOPPED.includes(service.name)
    );
  });
}
