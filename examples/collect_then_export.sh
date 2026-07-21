#!/usr/bin/env bash
set -euo pipefail
# Example pipeline: start from the bundled sample, export SFT JSONL
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
drillwright export "$ROOT/data/samples/appsec_vuln_loc.sample.jsonl" \
  --format sft \
  --out "$ROOT/data/appsec.sft.jsonl"
echo "Wrote $ROOT/data/appsec.sft.jsonl"
