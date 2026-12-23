#!/usr/bin/env bash
set -euo pipefail

[[ "$BRANCH" == "feature/novaskill-v2" && "$CONTEXT" == production ]]
python -m pip install --disable-pip-version-check --quiet playwright==1.66.1
python -m playwright install --only-shell chromium
# Netlify may restore the last publish directory. Never reuse its contents.
if [[ -e dist || -L dist ]]; then
  mv -- dist "$(mktemp -d)/previous"
fi
python tests/site.py build dist
NOVASKILL_ROOT="$PWD/dist" python tests/regression.py chromium
