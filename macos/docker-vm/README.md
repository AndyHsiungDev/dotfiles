# docker-vm

A small CLI for the memory that Docker Desktop's Linux VM holds on macOS: which
Compose projects use it, and how to get it back.

```
Docker VM: 2.3 GB held on the Mac, limit 13.7 GB

  PROJECT    RUNNING    MEMORY  NOTES
  myapp-th3        4    366 MB
  other-app        1     13 MB  auto-restart: 1

  Containers in total: 0.4 GB
```

## Install

```sh
macos/docker-vm/install.sh
```

Symlinks `docker-vm` into `~/.local/bin`. Requires Docker Desktop and
`/usr/bin/python3` (Xcode Command Line Tools).

## Commands

```sh
docker-vm                          # the table above
docker-vm stop myapp-th3           # stop a project and keep it stopped
docker-vm stop --all               # stop every project
docker-vm stop --all --except myapp-th3
docker-vm reclaim                  # restart Docker so macOS gets the memory back
docker-vm limit 10                 # let the VM use at most 10 GB
```

Stopping keeps containers and volumes. A project where a one-off command
(`docker compose run`) is still running counts as busy: `stop` skips it and
`reclaim` and `limit` refuse, unless you pass `--force`. Both restart Docker
Desktop and then start the same containers again.

## Why this exists

- **Stopping a container frees memory inside the VM, not on the Mac.** The VM
  keeps what it once used, so Activity Monitor shows no change until Docker
  restarts.
- **`restart: always` revives stopped containers** the next time Docker starts.
  `auto-restart` in the table counts them, and `stop` turns it off.
- **Resource Saver only works when nothing runs.** One forgotten container keeps
  the whole VM up.
