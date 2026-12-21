#!/usr/bin/env bash
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt
python manage.py collectstatic --no-input

if [ "${RUN_MIGRATIONS:-False}" = "True" ] || [ "${RUN_MIGRATIONS:-false}" = "true" ]; then
  python manage.py migrate --no-input
fi

if [ "${AUTO_SEED_DATA:-False}" = "True" ] || [ "${AUTO_SEED_DATA:-false}" = "true" ]; then
  python manage.py seed_data
fi
