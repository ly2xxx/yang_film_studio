#!/usr/bin/env bash
# What the show's tests need. The words after the script's name install it: bash shows/tech-daily/install.sh pip install
set -euo pipefail
cd "$(dirname "$0")/../.."
"$@" -r shows/tech-daily/requirements.txt
