#!/bin/bash
set -e

echo "Running database migrations..."
python manage.py migrate

echo "Collecting static files..."
python manage.py collectstatic --noinput

echo "Seeding database..."
python manage.py seed --users 5 --stocks 20 || true

echo "Starting gunicorn..."
exec "$@"