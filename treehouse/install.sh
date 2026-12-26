#!/bin/sh
# Installs the treehouse setup on this machine:
#   1. symlinks config.toml and the generic hooks into ~/.config/treehouse
#   2. symlinks stop-slot-stack.py into ~/.claude/hooks and adds it to
#      ~/.claude/settings.json as a SessionEnd hook
#
# Idempotent - safe to re-run. settings.json is merged, never overwritten, and a
# timestamped backup is kept.
set -eu

REPO_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
CONFIG_DIR="$HOME/.config/treehouse"
STOP_HOOK="$HOME/.claude/hooks/stop-slot-stack.py"

link() {
	target=$1
	link_path=$2
	mkdir -p "$(dirname -- "$link_path")"
	if [ -L "$link_path" ] && [ "$(readlink "$link_path")" = "$target" ]; then
		echo "  ok       $link_path"
		return
	fi
	if [ -e "$link_path" ] && [ ! -L "$link_path" ]; then
		echo "  SKIPPED  $link_path already exists and is not a symlink - move it aside first" >&2
		return
	fi
	ln -sfn "$target" "$link_path"
	echo "  linked   $link_path -> $target"
}

chmod +x "$REPO_DIR"/hooks/*.sh "$REPO_DIR/claude/stop-slot-stack.py"

echo "Symlinks:"
link "$REPO_DIR/config.toml" "$CONFIG_DIR/config.toml"
link "$REPO_DIR/hooks/post-create.sh" "$CONFIG_DIR/hooks/post-create.sh"
link "$REPO_DIR/hooks/pre-destroy.sh" "$CONFIG_DIR/hooks/pre-destroy.sh"
link "$REPO_DIR/claude/stop-slot-stack.py" "$STOP_HOOK"

echo "Claude Code hook:"
STOP_HOOK="$STOP_HOOK" python3 - <<'PY'
import json, os, shutil, time

command = os.environ["STOP_HOOK"]
settings_path = os.path.expanduser("~/.claude/settings.json")

try:
    with open(settings_path) as f:
        settings = json.load(f)
except FileNotFoundError:
    settings = {}

groups = settings.setdefault("hooks", {}).setdefault("SessionEnd", [])
if any(h.get("command") == command for g in groups for h in g.get("hooks", [])):
    print("  ok       SessionEnd")
else:
    if os.path.exists(settings_path):
        backup = f"{settings_path}.bak.{time.strftime('%Y%m%d%H%M%S')}"
        shutil.copy2(settings_path, backup)
        print(f"  backup   {backup}")
    groups.append({"hooks": [{"type": "command", "command": command, "timeout": 10}]})
    with open(settings_path, "w") as f:
        json.dump(settings, f, indent=2)
        f.write("\n")
    print("  added    SessionEnd")
PY

echo
echo "Done. Restart running Claude Code sessions to pick up the hook."
