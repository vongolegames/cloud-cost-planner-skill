#!/bin/sh
# 검증과 테스트를 통과하면 dist/cloud-cost-planner.skill(claude.ai 업로드용 zip)을 만든다.
set -eu
ROOT=$(cd "$(dirname "$0")/.." && pwd)
SKILL="$ROOT/skills/cloud-cost-planner"
cd "$ROOT"

python3 -m unittest discover -s tests
if command -v claude >/dev/null 2>&1; then
  claude plugin validate "$ROOT"
else
  echo "claude CLI 없음: 매니페스트 검증을 건너뜀"
fi

VERSION=$(python3 -c "import json; print(json.load(open('.claude-plugin/plugin.json'))['version'])")
MVERSION=$(python3 -c "import json; print(json.load(open('.claude-plugin/marketplace.json'))['plugins'][0]['version'])")
if [ "$VERSION" != "$MVERSION" ]; then
  echo "버전 불일치: plugin.json $VERSION, marketplace.json $MVERSION" >&2
  exit 1
fi

mkdir -p dist
OUT="$ROOT/dist/cloud-cost-planner.skill"
rm -f "$OUT"
( cd "$ROOT/skills" && zip -qr -X "$OUT" cloud-cost-planner -x '*/__pycache__/*' '*.pyc' '*/.DS_Store' )
echo "만듦: dist/cloud-cost-planner.skill (v$VERSION)"
unzip -l "$OUT" | tail -n +4 | sed '$d' | sed '$d'
