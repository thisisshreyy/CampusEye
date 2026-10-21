#!/bin/sh
# Run only on a new PostgreSQL volume. The API owns its schema without superuser rights.
set -eu
psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" --set=app_password="$APP_DB_PASSWORD" --set=ON_ERROR_STOP=1 <<'SQL'
CREATE ROLE campuseye LOGIN PASSWORD :'app_password' NOSUPERUSER NOCREATEDB NOCREATEROLE;
GRANT CONNECT ON DATABASE :"DBNAME" TO campuseye;
GRANT USAGE, CREATE ON SCHEMA public TO campuseye;
SQL
