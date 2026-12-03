#!/usr/bin/env bash
# Safety checks for the bootstrap scripts. They use a fake HOME and do not
# touch the real Neovim or git config.
# shellcheck disable=SC2030,SC2031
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
if ! version_ge 0.12.0 0.12.0; then fail "0.12.0 floor"; fi
if ! version_ge 0.12 0.12.0; then fail "0.12 should meet 0.12.0"; fi
if version_ge 0.11.9 0.12.0; then fail "0.11.9 should be below 0.12.0"; fi

ROOT="$(mktemp -d)"
trap 'rm -rf "$ROOT"' EXIT

make_bin() {
  local bindir="$1"
  local nvim_ver="${DDIFM_TEST_NVIM_VERSION:-0.12.7}"
  mkdir -p "$bindir"
  cat > "$bindir/nvim" <<EOF
#!/bin/sh
printf '%s\n' "NVIM v${nvim_ver}"
EOF
  cat > "$bindir/curl" <<'EOF'
#!/bin/sh
if [ -n "${DDIFM_CURL_LOG:-}" ]; then
  printf '%s\n' "$*" >> "$DDIFM_CURL_LOG"
fi
exit 99
EOF
  chmod +x "$bindir/nvim" "$bindir/curl"
  if [[ "${DDIFM_TEST_OMIT_TOOLS:-}" == 1 ]]; then
    return 0
  fi
  local cmd
  for cmd in tree-sitter make gcc unzip rg fd; do
    cat > "$bindir/$cmd" <<'EOF'
#!/bin/sh
if [ "$(basename "$0")" = "tree-sitter" ]; then
  printf '%s\n' "tree-sitter 0.27.2"
fi
exit 0
EOF
    chmod +x "$bindir/$cmd"
  done
  if [[ -n "${DDIFM_TEST_APT_NVIM:-}" ]]; then
    cat > "$bindir/dpkg" <<EOF
#!/bin/sh
if [ "\$1" = "-L" ] && [ "\$2" = "neovim" ]; then
  printf '%s\n' "${DDIFM_TEST_APT_NVIM}"
  exit 0
fi
exit 1
EOF
    cat > "$bindir/dpkg-query" <<'EOF'
#!/bin/sh
if [ "$1" = "-W" ]; then
  printf '%s\n' "install ok installed"
  exit 0
fi
exit 1
EOF
    chmod +x "$bindir/dpkg" "$bindir/dpkg-query"
  fi
  if [[ "${DDIFM_TEST_FAKE_APT:-}" == 1 ]]; then
    local home
    home="$(cd "$bindir/.." && pwd)"
    cat > "$bindir/sudo" <<EOF
#!/bin/sh
printf '%s\n' "\$*" >> "${home}/sudo.log"
exec "\$@"
EOF
    cat > "$bindir/apt-get" <<EOF
#!/bin/sh
printf '%s\n' "\$*" >> "${home}/apt.log"
exit 0
EOF
    chmod +x "$bindir/sudo" "$bindir/apt-get"
  fi
  if [[ -n "${DDIFM_TEST_GETENT_SHELL:-}" ]]; then
    if [[ "${DDIFM_TEST_GETENT_SHELL}" == fail ]]; then
      cat > "$bindir/getent" <<'EOF'
#!/bin/sh
exit 1
EOF
    else
      cat > "$bindir/getent" <<EOF
#!/bin/sh
if [ "\$1" = "passwd" ]; then
  printf '%s\n' "tester:x:1000:1000::/home/tester:${DDIFM_TEST_GETENT_SHELL}"
  exit 0
fi
exit 1
EOF
    fi
    chmod +x "$bindir/getent"
  fi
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
  local path="$bindir${DDIFM_TEST_EXTRA_PATH:+:$DDIFM_TEST_EXTRA_PATH}:/usr/bin:/bin"
  local nvim_ver_val="0.12.7"
  local skip_val="1"
  local code=0
  local errexit=0
  make_bin "$bindir"
  : > "$curl_log"
  if [[ "${DDIFM_TEST_UNSET_NEOVIM_VERSION:-}" == 1 ]]; then
    nvim_ver_val=""
  fi
  if [[ "${DDIFM_TEST_DO_PACKAGES:-}" == 1 ]]; then
    skip_val="0"
  fi
  # stdin is not a terminal, so the script must not ask for a name or email.
  # Capture the status explicitly. Callers may disable set -e.
  if [[ $- == *e* ]]; then
    errexit=1
  fi
  set +e
  env \
    HOME="$home" \
    XDG_CONFIG_HOME="$home/.config" \
    GIT_CONFIG_NOSYSTEM=1 \
    PATH="$path" \
    DDIFM_NEOVIM_VERSION="$nvim_ver_val" \
    DDIFM_SKIP_PACKAGE_INSTALL="$skip_val" \
    DDIFM_KICKSTART_URL="$KICK" \
    DDIFM_BACKUP_ROOT="$home/backups" \
    DDIFM_CURL_LOG="$curl_log" \
    bash "$REPO/scripts/bootstrap-linux.sh" "$@" </dev/null
  code=$?
  if [[ "$errexit" -eq 1 ]]; then
    set -e
  fi
  if [[ "${DDIFM_TEST_ALLOW_CURL:-}" != 1 && -s "$curl_log" ]]; then
    fail "curl was invoked: $(cat "$curl_log")"
  fi
  return "$code"
}

