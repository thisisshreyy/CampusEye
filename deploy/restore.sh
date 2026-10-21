#!/bin/sh
# Restore only into a separately created, empty disposable database. The caller
# supplies its DSN explicitly; this script never drops or cleans an existing DB.
set -eu
[ "$#" -eq 2 ] || { echo 'Usage: sh deploy/restore.sh backup.dump empty_database_dsn' >&2; exit 1; }
pg_restore --exit-on-error --single-transaction --no-owner --no-privileges --dbname="$2" "$1"
