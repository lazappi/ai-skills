#!/usr/bin/env bash
# Tests for the address-pr-comments open_threads.sh script, with a stand-in gh
# that logs its arguments and prints one canned thread for every query.
set -uo pipefail

SRC="$(cd "$(dirname "$0")/.." && pwd)"
SCRIPT="$SRC/skills/address-pr-comments/scripts/open_threads.sh"
FAILS=0
TMP_ROOT="$(mktemp -d)"
trap 'rm -rf "$TMP_ROOT"' EXIT
LOG="$TMP_ROOT/gh.log"
mkdir "$TMP_ROOT/bin"
cat > "$TMP_ROOT/bin/gh" <<'STUB'
#!/usr/bin/env bash
if [ "$1 $2" = "repo view" ]; then
  echo "current/repo"
  exit 0
fi
for arg in "$@"; do
  case "$arg" in owner=* | name=* | pr=*) printf '%s ' "$arg" ;; esac
done >> "$GH_LOG"
echo >> "$GH_LOG"
case " $* " in *" pr=404 "*) exit 1 ;; esac
[ -n "${GH_EMPTY:-}" ] || echo "== file.sh:1"
STUB
chmod +x "$TMP_ROOT/bin/gh"
export PATH="$TMP_ROOT/bin:$PATH" GH_LOG="$LOG"

fail() {
  echo "  FAIL: $*"
  FAILS=$((FAILS + 1))
}

expect_log() {
  [ "$(cat "$LOG")" = "$1" ] || fail "queries were: $(cat "$LOG")"
}

test_one_pr_in_current_repo() {
  bash "$SCRIPT" 12 > /dev/null || fail "exit status"
  expect_log "owner=current name=repo pr=12 "
}

test_several_prs_in_named_repo() {
  local out
  out="$(bash "$SCRIPT" 12 13 some/project)" || fail "exit status"
  expect_log "owner=some name=project pr=12 
owner=some name=project pr=13 "
  case "$out" in "#### PR 12 (some/project)"*"#### PR 13 (some/project)"*) ;; *) fail "headings: $out" ;; esac
}

test_says_when_there_are_no_threads() {
  local out
  out="$(GH_EMPTY=1 bash "$SCRIPT" 12)" || fail "exit status"
  case "$out" in *"No open threads"*) ;; *) fail "output: $out" ;; esac
}

test_failed_query_fails() {
  bash "$SCRIPT" 404 > /dev/null 2>&1 && fail "should have failed"
}

test_needs_a_pr_number() {
  bash "$SCRIPT" > /dev/null 2>&1 && fail "no arguments should fail"
  bash "$SCRIPT" some/project > /dev/null 2>&1 && fail "only a repo should fail"
  bash "$SCRIPT" twelve > /dev/null 2>&1 && fail "a word should fail"
}

for t in $(declare -F | awk '{print $3}' | grep '^test_'); do
  echo "$t"
  : > "$LOG"
  "$t"
done

if [ "$FAILS" -gt 0 ]; then
  echo "$FAILS failure(s)"
  exit 1
fi
echo "all open_threads tests passed"
