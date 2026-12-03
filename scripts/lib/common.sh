#!/usr/bin/env bash
# Shared setup for the dont-do-it-for-me bootstrap scripts.
# Sourced, not executed. Linux and WSL share one path. macOS is the other.
# Native Windows is out of scope.

if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
  printf '%s\n' "Source this file from a bootstrap script. Do not run it directly." >&2
  exit 1
fi

set -euo pipefail

MIN_GIT="${DDIFM_MIN_GIT_VERSION:-2.43.0}"
MIN_NVIM="${DDIFM_MIN_NVIM_VERSION:-0.12.0}"
KICKSTART_URL_DEFAULT="https://github.com/nvim-lua/kickstart.nvim.git"
WSL_INSTALL_URL="https://learn.microsoft.com/en-us/windows/wsl/install"
# Marker for the one PATH line this script appends. A zsh startup file is never
# told to read the bash startup file.
PATH_MARKER='# dont-do-it-for-me: prepend ~/.local/bin'
DRY_RUN=0
PLAIN=0
APT_NEOVIM_NOTE=""

info() {
  printf '%s\n' "$*"
}

die() {
  printf '%s\n' "$*" >&2
  exit 1
}

usage() {
  cat <<'EOF'
Usage: bootstrap-linux.sh [--dry-run] [--plain]
       bootstrap-macos.sh [--dry-run] [--plain]
       bootstrap-wsl.sh   [--dry-run] [--plain]

Installs a recent Git and Neovim 0.12 or newer without replacing an
existing Neovim or git config. kickstart.nvim needs that Neovim.

Default: if ~/.config/nvim has no files, clone kickstart.nvim there.
Also installs the tree-sitter CLI, a C compiler, make, unzip, ripgrep,
and fd, and puts ~/.local/bin on PATH in the login shell's startup file.
--plain: install Neovim and git defaults only. Do not clone kickstart.
--dry-run: print what would change. Write nothing.

Windows users install WSL (Ubuntu) and run the Linux script inside it.
Native Windows is not supported.

Existing config is copied to a timestamped backup and left in place.
Git user.name, user.email, init.defaultBranch, and pull.ff are set only
when they are unset. The script asks for your name and email on a
terminal. It never invents them and never prints them back.
EOF
}

parse_args() {
  DRY_RUN=0
  PLAIN=0
  local arg
  for arg in "$@"; do
    case "$arg" in
      --dry-run) DRY_RUN=1 ;;
      --plain) PLAIN=1 ;;
      -h|--help)
        usage
        exit 0
        ;;
      *) die "Unknown argument: ${arg}. Nothing was changed." ;;
    esac
  done
}

require_home() {
  if [[ -z "${HOME:-}" ]]; then
    die "HOME is not set. Nothing was changed."
  fi
}

config_home() {
  printf '%s\n' "${XDG_CONFIG_HOME:-$HOME/.config}"
}

is_wsl() {
  if [[ -n "${WSL_DISTRO_NAME:-}" ]]; then
    return 0
  fi
  if [[ -r /proc/version ]] && grep -qiE 'microsoft|wsl' /proc/version; then
    return 0
  fi
  return 1
}

is_ubuntu() {
  [[ -r /etc/os-release ]] || return 1
  local id
  id="$(sed -n 's/^ID=//p' /etc/os-release | head -n 1 | tr -d '"')"
  [[ "$id" == "ubuntu" ]]
}

refuse_native_windows() {
  case "$(uname -s)" in
    MINGW*|MSYS*|CYGWIN*)
      die "Native Windows is out of scope for v1. Install WSL Ubuntu with: wsl --install. Docs: ${WSL_INSTALL_URL}. Then open Ubuntu and run scripts/bootstrap-linux.sh. Nothing was changed."
      ;;
  esac
}

clipboard_note() {
  cat <<'EOF'
WSL clipboard: Neovim in WSL does not share the Windows clipboard until you set it.
clip.exe can send text to the Windows clipboard. win32yank can copy and paste.
This script does not edit your Neovim config to set either one. Ask the tutor
to teach the clipboard lines when you want them.
EOF
}

