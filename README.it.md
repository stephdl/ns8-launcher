# ns8-launcher

[English](README.md) · [Français](README.fr.md) · [Español](README.es.md) · **Italiano** · [Deutsch](README.de.md)

Una home page per un cluster [NethServer 8](https://github.com/NethServer/ns8-core).
Elenca tutte le applicazioni pubblicate con un nome host su qualsiasi nodo, con il loro nome e
logo, oltre a link esterni e contatti del supporto.

La pagina funziona in due modalità:

- `public`: nessun login, ogni applicazione è visibile.
- `ldap`: gli utenti di un dominio utenti effettuano prima l'accesso. Ogni applicazione può
  essere riservata ad alcuni gruppi LDAP, e così ogni link esterno. Un'applicazione o un link
  senza gruppi è visibile a ogni utente che ha effettuato l'accesso. I visitatori anonimi
  vedono solo il modulo di accesso.

Un accesso dura 8 ore, o fino alla chiusura del browser. Con l'opzione "Resta connesso per 7
giorni" dura 7 giorni e ogni visita lo prolunga; l'account e i suoi gruppi vengono allora
riletti da LDAP al massimo una volta all'ora, così un account bloccato o rimosso perde la sua
sessione.

La pagina è sempre servita tramite HTTPS. Let's Encrypt è facoltativo. Clonazione,
spostamento e ripristino lo disattivano, perché il nuovo host potrebbe non raggiungere
Internet: riattivarlo dalla pagina Impostazioni.

## Installazione

    add-module ghcr.io/stephdl/launcher:latest 1

L'output restituisce il nome dell'istanza, per esempio `launcher1`.

## Configurazione

    api-cli run configure-module --agent module/launcher1 --data - <<EOF
    {
      "host": "home.example.org",
      "lets_encrypt": true,
      "auth_mode": "ldap",
      "ldap_domain": "example.org"
    }
    EOF

`auth_mode` è `public` oppure `ldap`. `ldap_domain` è obbligatorio in modalità `ldap`.

In modalità `ldap`, il parametro facoltativo `password_portal_url` aggiunge un pulsante
"Cambia password" per gli utenti che hanno effettuato l'accesso. Punta al portale utente NS8,
per esempio `https://node1.example.org/users-admin/example.org/`. L'interfaccia di
amministrazione propone lo stesso URL della pagina del dominio del core; gli utenti devono
poter raggiungere quell'host. Una stringa vuota rimuove il pulsante, e la modalità pubblica
azzera il parametro.

`get-health` fornisce alla pagina Stato i suoi contatori, lo stato dell'ultimo aggiornamento e
l'indicazione se la pagina risponde. Non contatta il dominio utenti.

Il contenuto della pagina si imposta con `set-settings` e si legge con `get-settings`: frase di
benvenuto, logo (PNG o JPEG in base64, al massimo 512 KB), contatti del supporto, categorie,
link esterni e personalizzazioni per singola applicazione (nascosta, nome, categoria, gruppi).
Anche i link esterni possono essere riservati a dei gruppi: un link senza gruppi è visibile a
ogni utente che ha effettuato l'accesso. L'interfaccia di amministrazione NS8 del modulo copre
tutto questo.

## Come viene costruito l'elenco delle applicazioni

`bin/refresh-apps` chiama `list-routes` su ogni istanza di Traefik del cluster e conserva le
route che hanno un nome host. Il nome visualizzato proviene dall'etichetta dell'istanza, poi
dai metadati del repository; il logo dai metadati del repository, salvato nella cache locale.
Il risultato è `state/launcher/apps.json`. Quando un Traefik non risponde, le sue applicazioni
precedenti vengono mantenute e l'ID del suo nodo è elencato in `failed_nodes`.

Le route il cui percorso termina con l'estensione di un file statico (XML, JSON, CSS, JS,
font, immagini) sono nascoste in partenza, come le route di autoconfigurazione di ns8-automx.
Restano elencate nella pagina App, dove l'amministratore può mostrarle.

L'elenco viene aggiornato:

- su `hosts-changed`, emesso da Traefik quando cambiano i nomi host delle sue route;
- su `module-removed`, perché Traefik elimina le route di un modulo rimosso senza emettere
  `hosts-changed`. Le personalizzazioni delle applicazioni rimosse vengono eliminate;
- ogni ora, per recuperare gli eventi persi mentre il modulo era fermo;
- su richiesta, con l'azione `refresh-apps` (il pulsante Aggiorna della pagina App).

Il modulo richiede `traefik@any:routeadm` per leggere le route di tutti i nodi,
`cluster:reader` per leggere i metadati del repository e `cluster:accountconsumer` per
collegare il dominio utenti.

## Log e CrowdSec

Il container scrive i log in journald con il tag `launcher`. Ogni richiesta viene registrata
con l'indirizzo del client e il codice di stato, per esempio
`192.0.2.10 "POST /api/login" 401 18ms`. Un accesso registra anche
`login failed user='alice' ip=192.0.2.10` oppure
`login ok user='alice' ip=192.0.2.10 remember=False`, e una sessione mantenuta di un account
bloccato o rimosso registra `session revoked user='alice' ip=192.0.2.10`.

I codici di stato sono precisi: 401 per un accesso fallito o una sessione mancante, 429 quando
un indirizzo ha effettuato 10 accessi falliti in 15 minuti, 404 per i percorsi sconosciuti.
Traefik registra le stesse richieste, quindi lo scenario `http-generic-401-bf` di CrowdSec
blocca un indirizzo dopo 5 accessi falliti di seguito.

## Disinstallazione

    remove-module --no-preserve launcher1

## Debug

    runagent -m launcher1 env
    runagent -m launcher1 systemctl --user status launcher.service launcher-refresh.timer
    journalctl -t launcher -t launcher-refresh
    runagent -m launcher1 cat launcher/apps.json

## Test

Provare il modulo con lo script `test-module.sh`:

    ./test-module.sh <NODE_ADDR> ghcr.io/stephdl/launcher:latest

I test sono realizzati con [Robot Framework](https://robotframework.org/).
I casi con il tag `ui` acquisiscono screenshot delle pagine di amministrazione e della pagina
launcher.

I test unitari richiedono solo podman. Vengono eseguiti in container e non modificano nulla
nell'albero dei sorgenti:

    tests/unit/run.sh

Il server web è testato sull'immagine Python del suo Containerfile. Gli script del modulo sono
testati su Python 3.11 e 3.13, le versioni del core di NS8. I test dell'interfaccia vengono
eseguiti sull'immagine Node.js di `build-images.sh`.

## Traduzioni

L'interfaccia è tradotta in inglese, francese, italiano, tedesco, spagnolo, portoghese,
portoghese brasiliano e basco, in `ui/public/i18n/<lang>/translation.json`. Questo README è
tradotto in francese, spagnolo, italiano e tedesco, in `README.<lang>.md`.
