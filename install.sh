#!/usr/bin/env bash
set -euo pipefail
repo_dir=$(cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
exec python3 "$repo_dir/scripts/install.py" "$@"