version_ge() {
  # True when $1 >= $2. Compares up to three numeric parts. Ignores a -suffix.
  local left right
  left="${1#v}"
  right="${2#v}"
  left="${left%%-*}"
  right="${right%%-*}"
  local l1 l2 l3 r1 r2 r3
  IFS=. read -r l1 l2 l3 <<<"${left}"
  IFS=. read -r r1 r2 r3 <<<"${right}"
  l1="${l1:-0}"
  l2="${l2:-0}"
  l3="${l3:-0}"
  r1="${r1:-0}"
  r2="${r2:-0}"
  r3="${r3:-0}"
  l1="${l1//[^0-9]/}"
  l2="${l2//[^0-9]/}"
  l3="${l3//[^0-9]/}"
  r1="${r1//[^0-9]/}"
  r2="${r2//[^0-9]/}"
  r3="${r3//[^0-9]/}"
  l1="${l1:-0}"
  l2="${l2:-0}"
  l3="${l3:-0}"
  r1="${r1:-0}"
  r2="${r2:-0}"
  r3="${r3:-0}"
  if ((10#$l1 > 10#$r1)); then return 0; fi
  if ((10#$l1 < 10#$r1)); then return 1; fi
  if ((10#$l2 > 10#$r2)); then return 0; fi
  if ((10#$l2 < 10#$r2)); then return 1; fi
  if ((10#$l3 > 10#$r3)); then return 0; fi
  if ((10#$l3 < 10#$r3)); then return 1; fi
  return 0
}

nvim_version_of() {
  local bin="$1"
  local line=""
  line="$("$bin" --version 2>/dev/null | head -n 1 || true)"
  printf '%s\n' "$line" | sed -n 's/.*[vV]\([0-9][0-9.]*\).*/\1/p'
}

nvim_version_string() {
  local bin=""
  command -v nvim >/dev/null 2>&1 || return 0
  bin="$(command -v nvim)"
  nvim_version_of "$bin"
}

bootstrap_os() {
  if [[ -n "${DDIFM_OS:-}" ]]; then
    printf '%s\n' "$DDIFM_OS"
    return 0
  fi
  uname -s
}

login_shell_path() {
  local user="" shell=""
  user="${USER:-}"
  if [[ -z "$user" ]]; then
    user="$(id -un 2>/dev/null || true)"
  fi
  if command -v getent >/dev/null 2>&1 && [[ -n "$user" ]]; then
    shell="$(getent passwd "$user" 2>/dev/null | awk -F: 'NR==1 {print $7}' || true)"
  fi
  case "$shell" in
    ""|/usr/sbin/nologin|/bin/false|/usr/bin/nologin)
      shell="${SHELL:-/bin/bash}"
      ;;
  esac
  printf '%s\n' "$shell"
}

shell_kind() {
  local base
  base="$(basename "$(login_shell_path)")"
  case "$base" in
    zsh) printf '%s\n' "zsh" ;;
    fish) printf '%s\n' "fish" ;;
    *) printf '%s\n' "bash" ;;
  esac
}

shell_rc_file() {
  case "$(shell_kind)" in
    zsh) printf '%s\n' "${HOME}/.zshrc" ;;
    fish) printf '%s\n' "$(config_home)/fish/config.fish" ;;
    *) printf '%s\n' "${HOME}/.bashrc" ;;
  esac
}

shell_path_line() {
  case "$(shell_kind)" in
    fish) printf '%s\n' "fish_add_path --prepend \"\$HOME/.local/bin\"" ;;
    *) printf '%s\n' "export PATH=\"\$HOME/.local/bin:\$PATH\"" ;;
  esac
}

rc_has_path_line() {
  local rc="$1"
  local line
  line="$(shell_path_line)"
  [[ -f "$rc" ]] || return 1
  if grep -qF "$PATH_MARKER" "$rc"; then
    return 0
  fi
  if grep -qF "$line" "$rc"; then
    return 0
  fi
  return 1
}

prepend_local_bin() {
  local dir="${HOME}/.local/bin"
  local part cleaned=""
  local -a parts=()
  IFS=':' read -ra parts <<< "${PATH}"
  for part in "${parts[@]}"; do
    [[ -n "$part" && "$part" != "$dir" ]] || continue
    cleaned="${cleaned:+$cleaned:}${part}"
  done
  PATH="${dir}${cleaned:+:$cleaned}"
  export PATH
}

ensure_user_path() {
  local rc line
  rc="$(shell_rc_file)"
  line="$(shell_path_line)"
  prepend_local_bin
  hash -r || true
  if [[ "$DRY_RUN" -eq 1 ]]; then
    info "Would add ~/.local/bin to PATH in ${rc} for login shell $(login_shell_path)."
    return 0
  fi
  if rc_has_path_line "$rc"; then
    info "PATH line already present in ${rc}."
    return 0
  fi
  mkdir -p "$(dirname "$rc")"
  # Append only. Do not source the file, and do not point zsh at ~/.bashrc.
  if [[ -s "$rc" ]]; then
    printf '\n%s\n%s\n' "$PATH_MARKER" "$line" >> "$rc"
  else
    printf '%s\n%s\n' "$PATH_MARKER" "$line" > "$rc"
  fi
  info "Added ~/.local/bin to PATH in ${rc}."
}

git_version() {
  git --version 2>/dev/null | sed -n 's/.* \([0-9][0-9.]*\).*/\1/p' | head -n 1
}

git_ok() {
  command -v git >/dev/null 2>&1 || return 1
  local ver
  ver="$(git_version)"
  [[ -n "$ver" ]] || return 1
  version_ge "$ver" "$MIN_GIT"
}

run_root() {
  if [[ "$(id -u)" -eq 0 ]]; then
    "$@"
  else
    sudo "$@"
  fi
}

hash_file() {
  local target="$1"
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$target" | awk '{print $1}'
  else
    shasum -a 256 "$target" | awk '{print $1}'
  fi
}

hash_stream() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum | awk 'NR==1 {print $1}'
  else
    shasum -a 256 | awk 'NR==1 {print $1}'
  fi
}

hash_tree() {
  local dir="$1"
  (
    cd "$dir" || exit 1
    find . \( -type f -o -type l \) ! -name '.DS_Store' -print | LC_ALL=C sort | while IFS= read -r rel; do
      [[ -n "$rel" ]] || continue
      printf '%s  %s\n' "$(hash_file "$rel")" "$rel"
    done
  ) | hash_stream
}

hash_path() {
  local src="$1"
  if [[ -d "$src" ]]; then
    hash_tree "$src"
  else
    hash_file "$src"
  fi
}

copy_snapshot() {
  local src="$1"
  local dest="$2"
  if [[ -d "$src" ]]; then
    mkdir -p "$dest"
    cp -R "$src/." "$dest/"
  else
    mkdir -p "$(dirname "$dest")"
    cp -p "$src" "$dest"
  fi
}

find_matching_sidecar() {
  local root="$1"
  local label="$2"
  local hash="$3"
  local was=0
  local sidecar
  local found=""
  if shopt -q nullglob; then
    was=1
  fi
  shopt -s nullglob
  for sidecar in "$root/${label}."*.sha256; do
    if [[ "$(tr -d '[:space:]' < "$sidecar")" == "$hash" ]]; then
      found="${sidecar%.sha256}"
      break
    fi
  done
  if [[ "$was" -eq 0 ]]; then
    shopt -u nullglob
  fi
  printf '%s\n' "$found"
}

backup_existing() {
  local src="$1"
  local label="$2"
  if [[ ! -e "$src" ]]; then
    return 0
  fi
  local hash root existing dest n final
  hash="$(hash_path "$src")"
  root="${DDIFM_BACKUP_ROOT:-$HOME/.local/share/dont-do-it-for-me/backups}"
  mkdir -p "$root"
  existing="$(find_matching_sidecar "$root" "$label" "$hash")"
  if [[ -n "$existing" ]]; then
    info "Backup already recorded for the current ${label}: ${existing}"
    return 0
  fi
  dest="$root/${label}.$(date -u +%Y%m%dT%H%M%SZ)"
  n=0
  final="$dest"
  while [[ -e "$final" || -e "${final}.sha256" ]]; do
    n=$((n + 1))
    final="${dest}-${n}"
  done
  copy_snapshot "$src" "$final"
  printf '%s\n' "$hash" > "${final}.sha256"
  info "Backed up ${src} to ${final}"
}

git_file_value() {
  local file="$1"
  local key="$2"
  if [[ -f "$file" ]]; then
    git config --file "$file" --get "$key" 2>/dev/null || true
  fi
}

global_key_set() {
  local key="$1"
  local val
  val="$(git_file_value "$HOME/.gitconfig" "$key")"
  if [[ -n "$val" ]]; then
    return 0
  fi
  val="$(git_file_value "$(config_home)/git/config" "$key")"
  if [[ -n "$val" ]]; then
    return 0
  fi
  return 1
}

install_git_package() {
  if command -v apt-get >/dev/null 2>&1; then
    if run_root apt-get update && run_root apt-get install -y git; then
      return 0
    fi
    return 1
  fi
  if command -v dnf >/dev/null 2>&1; then
    if run_root dnf install -y git; then
      return 0
    fi
    return 1
  fi
  if command -v pacman >/dev/null 2>&1; then
    if run_root pacman -S --noconfirm --needed git; then
      return 0
    fi
    return 1
  fi
  if command -v zypper >/dev/null 2>&1; then
    if run_root zypper --non-interactive install git; then
      return 0
    fi
    return 1
  fi
  if command -v brew >/dev/null 2>&1; then
    if brew install git; then
      return 0
    fi
    return 1
  fi
  return 1
}

install_ubuntu_git_ppa() {
  info "Ubuntu's Git is still older than ${MIN_GIT}. Adding the git-core PPA. This changes apt sources, not your git config."
  run_root apt-get update
  run_root apt-get install -y software-properties-common
  run_root add-apt-repository -y ppa:git-core/ppa
  run_root apt-get update
  run_root apt-get install -y git
}

ensure_git() {
  if git_ok; then
    info "Git $(git_version) is ${MIN_GIT} or newer. Left the installed Git alone."
    return 0
  fi
  if [[ "${DDIFM_SKIP_PACKAGE_INSTALL:-}" == "1" ]]; then
    die "Git is missing or older than ${MIN_GIT}. Package install is off, so nothing else was changed."
  fi
  info "Git is missing or older than ${MIN_GIT}. Trying the system package manager."
  install_git_package || info "The package manager did not install a new enough Git."
  if git_ok; then
    info "Git $(git_version) is ${MIN_GIT} or newer."
    return 0
  fi
  if is_ubuntu; then
    install_ubuntu_git_ppa
    if git_ok; then
      info "Git $(git_version) is ${MIN_GIT} or newer after the git-core PPA."
      return 0
    fi
  fi
  die "Git is still missing or older than ${MIN_GIT}. Install a newer Git from https://git-scm.com/install/linux and run this again. Neovim and git config were not changed."
}

neovim_asset_name() {
  local os arch
  os="$(uname -s)"
  arch="$(uname -m)"
  case "$os" in
    Linux)
      case "$arch" in
        x86_64) printf '%s\n' "nvim-linux-x86_64.tar.gz" ;;
        aarch64|arm64) printf '%s\n' "nvim-linux-arm64.tar.gz" ;;
        *) die "No official Neovim build for Linux ${arch}. Nothing else was changed." ;;
      esac
      ;;
    Darwin)
      case "$arch" in
        x86_64) printf '%s\n' "nvim-macos-x86_64.tar.gz" ;;
        arm64) printf '%s\n' "nvim-macos-arm64.tar.gz" ;;
        *) die "No official Neovim build for macOS ${arch}. Nothing else was changed." ;;
      esac
      ;;
    *) die "No official Neovim build for $(uname -s). Nothing else was changed." ;;
  esac
}

