#!/usr/bin/env bash
# Pass only when submodule <dir> is checked out at the commit this repo records, with no changed or extra files.
# usage: scripts/vendor_check.sh <submodule dir, relative to the repo root>
set -euo pipefail

cd "$(dirname "$0")/.."
# shellcheck disable=SC2046  # one variable name per word; a git hook's GIT_DIR would redirect git -C
unset $(git rev-parse --local-env-vars)
dir=$1
fail() { printf 'vendor check: %s\n  fix: %s\n' "$1" "$2" >&2; exit 1; }

# Without its own .git, git -C would answer for this repo instead.
[ -e "$dir/.git" ] || fail "$dir is not checked out" "git submodule update --init $dir"

want=$(git ls-tree HEAD -- "$dir" | awk '$2 == "commit" { print $3 }')
[ -n "$want" ] || fail "this repo's HEAD records no submodule at $dir" "git checkout main"
have=$(git -C "$dir" rev-parse HEAD)
[ "$have" = "$want" ] || fail "$dir is at $have, the reviewed commit is $want" "git submodule update --init $dir"

extra=$(git -C "$dir" status --porcelain --ignored --untracked-files=all)
[ -z "$extra" ] || fail "$dir differs from the reviewed commit:
$extra" "look at the files above, then: git -C $dir reset --hard && git -C $dir clean -ffdx"

echo "vendor check: $dir is clean at $want"
