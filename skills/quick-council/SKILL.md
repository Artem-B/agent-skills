---
name: quick-council
description: Trigger this if the user says 'quick council': one read-only council review round that ends in a verdict, with no fixes.
---

# Quick council

Run one round of the `council` review and return a verdict. Change nothing: the user decides what to fix.

Follow [`council`](../council/SKILL.md) for choosing the three delegates, resolving models, dropouts and non-blocking members. Replace the rest of council's loop with the steps below.

## 1. Scope

Review the work as it stands. Skip council's pre-audit fixes.

- If the user names files, a diff, a PR or a document, review that.
- On a feature branch, review `git diff <base>...HEAD` plus any uncommitted changes.
- Otherwise review the recent work in this conversation.

Done when you can list every file, or name the document, under review.

## 2. Intent

Write one paragraph stating what the work is meant to achieve. Base it on the user's message, commit messages, the PR description and the work itself. Delegates judge whether the work achieves this intent, not whether the intent is right. If you cannot state the intent with confidence, ask the user before dispatching.

## 3. Dispatch

Start all three delegates in parallel, each read-only. Choose the snapshot:

- If everything under review is committed, use `delegate_task` with `isolation: "worktree"`.
- Otherwise use a shared checkout and include the uncommitted diff in the prompt. Make no edits in that checkout until every delegate has returned.

Give every delegate the same prompt, with no assigned persona. Model diversity supplies the different angles. The prompt contains the intent, the scope (paths or diff), and this output contract:

- Findings, each with severity (high, medium, low), a location (`file:line` or a quoted passage), a concrete failure scenario, and a suggested fix.
- A score out of 10.
- "No findings" is a complete answer. Ask for real problems only, not padding.

## 4. Lead judgment

Triage each result as it arrives. You are the lead reviewer: you hold the context the delegates lack (the goal, the constraints, what was already tried). Use it.

1. Merge duplicates, recording which delegates raised each finding.
2. Treat findings raised by two or more delegates as high signal. Before ruling on a finding only one delegate raised, check it against the code yourself.
3. Trace each hypothetical ("what if X is null") to a real call site or input. It is a finding only if that path exists.
4. Put every finding in one bucket:
   - **Act on:** correctness, security or maintainability problems that would block a real PR. Aim for five or fewer.
   - **Consider:** legitimate points whose cost-benefit the user should weigh.
   - **Noted:** valid but not worth acting on now.
   - **Dismissed:** wrong, out of context, or a preference with no concrete problem attached. Give a one-line reason, so the user can override you.

Give single-delegate security and correctness findings extra scrutiny before dismissing them.

Done when every finding from every delegate sits in exactly one bucket.

## 5. Report

Put the verdict in the final reply:

```markdown
### Intent
<paragraph from step 2>

### Delegates
- <model>: <score>/10, <N> findings (or: dropout, reason)

### Act on
- <finding>. Raised by: <delegates>. <why it matters>

### Consider
- <finding>. Raised by: <delegates>. <tradeoff>

### Noted
- <finding>. Raised by: <delegates>.

### Dismissed
- <finding>. Raised by: <delegates>. <reason>

### Agreement map
<where delegates agreed, where only one saw something, where they contradicted each other>
```

Write `no score` for a delegate that gave none. Leave PR descriptions untouched unless the user asks. If they ask, use council's `## Council review` table with `Rounds: 1`.

End by offering to run the full `council` on the Act-on items, counting this review as round 1.
