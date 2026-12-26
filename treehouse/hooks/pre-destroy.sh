#!/usr/bin/env bash
# Treehouse pre_destroy hook: runs <repo>-pre-destroy.sh from the same folder,
# when this machine has one, for example to remove the worktree's containers.
#
# Runs in the worktree root.
set -euo pipefail

main="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"

repo_hook="$HOME/.config/treehouse/hooks/$(basename "$main")-pre-destroy.sh"
if [ -x "$repo_hook" ]; then
  "$repo_hook"
fi
