#!/usr/bin/env bash
# Safety checks for the bootstrap scripts. They use a fake HOME and do not
# touch the real Neovim or git config.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$REPO/scripts/lib/common.sh"
unset GIT_CONFIG_GLOBAL || true
unset GIT_CONFIG_SYSTEM || true

fail() {
  printf '%s\n' "$*" >&2
  exit 1
}

if ! version_ge 0.12.7 0.12.7; then fail "equal versions should pass"; fi
if ! version_ge 0.12.7 0.11.0; then fail "greater version should pass"; fi
if version_ge 0.11.0 0.12.7; then fail "lesser version should fail"; fi
if ! version_ge 2.43.0 2.43.0; then fail "git floor equal"; fi
if ! version_ge 2.50.0 2.43.0; then fail "git newer"; fi
if version_ge 2.39.1 2.43.0; then fail "git older"; fi
if ! version_ge 0.13.0-dev 0.12.7; then fail "dev build newer than stable"; fi

ROOT="$(mktemp -d)"
trap 'rm -rf "$ROOT"' EXIT

make_bin() {
  local bindir="$1"
  mkdir -p "$bindir"
  cat > "$bindir/nvim" <<'EOF'
#!/bin/sh
printf '%s\n' "NVIM v0.12.7"
EOF
  cat > "$bindir/curl" <<'EOF'
#!/bin/sh
if [ -n "${DDIFM_CURL_LOG:-}" ]; then
  printf '%s\n' "$*" >> "$DDIFM_CURL_LOG"
fi
exit 99
EOF
  chmod +x "$bindir/nvim" "$bindir/curl"
}

KICK="$ROOT/kickstart-src"
mkdir -p "$KICK"
printf '%s\n' "-- kickstart test fixture" > "$KICK/init.lua"
git -C "$KICK" init -b master >/dev/null
git -C "$KICK" add init.lua
git -C "$KICK" -c user.name=BootstrapTest -c user.email=bootstrap@invalid commit -m fixture >/dev/null

run_bootstrap() {
  local home="$1"
  shift
  local bindir="$home/bin"
  local curl_log="$home/curl.log"
  make_bin "$bindir"
  : > "$curl_log"
  # stdin is not a terminal, so the script must not ask for a name or email.
  env \
    HOME="$home" \
    XDG_CONFIG_HOME="$home/.config" \
    GIT_CONFIG_NOSYSTEM=1 \
    PATH="$bindir:/usr/bin:/bin" \
    DDIFM_NEOVIM_VERSION=0.12.7 \
    DDIFM_SKIP_PACKAGE_INSTALL=1 \
    DDIFM_KICKSTART_URL="$KICK" \
    DDIFM_BACKUP_ROOT="$home/backups" \
    DDIFM_CURL_LOG="$curl_log" \
    bash "$REPO/scripts/bootstrap-linux.sh" "$@" </dev/null
  if [[ -s "$curl_log" ]]; then
    fail "curl was invoked: $(cat "$curl_log")"
  fi
}

backup_count() {
  find "$1/backups" -name '*.sha256' 2>/dev/null | wc -l | tr -d ' '
}

# Wrong OS scripts must refuse before writing.
REFUSE="$ROOT/refuse"
mkdir -p "$REFUSE"
if bash "$REPO/scripts/bootstrap-macos.sh" --dry-run >"$REFUSE/macos.out" 2>"$REFUSE/macos.err"; then
  fail "macos script should refuse on linux"
fi
grep -q "WSL" "$REFUSE/macos.err"
grep -q "learn.microsoft.com/en-us/windows/wsl/install" "$REFUSE/macos.err"
if bash "$REPO/scripts/bootstrap-wsl.sh" --dry-run >"$REFUSE/wsl.out" 2>"$REFUSE/wsl.err"; then
  fail "wsl script should refuse outside WSL"
fi
grep -q "learn.microsoft.com/en-us/windows/wsl/install" "$REFUSE/wsl.err"
grep -q "win32yank" "$REPO/scripts/lib/common.sh"
grep -q "clip.exe" "$REPO/scripts/lib/common.sh"

# Dry run writes nothing.
DRY="$ROOT/dry/home"
mkdir -p "$DRY"
run_bootstrap "$DRY" --dry-run >"$ROOT/dry.out"
grep -q "kickstart" "$ROOT/dry.out"
grep -q "Dry run" "$ROOT/dry.out"
if [[ -e "$DRY/.config/nvim" ]]; then
  fail "dry run created a neovim config"
fi
if [[ -e "$DRY/.gitconfig" ]]; then
  fail "dry run created a gitconfig"
fi

# Existing config is backed up and left byte-for-byte.
KEEP="$ROOT/keep/home"
mkdir -p "$KEEP/.config/nvim"
printf '%s\n' "user config" > "$KEEP/.config/nvim/init.lua"
printf '%s\n' "dot" > "$KEEP/.config/nvim/.keep"
before="$(sha256sum "$KEEP/.config/nvim/init.lua" | awk '{print $1}')"
run_bootstrap "$KEEP" >"$ROOT/keep.out"
after="$(sha256sum "$KEEP/.config/nvim/init.lua" | awk '{print $1}')"
[[ "$before" == "$after" ]] || fail "existing init.lua changed"
grep -q "user config" "$KEEP/.config/nvim/init.lua"
if grep -q "kickstart test fixture" "$KEEP/.config/nvim/init.lua"; then
  fail "kickstart was written over an existing config"