lookup_release_asset() {
  local repo="$1"
  local asset="$2"
  local json
  if ! command -v curl >/dev/null 2>&1; then
    die "curl is required to download ${repo}."
  fi
  if ! command -v python3 >/dev/null 2>&1; then
    die "python3 is required to read the ${repo} release metadata."
  fi
  json="$(curl -fsSL "https://api.github.com/repos/${repo}/releases/latest")" \
    || die "Could not read the ${repo} release list."
  printf '%s' "$json" | python3 -c '
import json, sys
asset = sys.argv[1]
data = json.load(sys.stdin)
found = {item["name"]: item for item in data.get("assets", [])}
if asset not in found:
    sys.stderr.write("Release has no %s\n" % asset)
    sys.exit(1)
item = found[asset]
digest = item.get("digest") or ""
if digest.startswith("sha256:"):
    digest = digest.split(":", 1)[1]
if len(digest) != 64:
    sys.stderr.write("Refusing to install without a sha256 digest.\n")
    sys.exit(1)
sys.stdout.write(data["tag_name"].lstrip("v") + "\n")
sys.stdout.write(item["browser_download_url"] + "\n")
sys.stdout.write(digest + "\n")
' "$asset" || die "Could not use the ${asset} asset from ${repo}."
}

lookup_neovim_release() {
  lookup_release_asset "neovim/neovim" "$1"
}

link_nvim() {
  local bin="$1"
  local dest="${HOME}/.local/bin/nvim"
  local target="" existing_ver=""
  mkdir -p "${HOME}/.local/bin"
  if [[ -e "$dest" || -L "$dest" ]]; then
    if [[ -x "$dest" ]]; then
      existing_ver="$(nvim_version_of "$dest")"
    fi
    if [[ -n "$existing_ver" ]] && version_ge "$existing_ver" "$MIN_NVIM"; then
      if [[ -L "$dest" ]]; then
        target="$(readlink "$dest")"
        case "$target" in
          *dont-do-it-for-me/neovim*)
            ln -sfn "$bin" "$dest"
            info "Updated ${dest} to point at this Neovim."
            return 0
            ;;
        esac
      fi
      info "Left ${dest} alone (${existing_ver}). The new binary is ${bin}."
      return 0
    fi
    if [[ -e "$dest" && ! -L "$dest" ]]; then
      mv "$dest" "${dest}.replaced-$(date -u +%Y%m%dT%H%M%SZ)"
      info "Moved the older ${dest} aside because it is older than ${MIN_NVIM}."
    fi
    ln -sfn "$bin" "$dest"
    info "Linked ${dest} to ${bin}."
    return 0
  fi
  ln -s "$bin" "$dest"
  info "Linked ${dest} to ${bin}."
}

