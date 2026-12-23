#!/usr/bin/env bash
set -euo pipefail

[[ "$BRANCH" == "feature/novaskill-v2" && "$CONTEXT" == production ]]
python -m pip install --disable-pip-version-check --quiet playwright==1.66.1
python -m playwright install --only-shell chromium
python tests/site.py build dist
NOVASKILL_ROOT="$PWD/dist" python tests/regression.py chromium
