#!/usr/bin/env bash
# One-shot pipeline for ThroughTheMountains root OR any graphical variant (`variants/<slug>`).
# Runs: generate_assets.py -> test_watchface.mjs -> zeus build -> generate_qr.py -> cleanup.
#
# Usage:
#   bash scripts/build_variant.sh                      # builds root watchface
#   bash scripts/build_variant.sh variants/alpine-hud  # builds a specific variant

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET_REL="${1:-.}"

if [[ "$TARGET_REL" == "." || "$TARGET_REL" == "root" ]]; then
  WORK_DIR="$REPO_ROOT"
else
  WORK_DIR="$REPO_ROOT/$TARGET_REL"
fi

if [[ ! -f "$WORK_DIR/app.json" ]]; then
  echo "Error: $WORK_DIR/app.json not found." >&2
  exit 1
fi

echo "=== [1/4] Generating assets in $WORK_DIR ==="
(cd "$WORK_DIR" && python3 scripts/generate_assets.py)

echo "=== [2/4] Running offline runtime & asset tests ==="
(cd "$WORK_DIR" && node scripts/test_watchface.mjs)

echo "=== [3/4] Building with Zeus CLI (Amazfit T-Rex 3 Pro 48mm) ==="
(cd "$WORK_DIR" && timeout 300 zeus build --target "Amazfit T-Rex 3 Pro (48mm)" | tail -n 12)

echo "=== [4/4] Exporting .zab/.zpk and generating QR code ==="
(cd "$WORK_DIR" && python3 scripts/generate_qr.py)

# Clean temporary timestamped Zeus .zab files (keep only our stable *-v*.zab)
APP_ID="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["app"]["appId"])' "$WORK_DIR/app.json")"
rm -f "$WORK_DIR"/dist/"${APP_ID}"-*.zab

echo "=== Build Complete ==="
ls -lh "$WORK_DIR/dist/" "$WORK_DIR/docs/"