install_neovim_tree() {
  local version="$1"
  local tarball="$2"
  local sha="$3"
  local tmp top bin dest got
  if [[ -z "$sha" ]]; then
    die "Refusing to install a Neovim tarball without a sha256. Nothing else was changed."
  fi
  got="$(hash_file "$tarball")"
  if [[ "$got" != "$sha" ]]; then
    die "Neovim checksum did not match. Refusing to install. Nothing else was changed."
  fi
  if [[ "$(uname -s)" == "Darwin" ]] && command -v xattr >/dev/null 2>&1; then
    xattr -c "$tarball" || true
  fi
  tmp="$(mktemp -d)"
  tar -xzf "$tarball" -C "$tmp"
  top="$(find "$tmp" -mindepth 1 -maxdepth 1 -type d -name 'nvim-*' | head -n 1)"
  if [[ -z "$top" || ! -x "$top/bin/nvim" ]]; then
    rm -rf "$tmp"
    die "The Neovim archive did not contain bin/nvim. Nothing else was changed."
  fi
  if ! "$top/bin/nvim" --version >/dev/null 2>&1; then
    rm -rf "$tmp"
    die "This Neovim build does not run on this system. Nothing else was changed."
  fi
  dest="${HOME}/.local/share/dont-do-it-for-me/neovim/v${version}"
  rm -rf "$dest"
  mkdir -p "$(dirname "$dest")"
  mv "$top" "$dest"
  rm -rf "$tmp"
  bin="${dest}/bin/nvim"
  link_nvim "$bin"
  info "Installed Neovim ${version} under ${dest}."
}

install_latest_neovim() {
  local current="$1"
  local asset meta tag url sha
  if ! command -v curl >/dev/null 2>&1; then
    die "curl is required to download Neovim. Nothing else was changed."
  fi
  if ! command -v python3 >/dev/null 2>&1; then
    die "python3 is required to read the Neovim release metadata. Nothing else was changed."
  fi
  asset="$(neovim_asset_name)"
  meta="$(lookup_neovim_release "$asset")"
  tag="$(printf '%s\n' "$meta" | sed -n '1p')"
  url="$(printf '%s\n' "$meta" | sed -n '2p')"
  sha="$(printf '%s\n' "$meta" | sed -n '3p')"
  if [[ -n "$current" ]] && version_ge "$current" "$tag"; then
    if version_ge "$current" "$MIN_NVIM"; then
      info "Neovim ${current} is at least the latest stable (${tag}). Left it in place."
      return 0
    fi
    die "Neovim ${current} is not older than the latest stable (${tag}), but kickstart.nvim needs ${MIN_NVIM}+. Older Neovim fails with: Invalid 'event': 'PackChanged'."
  fi
  if ! version_ge "$tag" "$MIN_NVIM"; then
    die "Latest stable Neovim is ${tag}, which is older than ${MIN_NVIM}. Refusing to install a Neovim that cannot run kickstart.nvim (Invalid 'event': 'PackChanged')."
  fi
  local tmp_tar
  tmp_tar="$(mktemp)"
  curl -fsSL -o "$tmp_tar" "$url" || {
    rm -f "$tmp_tar"
    die "Could not download Neovim. Nothing else was changed."
  }
  install_neovim_tree "$tag" "$tmp_tar" "$sha"
  rm -f "$tmp_tar"
}

ensure_neovim() {
  local current="" desired=""
  hash -r || true
  if command -v nvim >/dev/null 2>&1; then
    current="$(nvim_version_string || true)"
  fi
  if [[ -n "${DDIFM_NEOVIM_TARBALL:-}" ]]; then
    desired="${DDIFM_NEOVIM_VERSION:-$current}"
    desired="${desired#v}"
    install_neovim_tree "$desired" "$DDIFM_NEOVIM_TARBALL" "${DDIFM_NEOVIM_SHA256:-}"
    return 0
  fi
  if [[ -n "${DDIFM_NEOVIM_VERSION:-}" ]]; then
    desired="${DDIFM_NEOVIM_VERSION#v}"
    if [[ -n "$current" ]] && version_ge "$current" "$desired" && version_ge "$current" "$MIN_NVIM"; then
      info "Neovim ${current} is at least ${desired}. Left it in place."
      return 0
    fi
    die "Neovim ${current:-is missing} is older than ${desired}. kickstart.nvim needs Neovim ${MIN_NVIM}+ (vim.pack) and fails on older Neovim with: Invalid 'event': 'PackChanged'. Unset DDIFM_NEOVIM_VERSION to download the latest stable release. Nothing else was changed."
  fi
  if [[ -n "$current" ]] && version_ge "$current" "$MIN_NVIM"; then
    if [[ "${DDIFM_SKIP_PACKAGE_INSTALL:-}" == "1" ]]; then
      info "Neovim ${current} is ${MIN_NVIM} or newer. Left it in place."
      return 0
    fi
    install_latest_neovim "$current"
    return 0
  fi
  if [[ "${DDIFM_SKIP_PACKAGE_INSTALL:-}" == "1" ]]; then
    die "Neovim ${current:-is missing} is older than ${MIN_NVIM}. kickstart.nvim uses vim.pack and fails on older Neovim with: Invalid 'event': 'PackChanged'. Install Neovim ${MIN_NVIM}+ and re-run. Nothing else was changed."
  fi
  install_latest_neovim "$current"
}

try_install_package() {
  local package="$1"
  if [[ "${DDIFM_SKIP_PACKAGE_INSTALL:-}" == "1" ]]; then
    return 0
  fi
  if command -v apt-get >/dev/null 2>&1; then
    run_root apt-get install -y "$package" || info "Warning: could not install ${package}. Continuing."
    return 0
  fi
  if command -v dnf >/dev/null 2>&1; then
    run_root dnf install -y "$package" || info "Warning: could not install ${package}. Continuing."
    return 0
  fi
  if command -v pacman >/dev/null 2>&1; then
    run_root pacman -S --noconfirm --needed "$package" || info "Warning: could not install ${package}. Continuing."
    return 0
  fi
  if command -v zypper >/dev/null 2>&1; then
    run_root zypper --non-interactive install "$package" || info "Warning: could not install ${package}. Continuing."
    return 0
  fi
  if command -v brew >/dev/null 2>&1; then
    brew install "$package" || info "Warning: could not install ${package}. Continuing."
    return 0
  fi
  info "Warning: no supported package manager. Install ${package} yourself if kickstart needs it."
}

