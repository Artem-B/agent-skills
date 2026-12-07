---
name: refine
description: Multi-model critique and revision of a plan, design doc, idea or concept, with blind review by three providers, a targeted second round and one editor. Use when the user says "refine", or asks for several models to debate, stress-test or improve a non-code document. For code review use council.
---

# Refine

Three models from different providers critique the input blind. The coordinator triages their findings. A second round handles only the contested items, each answered in the form that fits it. The coordinator then edits the input once.

The skill returns the input improved, not replaced. It differs from `council`, which runs a code-review loop until reviewers are satisfied, and from `arena`, which makes parallel attempts and grafts them.

**Cost:** 3 calls when round 1 finds nothing contested, up to 7 with round 2 and the verify step.

## Setup

- **Reviewers:** use the models the user names. Otherwise use the latest flagship from each of three providers, at high effort: Claude Opus, GPT Sol and Gemini Neon. In T3 Code, resolve the ids with `orchestrator_capabilities` and launch with `delegate_task`, one call per reviewer, all in the same message. Elsewhere, use the harness's subagent tool. If three providers can't be reached, report it instead of substituting.
- **Run directory:** create one in the scratchpad, outside the repo, holding `input.md` (a frozen copy), `charter.md`, and the `r1/`, `r2/` and output files. Delegates read and write there by absolute path.
- **Anonymity:** reviewers appear as Reviewer 1, 2 and 3 in everything a delegate or the author's change log shows. Keep the mapping to models only in your head or in a key file that no delegate reads.
- **Waiting:** end your turn, or do other work, until T3 delivers each result. Triage only after all three round-1 results are in.

## Steps

1. **Charter.** Write `charter.md` with intent, constraints and non-goals.
   - Mark everything you inferred, as opposed to what the author stated, `inferred (challengeable)`.
   - If the goal's priorities are inferred, for example which of several goals is primary, ask the author before round 1. A charter with the wrong scope makes all three reviewers agree on the wrong design.
   - If the input refers to code or data, give reviewers that repo read-only. Without it they can't check the facts that matter most.
   - For a bare idea with no draft, write a short v0 first, labelled as yours, that separates the author's commitments from your assumptions. Full alternative drafts are `arena`'s job.

   *Done when:* intent, constraints and non-goals are written, inferred items are marked, and any priority question has the author's answer.

2. **Round 1: blind critique (3 calls).** Every reviewer gets the same prompt: the round-1 prompt in [prompts.md](prompts.md), with the input and the charter, and no conversation history or persona. *Done when:* all three `r1/` files are in.

3. **Triage (0 calls).** Merge the findings into items with stable IDs. Then write `slate.md`, sorting each item into one of these buckets:
   - **Applied directly:** raised by two or more reviewers with no conflict. Apply the part they share; details only one of them gave follow the single-source rule.
   - **Single source:** low- or medium-severity findings raised by one reviewer that you can check against the input text or the repo. The editor applies them if they hold, tagged `single source`. A finding that needs an outside source to settle, such as a citation, goes to round 2 as a `claim`.
   - **To the author:** answers to questions the author asked, and cuts of anything the author included. These are recommendations, even when unanimous. If reviewers split on one, also put it in round 2 (usually as a `judgment`); its outcome is still a recommendation.
   - **Round 2:** direct conflicts, premise challenges, and single-reviewer findings that are high severity, change scope or design, or that you can't check yourself. Give each one a type from "Item types" below. Cap the slate at 6 items, ranked by severity, and send the overflow to open decisions.

   Show no counts and no model names in the slate. Write each `crux` card with both options argued at equal length, in the same voice. A card that argues one side harder sways the verdict. On `judgment` cards, give each round-1 position with its reason, labelled only A, B, C. Shuffle the order of options and positions differently for each reviewer, since order shifts verdicts; when there are fewer orders than reviewers, vary them as much as you can. Write one copy per reviewer as `slate-<slot>.md`, and record each copy's order in the key file so you can decode the answers.

   *Done when:* every round-1 finding is in exactly one bucket. If the round-2 slate is empty, skip to step 5.

