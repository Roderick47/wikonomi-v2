#!/usr/bin/env bash
set -euo pipefail

pip install -r requirements.txt
python wikonomi/manage.py generate_default_og_image
# A successful build makes /v3/ available as a preview. The classic homepage
# remains the default. WIKONOMI_V3=0 skips the preview and all Node work.
if [[ "${WIKONOMI_V3:-1}" == "1" ]]; then
    (cd frontend && npm ci --no-audit --no-fund && npm run build:django)
fi
python wikonomi/manage.py collectstatic --noinput
if [[ "${WIKONOMI_V3:-1}" == "1" ]]; then
    python wikonomi/manage.py check_v3_assets
fi
