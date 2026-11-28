# Multi-model critique and refinement: research behind `refine`

[`refine`](../../skills/refine/SKILL.md) has three models from different providers critique a plan or design doc, and a single editor revises it. This document surveys the published work on multi-agent debate, critique and revision, then shows which findings shaped each part of the skill. It ends with the skill's own small experiments.

Every arXiv ID, quote and figure here was checked against the paper's abstract, landing page or body in November 2026. Figures that could not be checked are left out. Tool descriptions reflect the repositories as accessed in November 2026. Most of the debate literature tests closed-answer tasks (math, QA, multiple choice) or small models, and much of it is negative: it shows what fails. So it is better read as a list of failure modes to design around than as evidence for this design. A newer body of work on judging with 2026 frontier models is closer to the skill's setting, and gets its own section.

`refine` is closer to Delphi plus blind review plus minimal editing than to debate. Reviewers never read each other's full reviews, only cards the coordinator writes.

## Summary

- **The idea is old.** "Answer independently, read each other's answers, revise" is multi-agent debate ([Du et al. 2023](https://arxiv.org/abs/2305.14325)). The multi-provider version is [ReConcile](https://arxiv.org/abs/2309.13007). "Answer, rank anonymously, have a chairman synthesize" is [llm-council](https://github.com/karpathy/llm-council). Plan-debate tools for coding agents already exist.
- **Most of debate's gain is the ensemble.** On seven closed-answer benchmarks, majority voting over independent answers accounts for most of the improvement attributed to debate. For homogeneous agents, the paper proves debate is a martingale over beliefs: on its own it does not raise expected correctness ([Choi et al. 2025](https://arxiv.org/abs/2508.17536)).
- **Conformity is well documented in smaller models, less so at the frontier.** Small and mid-size models switch from correct to incorrect answers to agree with peers ([Wynn et al. 2025](https://arxiv.org/abs/2509.05396); [Yao et al. 2025](https://arxiv.org/abs/2509.23055)). Frontier models rarely change the option they chose, but they readily *say* they agree ([What Does Multi-Agent Debate Actually Change?](https://arxiv.org/abs/2609.08016)).
- **Frontier judges are consistent on average and noisy on close calls.** Verdicts flip across identical reruns, on reordering and on rewording. Judges agreeing with each other is not the same as being right ([Pinned and Still Unstable](https://arxiv.org/abs/2609.33044); [The Geometry of LLM-as-Judge](https://arxiv.org/abs/2606.03043)).
- **Models give way where claims are hard to verify.** They hold anchored facts under pushback and yield on value calls ([Beyond the Sycophancy Score](https://arxiv.org/abs/2610.08840)). Debate helps mainly when updates are tied to checked evidence ([Zhao et al. 2026](https://arxiv.org/abs/2610.04686)).
- **A strong single model is a serious rival to a panel.** Mixing model families helped on reasoning benchmarks ([ReConcile](https://arxiv.org/abs/2309.13007); [Zhang et al. 2025](https://arxiv.org/abs/2502.08788)). But samples from the single strongest model beat a mixed panel in [Self-MoA](https://arxiv.org/abs/2502.00674). In an exploratory comparison from a 2026 document-review study, three draws from one model, flagging anything any draw flagged, beat a three-agent team that split the requirements, on two Claude models ([The More the Better?](https://arxiv.org/abs/2610.27488)).
- **Collaboration helps critique more than rewriting** ([MAMM-Refine](https://arxiv.org/abs/2503.15272), on faithfulness in summarization and QA). Revision damages content that was already good ([Mr Dre](https://aclanthology.org/2026.acl-long.609/); [DELEGATE-52](https://arxiv.org/abs/2604.15597)). "Many critics, one editor" is this skill's inference from both.

## Research overview

### Debate protocols

- **Society-of-minds debate** ([Du et al. 2023](https://arxiv.org/abs/2305.14325)). N copies of one model answer independently. Each round, every agent reads all peers' answers and updates, for a fixed number of rounds. It improved factuality and reasoning, and gains leveled off after about 4 rounds. Every agent reads every peer, so token cost grows with N², and nothing guards against conformity.
- **Adversarial debate with a judge** ([Liang et al. 2023](https://arxiv.org/abs/2305.19118)). An affirmative and a negative debater argue, and a judge can stop early. This counters a single model locking into its first answer ("degeneration of thought"). The authors find moderate disagreement works better than forced disagreement on every point, and that judges favor debaters built on their own model.
- **Referee panels** ([ChatEval, Chan et al. 2023](https://arxiv.org/abs/2308.07201)). Agents with different roles discuss and score existing text. It only evaluates and does not revise. Distinct roles mattered, but every team used a single model.
- **Cross-provider round table** ([ReConcile, Chen et al. 2023](https://arxiv.org/abs/2309.13007)). Models from different providers share answers, explanations and confidence, then take a confidence-weighted vote. It gained up to 11.4 percentage points over baselines, and the gain comes from cross-model diversity. It assumes answers can be grouped, which a design document's answers can't.
- **Peer review between agents** ([Xu et al. 2023](https://arxiv.org/abs/2311.08152)). Agents solve, review each other's solutions with a confidence score, and revise. Exchanging feedback beats exchanging solutions.
- **Who hears whom.** [Exchange-of-Thought](https://arxiv.org/abs/2312.01823) compares four communication patterns across models. [Sparse topology (Li et al. 2024)](https://arxiv.org/abs/2406.11776) restricts each agent to some of its peers:
  - the sparsest setting cut input tokens by 41.5% and gained 2.0 points over all-to-all debate on MATH;
  - the largest gain over self-consistency (7.5 points) came from a denser setting that saved only 14.6%;
  - the MATH test is one subtask of 100 examples, on GPT-3.5.
- **Debate for a weak judge** ([Khan et al. 2024](https://arxiv.org/abs/2402.06782)). Judges are made non-experts by withholding the source passage. Two GPT-4-Turbo experts, using best-of-16 sampling, argue assigned answers. Judge accuracy reached 76% for model judges and 88% for humans. Naive judges, who see only the question and options, reached 48% and 60%, and a single-expert consultancy 54% and 78%. The judge never holds a prior position, so this is a different mechanism from consensus debate.

### Skeptical and failure-mode evidence

- **Debate or vote** ([Choi et al. 2025](https://arxiv.org/abs/2508.17536)). Across seven benchmarks, majority voting alone accounts for most of the gains attributed to debate. Debate induces a martingale over belief trajectories, so talking alone does not raise expected correctness. Interventions that bias updates toward correction do help. Most experiments use 7–32B open models.
- **Untuned debate rarely beats cheaper baselines.**
  - [Smit et al. 2023](https://arxiv.org/abs/2311.17371) find multi-agent debate doesn't reliably beat self-consistency, and is sensitive to its settings.
  - [Wang et al. 2024, "Are Multi-Agent Discussions the Key?"](https://arxiv.org/abs/2402.18272) find one well-prompted agent roughly matches the best discussion methods.
  - [Zhang et al. 2025](https://arxiv.org/abs/2502.08788) test 5 methods on 9 benchmarks: debate often fails to beat chain-of-thought and self-consistency, and model heterogeneity is the lever that helps.
- **Shared misconceptions** ([Estornell & Liu, NeurIPS 2024](https://proceedings.neurips.cc/paper_files/paper/2024/file/32e07a110c6c6acf1afbf2bf82b614ad-Paper-Conference.pdf)). Similar models converge on shared misconceptions. Diversity pruning, quality pruning and explicit refutation helped on closed-answer QA.
- **Conformity in smaller models.**
  - [Wynn et al. 2025](https://arxiv.org/abs/2509.05396): accuracy can fall over rounds even when stronger models outnumber weaker ones.
  - [Yao et al. 2025](https://arxiv.org/abs/2509.23055): sycophancy between debaters collapses disagreement. On CommonsenseQA in decentralized debate, the disagreement-collapse rate (DCR; lower is better) was 43.3–51.6% for three agents against 80.4–86.4% for two. With a judge, the ordering partly reversed: 50.0–59.1% for three against 35.5–41.3% for two.
  - [Bertalanič & Fortuna 2026](https://arxiv.org/abs/2605.00914), with ten homogeneous 7–8B agents: up to 85.5% adopt the majority answer; the gap to the best answer in the pool reaches 32.3 points; and debate costs 2.1–3.4× the tokens of isolated self-correction.

  These studies used 7–70B open models, GPT-4o-mini and GPT-5-mini. The frontier picture is in the next section.
- **Identity.** [Choi et al. 2025b](https://arxiv.org/abs/2510.07517) find identity-driven deference (sycophancy toward peers, or self-bias), and that removing self/peer labels reduces it.
- **Problem drift** ([Becker et al. 2025](https://arxiv.org/abs/2502.19559)). In generative tasks, 76–89% of long debates drift away from the problem. A feedback agent mitigated 31% of cases.
- **Decision rules matter** ([Kaesberg et al. 2025](https://arxiv.org/abs/2502.19130)). Comparing seven decision protocols, voting improved reasoning tasks by 13.2%, and consensus improved knowledge tasks by 2.8%.
- **When debate does help** ([Zhao et al. 2026](https://arxiv.org/abs/2610.04686)). Debate beats voting mainly when a correct proposal is available, either from the start or emerging during debate, and the readout uses verification evidence to pick it out when the majority misses it. The tests are closed-answer tasks on small open models.
- **Self-preference.** LLM judges recognize and favor their own outputs ([Panickssery et al. 2024](https://arxiv.org/abs/2404.13076)). GPT-4 favors its own outputs, which [Wataoka et al. 2024](https://arxiv.org/abs/2410.21819) attribute to a preference for lower-perplexity, more familiar text. Anonymous labels don't hide prose style.
- **System failures** ([Cemri et al. 2025](https://arxiv.org/abs/2503.13657)). A taxonomy of multi-agent failures; task verification is one of the main categories.

### Judgment quality and stability in frontier models (2026)

These studies use 2026 frontier models: GPT-5.x and 6.x, Claude 4.6–5.5, Gemini 3.x and Grok 4.3. Most test scoring or pairwise judging, not critique of a document. Models were identified from the papers' text.

- **The closest test of a review panel** ([The More the Better?](https://arxiv.org/abs/2610.27488)). Four models, two of them Claude, reviewed 300 synthetic credit memos with every requirement labeled. A same-model three-agent team, splitting the requirements two each, caught 0.08–0.10 more defects but raised more false alarms. Balanced accuracy changed by 0.02 or less, at 2.2–2.4× the tokens. Sampling the single agent three times and flagging on any draw scored higher than the team. The team split the work, so it is not the same setup as `refine`, where every reviewer reads the whole document.
- **What debate changes** ([What Does Multi-Agent Debate Actually Change?](https://arxiv.org/abs/2609.08016)). In 2–3-member committees on opinion questions, instructed tone drove stated agreement: 70.7–96.3% of replies reported strong agreement under friendly instructions, against 9.5–19.3% under hostile ones. The selected option was unchanged from first to final position in over 90% of comparisons, in every configuration. Stated agreement is not a change of position.
- **The same judge on the same input.**
  - [Pinned and Still Unstable](https://arxiv.org/abs/2609.33044): four frontier judges at temperature 0. About 5% of verdicts flip across identical runs, and about 40% on close calls.
  - [All Verdicts are Not Equal](https://arxiv.org/abs/2610.12083): with six frontier judges, swapping the order of two answers flipped most verdicts on hard tasks. The most consistent judge agreed with ground truth only 51% of the time, and reliability varied by item more than by model.
  - [Reliability without Validity](https://arxiv.org/abs/2606.19544): some judges re-score themselves with reliability above 0.95, yet keep a position bias above 0.10.
- **Wording and setup.** Rephrasing the judge prompt without changing its meaning can reverse rankings ([Prompt Lottery](https://arxiv.org/abs/2610.38076)). Scores are reliable on average, with a mean deviation of 0.11 on a 1–7 scale, but prompt and scale choices still shift verdicts ([How Much Do LLM-as-a-Judge Design Choices Matter?](https://arxiv.org/abs/2610.05094)).
- **Agreement between judges is not validity.**
  - [The Geometry of LLM-as-Judge](https://arxiv.org/abs/2606.03043): judges agree with each other as much as humans do, but reach only 58–66% of human agreement. Ensembles converge on the judges' shared axis, not the human one.
  - [Swapping the Judge Changes the Ranking](https://arxiv.org/abs/2611.04090): agreement with humans was κ = 0.22, and rankings did not survive a change of judge. Requiring two providers to agree raised precision by 0.10, because it filtered out one poorly aligned judge.
- **Same-provider favoritism** ([Evaluating medical AI under missing information](https://arxiv.org/abs/2607.18828)). Four frontier models, including Claude Opus 4.8, GPT-5.5 and Grok 4.3, were graded by a four-provider judge panel. Inter-judge agreement was κ = 0.65. Judges favored their own provider's model, by about 0.10 in probability for GPT-5.5, enough to change the ranking.
- **Where models give way** ([Beyond the Sycophancy Score](https://arxiv.org/abs/2610.08840)). Across eight models, whether a model yields to pushback depends mostly on how costly the claim is to verify. In the fitted model, that factor accounts for 0.485 of McFadden R², against 0.139 for model family and 0.009 for the pressure tactic. Anchored facts were conceded 1.3% of the time, and personal choices endorsed in 77.0% of conversations.
- **Judges fill in missing priorities** ([When Rubrics Do Not Decide](https://arxiv.org/abs/2611.28940)). When criteria conflict and the rubric doesn't say which wins, judges pick a winner anyway. GPT-6.1-sol left out the trade-off it assumed in 29.8% of such conflicts. Reasoning judges gave a definite verdict on 16 to 35 of 45 cases that humans agree are undetermined.

### Aggregation and synthesis

- **Mixture-of-Agents** ([Wang et al. 2024, MoA](https://arxiv.org/abs/2406.04692)). Layers of proposers feed an aggregator that synthesizes. It scored 65.1% on AlpacaEval 2.0, against 57.5% for GPT-4o.
- **Self-MoA** ([Li et al. 2025](https://arxiv.org/abs/2502.00674)). Aggregating samples from the single best model beat mixed-model MoA by 6.6 points on AlpacaEval 2.0, because weaker members lower average quality. Together with the 2026 credit-memo study above, it is the strongest argument against a cross-provider panel. Nothing yet tests three samples of the best model against three providers for document critique.
- **Universal Self-Consistency** ([Chen et al. 2023](https://arxiv.org/abs/2311.17311)). An LLM picks the candidate most consistent with the others: the vote analogue for free text. It selects and cannot merge.
- **llm-council** ([karpathy](https://github.com/karpathy/llm-council)). Parallel answers, then anonymous peer ranking ("Response A/B/C"), then a chairman synthesizes. Only the ranking stage is anonymous. Its README describes it as a weekend experiment, with no evaluation.

### Single-model refine loops and editing fidelity

- **Self-Refine** ([Madaan et al. 2023](https://arxiv.org/abs/2303.17651)): generate, critique, rewrite with the same model. About 20% average improvement across seven tasks, with diminishing returns per iteration.
- **Reflexion** ([Shinn et al. 2023](https://arxiv.org/abs/2303.11366)) carries verbal reflections on feedback into the next try. **CRITIC** ([Gou et al. 2023](https://arxiv.org/abs/2305.11738)) checks claims with external tools before revising.
- **Constitutional AI** ([Bai et al. 2022](https://arxiv.org/abs/2212.08073)) critiques and revises against written principles.
- **Limit:** without external feedback, self-correction can make reasoning worse ([Huang et al. 2023](https://arxiv.org/abs/2310.01798)). Some independent signal is needed: tools, principles, or other models.
- **Delegated editing corrupts documents** ([DELEGATE-52, Laban et al. 2026](https://arxiv.org/abs/2604.15597)). Across 52 domains, even frontier models "corrupt an average of 25% of document content by the end of long workflows."
- **Preservation instructions help a little** ([Zhu et al. 2026, "Minimal Code Edits"](https://arxiv.org/abs/2609.04061)). On code repairs, an instruction to preserve the original cut excess edit distance from 0.195 to 0.131. That is code, not prose.

### Open-ended and creative generation

- **Critique of generated text** ([MAMM-Refine, Wan et al. 2025](https://arxiv.org/abs/2503.15272)). Multiple agents and multiple models help error detection and critique in long-form generation, on faithfulness tasks. Its refinement stage reranks several candidate corrections, so it does not test a single editor.
- **Revision regresses** ([Mr Dre, ACL 2026](https://aclanthology.org/2026.acl-long.609/)). Research agents address most feedback but regress on 16–27% of previously covered content. Prompt engineering and a dedicated revision subagent did not resolve it, though prompting for localized edits reduced it.
- **Debate suppresses diversity** ([Creative-MAD, Nguyen et al. 2026](https://arxiv.org/abs/2609.00683)). Convergent debate steadily reduced diversity across rounds in creative tasks. Persistent "cognitive lenses" and distant-peer selection kept agents apart. Win rates were scored by a large external judge (Qwen3.5-397B-A17B) with human studies:
  - with 5 agents over 2 rounds on Qwen3-8B, persona-varied debate reached 51.2–65.3% pairwise win rates;
  - voting reached 5.8–19.0%, and Self-Refine 8.9–29.3%;
  - Creative-MAD itself reached 45.7–65.6%.
- **Feedback without shared drafts** ([LLM Review, Li et al. 2026](https://arxiv.org/abs/2601.08003)). Agents exchange targeted feedback but revise independently, which avoids homogenized content. It beat multi-agent baselines on science-fiction writing.
- **Ideation panels** ([Ueda et al., SIGDIAL 2025](https://aclanthology.org/2025.sigdial-1.26/)). In research-ideation dialogues, personas raised idea diversity, and diversity among critics raised judged feasibility. Quality was judged by LLM preference.
- **Persona-driven and tournament generation.** Personas help generate more diverse and persuasive arguments ([Debate-to-Write](https://arxiv.org/abs/2406.19643)). [Co-Scientist](https://arxiv.org/abs/2502.18864) generates, critiques and ranks hypotheses in a tournament. Both are greenfield generation, not editing an author's draft.
- **Writing as a testbed** ([Gooding et al. 2025](https://arxiv.org/abs/2503.19711)). Among three co-writing models, Claude 3.5 Sonnet made the heaviest insertions and GPT-4o stayed the most conservative. Heavier insertion correlated with lower ratings, and the authors interpret it as drift from the author's intent.

### Human deliberation methods

- **Delphi.** Anonymous experts answer independently, see controlled feedback from the group, and repeat ([Rowe & Wright 1999](https://doi.org/10.1016/S0169-2070(99)00018-7)). [Scalable Delphi (Lorenz & Fritz 2026)](https://arxiv.org/abs/2602.08889) uses LLM panels for structured risk estimation. It reports Pearson correlations of 0.91–0.98 with ground truth for two frontier models on three cybersecurity benchmarks.
- **Nominal group technique.** Silent independent idea generation before any discussion ([Van de Ven & Delbecq 1974](https://doi.org/10.2307/255641)).
- **Pre-mortem.** Assume the plan failed and explain why ([Klein 2007](https://hbr.org/2007/09/performing-a-project-premortem)).
- **Authentic dissent.** Genuine minority dissent stimulates better thinking than an assigned devil's advocate ([Nemeth et al. 2001](https://doi.org/10.1002/ejsp.58)).
- **Rough consensus.** Objections must be addressed, not necessarily accommodated ([RFC 7282](https://www.rfc-editor.org/rfc/rfc7282)).
- **Design docs and RFCs.** One owning author, explicit goals and non-goals, alternatives considered, a bounded review period ([Design Docs at Google](https://www.industrialempathy.com/posts/design-docs-at-google/); [Rust RFCs](https://github.com/rust-lang/rfcs)).

Apart from Scalable Delphi, none of these has measured effects with LLM panels. They are precedents for facilitation.

### Existing agent tools

- **[PAL `consensus`](https://github.com/BeehiveInnovations/pal-mcp-server/blob/main/docs/tools/consensus.md).** Models get for, against or neutral stances and are consulted one at a time without seeing each other. The host synthesizes, in one round.
- **[cc-debate](https://github.com/strml/cc-debate).** Parallel plan reviews, then debate only between reviewers who contradict each other, passing raw quotes of each position. A "Grounder" seat checks the plan's factual claims against the code. Claude revises until every reviewer approves, with a cap of 3 revision rounds.
- **[parallax](https://github.com/bmwascher/parallax).** The session model and a reviewer from another vendor debate a plan. Uncited checkable claims are struck. There is a cap of 4 consecutive contested exchanges, plus a fix-verify budget the caller sets, and deadlocks go to the user.
- **[adversarial-spec](https://github.com/zscole/adversarial-spec).** Parallel critiques and a single editor, looping until every reviewer agrees. Errors and risks are kept separate from preferences, and an explicit prompt preserves intent.
- **[NielsMooren/council](https://github.com/NielsMooren/council).** A blind first round with a self-objection and a falsifier, then a grounded cross-examination round, red lines, and a chair synthesis.
- **[Plan Arbiter](https://github.com/BuilderIO/skills/blob/main/skills/plan-arbiter/SKILL.md).** Normalizes and cross-checks claims from competing plans, then adopts one, builds a hybrid, or replans.
- **This repo and related skills.**
  - [`council`](../../skills/council/SKILL.md): three providers review code in worktrees, the coordinator fixes, and it repeats until all are satisfied, with scores.
  - [`quick-council`](../../skills/quick-council/SKILL.md): one read-only council round that ends in a verdict.
  - pstack [`arena`](https://github.com/ericlitman/open-pstack/blob/main/plugins/pstack/skills/arena/SKILL.md): N parallel attempts, a cross-judge, pick a base, graft from the losers.
  - pstack [`interrogate`](https://github.com/ericlitman/open-pstack/blob/main/plugins/pstack/skills/interrogate/SKILL.md): several models get the same brief, each in its own worktree. Only findings reproduced by an actual run are kept. Diversity comes from the models, not personas. Findings are triaged with no automatic edits.

Several of these tools already bound their rounds: parallax caps contested exchanges, NielsMooren/council runs bounded rounds with a chair, and cc-debate caps revisions. What sets `refine` apart is one edit pass by a single editor, and a second round that asks each contested item in the form that fits it.

## How the research shaped the skill

Exact values (the round-2 cap, bucket rules, verify trigger, default models) live in [SKILL.md](../../skills/refine/SKILL.md). This table gives the reasoning only. The **Evidence** column says how direct the support is:
- **direct:** tested on a comparable task;
- **analogical:** tested on closed-answer tasks, judging, or a different setup;
- **own pilot:** the single-document experiments below;
- **untested:** a design choice with no test.

| Design choice | Motivating evidence | Evidence |
| --- | --- | --- |
| **Blind round 1, the same input for all, no history** | Most of the gain is the ensemble of independent answers ([Choi et al.](https://arxiv.org/abs/2508.17536)). The nominal group technique and Delphi start with silent independent work. | analogical |
| **Three flagships from different providers** | Cross-family diversity helped on reasoning benchmarks ([ReConcile](https://arxiv.org/abs/2309.13007); [Zhang et al.](https://arxiv.org/abs/2502.08788)), and multi-model critique helped error detection ([MAMM-Refine](https://arxiv.org/abs/2503.15272)). Judges from different providers favor different models ([medical-AI judges](https://arxiv.org/abs/2607.18828)), so one provider's bias can't dominate. Against that, [Self-MoA](https://arxiv.org/abs/2502.00674) and [The More the Better?](https://arxiv.org/abs/2610.27488) favor repeated draws from one strong model. Three reviewers, rather than two, give triage a majority to work with; Yao et al.'s panel-size result doesn't settle it, since it reverses with a judge. | analogical; single-model alternative untested |
| **Same prompt with required fields (premise challenge, pre-mortem, scope cut), no personas** | A design trade-off with mixed evidence. Personas helped when every agent was the same model ([ChatEval](https://arxiv.org/abs/2308.07201); [Creative-MAD](https://arxiv.org/abs/2609.00683)). Across providers, identical fields keep findings comparable, so triage can tell shared findings from one-off ones. The pre-mortem comes from [Klein](https://hbr.org/2007/09/performing-a-project-premortem). The forced scope cut counters the tendency to keep adding. | untested |
| **Model names, counts and self-labels hidden; card order shuffled** | Identity drives deference ([Choi et al. 2025b](https://arxiv.org/abs/2510.07517)), and flips track peer agreement in smaller models ([Wynn et al.](https://arxiv.org/abs/2509.05396)). Order and wording shift frontier verdicts ([All Verdicts are Not Equal](https://arxiv.org/abs/2610.12083); [Prompt Lottery](https://arxiv.org/abs/2610.38076)), so cards give options and positions in a different random order for each reviewer. A reviewer may still recognize its own reasoning, or see a 2-against-1 split, on a `judgment` card. | analogical, partial |
| **Triage: shared findings applied, the rest routed** | Agreement among independent reviewers is used as a triage heuristic, by analogy to majority voting ([Choi et al.](https://arxiv.org/abs/2508.17536)). Frontier judges share blind spots ([Geometry of LLM-as-Judge](https://arxiv.org/abs/2606.03043); [Swapping the Judge](https://arxiv.org/abs/2611.04090)), so agreement is not validation. A finding from one reviewer is unexamined rather than uncontested. The editor checks low- and medium-severity ones against the input text. The rest go to round 2, including anything that needs an outside source, since the coordinator shares a model family with one reviewer. | analogical |
| **Round 2 for conflicts, premise challenges, and single findings that are high severity, change scope or design, or can't be checked from the text, with a small cap** | Debating only contradictions ([cc-debate](https://github.com/strml/cc-debate)) cuts cost. Sparse exchange ([Li et al. 2024](https://arxiv.org/abs/2406.11776)) is only an analogy, since it limits which peers each agent reads. Long debates drift ([Becker et al.](https://arxiv.org/abs/2502.19559)). | analogical |
| **Item types: `claim`, `crux`, `judgment`** | Frontier models hold verifiable facts and yield on hard-to-verify value calls ([Beyond the Sycophancy Score](https://arxiv.org/abs/2610.08840)), so the type should follow what the item is. A plain "reconsider" round is neutral or harmful ([Choi et al.](https://arxiv.org/abs/2508.17536)), and stated agreement isn't a real change ([What Does Debate Change?](https://arxiv.org/abs/2609.08016)), so a `claim` asks for verification evidence ([Zhao et al.](https://arxiv.org/abs/2610.04686); [CRITIC](https://arxiv.org/abs/2305.11738)). The two-option `crux` card format comes from cc-debate; the rule that both options get equal arguments comes from the skill's own crux round. A `judgment` keeps Delphi's reconsideration for priorities and estimates, and must name the priority it assumes, since judges otherwise fill in trade-offs silently ([When Rubrics Do Not Decide](https://arxiv.org/abs/2611.28940)). | analogical; own pilot |
| **Close calls treated as low confidence** | About 40% of close-call verdicts flip across identical reruns ([Pinned and Still Unstable](https://arxiv.org/abs/2609.33044)). Low-confidence or split round-2 answers go to open decisions rather than into an edit. Reviewers run in fresh threads and no longer see their own round-1 position marked, so "a change counts only with a new reason" in practice means a reviewer adopted a peer's reason. | analogical |
| **Single editor, minimal edits, structure and voice kept** | Collaboration helps critique more than rewriting ([MAMM-Refine](https://arxiv.org/abs/2503.15272)). Revisions regress existing content ([Mr Dre](https://aclanthology.org/2026.acl-long.609/); [DELEGATE-52](https://arxiv.org/abs/2604.15597)) and correlate with drift from intent ([Gooding et al.](https://arxiv.org/abs/2503.19711)). RFCs and design docs keep one owning author. Localized-edit and preservation prompts reduce regression but don't remove it ([Mr Dre](https://aclanthology.org/2026.acl-long.609/); [Zhu et al.](https://arxiv.org/abs/2609.04061)), so "minimal edits" is a partial guard. | direct for regression; single editor untested |
| **Conditional verify step by a different provider** | Regression is the measured failure of revision, and the verify step is the skill's main guard against it. Skipping verify on a quick run accepts that risk. The editor must not grade its own work ([Panickssery et al.](https://arxiv.org/abs/2404.13076)), and judges favor their own provider ([medical-AI judges](https://arxiv.org/abs/2607.18828)). One limit remains: the coordinator triages, writes the cards and edits, and it shares a model family with one reviewer when its provider is on the panel. The cross-provider verify step checks only the edit. | analogical; effect untested |
| **At most round 2 plus one verify call; no "until all approve"** | Gains plateau after a few rounds ([Du et al.](https://arxiv.org/abs/2305.14325); [Self-Refine](https://arxiv.org/abs/2303.17651)), and drift grows with them ([Becker et al.](https://arxiv.org/abs/2502.19559)). Unanimity is what sycophancy produces ([Yao et al.](https://arxiv.org/abs/2509.23055)). RFC 7282 addresses objections without requiring everyone to agree. | analogical |
| **Charter with inferred items marked; ask about priorities** | Critics need the author's intent to judge against ([pstack `interrogate`](https://github.com/ericlitman/open-pstack/blob/main/plugins/pstack/skills/interrogate/SKILL.md); Constitutional AI's written principles). Also the skill's own comparison result, below. | own pilot |
| **Answers to the author's questions and cuts never applied directly** | The skill's own comparison result, below. | own pilot |
| **Repo read-only for reviewers when the input refers to code** | Self-correction needs external signals ([Huang et al.](https://arxiv.org/abs/2310.01798); [CRITIC](https://arxiv.org/abs/2305.11738)). cc-debate's Grounder checks plan claims against code. Also the skill's own comparison result. | analogical; own pilot |

The most distinctive rules (routing by item type, sending author questions and cuts back to the author, repo access) rest on the skill's own single-document pilot or on no test at all.

## The skill's own evidence

Three small experiments shaped the current design. Treat all three as directional. Their artifacts aren't published, because inputs included a private project's proposal.

### Crux round on the design itself

Four models (Claude Fable 5.2, GPT-6.2 Astra, Gemini 4 Carbon, Gemini 4 Neon) each researched the question independently and proposed a protocol. Two of the four were Gemini models. The coordinator kept what all four agreed on and wrote four disagreements as neutral two-option cards. All four ruled on the cards without seeing each other's work.

- **What came out:** a round 2 that verifies claims instead of reconsidering, a capped slate, one conditional verify call, and the same prompt for every reviewer.
- **What it showed about the format:** one card argued one side harder than the other, and every model sided with the stronger argument. So cards must give both options equal arguments.

### Five-strategy comparison

**Setup.** One real tool-set proposal (about 400 words) went through five arms that differed only in round 2. Held constant across arms:
- the input, the charter and round 1 (three providers, shared);
- the triage slate;
- the editor model (Claude Opus 5.5) and its instructions.

Each arm's editor ran in a fresh thread. The skill itself has the coordinator edit in-session, so the setup differs from the skill there.

**Judging.** Four judges from four providers saw the original, the charter, and each revision with its open decisions, but not the change logs, in a different order per judge. They scored each revision from 1 to 10 on:
- fixing real problems;
- preserving intent;
- avoiding regressions;
- escalating the right open decisions;
- overall.

Then they ranked the five.

| Round-2 strategy | Borda score (4 judges, 5 = first) |
| --- | --- |
| mixed types (the default) | 19 |
| all `judgment` (Delphi-style reconsideration) | 17 |
| all `crux` | 11 |
| all `claim` | 9 |
| no round 2 | 4 |

The ranks are the judges' relative preferences among these five revisions. They are not quality measured against a baseline: no single-model edit or unedited draft was scored. This comparison, and the framing effect below, ran with an earlier `judgment` format in which each reviewer saw its own position marked and answered keep, change or withdraw. The current unlabeled, shuffled format is untested.

- **Every judge ranked "no round 2" last.** Without it, the editor reopened settled questions and left gaps.
- **The format decided one item.** On whether to keep a feature in v1, all three models said "defer" when it was a claim or a crux, and "keep" when it was a judgment. The skill routes each item by what it is, because the format changes the answer.
- **The default's lead over all-`judgment` is within noise:** one document, and one editor run per arm. Some of the lead came from a single reviewer's missed-constraint note.
- **Missing context outweighed the strategy.** The author's own review had the code and a narrower scope. It rejected three points that every revision treated as settled: an answer to one of the author's own questions, a rename, and a cut. Those three became rules in the skill:
  - ask about priorities before round 1;
  - give reviewers the repo when the input refers to code;
  - never apply answers to the author's own questions, or cuts, directly.
- **The single-source and missed-constraint channels caught real issues.** Two such points matched issues in the author's own review.

### Refining this document

Two drafts of this document, written independently by Claude Opus 5.5 and Gemini 4 Neon, each went through `refine`. The reviewers were GPT-6.2 Sol, Gemini 4 Carbon and Claude Opus 5.5. Each run used 7 calls. This document combines the two results. The section on 2026 frontier-model evidence and several additions from the second draft came after both runs, so no reviewer or verify step has checked them.

- **Reviewers caught the overreach on their own.** In both drafts, they flagged conformity claims that rested on small models, and the overstated anonymity claim. That anonymity issue led to a skill change: `judgment` cards no longer mark the reviewer's own position.
- **Round 2 stopped a wrong finding.** One reviewer's claim that a paper was miscited was refuted by the two others and not applied. Several other single-reviewer findings were narrowed before editing.
- **Verify caught an error the editor introduced.** "Reviewers never read each other's prose" was false, since `judgment` cards show peers' reasons.
- **Triage had a gap.** Medium-severity findings from a single reviewer fit no bucket, so the skill now defines one.
- **Specific figures carried the most errors.** The draft that quoted more numbers from paper tables had more of them wrong.

## Open questions

- **No published comparison** tests these protocols on plan or design-doc refinement with frontier models. The closest study ([The More the Better?](https://arxiv.org/abs/2610.27488)) found that three draws from one model beat a team. A comparison against three runs of the best single model is the first experiment to run.
- **The coordinator writes the cards and the slate.** A second coordinator from another provider writing them independently would show how much framing matters.
- **Findings two reviewers share skip round 2,** unless they conflict with the third reviewer or answer one of the author's questions. A blind spot shared across providers reaches the editor unchecked. A fourth reviewer, or a spot check of applied findings, would catch some of these at extra cost.
- **The round-2 cap and the verify trigger are judgment calls.** No source fixes either.
