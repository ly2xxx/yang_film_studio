#!/usr/bin/env bash
# The shows' engine, at the commit that the show's workflow names, in .vdlc-engine, and its packages.
# What follows the script's name installs them: bash shows/sports-daily/install.sh pip install
set -euo pipefail
cd "$(dirname "$0")/../.."
commit=$(sed -n 's#^ *uses: ly2xxx/\.vdlc-shows/[^@]*@\([0-9a-f]\{40\}\).*#\1#p' .github/workflows/bounce-back.yml)
if [ -z "$commit" ]; then
  echo "bounce-back.yml doesn't name the engine's full commit after the @" >&2
  exit 1
fi
git init -q .vdlc-engine
git -C .vdlc-engine fetch -q --depth 1 https://github.com/ly2xxx/.vdlc-shows "$commit"
git -C .vdlc-engine checkout -q --force --detach FETCH_HEAD
"$@" -r shows/sports-daily/requirements.txt   # for the tools that this show still has
"$@" -r .vdlc-engine/requirements.txt
