#!/usr/bin/env bash
# Treehouse post_create hook: prepares a worktree of any repository.
#
# 1. Links the main checkout's .env files, which are gitignored and so missing
#    from a new worktree. They are linked, not copied, so an edit or a rotated
#    secret reaches every worktree at once.
# 2. Runs <repo>-post-create.sh from the same folder, when this machine has one.
#
# Runs in the worktree root. Safe to run again.
set -euo pipefail

ENV_FILES=(.env backend/.env)

main="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"

for env_file in "${ENV_FILES[@]}"; do
  if [ -f "$main/$env_file" ] && [ -d "$(dirname "$env_file")" ] &&
    [ ! -e "$env_file" ] && [ ! -L "$env_file" ]; then
    ln -s "$main/$env_file" "$env_file"
  fi
done

repo_hook="$HOME/.config/treehouse/hooks/$(basename "$main")-post-create.sh"
if [ -x "$repo_hook" ]; then
  "$repo_hook"
fi
