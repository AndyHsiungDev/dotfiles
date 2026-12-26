#!/bin/sh
# Installs the `docker-vm` command on this machine by symlinking it into
# ~/.local/bin. Idempotent - safe to re-run.
set -eu

REPO_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
BIN_DIR="$HOME/.local/bin"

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

case "$(uname -s)" in
	Darwin) ;;
	*) echo "Error: docker-vm measures Docker Desktop's VM and is macOS-only." >&2; exit 1 ;;
esac

chmod +x "$REPO_DIR/docker-vm"

echo "Symlinks:"
link "$REPO_DIR/docker-vm" "$BIN_DIR/docker-vm"

echo
case ":${PATH}:" in
	*:"$BIN_DIR":*) echo "Done. Run 'docker-vm' to see what uses the memory." ;;
	*) echo "Done, but $BIN_DIR is not on your PATH." ;;
esac
