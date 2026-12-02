#!/usr/bin/env bash
# postCreateCommand of the kit's dev container and of templates/devcontainer: runs once when the
# container is created (and after every rebuild). Safe to run again by hand.
#
#   1. Hands the ~/.claude volume to the container user (a new Docker volume belongs to root).
#   2. Makes the kit reachable at the stable path ~/.ai-kit. The ~/.claude volume is shared by all
#      dev containers, so the links install.sh writes must point to the same path in each of them.
#   3. Installs gitleaks (pinned, checksum verified): the pre-push hook needs it.
#   4. Runs scripts/install.sh --with-hooks.
#
# Usage: bash <kit>/scripts/devcontainer/post-create.sh
set -euo pipefail

GITLEAKS_VERSION=8.30.1
declare -A GITLEAKS_SHA256=(
  [x64]=551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb
  [arm64]=e4a487ee7ccd7d3a7f7ec08657610aa3606637dab924210b3aee62570fb4b080
)

KIT=$(cd "$(dirname "$0")/../.." && pwd -P)
STABLE="$HOME/.ai-kit"

# 1. ~/.claude volume
mkdir -p "$HOME/.claude" 2>/dev/null || sudo mkdir -p "$HOME/.claude"
if [ "$(stat -c %u "$HOME/.claude")" != "$(id -u)" ]; then
  sudo chown "$(id -u):$(id -g)" "$HOME/.claude"
fi

# 2. stable kit path
if [ "$KIT" != "$(cd "$STABLE" 2>/dev/null && pwd -P)" ]; then
  if [ -e "$STABLE" ] && [ ! -L "$STABLE" ]; then
    echo "$STABLE exists and is not the kit at $KIT; leaving it alone." >&2
    exit 1
  fi
  ln -sfn "$KIT" "$STABLE"
  echo "link $STABLE -> $KIT"
fi

# 3. gitleaks
if ! command -v gitleaks >/dev/null 2>&1; then
  case "$(uname -m)" in
    x86_64) arch=x64 ;;
    aarch64|arm64) arch=arm64 ;;
    *) arch="" ;;
  esac
  if [ -z "$arch" ]; then
    echo "note: no pinned gitleaks for $(uname -m); install it yourself, the pre-push hook asks until then."
  else
    tmp=$(mktemp -d)
    file="gitleaks_${GITLEAKS_VERSION}_linux_${arch}.tar.gz"
    curl -sSfL -o "$tmp/$file" \
      "https://github.com/gitleaks/gitleaks/releases/download/v${GITLEAKS_VERSION}/$file"
    echo "${GITLEAKS_SHA256[$arch]}  $tmp/$file" | sha256sum -c --quiet
    tar -xzf "$tmp/$file" -C "$tmp" gitleaks
    sudo install -m 0755 "$tmp/gitleaks" /usr/local/bin/gitleaks
    rm -- "$tmp/$file" "$tmp/gitleaks"
    rmdir "$tmp"
    echo "gitleaks $GITLEAKS_VERSION installed"
  fi
fi

# 4. the kit
bash "$STABLE/scripts/install.sh" --with-hooks
