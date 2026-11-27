#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $EUID == 0 && $(pwd -P) == /opt/unbound-dashboard ]]
[[ -f /etc/unbound-dashboard/dashboard.conf ]]
[[ -z $(git status --porcelain --untracked-files=no) ]] || { echo "Commit or restore local changes first"; exit 1; }
old=$(git rev-parse HEAD)
python3 - <<'PY'
import sqlite3
from pathlib import Path
p=Path('/var/lib/unbound-dashboard/history.sqlite')
if p.exists():
    with sqlite3.connect(p) as src, sqlite3.connect('/var/lib/unbound-dashboard/history.pre-update.sqlite') as dst:
        src.backup(dst)
PY
git pull --ff-only
if ! python3 -m unittest discover -s tests; then
  git reset --keep "$old"
  exit 1
fi
bash install.sh