4. **Round 2 (3 calls).** Use the round-2 prompt in [prompts.md](prompts.md), one call per reviewer, all in parallel.
   - Each reviewer skips the `claim` items it raised.
   - In `judgment` items, each reviewer sees every position unlabeled, its own included. Compare each answer with that reviewer's round-1 position yourself to see who changed.
   - A `missed_constraint` counts as a single-source finding and starts no new round.

   *Done when:* all three `r2/` files are in.

5. **Edit (0 calls).** Write `revision.md`.
   - Apply what the slate and round 2 support.
   - Make minimal edits, keep the author's structure, voice and format, and add nothing nobody asked for. Keep the revision near the original's length, under about 1.5×; reasons and evidence go in the change log, not the document.
   - When a settled finding needs a design choice no reviewer made, such as a new command or a default rule, don't invent it. Add the smallest placeholder and list the choice as an open decision.
   - Decide on evidence and reasons. A change of stance counts only with a new reason, and a headcount never does.
   - Treat close calls as low confidence. An item with split verdicts, mostly `cannot tell`, an `open tradeoff`, an `undetermined` judgment, or confidence of 2 or below goes to open decisions, not into an edit. A 2–1 `crux` is a split unless one side is clearly better argued; then apply it and log the dissent as an open decision.
   - Escalate premise and value splits as open decisions; never fake agreement.

   Also write `changelog.md`: one line per edit as ID → change, then a list of rejected items, ID → reason.

   *Done when:* every slate item is applied, rejected with a reason, or listed as an open decision.

6. **Verify (0 or 1 call).** Run this when edits interact, restructure the document, or touch a constraint or a `keep` item. Skip it for local wording changes, or when the user asks for a quick run.
   - One reviewer from a provider other than yours runs the verify prompt in [prompts.md](prompts.md), with the union of the round-1 `keep` lists. If that model is unavailable, use another from a provider other than yours; if none is, skip verify and say so in the report.
   - A `not fixed`, `partly`, broken `keep`, or a blocker your own edit introduced gets one repair pass from you.
   - A blocker that was already in the original goes to open decisions and starts nothing.

7. **Report.** Give the author:
   - the revision, as a diff against the original if the input is a file;
   - the charter as you assumed it;
   - the change log;
   - the open decisions, each with its options and what decides it.

   Change the author's file only if asked.

## Item types

| Type | Use for | The card shows | Reviewers answer | The editor weighs |
| --- | --- | --- | --- | --- |
| `claim` | An assertion about the input that the text, the repo or a source can settle | The claim and its anchor | `confirm`, `refute` or `cannot tell`, with a quote or counter-case; may narrow the claim | Evidence only; mostly `cannot tell` → open decision |
| `crux` | Two incompatible options, from a conflict or a premise challenge | Both options, argued equally, in shuffled order | A, B, a synthesis, or `open tradeoff` naming the deciding priority; plus a red line | The best-argued verdict; a split → open decision |
| `judgment` | A priority, estimate, risk level, threshold, name or other taste call with no fact to check | The question and each round-1 position with its reason, unlabeled, in shuffled order | Its position now, a reason, the priority it assumes, and a confidence of 1–5; or `undetermined`, naming the priority that would decide it | Reasons, assumed priorities and confidence; a change from round 1 counts only with a new reason |

The type changes the answer. On the same item, the same three models chose "defer" as a crux and "keep" as a judgment. So choose the type for what the item is, not for the result you expect.

**Strategy override.** The user may ask for `strategy=claims`, `cruxes` or `delphi` to send every item as one type, or `strategy=none` to skip round 2. The default mixes types by item. In a five-arm comparison on one real document, the mixed default ranked first, all-`judgment` second, and skipping round 2 ranked last with all four blind judges.