ensure_kickstart_deps() {
  if [[ "${DDIFM_SKIP_PACKAGE_INSTALL:-}" != "1" ]]; then
    if command -v apt-get >/dev/null 2>&1; then
      run_root apt-get update || info "Warning: apt-get update failed. Continuing."
      try_install_package make
      try_install_package gcc
      try_install_package unzip
      try_install_package ripgrep
      try_install_package fd-find
    elif command -v dnf >/dev/null 2>&1; then
      try_install_package make
      try_install_package gcc
      try_install_package unzip
      try_install_package ripgrep
      try_install_package fd-find
    elif command -v pacman >/dev/null 2>&1; then
      try_install_package make
      try_install_package gcc
      try_install_package unzip
      try_install_package ripgrep
      try_install_package fd
    elif command -v zypper >/dev/null 2>&1; then
      try_install_package make
      try_install_package gcc
      try_install_package unzip
      try_install_package ripgrep
      try_install_package fd
    elif command -v brew >/dev/null 2>&1; then
      try_install_package make
      try_install_package ripgrep
      try_install_package fd
      try_install_package unzip
    fi
  fi
  ensure_fd_alias
  ensure_cc_alias
  ensure_tree_sitter
}

ensure_fd_alias() {
  local target
  if command -v fd >/dev/null 2>&1; then
    return 0
  fi
  if ! command -v fdfind >/dev/null 2>&1; then
    return 0
  fi
  if [[ ! -e "${HOME}/.local/bin/fd" ]]; then
    mkdir -p "${HOME}/.local/bin"
    target="$(command -v fdfind)"
    ln -s "$target" "${HOME}/.local/bin/fd"
    info "Linked ~/.local/bin/fd to fdfind. Debian names the command fdfind."
  fi
  prepend_local_bin
  hash -r || true
}

ensure_cc_alias() {
  local compiler=""
  if command -v cc >/dev/null 2>&1; then
    return 0
  fi
  if command -v gcc >/dev/null 2>&1; then
    compiler="$(command -v gcc)"
  elif command -v clang >/dev/null 2>&1; then
    compiler="$(command -v clang)"
  else
    return 0
  fi
  if [[ ! -e "${HOME}/.local/bin/cc" ]]; then
    mkdir -p "${HOME}/.local/bin"
    ln -s "$compiler" "${HOME}/.local/bin/cc"
    info "Linked ~/.local/bin/cc to ${compiler}."
  fi
  prepend_local_bin
  hash -r || true
}

treesitter_asset_for() {
  local os="$1"
  local arch="$2"
  case "$os" in
    Linux)
      case "$arch" in
        x86_64|amd64) printf '%s\n' "tree-sitter-linux-x64.gz" ;;
        aarch64|arm64) printf '%s\n' "tree-sitter-linux-arm64.gz" ;;
        *) die "No official tree-sitter build for Linux ${arch}." ;;
      esac
      ;;
    *)
      die "No tree-sitter GitHub release asset for ${os}."
      ;;
  esac
}

treesitter_asset_name() {
  treesitter_asset_for "$(uname -s)" "$(uname -m)"
}

tree_sitter_bindir() {
  if [[ "$(id -u)" -eq 0 && -d /usr/local/bin && -w /usr/local/bin ]]; then
    printf '%s\n' "/usr/local/bin"
    return 0
  fi
  printf '%s\n' "${HOME}/.local/bin"
}

tree_sitter_ok() {
  local ver=""
  command -v tree-sitter >/dev/null 2>&1 || return 1
  ver="$(tree-sitter --version 2>/dev/null | head -n 1 || true)"
  [[ -n "$ver" ]]
}

install_tree_sitter_release_file() {
  local gz="$1"
  local sha="$2"
  local dest_dir="" bin="" tmp="" got=""
  if [[ -z "$sha" || "${#sha}" -ne 64 ]]; then
    die "Refusing to install the tree-sitter CLI without a sha256."
  fi
  got="$(hash_file "$gz")"
  if [[ "$got" != "$sha" ]]; then
    die "tree-sitter checksum did not match. Refusing to install."
  fi
  if ! command -v gzip >/dev/null 2>&1; then
    die "gzip is required to unpack the tree-sitter CLI."
  fi
  dest_dir="$(tree_sitter_bindir)"
  mkdir -p "$dest_dir"
  tmp="$(mktemp)"
  if ! gzip -dc "$gz" > "$tmp"; then
    rm -f "$tmp"
    die "The tree-sitter release is not a gzip file."
  fi
  chmod 755 "$tmp"
  bin="${dest_dir}/tree-sitter"
  mv "$tmp" "$bin"
  prepend_local_bin
  hash -r || true
  info "Installed the tree-sitter CLI to ${bin}."
}

install_tree_sitter_github() {
  local asset meta tag url sha tmp
  asset="$(treesitter_asset_name)"
  meta="$(lookup_release_asset "tree-sitter/tree-sitter" "$asset")"
  tag="$(printf '%s\n' "$meta" | sed -n '1p')"
  url="$(printf '%s\n' "$meta" | sed -n '2p')"
  sha="$(printf '%s\n' "$meta" | sed -n '3p')"
  tmp="$(mktemp)"
  curl -fsSL -o "$tmp" "$url" || {
    rm -f "$tmp"
    die "Could not download the tree-sitter CLI."
  }
  install_tree_sitter_release_file "$tmp" "$sha"
  rm -f "$tmp"
  info "Installed tree-sitter ${tag} from the official GitHub release (${asset})."
}

