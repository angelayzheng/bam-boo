#!/bin/bash
set -euo pipefail

if ! mountpoint -q /data; then
    echo "Mount the production data volume at /data before starting." >&2
    exit 1
fi

mkdir -p /data/challenges /data/media
chown www-data:www-data /data /data/challenges /data/media

# Migrations need access to the volume attached to this Machine.
setpriv --reuid=www-data --regid=www-data --init-groups python manage.py migrate --noinput

setpriv --reuid=www-data --regid=www-data --init-groups gunicorn config.wsgi:application \
    --bind 127.0.0.1:8000 --workers 2 --timeout 300 --no-control-socket &
django_pid=$!
nginx -g 'daemon off;' &
nginx_pid=$!

stop() {
    kill -TERM "$django_pid" 2>/dev/null || true
    kill -QUIT "$nginx_pid" 2>/dev/null || true
    wait "$django_pid" "$nginx_pid" || true
}

trap 'stop; exit 0' TERM INT
status=1
wait -n "$django_pid" "$nginx_pid" || status=$?
stop
exit "$status"

