#!/bin/sh
# Write a PostgreSQL custom-format archive. Backups contain biometric data;
# store them on encrypted storage with access limited to the database operator.
set -eu
umask 077
[ "$#" -eq 1 ] || { echo 'Usage: sh deploy/backup.sh /secure/path/backup.dump' >&2; exit 1; }
[ ! -e "$1" ] || { echo 'Refusing to overwrite an existing backup' >&2; exit 1; }
docker compose -f docker-compose.prod.yml exec -T db sh -c 'pg_dump -U postgres -d "$POSTGRES_DB" -Fc' > "$1.partial"
mv "$1.partial" "$1"