install_tree_sitter_brew() {
  if ! command -v brew >/dev/null 2>&1; then
    die "Homebrew is required to install the tree-sitter CLI on macOS. Install it from https://brew.sh and run: brew install tree-sitter"
  fi
  brew install tree-sitter || die "brew install tree-sitter failed."
  hash -r || true
  info "Installed the tree-sitter CLI with Homebrew."
}

ensure_tree_sitter() {
  if tree_sitter_ok; then
    info "tree-sitter CLI already works ($(command -v tree-sitter)). Left it."
    return 0
  fi
  if [[ "$DRY_RUN" -eq 1 ]]; then
    if [[ "$(bootstrap_os)" == "Darwin" ]]; then
      info "Would install the tree-sitter CLI with Homebrew (brew install tree-sitter)."
    else
      info "Would install the tree-sitter CLI from the official GitHub release ($(treesitter_asset_name)) into $(tree_sitter_bindir)."
    fi
    return 0
  fi
  if [[ -n "${DDIFM_TREE_SITTER_GZ:-}" ]]; then
    install_tree_sitter_release_file "$DDIFM_TREE_SITTER_GZ" "${DDIFM_TREE_SITTER_SHA256:-}"
    return 0
  fi
  if [[ "${DDIFM_SKIP_PACKAGE_INSTALL:-}" == "1" ]]; then
    info "Warning: tree-sitter CLI is not on PATH and download is skipped."
    return 0
  fi
  case "$(bootstrap_os)" in
    Darwin) install_tree_sitter_brew ;;
    Linux) install_tree_sitter_github ;;
    *) die "No tree-sitter install path for $(bootstrap_os)." ;;
  esac
  if ! tree_sitter_ok; then
    die "tree-sitter CLI is still not on PATH after install. nvim-treesitter fails with: Error during \"tree-sitter build\": ENOENT 'tree-sitter'."
  fi
}

apt_neovim_installed() {
  local status=""
  command -v dpkg-query >/dev/null 2>&1 || return 1
  status="$(dpkg-query -W -f '${Status}' neovim 2>/dev/null || true)"
  [[ "$status" == "install ok installed" ]]
}

apt_neovim_binary() {
  local bin=""
  apt_neovim_installed || return 1
  command -v dpkg >/dev/null 2>&1 || return 1
  bin="$(dpkg -L neovim 2>/dev/null | awk '/\/nvim$/ {print; exit}' || true)"
  [[ -n "$bin" && -x "$bin" ]] || return 1
  printf '%s\n' "$bin"
}

old_apt_neovim_version() {
  local bin="" ver=""
  bin="$(apt_neovim_binary 2>/dev/null || true)"
  [[ -n "$bin" ]] || return 1
  ver="$(nvim_version_of "$bin")"
  if [[ -n "$ver" ]] && version_ge "$ver" "$MIN_NVIM"; then
    return 1
  fi
  printf '%s %s\n' "${ver:-unknown}" "$bin"
}

should_purge_apt_neovim() {
  local answer
  if [[ "$DRY_RUN" -eq 1 ]]; then
    return 1
  fi
  case "${DDIFM_PURGE_APT_NEOVIM:-}" in
    yes|YES|y|Y) return 0 ;;
    no|NO|n|N) return 1 ;;
  esac
  if [[ ! -t 0 ]]; then
    return 1
  fi
  printf '%s' "Purge the apt neovim package now? [y/N] " >&2
  if ! IFS= read -r answer; then
    return 1
  fi
  case "$answer" in
    y|Y|yes|YES) return 0 ;;
    *) return 1 ;;
  esac
}

warn_or_purge_old_apt_neovim() {
  local spec="" ver="" bin=""
  spec="$(old_apt_neovim_version || true)"
  [[ -n "$spec" ]] || return 0
  ver="${spec%% *}"
  bin="${spec#* }"
  info "apt neovim ${ver} at ${bin} is older than ${MIN_NVIM}."
  info "It can shadow ~/.local/bin/nvim when it comes first on PATH. kickstart.nvim then fails with: Invalid 'event': 'PackChanged'."
  info "Remove it with: sudo apt-get purge -y neovim"
  APT_NEOVIM_NOTE="apt neovim ${ver} at ${bin} can shadow Neovim ${MIN_NVIM}+. Fix: sudo apt-get purge -y neovim"
  if [[ "$DRY_RUN" -eq 1 ]]; then
    info "Dry run: would offer to purge the apt neovim package."
    return 0
  fi
  if should_purge_apt_neovim; then
    if run_root apt-get purge -y neovim; then
      info "Purged the apt neovim package."
      APT_NEOVIM_NOTE=""
      hash -r || true
    else
      info "Could not purge the apt neovim package. Keep ~/.local/bin ahead of ${bin} on PATH."
    fi
  fi
}

check_nvim() {
  local ver=""
  if command -v nvim >/dev/null 2>&1; then
    ver="$(nvim_version_string || true)"
  fi
  if [[ -n "$ver" ]] && version_ge "$ver" "$MIN_NVIM"; then
    info "PASS  nvim ${ver} (>= ${MIN_NVIM})"
    return 0
  fi
  info "FAIL  nvim ${ver:-missing} is older than ${MIN_NVIM} or not on PATH."
  info "      Fix: install Neovim ${MIN_NVIM}+ and put it before any apt nvim. kickstart.nvim uses vim.pack and fails on older Neovim with: Invalid 'event': 'PackChanged'."
  return 1
}

check_tree_sitter() {
  local ver=""
  if command -v tree-sitter >/dev/null 2>&1; then
    ver="$(tree-sitter --version 2>/dev/null | head -n 1 || true)"
  fi
  if [[ -n "$ver" ]]; then
    info "PASS  tree-sitter ${ver}"
    return 0
  fi
  info "FAIL  tree-sitter CLI is missing."
  info "      Fix: nvim-treesitter fails with: Error during \"tree-sitter build\": ENOENT 'tree-sitter'. On Linux and WSL, install the official GitHub release (tree-sitter-linux-x64.gz or tree-sitter-linux-arm64.gz) into ~/.local/bin or /usr/local/bin. On macOS: brew install tree-sitter."
  return 1
}

