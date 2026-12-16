#!/usr/bin/env bash

# Install dependencies
pip install -r requirements.txt

# Generate the default social preview image before collecting static files
python wikonomi/manage.py generate_default_og_image

if [[ "${WIKONOMI_V3:-0}" == "1" ]]; then
    (cd frontend && npm ci --no-audit --no-fund && npm run build:django) || exit 1
fi

# Collect static files for production
python wikonomi/manage.py collectstatic --noinput

# Run migrations
python wikonomi/manage.py migrate --noinput
