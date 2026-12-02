#!/usr/bin/env bash
# Runs inside the WSL2 Ubuntu distribution, as root, started by scripts/setup-container.ps1.
# Safe to run again: every step checks first and only changes what is missing.
#
#   1. Turns on systemd in /etc/wsl.conf (Docker Engine runs as a systemd service).
#      Exit code 10: wsl.conf changed, WSL must restart the distribution, then run this again.
#   2. Installs Docker Engine from Docker's apt repository (open source, free for everyone).
#   3. Adds the WSL user to the docker group (no sudo for docker).
#   4. Clones the kit into the user's home (or fast-forwards an existing clone).
#
# Usage: bash wsl-docker.sh --user <wsl user> [--kit-dir ai-kit] [--repo <url>] [--dry-run]
set -euo pipefail

USER_NAME=""
KIT_DIR="ai-kit"
REPO="https://github.com/catafeidi/abap-ai-kit"
DRY=0
while [ $# -gt 0 ]; do
  case "$1" in
    --user) USER_NAME="$2"; shift 2 ;;
    --kit-dir) KIT_DIR="$2"; shift 2 ;;
    --repo) REPO="$2"; shift 2 ;;
    --dry-run) DRY=1; shift ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

say() { if [ "$DRY" = 1 ]; then echo "[dry] $*"; else echo "$*"; fi; }
run() { say "$*"; [ "$DRY" = 1 ] || "$@"; }

[ "$(id -u)" = 0 ] || { echo "run as root (wsl -u root ...)" >&2; exit 2; }
[ -n "$USER_NAME" ] || { echo "--user is required" >&2; exit 2; }
id "$USER_NAME" >/dev/null 2>&1 || { echo "WSL user $USER_NAME does not exist" >&2; exit 2; }
. /etc/os-release
[ "${ID:-}" = ubuntu ] || { echo "this script supports Ubuntu, found ${ID:-unknown}" >&2; exit 2; }

# 1. systemd ---------------------------------------------------------------------------------
if [ "$(ps -p 1 -o comm= 2>/dev/null)" != systemd ]; then
  conf=/etc/wsl.conf
  say "turn on systemd in $conf"
  if [ "$DRY" = 0 ]; then
    touch "$conf"
    cp "$conf" "$conf.bak"
    if grep -qE '^\s*systemd\s*=' "$conf"; then
      sed -i -E 's/^\s*systemd\s*=.*/systemd=true/' "$conf"
    elif grep -qE '^\s*\[boot\]' "$conf"; then
      sed -i -E '0,/^\s*\[boot\]/s//[boot]\nsystemd=true/' "$conf"
    else
      printf '\n[boot]\nsystemd=true\n' >> "$conf"
    fi
  fi
  if [ "$DRY" = 0 ]; then
    echo "RESTART: WSL must restart the distribution for systemd, then run this script again."
    exit 10
  fi
fi

# 2. Docker Engine ---------------------------------------------------------------------------
if ! command -v dockerd >/dev/null 2>&1; then
  say "install Docker Engine from download.docker.com"
  if [ "$DRY" = 0 ]; then
    export DEBIAN_FRONTEND=noninteractive
    apt-get update -q
    apt-get install -y -q ca-certificates curl git
    install -m 0755 -d /etc/apt/keyrings
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
    chmod a+r /etc/apt/keyrings/docker.asc
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu ${UBUNTU_CODENAME:-$VERSION_CODENAME} stable" \
      > /etc/apt/sources.list.d/docker.list
    apt-get update -q
    apt-get install -y -q docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
  fi
fi
command -v git >/dev/null 2>&1 || run apt-get install -y -q git
if ! systemctl is-enabled --quiet docker 2>/dev/null || ! systemctl is-active --quiet docker 2>/dev/null; then
  run systemctl enable --now docker
fi

# 3. docker group ----------------------------------------------------------------------------
if ! id -nG "$USER_NAME" | tr ' ' '\n' | grep -qx docker; then
  run usermod -aG docker "$USER_NAME"
  say "GROUP: $USER_NAME was added to the docker group (active after WSL restarts the distribution)."
fi

# 4. the kit ---------------------------------------------------------------------------------
home=$(getent passwd "$USER_NAME" | cut -d: -f6)
kit="$home/$KIT_DIR"
if [ -d "$kit/.git" ]; then
  run sudo -u "$USER_NAME" -H git -C "$kit" pull --ff-only
elif [ -e "$kit" ]; then
  echo "$kit exists and is not a Git clone: move it away or pass --kit-dir" >&2
  exit 3
else
  run sudo -u "$USER_NAME" -H git clone "$REPO" "$kit"
fi

say "done. Docker Engine $(docker --version 2>/dev/null | sed 's/Docker version //') ; kit: $kit"
