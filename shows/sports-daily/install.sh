#!/usr/bin/env bash
# Installs what Bounce Back's tests need, with the command it is given: bash shows/sports-daily/install.sh pip install
set -euo pipefail
"$@" -r "$(dirname "$0")/requirements.txt"
