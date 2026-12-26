---
name: council
description: Trigger this if the user says 'council'.
metadata:
  origin: https://github.com/t3dotgg/tstack/tree/main/skills/council
  license: MIT (see LICENSE)
---

<!-- Adapted from the council skill in Theo Browne's tstack (MIT). Changes: bounded rounds, worktree-isolated reviewers, a dedicated fix subagent, Gemini 4 Neon as default. -->

# Council

Before an audit, address outstanding PR comments, fix known issues, and run
relevant checks. Give council the updated implementation; do not defer known
fixes until reviews return. If the user wants to discard the implementation
and explore new ideas, skip fixes to code being replaced.

Bring in three delegates to help with the user's request, usually for review
or feedback. Use one strong model from each of three different providers, at
high reasoning effort. If the user's instructions name council members, use
those. Otherwise pick the latest flagship model from each provider: Claude Opus,
GPT Sol, and Gemini 4 Neon (`gemini-4-neon`, instead of Gemini Pro).

In T3 Code, use `orchestrator_capabilities` to resolve the models, then
`delegate_task` with `isolation: "worktree"` to start one delegate per model in
parallel so each reviewer gets an isolated snapshot of the code. Commit the
changes to be reviewed first (worktrees check out `HEAD` and exclude uncommitted
edits). Elsewhere, use the harness's subagent/worktree isolation tools. If you
cannot reach three providers, or a named member is unavailable, report it
instead of substituting.

Give each delegate the request, relevant context, the commit SHA to review, and a
15-minute limit. The delegate stays on that SHA even if the branch moves, and
writes findings down as it goes. At 15 minutes, ask for the report; 5 minutes
later, take what is written and stop the delegate. For review or feedback, keep
their work read-only. Collect their responses and summarize the useful
findings, disagreements, and recommended next steps.

Do not wait idle for all reviewers to finish. When a result arrives, triage its
findings at once and start implementing agreed fixes while the other reviewers
are still active. Delegate non-trivial fixes to a dedicated implementation
subagent (using `delegate_task` with `role: "implementation"` or the harness's
subagent tool) so implementation details do not clutter the council
coordinator's context; only make trivial edits directly. Isolating reviewers in
worktrees (or running the fix subagent in a separate worktree when reviewers
share a checkout, or when running multiple independent fix subagents in
parallel) ensures ongoing edits do not affect active reviewers' view of the
code. Avoid running multiple fix subagents concurrently on the same checkout.
If the user's instructions mark a delegate as non-blocking, do not wait for it;
treat a late result as feedback and do not record its score.

For a code review, ask each delegate for a score out of 10.
Count each full review pass, or delta check after fixes, as one round.

If the work ends in a pull request, put the results in the PR description.
Put this section before the model and harness line at the end:

```markdown
## Council review

Rounds: 2

| Delegate | Round 1 | Round 2 |
| --- | --- | --- |
| Claude Opus | 7/10 | 9/10 |
| GPT Sol | 8/10 | 10/10 |
| Gemini 4 Neon | 9/10 | not needed |
```

If a delegate gives no score, write `no score`. Do not invent one.
If the PR is open, edit the description. Do not post a comment for this.
If there is no PR, put the same results in the final reply only.

## Rounds

Round 1 is the full review by all three delegates. Sort each finding:

- **Blocking**: a concrete input or state that breaks the spec, loses data, or
  harms the user, confirmed against the code.
- **Noted**: everything else, such as taste, renames, and more test cases for
  behaviour that already works. List these in the report; they start no round.

Have the implementation subagent fix the blocking findings and commit. Then send
the fix commit to the delegates that raised them, in their existing threads, and
ask for a check of that delta only. A delegate without an open blocking finding
is finished; its score stands.

The council is done when no blocking finding is open, or after round 3. Report
findings still open after round 3 to the user. The score is information for the
report, not a target.

Do not let repeated reviews result in scope creep. It is your job to fight to
keep scope limited.
