# ns8-launcher

[English](README.md) · **Français** · [Español](README.es.md) · [Italiano](README.it.md) · [Deutsch](README.de.md)

Une page d'accueil pour un cluster [NethServer 8](https://github.com/NethServer/ns8-core).
Elle liste toutes les applications publiées avec un nom d'hôte sur n'importe quel nœud, avec
leur nom et leur logo, ainsi que des liens externes et les contacts du support.

La page fonctionne selon deux modes :

- `public` : pas de connexion, toutes les applications sont visibles.
- `ldap` : les utilisateurs d'un domaine utilisateurs se connectent d'abord. Chaque application
  peut être réservée à certains groupes LDAP, tout comme chaque lien externe. Une application ou
  un lien sans groupe est visible par tous les utilisateurs connectés. Les visiteurs anonymes ne
  voient que le formulaire de connexion.

Une connexion dure 8 heures, ou jusqu'à la fermeture du navigateur. Avec
« Rester connecté pendant 7 jours », elle dure 7 jours et chaque visite la
prolonge ; le compte et ses groupes sont alors relus dans LDAP au plus une fois par heure. Un
compte verrouillé ou supprimé perd donc sa session.

La page est toujours servie en HTTPS. Let's Encrypt est facultatif. Le clonage, le déplacement
et la restauration le désactivent, parce que le nouvel hôte peut ne pas atteindre Internet :
réactivez-le depuis la page Paramètres.

## Installer

    add-module ghcr.io/stephdl/launcher:latest 1

La commande renvoie le nom de l'instance, comme `launcher1`.

## Configurer

    api-cli run configure-module --agent module/launcher1 --data - <<EOF
    {
      "host": "home.example.org",
      "lets_encrypt": true,
      "auth_mode": "ldap",
      "ldap_domain": "example.org"
    }
    EOF

`auth_mode` vaut `public` ou `ldap`. `ldap_domain` est obligatoire en mode `ldap`.

En mode `ldap`, le paramètre facultatif `password_portal_url` ajoute un bouton
« Changer mon mot de passe » pour les utilisateurs connectés. Il pointe vers le portail
utilisateur NS8, comme `https://node1.example.org/users-admin/example.org/`. L'interface
d'administration propose la même URL que la page du domaine du core ; les utilisateurs doivent
pouvoir joindre cet hôte. Une chaîne vide supprime le bouton, et le mode public l'efface.

`get-health` fournit à la page État ses compteurs, l'état du dernier rafraîchissement et
indique si la page répond. Elle ne contacte pas le domaine utilisateurs.

Le contenu de la page se définit avec `set-settings` et se lit avec `get-settings` : phrase
d'accueil, logo (PNG ou JPEG en base64, 512 Ko au maximum), contacts du support, catégories,
liens externes, et réglages propres à chaque application (masquée, nom, catégorie, groupes). Les
liens externes peuvent eux aussi être réservés à des groupes : un lien sans groupe est visible
par tous les utilisateurs connectés. L'interface d'administration NS8 du module couvre tout
cela.

## Comment la liste des applications est construite

`bin/refresh-apps` appelle `list-routes` sur chaque instance Traefik du cluster et garde les
routes qui ont un nom d'hôte. Le nom affiché vient du libellé de l'instance, puis des
métadonnées du dépôt ; le logo vient des métadonnées du dépôt, mis en cache localement. Le
résultat est `state/launcher/apps.json`. Quand un Traefik ne répond pas, ses applications
précédentes sont conservées et l'ID de son nœud est listé dans `failed_nodes`.

Les routes dont le chemin se termine par une extension de fichier statique (XML, JSON, CSS, JS,
polices, images) sont masquées au départ, comme les routes autoconfig de ns8-automx. Elles
restent listées dans la page Applications, où l'administrateur peut les afficher.

La liste est rafraîchie :

- sur `hosts-changed`, émis par Traefik quand les noms d'hôte de ses routes changent ;
- sur `module-removed`, parce que Traefik retire les routes d'un module supprimé sans émettre
  `hosts-changed`. Les réglages des applications supprimées sont effacés ;
- toutes les heures, pour rattraper les événements manqués pendant que le module était arrêté ;
- à la demande, avec l'action `refresh-apps` (le bouton Rafraîchir de la page Applications).

Le module a besoin de `traefik@any:routeadm` pour lire les routes de chaque nœud, de
`cluster:reader` pour lire les métadonnées du dépôt, et de `cluster:accountconsumer` pour lier
le domaine utilisateurs.

## Journaux et CrowdSec

Le conteneur écrit dans journald avec l'étiquette `launcher`. Chaque requête est consignée avec
l'adresse du client et le code de statut, comme
`192.0.2.10 "POST /api/login" 401 18ms`. Une connexion consigne aussi
`login failed user='alice' ip=192.0.2.10` ou
`login ok user='alice' ip=192.0.2.10 remember=False`, et une session conservée d'un compte
verrouillé ou supprimé consigne `session revoked user='alice' ip=192.0.2.10`.

Les codes de statut sont exacts : 401 pour une connexion échouée ou une session absente, 429
quand une adresse a fait 10 connexions échouées en 15 minutes, 404 pour les chemins inconnus.
Traefik consigne les mêmes requêtes. Le scénario CrowdSec `http-generic-401-bf` bannit donc une
adresse après 5 connexions échouées à la suite.

## Désinstaller

    remove-module --no-preserve launcher1

## Débogage

    runagent -m launcher1 env
    runagent -m launcher1 systemctl --user status launcher.service launcher-refresh.timer
    journalctl -t launcher -t launcher-refresh
    runagent -m launcher1 cat launcher/apps.json

## Tests

Testez le module avec le script `test-module.sh` :

    ./test-module.sh <NODE_ADDR> ghcr.io/stephdl/launcher:latest

Les tests sont écrits avec [Robot Framework](https://robotframework.org/).
Les cas étiquetés `ui` prennent des captures d'écran des pages d'administration et de la page
launcher.

Les tests unitaires n'ont besoin que de podman. Ils s'exécutent dans des conteneurs et ne
modifient rien dans l'arborescence des sources :

    tests/unit/run.sh

Le serveur web est testé sur l'image Python de son Containerfile. Les scripts du module sont testés avec Python 3.11 et 3.13, les versions du core NS8. Les tests de l'interface s'exécutent sur l'image Node.js de `build-images.sh`.

## Traductions

L'interface est traduite en anglais, français, italien, allemand, espagnol, portugais,
portugais du Brésil et basque, dans `ui/public/i18n/<lang>/translation.json`. Ce README est
traduit en français, espagnol, italien et allemand, dans `README.<lang>.md`.
