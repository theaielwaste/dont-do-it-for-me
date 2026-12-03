#!/usr/bin/env bash
# WSL entry point. Setup is the Linux path. This script only checks that you
# are inside WSL, then continues. It is not a native Windows installer.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"
main_wsl "$@"
