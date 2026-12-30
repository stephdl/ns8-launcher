# ns8-launcher

[English](README.md) · [Français](README.fr.md) · **Español** · [Italiano](README.it.md) · [Deutsch](README.de.md)

Una página de inicio para un clúster [NethServer 8](https://github.com/NethServer/ns8-core).
Enumera todas las aplicaciones publicadas con un nombre de host en cualquier nodo, con su nombre
y su logotipo, además de enlaces externos y contactos de soporte.

La página funciona en dos modos:

- `public`: sin inicio de sesión, todas las aplicaciones son visibles.
- `ldap`: los usuarios de un dominio de usuarios inician sesión primero. Cada aplicación se puede
  restringir a algunos grupos LDAP, igual que cada enlace externo. Una aplicación o un enlace sin
  grupo es visible para todos los usuarios que hayan iniciado sesión. Los visitantes anónimos
  solo ven el formulario de inicio de sesión.

Una sesión dura 8 horas, o hasta que se cierra el navegador. Con "Mantener la sesión durante 7
días" dura 7 días y cada visita la prolonga; la cuenta y sus grupos se vuelven a leer
entonces de LDAP como máximo una vez por hora, así que una cuenta bloqueada o eliminada pierde su
sesión.

La página siempre se sirve por HTTPS. Let's Encrypt es opcional. La clonación, el traslado y la
restauración lo desactivan, porque el host nuevo puede no alcanzar Internet: vuelva a activarlo
desde la página Ajustes.

## Instalación

    add-module ghcr.io/stephdl/launcher:latest 1

La salida devuelve el nombre de la instancia, como `launcher1`.

## Configuración

    api-cli run configure-module --agent module/launcher1 --data - <<EOF
    {
      "host": "home.example.org",
      "lets_encrypt": true,
      "auth_mode": "ldap",
      "ldap_domain": "example.org"
    }
    EOF

`auth_mode` es `public` o `ldap`. `ldap_domain` es obligatorio en modo `ldap`.

En modo `ldap`, el parámetro opcional `password_portal_url` añade un botón "Cambiar contraseña"
para los usuarios que hayan iniciado sesión. Apunta al portal de usuario de NS8, como
`https://node1.example.org/users-admin/example.org/`. La interfaz de administración propone la
misma URL que la página de dominios del núcleo; los usuarios deben poder alcanzar ese host. Una
cadena vacía elimina el botón, y el modo público la borra.

`get-health` da a la página Estado sus contadores, el estado de la última actualización y si la
página responde. No contacta con el dominio de usuarios.

El contenido de la página se define con `set-settings` y se lee con `get-settings`: frase de
bienvenida, logotipo (PNG o JPEG en base64, 512 KB como máximo), contactos de soporte,
categorías, enlaces externos y ajustes por aplicación (oculta, nombre, categoría, grupos). Los
enlaces externos también se pueden restringir a grupos: un enlace sin grupo es visible para todos
los usuarios que hayan iniciado sesión. La interfaz de administración del módulo en NS8 lo cubre
todo.

## Cómo se construye la lista de aplicaciones

`bin/refresh-apps` llama a `list-routes` en cada instancia de Traefik del clúster y conserva las
rutas que tienen un nombre de host. El nombre mostrado procede de la etiqueta de la instancia, y
si no, de los metadatos del repositorio; el logotipo, de los metadatos del repositorio, guardado
en caché local. El resultado es `state/launcher/apps.json`. Cuando un Traefik no responde, se
conservan sus aplicaciones anteriores y su ID de nodo figura en `failed_nodes`.

Las rutas cuya dirección URL termina en una extensión de archivo estático (XML, JSON, CSS, JS, fuentes,
imágenes) empiezan ocultas, como las rutas de autoconfiguración de ns8-automx. Siguen figurando
en la página Aplicaciones, donde el administrador puede mostrarlas.

La lista se actualiza:

- con `hosts-changed`, emitido por Traefik cuando cambian los nombres de host de sus rutas;
- con `module-removed`, porque Traefik elimina las rutas de un módulo eliminado sin emitir
  `hosts-changed`. Los ajustes de las aplicaciones eliminadas se borran;
- cada hora, para recoger los eventos perdidos mientras el módulo estaba detenido;
- a petición, con la acción `refresh-apps` (el botón Actualizar de la página Aplicaciones).

El módulo necesita `traefik@any:routeadm` para leer las rutas de todos los nodos,
`cluster:reader` para leer los metadatos del repositorio y `cluster:accountconsumer` para
vincular el dominio de usuarios.

## Registros y CrowdSec

El contenedor escribe en journald con la etiqueta `launcher`. Cada petición se registra con la
dirección del cliente y el código de estado, como `192.0.2.10 "POST /api/login" 401 18ms`. Un
inicio de sesión registra además `login failed user='alice' ip=192.0.2.10` o
`login ok user='alice' ip=192.0.2.10 remember=False`, y una sesión conservada de una cuenta
bloqueada o eliminada registra `session revoked user='alice' ip=192.0.2.10`.

Los códigos de estado son exactos: 401 para un inicio de sesión fallido o una sesión ausente, 429
cuando una dirección ha hecho 10 inicios de sesión fallidos en 15 minutos, 404 para rutas
desconocidas. Traefik registra las mismas peticiones, así que el escenario
`http-generic-401-bf` de CrowdSec bloquea una dirección tras 5 inicios de sesión fallidos
seguidos.

## Desinstalación

    remove-module --no-preserve launcher1

## Depuración

    runagent -m launcher1 env
    runagent -m launcher1 systemctl --user status launcher.service launcher-refresh.timer
    journalctl -t launcher -t launcher-refresh
    runagent -m launcher1 cat launcher/apps.json

## Pruebas

Pruebe el módulo con el script `test-module.sh`:

    ./test-module.sh <NODE_ADDR> ghcr.io/stephdl/launcher:latest

Las pruebas están hechas con [Robot Framework](https://robotframework.org/).
Los casos etiquetados `ui` toman capturas de pantalla de las páginas de administración y de la
página del launcher.

Las pruebas unitarias solo necesitan podman. Se ejecutan en contenedores y no cambian nada en el
árbol de fuentes:

    tests/unit/run.sh

El servidor web se prueba con la imagen de Python de su Containerfile. Los scripts del módulo se prueban con Python 3.11 y 3.13, las versiones del núcleo de NS8. Las pruebas de la interfaz se ejecutan con la imagen de Node.js de `build-images.sh`.

## Traducciones

La interfaz está traducida al inglés, francés, italiano, alemán, español, portugués, portugués de
Brasil y euskera, en `ui/public/i18n/<lang>/translation.json`. Este README está
traducido al francés, español, italiano y alemán, en `README.<lang>.md`.
