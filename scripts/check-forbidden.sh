#!/usr/bin/env bash
# Fails if any term from a private list appears in the tree or in git history.
# The list is NOT in the repo: pass it as a file (FORBIDDEN_FILE) or as
# newline-separated extended regexes in FORBIDDEN_TERMS (used by CI from a secret).
set -euo pipefail
list="$(mktemp)"; trap 'rm -f "$list"' EXIT
if [[ -n "${FORBIDDEN_TERMS:-}" ]]; then
  printf '%s\n' "$FORBIDDEN_TERMS" > "$list"
elif [[ -f "${FORBIDDEN_FILE:-$HOME/.config/platform-casebook/forbidden.txt}" ]]; then
  cp "${FORBIDDEN_FILE:-$HOME/.config/platform-casebook/forbidden.txt}" "$list"
else
  echo "check-forbidden: no list available, skipping (set FORBIDDEN_FILE or FORBIDDEN_TERMS)"
  exit 0
fi
sed -i '/^[[:space:]]*$/d' "$list"
status=0
if git grep -I -n -i -E -f "$list" -- . ':!scripts/check-forbidden.sh' >/dev/null 2>&1; then
  echo "check-forbidden: forbidden terms found in tracked files:"
  git grep -I -n -i -E -f "$list" -- . ':!scripts/check-forbidden.sh' | cut -c1-160
  status=1
fi
mapfile -t untracked < <(git ls-files --others --exclude-standard -- . ':!scripts/check-forbidden.sh')
if (( ${#untracked[@]} )) && grep -I -n -i -E -f "$list" -- "${untracked[@]}" >/dev/null 2>&1; then
  echo "check-forbidden: forbidden terms found in untracked files:"
  grep -I -n -i -E -f "$list" -- "${untracked[@]}" | cut -c1-160
  status=1
fi
if git rev-parse --verify -q HEAD >/dev/null; then
  if git log -p --all | grep -i -E -f "$list" >/dev/null; then
    echo "check-forbidden: forbidden terms found in git history"
    status=1
  fi
fi
[[ $status -eq 0 ]] && echo "check-forbidden: OK"
exit $status
