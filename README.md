# ns8-launcher

**English** · [Français](README.fr.md) · [Español](README.es.md) · [Italiano](README.it.md) · [Deutsch](README.de.md)

A home page for a [NethServer 8](https://github.com/NethServer/ns8-core) cluster.
It lists every application published with a host name on any node, with its
name and logo, plus external links and support contacts.

The page works in two modes:

- `public`: no login, every application is visible.
- `ldap`: users of a user domain log in first. Each application can be
  restricted to some LDAP groups, and so can each external link. An
  application or a link with no group is visible to every logged in user.
  Anonymous visitors see only the login form.

A login lasts 8 hours, or until the browser closes. With "Keep me logged in for 7 days"
it lasts 7 days and each visit extends it; the account and its groups are then
read again from LDAP at most once an hour, so a locked or removed account loses
its session.

The page is always served over HTTPS. Let's Encrypt is optional. Clone, move and
restore turn it off, because the new host may not reach the Internet: enable it
again from the Settings page.

## Install

    add-module ghcr.io/stephdl/launcher:latest 1

The output returns the instance name, like `launcher1`.

## Configure

    api-cli run configure-module --agent module/launcher1 --data - <<EOF
    {
      "host": "home.example.org",
      "lets_encrypt": true,
      "auth_mode": "ldap",
      "ldap_domain": "example.org"
    }
    EOF

`auth_mode` is `public` or `ldap`. `ldap_domain` is required in `ldap` mode.

In `ldap` mode, the optional `password_portal_url` adds a "Change password"
button for logged in users. It points to the NS8 user portal, like
`https://node1.example.org/users-admin/example.org/`. The admin UI proposes the
same URL as the core domain page; users must be able to reach that host. An
empty string removes the button, and the public mode clears it.

`get-health` gives the Status page its counters, the state of the last refresh
and whether the page answers. It does not contact the user domain.

The page content is set with `set-settings` and read with `get-settings`:
welcome sentence, logo (base64 PNG or JPEG, 512 KB at most), support contacts,
categories, external links, and per-application overrides (hidden, name,
category, groups). External links can be restricted to groups too: a link with
no group is visible to every logged in user. The NS8 admin UI of the module
covers all of it.

## How the application list is built

`bin/refresh-apps` calls `list-routes` on every Traefik instance of the
cluster and keeps the routes that have a host name. The display name comes
from the instance label, then from the repository metadata; the logo from the
repository metadata, cached locally. The result is `state/launcher/apps.json`.
When a Traefik does not answer, its previous applications are kept and its node
ID is listed in `failed_nodes`.

Routes whose path ends with a static file extension (XML, JSON, CSS, JS,
fonts, images) start hidden, like the autoconfig routes of ns8-automx. They
stay listed in the Apps page, where the admin can show them.

The list is refreshed:

- on `hosts-changed`, fired by Traefik when the host names of its routes change;
- on `module-removed`, because Traefik drops the routes of a removed module
  without firing `hosts-changed`. The overrides of the removed apps are deleted;
- every hour, to catch events missed while the module was stopped;
- on demand, with the `refresh-apps` action (the Refresh button of the Apps page).

The module needs `traefik@any:routeadm` to read the routes of every node,
`cluster:reader` to read the repository metadata, and `cluster:accountconsumer`
to bind the user domain.

## Logs and CrowdSec

The container logs to journald with the `launcher` tag. Each request is logged
with the client address and the status code, like
`192.0.2.10 "POST /api/login" 401 18ms`. A login also logs
`login failed user='alice' ip=192.0.2.10` or
`login ok user='alice' ip=192.0.2.10 remember=False`, and a kept session of a
locked or removed account logs `session revoked user='alice' ip=192.0.2.10`.

Status codes are exact: 401 for a failed login or a missing session, 429 when
an address made 10 failed logins in 15 minutes, 404 for unknown paths.
Traefik logs the same requests, so the CrowdSec `http-generic-401-bf` scenario
bans an address after 5 failed logins in a row.

## Uninstall

    remove-module --no-preserve launcher1

## Debug

    runagent -m launcher1 env
    runagent -m launcher1 systemctl --user status launcher.service launcher-refresh.timer
    journalctl -t launcher -t launcher-refresh
    runagent -m launcher1 cat launcher/apps.json

## Testing

Test the module using the `test-module.sh` script:

    ./test-module.sh <NODE_ADDR> ghcr.io/stephdl/launcher:latest

The tests are made using [Robot Framework](https://robotframework.org/).
Cases tagged `ui` take screenshots of the admin pages and of the launcher page.

The unit tests need only podman. They run in containers and change nothing in the source tree:

    tests/unit/run.sh

The web server is tested on the Python image of its Containerfile. The module scripts are tested on Python 3.11 and 3.13, the versions of the NS8 core. The UI tests run on the Node.js image of `build-images.sh`.

## Translations

The UI is translated into English, French, Italian, German, Spanish, Portuguese, Brazilian
Portuguese and Basque, in `ui/public/i18n/<lang>/translation.json`. This README is
translated into French, Spanish, Italian and German, in `README.<lang>.md`.
