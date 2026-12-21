#!/usr/bin/env bash
set -euo pipefail

pip install -r requirements.txt
python wikonomi/manage.py generate_default_og_image
(cd frontend && npm ci --no-audit --no-fund && npm run build:django)
python wikonomi/manage.py collectstatic --noinput
python wikonomi/manage.py check_v3_assets
