#!/usr/bin/env bash
# Compare sales-portal (dev) vs sales-portal-ppd reference tests trees.
# Allowed permanent diffs: docs/adr/ADR-011-sales-portal-dual-tree-ppd-leads.md
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEV="${ROOT}/reference-projects/sales-portal/tests"
PPD="${ROOT}/reference-projects/sales-portal-ppd/tests"

if [[ ! -d "$DEV" || ! -d "$PPD" ]]; then
  echo "Missing reference trees under reference-projects/" >&2
  exit 2
fi

# Paths relative to tests/ that may differ between environments (ADR-011).
ALLOWED_DIFF=(
  conftest.py
  pytest.ini
  MODULES.md
  data/sim_pool.json
  data/hkid_pool.json
  helpers/cashier_sit_topup.py
  data/kyc_factory.py
  data/offer_factory.py
  pages/gateway_payment_page.py
)

# PPD-only diagnostics (no dev counterpart required).
PPD_ONLY_OK=(
  scripts/audit_sim_pool_ppd.py
  scripts/diag_english_fix.py
  scripts/diag_lang_click.py
  scripts/diag_locale_reload.py
  scripts/diag_login_flow.py
  scripts/diag_reach_offer.py
)

is_allowed_diff() {
  local rel="$1"
  local x
  for x in "${ALLOWED_DIFF[@]}"; do
    [[ "$rel" == "$x" ]] && return 0
  done
  return 1
}

is_ppd_only_ok() {
  local rel="$1"
  local x
  for x in "${PPD_ONLY_OK[@]}"; do
    [[ "$rel" == "$x" ]] && return 0
  done
  return 1
}

should_skip() {
  local rel="$1"
  [[ "$rel" == *"/__pycache__/"* ]] && return 0
  [[ "$rel" == *"/.pytest_cache/"* ]] && return 0
  [[ "$rel" == *"/.state/"* ]] && return 0
  [[ "$rel" == *"/test-results/"* ]] && return 0
  [[ "$rel" == *"/.runs/"* ]] && return 0
  [[ "$rel" == *.pyc ]] && return 0
  [[ "$rel" == fixtures/auth.json ]] && return 0
  return 1
}

collect_files() {
  local base="$1"
  (
    cd "$base"
    find . -type f ! -path './.git/*' | sed 's|^\./||' | sort
  )
}

mapfile -t DEV_FILES < <(collect_files "$DEV")
mapfile -t PPD_FILES < <(collect_files "$PPD")

failures=0

while IFS= read -r rel; do
  [[ -z "$rel" ]] && continue
  should_skip "$rel" && continue
  echo "ONLY IN DEV: ${rel}"
  failures=$((failures + 1))
done < <(comm -23 <(printf '%s\n' "${DEV_FILES[@]}") <(printf '%s\n' "${PPD_FILES[@]}"))

while IFS= read -r rel; do
  [[ -z "$rel" ]] && continue
  should_skip "$rel" && continue
  is_ppd_only_ok "$rel" && continue
  echo "ONLY IN PPD: ${rel}"
  failures=$((failures + 1))
done < <(comm -13 <(printf '%s\n' "${DEV_FILES[@]}") <(printf '%s\n' "${PPD_FILES[@]}"))

# Byte compare shared paths
for rel in "${DEV_FILES[@]}"; do
  should_skip "$rel" && continue
  [[ ! -f "${PPD}/${rel}" ]] && continue
  is_allowed_diff "$rel" && continue
  if ! cmp -s "${DEV}/${rel}" "${PPD}/${rel}"; then
    echo "DIFF (not allowlisted): ${rel}"
    failures=$((failures + 1))
  fi
done

if [[ "$failures" -gt 0 ]]; then
  echo "" >&2
  echo "Parity check failed: ${failures} issue(s). Merge PPD → dev or amend ADR-011 allowlist." >&2
  echo "See docs/adr/ADR-011-sales-portal-dual-tree-ppd-leads.md" >&2
  exit 1
fi

echo "Parity OK (shared files match; allowlisted env paths may still differ)."