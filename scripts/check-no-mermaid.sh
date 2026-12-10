#!/usr/bin/env bash
# Diagrams are SVG files: Mermaid blocks are not allowed.
set -euo pipefail
if git grep -n -I -E '```mermaid' -- docs README*.md >/dev/null 2>&1; then
  echo "check-no-mermaid: Mermaid block found (use an SVG in diagrams/):"
  git grep -n -I -E '```mermaid' -- docs README*.md
  exit 1
fi
echo "check-no-mermaid: OK"
