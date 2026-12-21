#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate

if [ "${AUTO_SEED_DATA:-False}" = "True" ] || [ "${AUTO_SEED_DATA:-false}" = "true" ]; then
  python manage.py seed_data
fi
