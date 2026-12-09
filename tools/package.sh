#!/bin/sh
# If validation and tests pass, build dist/cloud-cost-planner.skill (zip for uploading to claude.ai).
set -eu
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PLUGIN="$ROOT/plugins/cloud-cost-planner"
cd "$ROOT"

python3 -m unittest discover -s tests
if command -v claude >/dev/null 2>&1; then
  claude plugin validate --strict "$ROOT"
  claude plugin validate --strict "$PLUGIN"
else
  echo "no claude CLI: skipping manifest validation"
fi

VERSION=$(python3 -c "import json; print(json.load(open('plugins/cloud-cost-planner/.claude-plugin/plugin.json'))['version'])")
MVERSION=$(python3 -c "import json; print(json.load(open('.claude-plugin/marketplace.json'))['plugins'][0]['version'])")
if [ "$VERSION" != "$MVERSION" ]; then
  echo "version mismatch: plugin.json $VERSION, marketplace.json $MVERSION" >&2
  exit 1
fi

mkdir -p dist
OUT="$ROOT/dist/cloud-cost-planner.skill"
rm -f "$OUT"
( cd "$PLUGIN/skills" && zip -qr -X "$OUT" cloud-cost-planner -x '*/__pycache__/*' '*.pyc' '*/.DS_Store' )
echo "built: dist/cloud-cost-planner.skill (v$VERSION)"
unzip -l "$OUT" | tail -n +4 | sed '$d' | sed '$d'
