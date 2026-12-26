# treehouse

Setup for treehouse, the pool of git worktrees that lets several coding agents
work on one repository at the same time. It makes a new worktree usable at once,
and keeps the Docker stacks of many worktrees from filling the memory.

## Install

```sh
treehouse/install.sh
```

Symlinks the files below into place and adds the Claude Code hook to
`~/.claude/settings.json`. Idempotent.

| File                        | Linked to                            |
| --------------------------- | ------------------------------------ |
| `config.toml`               | `~/.config/treehouse/config.toml`    |
| `hooks/post-create.sh`      | `~/.config/treehouse/hooks/`         |
| `hooks/pre-destroy.sh`      | `~/.config/treehouse/hooks/`         |
| `claude/stop-slot-stack.py` | `~/.claude/hooks/`                   |

## New worktrees

`post-create.sh` runs in each worktree that treehouse hands out:

1. It links `.env` and `backend/.env` from the main checkout, when they exist
   there. They are links, not copies, so an edit reaches every worktree. Add
   other paths to `ENV_FILES`.
2. It runs `~/.config/treehouse/hooks/<repo>-post-create.sh`, when this machine
   has one. `<repo>` is the folder name of the main checkout.

`pre-destroy.sh` does the same with `<repo>-pre-destroy.sh`.

**Scripts for one repository do not belong in this repo, which is public.** Keep
them in `~/.config/treehouse/hooks/` on the machine.

### A Compose stack per worktree

A repository script can write a gitignored `docker-compose.override.yml` that
gives each worktree its own project name and ports, so worktrees do not share
containers. With many worktrees, keep each stack small as well:

```yaml
name: myapp-th3

services:
  db:
    # The default of many stacks, "always", brings every stack back each time
    # Docker starts.
    restart: "no"
    # Drops a service that only other services pull in, such as a read replica.
    depends_on: !reset []
    # MySQL 8: less than half the idle memory.
    command:
      - mysqld
      - --performance-schema=OFF
      - --table-open-cache=400
      - --table-definition-cache=400
    ports: !override
      - "3309:3306"
  db_replica:
    # Starts only when it is named.
    profiles: ["replica"]
```

`command` replaces the one in `docker-compose.yml`, so repeat its options.

## When a Claude session ends

`stop-slot-stack.py` stops the containers of the worktrees that the session used.
Containers and volumes are kept, so the next run starts them again. It skips a
worktree when:

- a one-off command (`docker compose run`), such as a test run, is still running
- another session that was active in the last 30 minutes also used it
- the session ended because of `/clear` or a resume

It writes what it did to `~/.claude/logs/stop-slot-stack.log`.

See [`macos/docker-vm`](../macos/docker-vm) for stopping stacks by hand and for
giving the memory back to macOS.
