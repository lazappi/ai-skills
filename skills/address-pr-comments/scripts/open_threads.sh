#!/usr/bin/env bash
# Print the unresolved review threads on one or more GitHub pull requests.
# Usage: open_threads.sh <pr-number>... [owner/repo]
# The repo defaults to the one in the current folder.
set -o errexit -o nounset -o pipefail

usage() {
  echo "usage: $0 <pr-number>... [owner/repo]" >&2
  exit 2
}

prs=""
repo=""
for arg in "$@"; do
  case "$arg" in
    */*) repo="$arg" ;;
    "" | *[!0-9]*) usage ;;
    *) prs="$prs $arg" ;;
  esac
done
[ -n "$prs" ] || usage

if [ -z "$repo" ]; then
  repo="$(gh repo view --json nameWithOwner --jq .nameWithOwner)"
fi
owner="${repo%%/*}"
name="${repo#*/}"

# shellcheck disable=SC2016
query='query($owner: String!, $name: String!, $pr: Int!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $pr) {
      reviewThreads(first: 100, after: $cursor) {
        pageInfo { hasNextPage endCursor }
        nodes {
          isResolved
          isOutdated
          path
          line
          originalLine
          comments(first: 50) {
            nodes { author { login } body url }
          }
        }
      }
    }
  }
}'

for pr in $prs; do
  echo "#### PR $pr ($repo)"
  threads="$(gh api graphql --paginate \
    -f query="$query" -F owner="$owner" -F name="$name" -F pr="$pr" \
    --jq '.data.repository.pullRequest.reviewThreads.nodes[]
      | select(.isResolved | not)
      | "== \(.path):\(.line // .originalLine // "?")\(if .isOutdated then " (outdated)" else "" end)\n"
        + ([.comments.nodes[] | "-- \(.author.login // "ghost"): \(.body)\n   \(.url)"] | join("\n"))
        + "\n"')"
  echo "${threads:-No open threads}"
  echo
done
