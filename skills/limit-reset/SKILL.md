---
name: limit-reset
description: Inspect banked Codex and Claude rate-limit reset credits, redeem credits about to expire, or schedule T3's daily expiry watcher. Use when asked about banked resets, expiring quota resets, or auto-redeeming a reset credit before it expires.
---

# Limit reset

Checks banked rate-limit reset credits for **Codex** (`codex app-server` JSON-RPC) and **Claude** (Anthropic OAuth HTTP API) via `limit-reset` ([`bin/limit-reset`](../../bin/limit-reset), linked into `~/.local/bin/limit-reset` by `install.sh`), and redeems a credit only when it is about to expire.

## Inspect or redeem

Run `limit-reset` (or `bin/limit-reset` from the repo; `--help` for flags):

```sh
limit-reset                     # dry-run (default: --within 30m --min-used 1)
limit-reset --json              # machine-readable dry-run
limit-reset --within 15m --apply
```

Safety defaults built into the script:
- Dry-run unless `--apply` is passed.
- Only credits with an explicit future expiry within `--within` and target-window usage `>= --min-used` are eligible; overlapping credits for an already-reset window are skipped in the same run.
- Always passes the explicit `creditId`/`grant_id` and a deterministic UUIDv5 idempotency key.
- Claude redemption uses file-backed OAuth credentials (`~/.claude/.credentials.json` + `~/.claude.json`; respects `CLAUDE_CONFIG_DIR`) and is unavailable for macOS Keychain logins.

## Schedule auto-redemption in T3 Code

Use a two-stage pattern so API checks stay at once per day while redemption fires right before expiry:

1. **Daily watcher** (`schedule_task` with `{ "type": "fixed_time", "timeOfDay": "09:00" }`, `freshSession: true`, `bindToCurrentThread: false`):
   - Runs `limit-reset --json` in dry-run mode (never `--apply`).
   - Calls `list_scheduled_tasks` for the watcher's project to avoid duplicates.
   - Groups usable credits (`action` in `keep`/`would_redeem`, `0 < remaining_seconds <= 604800`) by `(provider, expires_at)`.
   - For each unscheduled group, schedules a one-shot task (`{ "type": "once", "runAt": "<expires_at - 10m UTC>" }`, or `now + 90s` if `remaining_seconds <= 600`) titled `Redeem expiring <provider> reset [<credit_id>]`.
2. **One-shot runner**:
   - Runs `limit-reset --provider <provider> --within 15m --apply --json` and reports the JSON outcome.
   - Keeping `--within 15m` ensures a late or manual rerun still skips non-expiring credits.
