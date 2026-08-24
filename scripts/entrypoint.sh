#!/bin/sh
set -e

DB_HOST="${DB_HOST:-db}"
DB_PORT="${DB_PORT:-5432}"

until nc -z "$DB_HOST" "$DB_PORT"; do
  echo "Waiting for PostgreSQL at $DB_HOST:$DB_PORT..."
  sleep 1
done

python manage.py migrate --noinput
python manage.py collectstatic --noinput
python manage.py compilemessages || true
python manage.py seed_aleef

if [ "$CREATE_SUPERUSER" = "1" ]; then
  python manage.py createsuperuser --noinput || true
fi

gunicorn config.wsgi:application --bind 0.0.0.0:8000