check_c_compiler() {
  local cc
  for cc in gcc cc clang; do
    if command -v "$cc" >/dev/null 2>&1; then
      info "PASS  C compiler (${cc})"
      return 0
    fi
  done
  info "FAIL  C compiler (gcc, cc, or clang) is missing."
  info "      Fix: Linux: sudo apt-get install -y gcc make. macOS: xcode-select --install."
  return 1
}

check_cmd() {
  local cmd="$1"
  local label="$2"
  local hint="$3"
  if command -v "$cmd" >/dev/null 2>&1; then
    info "PASS  ${label}"
    return 0
  fi
  info "FAIL  ${label} is missing."
  info "      Fix: ${hint}"
  return 1
}

check_path_line() {
  local rc
  rc="$(shell_rc_file)"
  if rc_has_path_line "$rc"; then
    info "PASS  PATH in ${rc}"
    return 0
  fi
  info "FAIL  ${rc} does not put ~/.local/bin on PATH."
  info "      Fix: add the PATH line to ${rc}. The login shell is $(login_shell_path). A zsh startup file should not read the bash startup file."
  return 1
}

post_install_check() {
  local failed=0
  info "Post-install check:"
  if ! check_nvim; then
    failed=1
  fi
  if ! check_path_line; then
    failed=1
  fi
  if [[ "$PLAIN" -eq 1 ]]; then
    info "SKIP  tree-sitter, C compiler, make, unzip, rg, fd (--plain does not install kickstart plugins)"
  else
    if ! check_tree_sitter; then
      failed=1
    fi
    if ! check_c_compiler; then
      failed=1
    fi
    if ! check_cmd make "make" "Install make (apt: sudo apt-get install -y make)."; then
      failed=1
    fi
    if ! check_cmd unzip "unzip" "Install unzip (apt: sudo apt-get install -y unzip)."; then
      failed=1
    fi
    if ! check_cmd rg "rg (ripgrep)" "Install ripgrep (apt: sudo apt-get install -y ripgrep)."; then
      failed=1
    fi
    if ! check_cmd fd "fd" "Install fd (apt: sudo apt-get install -y fd-find). Debian names the binary fdfind."; then
      failed=1
    fi
  fi
  if [[ -n "$APT_NEOVIM_NOTE" ]]; then
    info "WARN  ${APT_NEOVIM_NOTE}"
  fi
  if [[ "$failed" -ne 0 ]]; then
    info "Post-install check failed."
    return 1
  fi
  info "Post-install check passed."
}

path_has_entries() {
  local dir="$1"
  local found
  [[ -d "$dir" ]] || return 1
  found="$(find "$dir" -mindepth 1 -print -quit 2>/dev/null || true)"
  [[ -n "$found" ]]
}

install_kickstart_if_absent() {
  local dest url sha marker
  dest="$(config_home)/nvim"
  url="${DDIFM_KICKSTART_URL:-$KICKSTART_URL_DEFAULT}"
  if [[ -L "$dest" ]]; then
    backup_existing "$dest" "nvim-config"
    info "Neovim config at ${dest} is a symlink. Left it in place. kickstart.nvim was not installed over it."
    return 0
  fi
  if [[ -e "$dest" && ! -d "$dest" ]]; then
    backup_existing "$dest" "nvim-config"
    info "A file is at ${dest}, not a config directory. Left it in place. kickstart.nvim was not installed."
    return 0
  fi
  if path_has_entries "$dest"; then
    backup_existing "$dest" "nvim-config"
    info "Neovim config already exists at ${dest}. Left it in place. kickstart.nvim was not installed over it."
    return 0
  fi
  mkdir -p "$(dirname "$dest")"
  info "Cloning kickstart.nvim into ${dest}."
  git clone --depth 1 "$url" "$dest"
  sha="$(git -C "$dest" rev-parse HEAD)"
  marker="${HOME}/.local/share/dont-do-it-for-me"
  mkdir -p "$marker"
  printf '%s\n' "kickstart" "$url" "$sha" "$dest" > "${marker}/kickstart-clone.txt"
  info "Cloned kickstart at ${sha}. Later runs will not pull or overwrite it."
  info "Open nvim once so it can download plugins. That needs a network connection."
}

prompt_git_value() {
  local key="$1"
  local label="$2"
  local value
  if [[ ! -t 0 ]]; then
    info "No terminal, so ${key} was left unset. This script will not invent one."
    return 0
  fi
  printf '%s' "$label" >&2
  if ! IFS= read -r value; then
    info "Left ${key} unset."
    return 0
  fi
  if [[ -z "$value" ]]; then
    info "Left ${key} unset."
    return 0
  fi
  if [[ "$key" == "user.email" ]]; then
    case "$value" in
      *" "*)
        info "That email contains a space. Left user.email unset."
        return 0
        ;;
      *"@"*) ;;
      *)
        info "That email has no @. Left user.email unset."
        return 0
        ;;
    esac
  fi
  git config --global "$key" "$value"
  info "Set ${key} because it was unset. The value is only in your git config, not in this log."
}

configure_git() {
  local need_name=0 need_email=0 need_branch=0 need_pull=0
  local xdg
  xdg="$(config_home)/git"
  if ! global_key_set user.name; then
    need_name=1
  fi
  if ! global_key_set user.email; then
    need_email=1
  fi
  if ! global_key_set init.defaultBranch; then
    need_branch=1
  fi
  if ! global_key_set pull.ff; then
    need_pull=1
  fi
  local will_change=0
  if [[ "$need_branch" -eq 1 || "$need_pull" -eq 1 ]]; then
    will_change=1
  fi
  # Name and email are only written from a terminal prompt. A non-interactive
  # re-run must not take another backup just because they are still unset.
  if [[ -t 0 ]]; then
    if [[ "$need_name" -eq 1 || "$need_email" -eq 1 ]]; then
      will_change=1
    fi
  fi
  if [[ "$will_change" -eq 0 ]]; then
    if [[ "$need_name" -eq 1 || "$need_email" -eq 1 ]]; then
      info "No terminal, so an unset user.name or user.email was left unset. This script will not invent one."
    else
      info "Git name, email, init.defaultBranch, and pull.ff are already set. Left them alone."
    fi
    return 0
  fi
  if [[ -e "$HOME/.gitconfig" || -e "$xdg" ]]; then
    backup_existing "$HOME/.gitconfig" "gitconfig"
    backup_existing "$xdg" "git-xdg"
  fi
  if [[ "$need_branch" -eq 1 ]]; then
    git config --global init.defaultBranch main
    info "Set init.defaultBranch=main because it was unset."
  else
    info "Left init.defaultBranch alone."
  fi
  if [[ "$need_pull" -eq 1 ]]; then
    git config --global pull.ff only
    info "Set pull.ff=only because it was unset. A pull that is not a fast-forward stops instead of merging or rebasing."
  else
    info "Left pull.ff alone."
  fi
  if [[ "$need_name" -eq 1 ]]; then
    prompt_git_value user.name "Git user.name (shown on commits). Press enter to skip: "
  else
    info "Left user.name alone."
  fi
  if [[ "$need_email" -eq 1 ]]; then
    prompt_git_value user.email "Git user.email (shown on commits). Press enter to skip: "
  else
    info "Left user.email alone."
  fi
}

