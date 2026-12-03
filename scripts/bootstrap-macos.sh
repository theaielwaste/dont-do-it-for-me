#!/usr/bin/env bash
# macOS bootstrap. Same rules as Linux: backup, never overwrite, kickstart by default.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"
main_macos "$@"