expect_fail() {
  local out="$1"
  shift
  local code
  set +e
  "$@" >"$out" 2>"${out}.err"
  code=$?
  set -e
  if [[ "$code" -eq 0 ]]; then
    fail "expected a non-zero exit. stdout: $(cat "$out") stderr: $(cat "${out}.err")"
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
if [[ -e "$DRY/.bashrc" || -e "$DRY/.zshrc" || -e "$DRY/.config/fish/config.fish" ]]; then
  fail "dry run edited a shell startup file"
fi
grep -qF ".bashrc" "$ROOT/dry.out"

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
grep -q "PASS  nvim" "$ROOT/fresh.out"
grep -q "PASS  tree-sitter" "$ROOT/fresh.out"
grep -q "PASS  C compiler" "$ROOT/fresh.out"
grep -q "PASS  make" "$ROOT/fresh.out"
grep -q "PASS  unzip" "$ROOT/fresh.out"
grep -q "PASS  rg" "$ROOT/fresh.out"
grep -q "PASS  fd" "$ROOT/fresh.out"
grep -q "Post-install check passed" "$ROOT/fresh.out"
grep -qF "export PATH=\"\$HOME/.local/bin:\$PATH\"" "$FRESH/.bashrc"
fresh_hash="$(sha256sum "$FRESH/.config/nvim/init.lua" | awk '{print $1}')"
run_bootstrap "$FRESH" >/dev/null
[[ "$(sha256sum "$FRESH/.config/nvim/init.lua" | awk '{print $1}')" == "$fresh_hash" ]] || fail "second run edited kickstart"
third_before="$(backup_count "$FRESH")"
run_bootstrap "$FRESH" >/dev/null
[[ "$(backup_count "$FRESH")" == "$third_before" ]] || fail "third run added a backup"
[[ "$(grep -c 'dont-do-it-for-me: prepend' "$FRESH/.bashrc")" -eq 1 ]] || fail "PATH line was duplicated"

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

# Neovim older than 0.12 is refused when the download is skipped. kickstart
# master needs vim.pack and dies with Invalid 'event': 'PackChanged'.
OLD="$ROOT/old/home"
mkdir -p "$OLD"
DDIFM_TEST_NVIM_VERSION=0.11.4 DDIFM_TEST_UNSET_NEOVIM_VERSION=1 \
  expect_fail "$ROOT/old.out" run_bootstrap "$OLD"
grep -q "PackChanged" "$ROOT/old.out" "$ROOT/old.out.err"
grep -q "0.12" "$ROOT/old.out" "$ROOT/old.out.err"
if [[ -s "$OLD/curl.log" ]]; then
  fail "refusing an old Neovim should not download: $(cat "$OLD/curl.log")"
fi
if [[ -e "$OLD/.config/nvim" ]]; then
  fail "old Neovim still got a kickstart config"
fi
if [[ -e "$OLD/.gitconfig" ]]; then
  fail "old Neovim still wrote a gitconfig"
fi

# Dry run names the upgrade and writes nothing, including shell startup files.
OLDDRY="$ROOT/olddry/home"
mkdir -p "$OLDDRY"
DDIFM_TEST_NVIM_VERSION=0.11.4 DDIFM_TEST_UNSET_NEOVIM_VERSION=1 \
  run_bootstrap "$OLDDRY" --dry-run >"$ROOT/olddry.out"
grep -q "Dry run" "$ROOT/olddry.out"
grep -q "PackChanged" "$ROOT/olddry.out"
grep -q "0.12" "$ROOT/olddry.out"
if [[ -e "$OLDDRY/.config/nvim" || -e "$OLDDRY/.bashrc" || -e "$OLDDRY/.zshrc" ]]; then
  fail "dry run with old Neovim wrote a file"
fi

# An old Neovim is upgraded (the release API is contacted) when downloads are allowed.
UP="$ROOT/upgrade/home"
mkdir -p "$UP"
DDIFM_TEST_NVIM_VERSION=0.11.4 DDIFM_TEST_UNSET_NEOVIM_VERSION=1 \
  DDIFM_TEST_DO_PACKAGES=1 DDIFM_TEST_ALLOW_CURL=1 \
  expect_fail "$ROOT/upgrade.out" run_bootstrap "$UP"
grep -q "neovim/neovim/releases/latest" "$UP/curl.log"

# zsh login shell: PATH goes to ~/.zshrc, never by sourcing ~/.bashrc.
ZSH="$ROOT/zsh/home"
mkdir -p "$ZSH"
printf '%s\n' "touch \"\$HOME/sourced-bashrc\"" > "$ZSH/.bashrc"
DDIFM_TEST_GETENT_SHELL=/usr/bin/zsh SHELL=/bin/bash \
  run_bootstrap "$ZSH" >"$ROOT/zsh.out"
grep -qF "export PATH=\"\$HOME/.local/bin:\$PATH\"" "$ZSH/.zshrc"
grep -q "dont-do-it-for-me: prepend" "$ZSH/.zshrc"
if grep -Eq 'source[[:space:]].*bashrc|\.[[:space:]].*bashrc' "$ZSH/.zshrc"; then
  fail "zshrc sources bashrc"
fi
if [[ -e "$ZSH/sourced-bashrc" ]]; then
  fail "bootstrap sourced ~/.bashrc for a zsh user"
fi
if grep -q "dont-do-it-for-me: prepend" "$ZSH/.bashrc"; then
  fail "PATH line was written to bashrc for a zsh user"
fi
marker_once="$(grep -c 'dont-do-it-for-me: prepend' "$ZSH/.zshrc")"
DDIFM_TEST_GETENT_SHELL=/usr/bin/zsh SHELL=/bin/bash \
  run_bootstrap "$ZSH" >/dev/null
[[ "$(grep -c 'dont-do-it-for-me: prepend' "$ZSH/.zshrc")" -eq "$marker_once" ]] || fail "zsh PATH line was duplicated"

# An existing PATH export is left as the only copy.
SEEDED="$ROOT/seeded/home"
mkdir -p "$SEEDED"
printf '%s\n' "export PATH=\"\$HOME/.local/bin:\$PATH\"" > "$SEEDED/.zshrc"
DDIFM_TEST_GETENT_SHELL=/usr/bin/zsh \
  run_bootstrap "$SEEDED" >/dev/null
[[ "$(grep -cF "export PATH=\"\$HOME/.local/bin:\$PATH\"" "$SEEDED/.zshrc")" -eq 1 ]] || fail "seeded PATH line was duplicated"

# getent failure falls back to $SHELL.
FALL="$ROOT/fall/home"
mkdir -p "$FALL"
DDIFM_TEST_GETENT_SHELL=fail SHELL=/usr/bin/zsh \
  run_bootstrap "$FALL" >/dev/null
[[ -f "$FALL/.zshrc" ]] || fail "SHELL fallback did not write zshrc"
if [[ -f "$FALL/.bashrc" ]] && grep -q "dont-do-it-for-me: prepend" "$FALL/.bashrc"; then
  fail "SHELL fallback wrote bashrc for zsh"
fi

# fish gets fish_add_path in its own config, not a bash export.
FISH="$ROOT/fish/home"
mkdir -p "$FISH"
DDIFM_TEST_GETENT_SHELL=/usr/bin/fish SHELL=/bin/bash \
  run_bootstrap "$FISH" >/dev/null
grep -qF "fish_add_path --prepend \"\$HOME/.local/bin\"" "$FISH/.config/fish/config.fish"
if [[ -f "$FISH/.bashrc" ]] && grep -q "dont-do-it-for-me: prepend" "$FISH/.bashrc"; then
  fail "fish user got a bashrc PATH line"
fi
if grep -Eq 'source[[:space:]].*bashrc|\.[[:space:]].*bashrc' "$FISH/.config/fish/config.fish"; then
  fail "fish config sources bashrc"
fi

# Missing kickstart tools fail the post-install check with a tree-sitter hint.
MISS="$ROOT/miss/home"
mkdir -p "$MISS"
DDIFM_TEST_OMIT_TOOLS=1 \
  expect_fail "$ROOT/miss.out" run_bootstrap "$MISS"
grep -q "FAIL  tree-sitter" "$ROOT/miss.out" "$ROOT/miss.out.err"
grep -q "ENOENT" "$ROOT/miss.out" "$ROOT/miss.out.err"
grep -q "Post-install check failed" "$ROOT/miss.out" "$ROOT/miss.out.err"
# --plain does not require those tools.
DDIFM_TEST_OMIT_TOOLS=1 \
  run_bootstrap "$MISS" --plain >"$ROOT/miss-plain.out"
grep -q "SKIP  tree-sitter" "$ROOT/miss-plain.out"
grep -q "Post-install check passed" "$ROOT/miss-plain.out"

# apt neovim older than 0.12 is a shadow warning, and a non-interactive run
# does not purge unless asked.
shadow_home() {
  local home="$1"
  local ver="$2"
  local old="$home/oldbin"
  mkdir -p "$home" "$old"
  cat > "$old/nvim" <<EOF
#!/bin/sh
printf '%s\n' "NVIM v${ver}"
EOF
  chmod +x "$old/nvim"
  printf '%s\n' "$old/nvim"
}

SHADOW="$ROOT/shadow/home"
shadow_bin="$(shadow_home "$SHADOW" "0.11.2")"
DDIFM_TEST_APT_NVIM="$shadow_bin" DDIFM_TEST_EXTRA_PATH="$(dirname "$shadow_bin")" \
  DDIFM_TEST_FAKE_APT=1 \
  run_bootstrap "$SHADOW" >"$ROOT/shadow.out"
grep -q "0.11.2" "$ROOT/shadow.out"
grep -q "shadow" "$ROOT/shadow.out"
grep -q "sudo apt-get purge -y neovim" "$ROOT/shadow.out"
grep -q "PackChanged" "$ROOT/shadow.out"
if [[ -f "$SHADOW/apt.log" ]] && grep -q "purge" "$SHADOW/apt.log"; then
  fail "non-interactive run purged apt neovim without a yes"
fi
grep -q "Post-install check passed" "$ROOT/shadow.out"

PURGE="$ROOT/purge/home"
purge_bin="$(shadow_home "$PURGE" "0.11.2")"
DDIFM_TEST_APT_NVIM="$purge_bin" DDIFM_TEST_EXTRA_PATH="$(dirname "$purge_bin")" \
  DDIFM_TEST_FAKE_APT=1 DDIFM_PURGE_APT_NEOVIM=yes \
  run_bootstrap "$PURGE" >"$ROOT/purge.out"
grep -q "purge -y neovim" "$PURGE/apt.log"
grep -q "Purged the apt neovim package" "$ROOT/purge.out"

NEWAPT="$ROOT/newapt/home"
newapt_bin="$(shadow_home "$NEWAPT" "0.12.7")"
DDIFM_TEST_APT_NVIM="$newapt_bin" DDIFM_TEST_EXTRA_PATH="$(dirname "$newapt_bin")" \
  DDIFM_TEST_FAKE_APT=1 DDIFM_PURGE_APT_NEOVIM=yes \
  run_bootstrap "$NEWAPT" >"$ROOT/newapt.out"
if [[ -f "$NEWAPT/apt.log" ]] && grep -q "purge" "$NEWAPT/apt.log"; then
  fail "a new enough apt neovim was purged"
fi
if grep -q "shadow" "$ROOT/newapt.out"; then
  fail "a new enough apt neovim was treated as a shadow"
fi

# Official tree-sitter asset names, and the CLI is not installed from apt.
[[ "$(treesitter_asset_for Linux x86_64)" == "tree-sitter-linux-x64.gz" ]]
[[ "$(treesitter_asset_for Linux amd64)" == "tree-sitter-linux-x64.gz" ]]
[[ "$(treesitter_asset_for Linux aarch64)" == "tree-sitter-linux-arm64.gz" ]]
[[ "$(treesitter_asset_for Linux arm64)" == "tree-sitter-linux-arm64.gz" ]]
if grep -q 'apt-get install -y tree-sitter' "$REPO/scripts/lib/common.sh"; then
  fail "tree-sitter should come from the GitHub release, not apt"
fi
grep -q "Purge the apt neovim package" "$REPO/scripts/lib/common.sh"

TS="$ROOT/ts"
mkdir -p "$TS/home" "$TS/bin" "$TS/payload"
cat > "$TS/payload/tree-sitter" <<'EOF'
#!/bin/sh
printf '%s\n' "tree-sitter 0.27.2"
EOF
chmod +x "$TS/payload/tree-sitter"
gzip -c "$TS/payload/tree-sitter" > "$TS/tree-sitter-linux-x64.gz"
TS_SHA="$(sha256sum "$TS/tree-sitter-linux-x64.gz" | awk '{print $1}')"
python3 - "$TS/release.json" "$TS_SHA" <<'PY'
import json, sys
path, sha = sys.argv[1], sys.argv[2]
json.dump({
    "tag_name": "v0.27.2",
    "assets": [{
        "name": "tree-sitter-linux-x64.gz",
        "browser_download_url": "https://github.com/tree-sitter/tree-sitter/releases/download/v0.27.2/tree-sitter-linux-x64.gz",
        "digest": "sha256:" + sha,
    }],
}, open(path, "w"))
PY
cat > "$TS/bin/curl" <<EOF
#!/bin/sh
printf '%s\n' "\$*" >> "$TS/curl.log"
out=""
prev=""
for arg in "\$@"; do
  if [ "\$prev" = "-o" ]; then
    out="\$arg"
  fi
  prev="\$arg"
done
if [ -n "\$out" ]; then
  cp "$TS/tree-sitter-linux-x64.gz" "\$out"
  exit 0
fi
cat "$TS/release.json"
exit 0
EOF
chmod +x "$TS/bin/curl"
: > "$TS/curl.log"
(
  export HOME="$TS/home"
  export PATH="$TS/bin:/usr/bin:/bin"
  unset DDIFM_SKIP_PACKAGE_INSTALL DDIFM_TREE_SITTER_GZ
  ensure_tree_sitter
  if [[ ! -x "$HOME/.local/bin/tree-sitter" ]]; then
    exit 1
  fi
  if [[ "$("$HOME/.local/bin/tree-sitter" --version)" != "tree-sitter 0.27.2" ]]; then
    exit 1
  fi
  lines="$(wc -l < "$TS/curl.log" | tr -d ' ')"
  ensure_tree_sitter
  if [[ "$(wc -l < "$TS/curl.log" | tr -d ' ')" != "$lines" ]]; then
    exit 1
  fi
) || fail "GitHub tree-sitter install failed"
grep -q "tree-sitter/tree-sitter/releases/latest" "$TS/curl.log"
grep -q "tree-sitter-linux-x64.gz" "$TS/curl.log"

BAD="$ROOT/tsbad"
mkdir -p "$BAD/home"
if (
  export HOME="$BAD/home"
  set +e
  install_tree_sitter_release_file "$TS/tree-sitter-linux-x64.gz" \
    "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  exit 0
); then
  fail "bad tree-sitter checksum was accepted"
fi
[[ ! -e "$BAD/home/.local/bin/tree-sitter" ]] || fail "bad checksum left a tree-sitter binary"

# macOS uses Homebrew, not the Linux gzip.
BREW="$ROOT/brew"
mkdir -p "$BREW/home" "$BREW/bin"
cat > "$BREW/bin/brew" <<EOF
#!/bin/sh
printf '%s\n' "\$*" >> "$BREW/brew.log"
if [ "\$1" = "install" ]; then
  cat > "$BREW/bin/tree-sitter" <<'END_TS'
#!/bin/sh
printf '%s\n' "tree-sitter 0.27.2"
END_TS
  chmod +x "$BREW/bin/tree-sitter"
fi
exit 0
EOF
chmod +x "$BREW/bin/brew"
: > "$BREW/brew.log"
(
  export HOME="$BREW/home"
  export PATH="$BREW/bin:/usr/bin:/bin"
  export DDIFM_OS=Darwin
  unset DDIFM_SKIP_PACKAGE_INSTALL
  ensure_tree_sitter
) || fail "brew tree-sitter install failed"
grep -q "install tree-sitter" "$BREW/brew.log"
if (
  export HOME="$BREW/home"
  export PATH="/usr/bin:/bin"
  export DDIFM_OS=Darwin
  unset DDIFM_SKIP_PACKAGE_INSTALL
  set +e
  ensure_tree_sitter
  exit 0
); then
  fail "missing Homebrew should refuse the tree-sitter install"
fi

# fdfind (Debian) is exposed as fd, and gcc is exposed as cc when cc is absent.
# The tool directory deliberately has no cc, so a system compiler cannot satisfy the check.
ALIAS="$ROOT/alias"
mkdir -p "$ALIAS/home" "$ALIAS/bin" "$ALIAS/tools"
cat > "$ALIAS/bin/fdfind" <<'EOF'
#!/bin/sh
exit 0
EOF
cat > "$ALIAS/bin/gcc" <<'EOF'
#!/bin/sh
exit 0
EOF
chmod +x "$ALIAS/bin/fdfind" "$ALIAS/bin/gcc"
ln -s /bin/mkdir "$ALIAS/tools/mkdir"
ln -s /bin/ln "$ALIAS/tools/ln"
(
  export HOME="$ALIAS/home"
  export PATH="$ALIAS/bin:$ALIAS/tools"
  ensure_fd_alias
  ensure_cc_alias
  if [[ "$(/bin/readlink "$HOME/.local/bin/fd")" != "$ALIAS/bin/fdfind" ]]; then
    exit 1
  fi
  if [[ "$(/bin/readlink "$HOME/.local/bin/cc")" != "$ALIAS/bin/gcc" ]]; then
    exit 1
  fi
  ensure_fd_alias
  ensure_cc_alias
  if [[ "$(/bin/readlink "$HOME/.local/bin/cc")" != "$ALIAS/bin/gcc" ]]; then
    exit 1
  fi
) || fail "fd or cc alias was not created"

printf '%s\n' "bootstrap tests passed"
