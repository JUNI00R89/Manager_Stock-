#!/bin/sh
# El volumen persistente se monta como root: se le asigna al usuario de la app
# y el servidor corre SIN privilegios de root.
set -eu
mkdir -p /data
chown -R app:app /data
# --proxy-headers: la plataforma (HTTPS) está delante; así se ve la IP real del cliente
# para los límites de intentos de inicio de sesión.
exec setpriv --reuid=app --regid=app --init-groups \
  uvicorn backend.main:app --host 0.0.0.0 --port "${PORT:-8000}" \
  --proxy-headers --forwarded-allow-ips="${FORWARDED_ALLOW_IPS:-*}" --no-server-header
