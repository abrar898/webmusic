#!/usr/bin/env bash
# Render build step: install, collect static, migrate, and seed demo music.
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input
python manage.py seed_demo

# Optional admin account: set DJANGO_SUPERUSER_USERNAME / _EMAIL / _PASSWORD in Render.
if [[ -n "$DJANGO_SUPERUSER_PASSWORD" ]]; then
  python manage.py createsuperuser --no-input || true
fi
