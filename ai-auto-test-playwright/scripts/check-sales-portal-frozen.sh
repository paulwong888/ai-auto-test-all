#!/usr/bin/env bash
# Fail if the frozen sales-portal (SIT) reference tree was modified.
# Canonical edits: reference-projects/sales-portal-ppd/ only (docs/decisions/adr-ppd-single-source.md).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REPO="$(git -C "$ROOT" rev-parse --show-toplevel 2>/dev/null || echo "$ROOT")"
PREFIX="ai-auto-test-playwright/reference-projects/sales-portal"

# When repo root is the playwright package itself
if [[ ! -d "$REPO/$PREFIX" ]] && [[ -d "$REPO/reference-projects/sales-portal" ]]; then
  PREFIX="reference-projects/sales-portal"
fi

if [[ ! -d "$REPO/$PREFIX" ]]; then
  echo "Frozen tree not found under $REPO/$PREFIX" >&2
  exit 2
fi

if [[ "${ALLOW_SALES_PORTAL_SIT_EDIT:-}" == "1" ]]; then
  echo "WARN: ALLOW_SALES_PORTAL_SIT_EDIT=1 — skipping frozen check (archival emergency only)." >&2
  exit 0
fi

collect() {
  git -C "$REPO" diff --name-only -- "$PREFIX" 2>/dev/null || true
  git -C "$REPO" diff --cached --name-only -- "$PREFIX" 2>/dev/null || true
}

mapfile -t ALL < <(collect | sort -u | grep -v '^$' || true)

if [[ ${#ALL[@]} -eq 0 ]]; then
  echo "Frozen tree OK: no git changes under $PREFIX/"
  exit 0
fi

echo "Frozen $PREFIX/ must not change. Edit sales-portal-ppd/ instead." >&2
echo "See ai-auto-test-playwright/docs/decisions/adr-ppd-single-source.md" >&2
printf '  %s\n' "${ALL[@]}" >&2
exit 1