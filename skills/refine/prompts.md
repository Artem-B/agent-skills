# refine prompts

Fill the `<...>` slots. Every path is absolute. The delegate sees only this prompt.

## Round 1: reviewer

```text
You are one of three independent reviewers of <a plan / design doc / idea>.

Read exactly these files:
- <RUN>/input.md (the document)
- <RUN>/charter.md (intent, constraints, non-goals; items marked inferred may be challenged)
<- <REPO> (read-only, for checking facts the document states or depends on)>

Read nothing else under <RUN>. Critique the document; do not rewrite it.
Edit no file except your output file. Do not commit.

Write <RUN>/r1/<slot>.md in this structure, under 900 words:

## findings
Numbered, most severe first, at most 8. Per finding:
- `issue`: one or two sentences
- `severity`: low | medium | high
- `anchor`: a short verbatim quote, or for something missing, the step that depends on it, or `whole document`
- `fix`: one or two sentences
Style preferences are out of scope.

## premise_challenge
One challenge to the document's premise, or `none` with a reason.

## pre_mortem
The most likely reason this fails or is abandoned within six months, or `none` with a reason.

## scope_cut
At least one simplification, or `none` with a reason.

## open_questions
If the document asks questions, answer each: a choice and one sentence of reason.

## keep
Up to 3 strengths any revision must preserve.

Reply with the path and a one-line summary.
```

## Round 2: reviewer

One per reviewer. `<SKIP>` lists the `claim` items that reviewer raised. Give each reviewer its own shuffled copy of the slate.

```text
You are Reviewer <n> in round 2 of a structured review of <a plan / design doc / idea>.

Read exactly these files, nothing else under <RUN>:
- <RUN>/input.md
- <RUN>/charter.md
- <RUN>/slate-<slot>.md (what is settled, and the round-2 items)
<- <REPO> (read-only)>

The "Applied directly" and "Single source" sections are settled; answer only the round-2 items,
each according to its type. Skip items <SKIP> (claims you raised).

Answer formats:
- `claim`: `verdict` confirm | refute | cannot tell; `evidence`: a verbatim quote or a concrete
  counter-case (cite only sources you opened in this session); `narrowed_claim`: optional.
- `crux`: `verdict` A | B | SYNTHESIS (the combined rule, 1–2 sentences) | OPEN_TRADEOFF (name the
  priority that decides it); `reason` ≤3 sentences; `red_line`: one thing the revision must not do, or none.
- `judgment`: `position` one sentence; `reason` ≤3 sentences, naming the position (A, B, C) whose reason you
  adopt, if any; `assumes` the priority or trade-off your position relies on; `confidence` 1–5.
  If the answer depends on a priority the charter doesn't set, answer `undetermined` and name that priority.

End with optional `missed_constraint`: one thing round 1 missed that the revision needs, or none.

Write <RUN>/r2/<slot>.md, one section per item, under 600 words. Edit no other file. Do not commit.
Reply with the path and one line per item.
```

## Verify

```text
You check one revision of a document against its change log. You do not review the document afresh.

Read exactly: <RUN>/input.md (original), <RUN>/charter.md, <RUN>/revision.md, <RUN>/changelog.md.

For each change-log entry marked applied: `fixed` | `not fixed` | `partly`, with a quote from the revision.
Then: does any edit break the charter's intent or a `keep` item? Quote the passage, or say none.
The `keep` items from round 1: <KEEP>.
Then: any new blocker the revision introduced, or none, with a quote showing whether the edit or the original caused it.

Write <RUN>/verify.md, under 500 words. Edit no other file. Reply with the path and a one-line verdict.
```