plan_only() {
  local current="" dest
  info "Dry run. No files will be written and no packages will be installed."
  if git_ok; then
    info "Git $(git_version) already meets ${MIN_GIT}."
  else
    info "Would install or upgrade Git to at least ${MIN_GIT}."
  fi
  if command -v nvim >/dev/null 2>&1; then
    current="$(nvim_version_string || true)"
    if [[ -n "$current" ]] && version_ge "$current" "$MIN_NVIM"; then
      info "Neovim ${current} is ${MIN_NVIM} or newer. Would leave a new enough binary in place."
    else
      info "Neovim ${current:-unknown} is older than ${MIN_NVIM}. Would install Neovim ${MIN_NVIM}+. kickstart.nvim fails on older Neovim with: Invalid 'event': 'PackChanged'."
    fi
  else
    info "Neovim is not on PATH. Would install Neovim ${MIN_NVIM}+ under ~/.local."
  fi
  if old_apt_neovim_version >/dev/null; then
    info "Would offer to purge apt neovim because it can shadow ~/.local/bin/nvim: sudo apt-get purge -y neovim"
  fi
  info "Would ensure ~/.local/bin is on PATH in $(shell_rc_file) for login shell $(login_shell_path). The zsh startup file is not told to read ~/.bashrc."
  if [[ "$PLAIN" -eq 0 ]]; then
    if tree_sitter_ok; then
      info "tree-sitter CLI is already on PATH."
    elif [[ "$(bootstrap_os)" == "Darwin" ]]; then
      info "Would install the tree-sitter CLI with Homebrew (brew install tree-sitter)."
    else
      info "Would install the tree-sitter CLI from the official GitHub release ($(treesitter_asset_name)) into $(tree_sitter_bindir)."
    fi
    info "Would ensure a C compiler, make, unzip, ripgrep, and fd are installed."
  else
    info "Plain path: would not install the tree-sitter CLI or kickstart build tools."
  fi
  info "Would run a post-install check and print a pass/fail summary."
  if global_key_set user.name; then
    info "user.name is set. Would leave it."
  else
    info "user.name is unset. On a terminal, would ask. Would not invent a name."
  fi
  if global_key_set user.email; then
    info "user.email is set. Would leave it."
  else
    info "user.email is unset. On a terminal, would ask. Would not invent an email."
  fi
  if global_key_set init.defaultBranch; then
    info "init.defaultBranch is set. Would leave it."
  else
    info "Would set init.defaultBranch=main."
  fi
  if global_key_set pull.ff; then
    info "pull.ff is set. Would leave it."
  else
    info "Would set pull.ff=only."
  fi
  dest="$(config_home)/nvim"
  if [[ "$PLAIN" -eq 1 ]]; then
    info "Plain path: would not clone kickstart.nvim."
  elif [[ -L "$dest" ]] || path_has_entries "$dest" || { [[ -e "$dest" ]] && [[ ! -d "$dest" ]]; }; then
    info "Neovim config exists at ${dest}. Would back it up and leave it. Would not install kickstart over it."
  else
    info "No Neovim config at ${dest}. Would clone kickstart.nvim there."
  fi
}

bootstrap_machine() {
  local target="$1"
  info "dont-do-it-for-me bootstrap (${target})."
  info "Existing Neovim and git config is backed up and left in place. This script does not overwrite it."
  if is_wsl; then
    info "WSL detected. Using the Linux setup inside WSL."
    clipboard_note
  fi
  if [[ "$DRY_RUN" -eq 1 ]]; then
    plan_only
    return 0
  fi
  ensure_git
  ensure_neovim
  ensure_user_path
  warn_or_purge_old_apt_neovim
  configure_git
  if [[ "$PLAIN" -eq 1 ]]; then
    info "Plain Neovim path: not cloning kickstart.nvim."
    post_install_check
    info "Done."
    return 0
  fi
  ensure_kickstart_deps
  install_kickstart_if_absent
  post_install_check
  info "Done."
}

main_linux() {
  parse_args "$@"
  require_home
  refuse_native_windows
  case "$(uname -s)" in
    Linux) ;;
    Darwin)
      die "This is macOS. Run scripts/bootstrap-macos.sh. Nothing was changed."
      ;;
    *)
      die "Unsupported system $(uname -s). On Windows, install WSL: ${WSL_INSTALL_URL}. Nothing was changed."
      ;;
  esac
  bootstrap_machine linux
}

main_macos() {
  parse_args "$@"
  require_home
  refuse_native_windows
  if [[ "$(uname -s)" != "Darwin" ]]; then
    die "bootstrap-macos.sh is for macOS. On Windows, install WSL Ubuntu (${WSL_INSTALL_URL}) and run scripts/bootstrap-linux.sh inside it. Nothing was changed."
  fi
  bootstrap_machine macos
}

main_wsl() {
  parse_args "$@"
  require_home
  refuse_native_windows
  if ! is_wsl; then
    die "bootstrap-wsl.sh runs inside WSL, not in Windows or another Linux. Install Ubuntu on WSL: ${WSL_INSTALL_URL}. Then run scripts/bootstrap-linux.sh there. Nothing was changed."
  fi
  bootstrap_machine linux
}
