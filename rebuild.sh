#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ -n "${PYTHONOPTIMIZE:-}" ]]; then echo "Enable Python assertions for QA"; exit 1; fi
case "${1:-}" in
  ""|--offline)
    python scripts/acquire.py "$@"
    python scripts/check.py
    python scripts/stage.py
    python scripts/clean.py
    python scripts/verify.py ;;
  --clean-inputs) echo "Starting at validated Parquet. Raw and staging checks skipped." ;;
  *) echo "Usage: bash rebuild.sh [--offline|--clean-inputs]"; exit 2 ;;
esac
python scripts/database.py
python scripts/kpis.py
python scripts/brief_checks.py
python scripts/workbook_inputs.py
python scripts/check_excel.py
python dashboard/build.py
python dashboard/powerbi.py
python dashboard/verify_snapshot.py
