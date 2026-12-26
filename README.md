# agent-skills

Skills and scripts for coding agents (Claude Code, Codex, Gemini via Antigravity) that run under [T3 Code](https://github.com/pingdotgg/t3code).

## Skills

### offload-watch

Hands mechanical, token-heavy work to a cheap model in its own T3 thread: running and waiting on CI, builds and test suites, and digesting large logs or transcripts. The caller gets back a short report instead of the raw output.

- [`SKILL.md`](skills/offload-watch/SKILL.md): when to offload, which model to use, and how to wait without polling.
- [`worker-prompt.md`](skills/offload-watch/worker-prompt.md): the worker prompt template.
- [`scripts/offload`](skills/offload-watch/scripts/offload): a fallback for when T3 is unavailable. It runs the command, then has `claude -p` or `codex exec` write the report.

Findings from benchmark runs (mock CI and build logs, 120 runs, list prices). The full analysis, with tables and charts, is on the wiki: [Offloading watch tasks to cheaper models](https://github.com/Artem-B/agent-skills/wiki/Offloading-watch-tasks-to-cheaper-models).

- **Quality:** Haiku 5.5 and GPT-6-Luna matched Opus 5.5 and GPT-6.1-Sol on CI and build watching (quality 0.97–1.0). Luna was weaker on build-error cascades and session summaries.
- **The heavy model's fixed cost per delegation dominates:**
  - Opus about $0.25 for a fresh Claude Code session (cache-writing ~25k tokens of start-up prompt).
  - Sol about $0.04 when it blocks.
- **Waiting matters more than the model:** Sol polling `task_status` took 16 requests and ~500k tokens per job; blocking in one `delegate_task` call (`mode: "wait"`) took 2–3. Claude Code callers end their turn and are woken by T3.
- **Cost of doing it yourself in a big session:** a 4-call watch job costs about calls × context × cache-read price. At 520k context that's $0.48 per job with Opus, against $0.11 at 53k.

### council

Triggered by "council". Runs three reviewers in parallel, one flagship model from each of three providers (default Claude Opus, GPT Sol, Gemini 4 Neon). Each one works in its own T3 worktree. The coordinator triages each result as it arrives and hands fixes to an implementation subagent. Each review has 15 minutes on a fixed commit. After fixes, only the delegates whose blocking findings were fixed check the delta. The council ends when no blocking finding is open, or after three rounds. The scores for each round go in the PR description.

- [`SKILL.md`](skills/council/SKILL.md): the whole procedure.

Adapted from the council skill in Theo Browne's [tstack](https://github.com/t3dotgg/tstack/tree/main/skills/council) (MIT, see [`skills/council/LICENSE`](skills/council/LICENSE)). Changes from the original: rounds are bounded, reviewers run in isolated worktrees, a dedicated subagent applies fixes, and the default Gemini model is Gemini 4 Neon.

### quick-council

Triggered by "quick council". Runs one read-only council round and returns a verdict instead of fixing anything. The coordinator states the intent, sends the same prompt to all three delegates, and sorts every finding into Act on, Consider, Noted or Dismissed, noting which models raised it. The reply ends with an agreement map and an offer to run the full `council` on the Act-on items.

- [`SKILL.md`](skills/quick-council/SKILL.md): the procedure. It defers to `council` for choosing and dispatching delegates.

The intent statement, the judgment buckets and the agreement map follow the `interrogate` skill in [open-pstack](https://github.com/ericlitman/open-pstack) (MIT).

### refine

Triggered by "refine". Improves a plan, design doc, idea or concept with three models from different providers:

1. Each model critiques it blind.
2. The coordinator applies what they agree on.
3. A second round covers only the contested items. Each item is asked as a factual claim to confirm or refute, a choice between two options, or a judgment with reasons.
4. The coordinator edits the input once. Answers to the author's own questions go back to the author as recommendations.

- [`SKILL.md`](skills/refine/SKILL.md): the procedure and item types.
- [`prompts.md`](skills/refine/prompts.md): the reviewer and verifier prompts.
- [`docs/research/refine-research.md`](docs/research/refine-research.md): the published research on multi-model debate, critique and judging, including 2026 frontier-model studies. It shows how that research shaped each design choice and how strong the evidence is, plus the skill's own small experiments.

### babysit-pr

Watches a pull request through CI and review bots until it is ready to merge. In T3 Code it uses `watch_pull_request`; elsewhere it uses the bundled `pr-wait` script, which prints one line per real event (a failed check, a new comment, the base moving under the PR) so a monitor wakes the agent only when something happened. It also covers verifying bot findings, keeping review rounds from growing the PR, and the checks to run before a merge.

- [`SKILL.md`](skills/babysit-pr/SKILL.md): the procedure.
- [`scripts/pr-wait`](skills/babysit-pr/scripts/pr-wait): the watcher (Python 3 and `gh`).

Copied unchanged from Theo Browne's [tstack](https://github.com/t3dotgg/tstack/tree/main/skills/babysit-pr) (MIT, see [`skills/babysit-pr/LICENSE`](skills/babysit-pr/LICENSE)).

### limit-reset

Inspects banked Codex and Claude rate-limit reset credits, redeems credits about to expire, and documents the two-stage T3 scheduled-task pattern (daily dry-run watcher scheduling a one-shot redemption 10 minutes before expiry). Dry-run by default; requires `--apply` and explicit expiry/usage guards before redeeming.

- [`SKILL.md`](skills/limit-reset/SKILL.md): usage, safety guards, and T3 watcher setup.
- [`bin/limit-reset`](bin/limit-reset): zero-dependency Python 3 CLI (Codex via `codex app-server` JSON-RPC, Claude via Anthropic's OAuth HTTP API).
- [`bin/test_limit_reset.py`](bin/test_limit_reset.py): mocked unit tests.

## Tools (`bin/`)

Standalone CLI tools linked into `~/.local/bin/` by `./install.sh`:

- [`bin/limit-reset`](bin/limit-reset): inspect and safely redeem expiring Codex/Claude banked rate-limit resets.

## Hooks (`hooks/`)

- [`hooks/no-shell-polling.py`](hooks/no-shell-polling.py): Claude Code `PreToolUse` hook. It refuses foreground commands that sleep for 30 s or more, and tells the agent to use a background task instead, so the thread stays free for messages and other work. It also gives commands that contain `<` an empty stdin: Claude Code leaves stdin open for them, and a stray `cat` then hangs. Tests: [`hooks/test_no_shell_polling.py`](hooks/test_no_shell_polling.py). Enable it in `~/.claude/settings.json`. The file check matters: Claude Code blocks every command when a hook exits with 2, as Python does for a missing script.

  ```json
  "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "f=/path/to/agent-skills/hooks/no-shell-polling.py; [ -f \"$f\" ] && python3 \"$f\"; exit 0", "timeout": 5}]}]}
  ```

## Install

```sh
npx skills add Artem-B/agent-skills -g -a claude-code codex
```

This copies each skill into `~/.agents/skills/`, which Codex reads, and links it from `~/.claude/skills/`. To work on the skills, run `./install.sh` from a checkout instead. It links the same two locations to the checkout, so edits take effect immediately.

Then add [`snippets/global-instructions.md`](snippets/global-instructions.md) to your global agent instructions (`~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`). That line is what makes agents reach for the skill reliably, and it tells Codex not to poll.

## License

Apache 2.0, except `skills/council` and `skills/babysit-pr`, which are MIT (from tstack).
