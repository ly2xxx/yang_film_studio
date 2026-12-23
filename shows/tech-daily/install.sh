#!/usr/bin/env bash
# The shows' engine, at the commit that the show's workflow names, in .vdlc-engine, and its packages.
# What follows the script's name installs them: bash shows/tech-daily/install.sh pip install
set -euo pipefail
cd "$(dirname "$0")/../.."
commit=$(grep -oP 'uses: ly2xxx/\.vdlc-shows/\S+@\K[0-9a-f]{40}\b' .github/workflows/safe-mode.yml)
git init -q .vdlc-engine
git -C .vdlc-engine fetch -q --depth 1 https://github.com/ly2xxx/.vdlc-shows "$commit"
git -C .vdlc-engine checkout -q --force --detach FETCH_HEAD
"$@" -r .vdlc-engine/requirements.txt
