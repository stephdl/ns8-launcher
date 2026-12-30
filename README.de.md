# ns8-launcher

[English](README.md) · [Français](README.fr.md) · [Español](README.es.md) · [Italiano](README.it.md) · **Deutsch**

Eine Startseite für einen [NethServer 8](https://github.com/NethServer/ns8-core)-Cluster.
Sie listet jede Anwendung, die auf einem beliebigen Knoten mit einem Hostnamen
veröffentlicht ist, mit Name und Logo, dazu externe Links und Support-Kontakte.

Die Seite arbeitet in zwei Modi:

- `public`: keine Anmeldung, jede Anwendung ist sichtbar.
- `ldap`: Die Benutzer einer Benutzerdomain melden sich zuerst an. Jede Anwendung kann
  auf bestimmte LDAP-Gruppen beschränkt werden, ebenso jeder externe Link. Eine
  Anwendung oder ein Link ohne Gruppe ist für jeden angemeldeten Benutzer sichtbar.
  Anonyme Besucher sehen nur das Anmeldeformular.

Eine Anmeldung dauert 8 Stunden oder bis der Browser geschlossen wird. Mit "7 Tage
angemeldet bleiben" dauert sie 7 Tage, und jeder Besuch verlängert sie. Das Konto und
seine Gruppen werden dann höchstens einmal pro Stunde erneut aus LDAP gelesen, sodass
ein gesperrtes oder entferntes Konto seine Sitzung verliert.

Die Seite wird immer über HTTPS ausgeliefert. Let's Encrypt ist optional. Klonen,
Verschieben und Wiederherstellen schalten es aus, weil der neue Host das Internet
möglicherweise nicht erreicht: Aktivieren Sie es wieder auf der Seite Einstellungen.

## Installation

    add-module ghcr.io/stephdl/launcher:latest 1

Die Ausgabe liefert den Namen der Instanz, etwa `launcher1`.

## Konfiguration

    api-cli run configure-module --agent module/launcher1 --data - <<EOF
    {
      "host": "home.example.org",
      "lets_encrypt": true,
      "auth_mode": "ldap",
      "ldap_domain": "example.org"
    }
    EOF

`auth_mode` ist `public` oder `ldap`. `ldap_domain` ist im Modus `ldap` erforderlich.

Im Modus `ldap` fügt das optionale `password_portal_url` eine Schaltfläche
"Passwort ändern" für angemeldete Benutzer hinzu. Sie zeigt auf das NS8-Benutzerportal,
etwa `https://node1.example.org/users-admin/example.org/`. Die Admin-Oberfläche schlägt
dieselbe URL vor wie die Domain-Seite des Core. Die Benutzer müssen diesen Host erreichen
können. Eine leere Zeichenkette entfernt die Schaltfläche, und der öffentliche Modus
leert den Wert.

`get-health` liefert der Seite Status ihre Zähler, den Zustand der letzten Aktualisierung
und die Angabe, ob die Seite antwortet. Die Benutzerdomain wird dabei nicht kontaktiert.

Der Inhalt der Seite wird mit `set-settings` gesetzt und mit `get-settings` gelesen:
Begrüßungssatz, Logo (PNG oder JPEG als base64, höchstens 512 KB), Support-Kontakte,
Kategorien, externe Links und Überschreibungen je Anwendung (ausgeblendet, Name,
Kategorie, Gruppen). Auch externe Links können auf Gruppen beschränkt werden: Ein Link
ohne Gruppe ist für jeden angemeldeten Benutzer sichtbar. Die NS8-Admin-Oberfläche des
Moduls deckt all dies ab.

## Wie die Anwendungsliste entsteht

`bin/refresh-apps` ruft `list-routes` auf jeder Traefik-Instanz des Clusters auf und
behält die Routen, die einen Hostnamen haben. Der Anzeigename stammt aus der Bezeichnung
der Instanz, dann aus den Metadaten des Repositorys. Das Logo stammt aus den Metadaten
des Repositorys und wird lokal zwischengespeichert. Das Ergebnis ist
`state/launcher/apps.json`. Antwortet ein Traefik nicht, bleiben seine bisherigen
Anwendungen erhalten, und seine Knoten-ID wird in `failed_nodes` aufgeführt.

Routen, deren Pfad auf die Endung einer statischen Datei endet (XML, JSON, CSS, JS,
Schriften, Bilder), sind anfangs ausgeblendet, wie die Autoconfig-Routen von ns8-automx.
Sie bleiben auf der Seite Apps aufgeführt, wo der Administrator sie einblenden kann.

Die Liste wird aktualisiert:

- bei `hosts-changed`, das Traefik auslöst, wenn sich die Hostnamen seiner Routen ändern;
- bei `module-removed`, weil Traefik die Routen eines entfernten Moduls verwirft, ohne
  `hosts-changed` auszulösen. Die Überschreibungen der entfernten Apps werden gelöscht;
- jede Stunde, um Ereignisse nachzuholen, die verpasst wurden, während das Modul
  angehalten war;
- bei Bedarf, mit der Aktion `refresh-apps` (die Schaltfläche Aktualisieren der Seite
  Apps).

Das Modul benötigt `traefik@any:routeadm`, um die Routen jedes Knotens zu lesen,
`cluster:reader`, um die Metadaten des Repositorys zu lesen, und `cluster:accountconsumer`,
um die Benutzerdomain einzubinden.

## Protokolle und CrowdSec

Der Container protokolliert nach journald mit dem Tag `launcher`. Jede Anfrage wird mit
der Adresse des Clients und dem Statuscode protokolliert, etwa
`192.0.2.10 "POST /api/login" 401 18ms`. Eine Anmeldung protokolliert außerdem
`login failed user='alice' ip=192.0.2.10` oder
`login ok user='alice' ip=192.0.2.10 remember=False`, und eine beibehaltene Sitzung eines
gesperrten oder entfernten Kontos protokolliert `session revoked user='alice' ip=192.0.2.10`.

Die Statuscodes sind exakt: 401 bei einer fehlgeschlagenen Anmeldung oder einer fehlenden
Sitzung, 429, wenn eine Adresse 10 fehlgeschlagene Anmeldungen in 15 Minuten hatte, 404
bei unbekannten Pfaden. Traefik protokolliert dieselben Anfragen, sodass das
CrowdSec-Szenario `http-generic-401-bf` eine Adresse nach 5 fehlgeschlagenen Anmeldungen
in Folge sperrt.

## Deinstallieren

    remove-module --no-preserve launcher1

## Fehlersuche

    runagent -m launcher1 env
    runagent -m launcher1 systemctl --user status launcher.service launcher-refresh.timer
    journalctl -t launcher -t launcher-refresh
    runagent -m launcher1 cat launcher/apps.json

## Tests

Testen Sie das Modul mit dem Skript `test-module.sh`:

    ./test-module.sh <NODE_ADDR> ghcr.io/stephdl/launcher:latest

Die Tests sind mit [Robot Framework](https://robotframework.org/) geschrieben.
Mit `ui` markierte Fälle erstellen Bildschirmfotos der Admin-Seiten und der Launcher-Seite.

Die Unit-Tests benötigen nur podman. Sie laufen in Containern und ändern nichts im
Quellbaum:

    tests/unit/run.sh

Der Webserver wird auf dem Python-Image seines Containerfiles getestet. Die Modulskripte werden mit Python 3.11 und 3.13 getestet, den Versionen des NS8-Core. Die Tests der Oberfläche laufen auf dem Node.js-Image von `build-images.sh`.

## Übersetzungen

Die Oberfläche ist ins Englische, Französische, Italienische, Deutsche, Spanische,
Portugiesische, brasilianische Portugiesisch und Baskische übersetzt, in
`ui/public/i18n/<lang>/translation.json`. Diese README ist ins Französische, Spanische,
Italienische und Deutsche übersetzt, in `README.<lang>.md`.
