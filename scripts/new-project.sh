#!/usr/bin/env bash
# Creates a project folder with the standard notes structure (guidelines/notes.md).
# Linux, macOS, dev container; the Windows counterpart is scripts/new-project.ps1 (same result).
#
# Usage: bash scripts/new-project.sh <NAME> [PARENT]
#   NAME    project name: letters, digits, '.', '_' and '-' (it becomes a folder name and replaces
#           {{NAME}} in the templates)
#   PARENT  folder to create the project in; default: the kit folder (the kit's .gitignore keeps
#           project folders out of the kit repository)
#
# Safe to run again: existing files are kept, missing ones are added.
set -euo pipefail

if [ $# -lt 1 ] || [ $# -gt 2 ] || [ "$1" = "-h" ] || [ "$1" = "--help" ]; then
  sed -n '2,11p' "$0"
  exit 2
fi
NAME=$1
if ! [[ "$NAME" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]]; then
  echo "Invalid project name '$NAME': use letters, digits, '.', '_' and '-'." >&2
  exit 2
fi

KIT=$(cd "$(dirname "$0")/.." && pwd)
PARENT=${2:-$KIT}
TEMPLATE="$KIT/templates/project"
TARGET="$PARENT/$NAME"

for dir in support/cases support/kb products implementations bugs docs tools repos _inbox \
           .claude/skills .claude/agents; do
  mkdir -p "$TARGET/$dir"
done

while IFS= read -r -d '' file; do
  relative=${file#"$TEMPLATE"/}
  destination="$TARGET/$relative"
  if [ -e "$destination" ]; then
    echo "keep   $relative (exists)"
    continue
  fi
  mkdir -p "$(dirname "$destination")"
  # {{NAME}} only; other placeholders (such as {{SAP_USER}}) are filled by later setup steps
  sed "s/{{NAME}}/$NAME/g" "$file" > "$destination"
  echo "create $relative"
done < <(find "$TEMPLATE" -type f -print0 | sort -z)

continuity="$TARGET/.claude/CONTINUITY.md"
if [ ! -e "$continuity" ]; then
  cp "$KIT/templates/CONTINUITY.md.template" "$continuity"
  echo "create .claude/CONTINUITY.md"
fi

# Own local git repository (never pushed): AI tools key project memory and project-scoped MCP
# servers on the git root, and the kit folder above is a repository too.
if [ ! -e "$TARGET/.git" ]; then
  git -C "$TARGET" init -q -b main
  git -C "$TARGET" add -A
  if git -C "$TARGET" commit -q -m "Project skeleton" 2>/dev/null; then
    echo "create local git repository (no remote)"
  else
    echo "WARNING: first commit failed (git user.name / user.email set?); run git commit in the project yourself"
  fi
fi
echo "Project ready: $TARGET. Fill in AGENTS.md first."