fi
[[ "$(backup_count "$KEEP")" -ge 1 ]] || fail "existing config was not backed up"
found=0
while IFS= read -r snap; do
  if [[ -f "$snap/init.lua" ]] && grep -q "user config" "$snap/init.lua"; then
    found=1
  fi
done < <(find "$KEEP/backups" -type d -name 'nvim-config.*')
[[ "$found" -eq 1 ]] || fail "backup is missing the original init.lua"
count_after_first="$(backup_count "$KEEP")"
run_bootstrap "$KEEP" >/dev/null
[[ "$(backup_count "$KEEP")" == "$count_after_first" ]] || fail "identical re-run created another backup"

# A symlinked config is not replaced.
LINK="$ROOT/link/home"
mkdir -p "$LINK/real-nvim"
printf '%s\n' "linked user" > "$LINK/real-nvim/init.lua"
mkdir -p "$LINK/.config"
ln -s "$LINK/real-nvim" "$LINK/.config/nvim"
run_bootstrap "$LINK" >/dev/null
[[ "$(readlink "$LINK/.config/nvim")" == "$LINK/real-nvim" ]] || fail "symlink was replaced"
grep -q "linked user" "$LINK/real-nvim/init.lua"

# Empty config gets kickstart once, and a re-run does not edit it.
FRESH="$ROOT/fresh/home"
mkdir -p "$FRESH"
run_bootstrap "$FRESH" >"$ROOT/fresh.out"
grep -q "kickstart test fixture" "$FRESH/.config/nvim/init.lua"
fresh_hash="$(sha256sum "$FRESH/.config/nvim/init.lua" | awk '{print $1}')"
run_bootstrap "$FRESH" >/dev/null
[[ "$(sha256sum "$FRESH/.config/nvim/init.lua" | awk '{print $1}')" == "$fresh_hash" ]] || fail "second run edited kickstart"
third_before="$(backup_count "$FRESH")"
run_bootstrap "$FRESH" >/dev/null
[[ "$(backup_count "$FRESH")" == "$third_before" ]] || fail "third run added a backup"

# Plain path does not create a Neovim config.
PLAIN="$ROOT/plain/home"
mkdir -p "$PLAIN"
run_bootstrap "$PLAIN" --plain >"$ROOT/plain.out"
grep -q "Plain Neovim path" "$ROOT/plain.out"
if [[ -e "$PLAIN/.config/nvim" ]]; then
  fail "--plain created a neovim config"
fi

# Git defaults fill only unset keys, including when XDG and ~/.gitconfig both exist.
GIT="$ROOT/git/home"
mkdir -p "$GIT/.config/git"
git -C "$REPO" config --file "$GIT/.gitconfig" user.name "Ada"
git -C "$REPO" config --file "$GIT/.config/git/config" pull.ff false
run_bootstrap "$GIT" >"$ROOT/git.out"
[[ "$(git -C "$REPO" config --file "$GIT/.gitconfig" --get user.name)" == "Ada" ]] || fail "user.name changed"
[[ "$(git -C "$REPO" config --file "$GIT/.config/git/config" --get pull.ff)" == "false" ]] || fail "xdg pull.ff changed"
if git -C "$REPO" config --file "$GIT/.gitconfig" --get pull.ff >/dev/null 2>&1; then
  fail "pull.ff was written over an existing XDG value"
fi
[[ "$(git -C "$REPO" config --file "$GIT/.gitconfig" --get init.defaultBranch)" == "main" ]] || fail "default branch was not set"
if git -C "$REPO" config --file "$GIT/.gitconfig" --get user.email >/dev/null 2>&1; then
  fail "user.email was invented"
fi
git_hash="$(sha256sum "$GIT/.gitconfig" | awk '{print $1}')"
run_bootstrap "$GIT" >/dev/null
[[ "$(sha256sum "$GIT/.gitconfig" | awk '{print $1}')" == "$git_hash" ]] || fail "second run rewrote gitconfig"

# Fresh git config gets the safe defaults and still no invented identity.
BARE="$ROOT/baregit/home"
mkdir -p "$BARE"
run_bootstrap "$BARE" --plain >/dev/null
[[ "$(env -u GIT_CONFIG_GLOBAL -u GIT_CONFIG_SYSTEM GIT_CONFIG_NOSYSTEM=1 HOME="$BARE" XDG_CONFIG_HOME="$BARE/.config" git config --global --get init.defaultBranch)" == "main" ]]
[[ "$(env -u GIT_CONFIG_GLOBAL -u GIT_CONFIG_SYSTEM GIT_CONFIG_NOSYSTEM=1 HOME="$BARE" XDG_CONFIG_HOME="$BARE/.config" git config --global --get pull.ff)" == "only" ]]
if env -u GIT_CONFIG_GLOBAL -u GIT_CONFIG_SYSTEM GIT_CONFIG_NOSYSTEM=1 HOME="$BARE" XDG_CONFIG_HOME="$BARE/.config" git config --global --get user.email >/dev/null 2>&1; then
  fail "bare run invented an email"
fi

printf '%s\n' "bootstrap tests passed"
