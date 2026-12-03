#!/usr/bin/env bash
# Linux bootstrap, including WSL. WSL uses this same path.
# Native Windows is out of scope. Install WSL Ubuntu and run this inside it.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"
main_linux "$@"
