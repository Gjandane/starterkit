Status: building
Amends: [0001 Sketchnotes](0001-sketchnotes.md), [0002 Sketchnotes house style](0002-sketchnotes-house-style.md) and [0003 Sketchnotes variety](0003-sketchnotes-variety.md)
Effort: .scratch/sketchnotes-improvements/

# Sketchnotes improvements

## Problem Statement

I can follow a drawing of C starting after A merges and still get the next case wrong. What if C also depends on unfinished work elsewhere? A caption can hide that condition. A sample can also assume I know what a worktree is when I only know branches. I need to see why the answer changes and be able to work it out on my own.

Producing the sample and study PDF takes repeated drawing, rendering and review. Even a spelling fix can trigger another full review. I want to spend less on that work and know which shortcuts affect what I learn.

## Solution

Use the same Sketchnotes workflow from the first sample through the verified PDF. Choose how to teach each Learning objective from what the learner can already explain and what they need to predict. Let the learner prefer a method, preview alternatives and approve page sizes that preserve a difficult comparison or sequence.

Carry the lesson, sources, approvals and checks across sessions. Reuse drawings and review results while their meaning and appearance hold. Measure token use at the saved sample and the verified PDF separately. Test whether learners can explain, apply and justify the idea without notes.

## User Stories

1. As a novice, I want the rule in plain words followed by a worked case, so that I can predict what happens when one condition changes.
2. As a returning learner, I want to start with the exception I find confusing, so that I can focus on the step I miss.
3. As a learner tracing a process, I want captions beside the arrows, so that I can follow what changes at each step.
4. As a learner comparing outcomes, I want the deciding condition beside each result, so that I can explain the difference.
5. As a learner, I want another complete example when the first leaves a specific doubt, so that I can test my reasoning.
6. As a learner, I want to preview two ways of teaching the same passage, so that I can choose one for a page or the set.
7. As a learner using a House style, I want the outline to explain departures from my preferred method, so that I can override one page and keep my Look.
8. As a learner approving a sample, I want unfamiliar terms explained on it, so that I can judge the lesson before the other pages exist.
9. As a learner supplying sources, I want to see missing support and the effect of changed rules, so that I decide what evidence to add or adopt.
10. As a reader, I want recaps to keep every condition that changes the answer, so that a heading cannot teach me the wrong rule.
11. As a reader, I want recurring symbols to keep their meaning and different actions to look distinct, so that I can tell choosing work from taking responsibility for it.
12. As a learner printing at home, I want pages to rotate or split on my paper, so that text stays legible at actual size.
13. As a learner studying on screen, I want to compare a wider diagram with the standard sheet, so that I can judge whether tracing it is worth the extra zoom.
14. As a learner switching printers, I want a version that fits available stock, so that I can keep my approved screen copy intact.
15. As a learner revising a lesson, I want corrections to reach every dependent page, so that an old explanation cannot survive in a recap.
16. As a learner resuming an older set, I want my approvals and editable drawings preserved, so that I can continue without recreating the design.
17. As a builder in a fresh session, I want to find the page that taught each assumed idea, so that I can verify it before relying on it.
18. As a learner, I want to know which checks passed and which cosmetic faults remain, so that I can decide whether to request another pass.
19. As a learner, I want the merged PDF checked in study order, so that I can follow the explanation across page turns.
20. As a learner paying for a build, I want routine edits to reuse valid checks, so that I pay for work that still needs doing.
21. As a learner, I want a say before losing examples or design choices, so that lower token use preserves what matters to me.
22. As a maintainer, I want matched sample and PDF measurements, so that I can distinguish fewer tokens from lower prices or faster runs.
23. As a maintainer, I want unaided tests for each objective and experience level, so that a gain for returning learners cannot hide a loss for novices.
24. As a maintainer, I want repeatable comparisons and regression cases, so that I can decide which changes to keep across releases.
25. As a learner, I want to know when only the author has checked a page, so that I can tell which pages still need independent review.

## Implementation Decisions

### Choose how to teach

**Sketchnotes** starts the set through `sketchnotes`. **Ideas and interviews** uses `interview` to record the goal, what the learner can explain and predict, and where their reasoning breaks down. For each Learning objective, choose the method that addresses that difficulty.

| Learner's task | Treatment |
| --- | --- |
| Learn a rule | State it plainly, work through one case and ask for a prediction after changing one condition. Derive the rule from first principles when the source supplies the premises and the learner needs to reconstruct it. |
| Apply a familiar rule | Begin at the difficult case or exception. Compare complete cases side by side when one condition changes the result. Compare methods once the learner can follow one. |
| Trace order, movement or relationships | Show the path. Attach captions to steps or arrows. Use labels for parts, actions and conditions. If a label implies an unconditional result, put a short explanation beside the decision. |
| Resolve a likely misreading or follow several reasoning steps | Work an example. Add a second for a remaining confusion or a different outcome. For novices, keep the method and change one condition first. Give a case its own page when the reasoning, labels or complete contrast need more room at the agreed density. |

Offer optional practice with the page covered. Ask for an explanation and a changed case. Fix the missed rule, step or condition before adding prose. Keep assessment cases separate from practice.

A template records a teaching preference for the set. Default to **Auto**. Name each objective's approach in the outline. Prefer the selected method where it fits and explain exceptions inline without another approval round. For example, trace compression between the two coils so the reader can explain why the refrigerant gets hotter before it reaches the room. Let the learner override a page or restore Auto locally. Each page can vary its sequence, panels, drawings and orientation within those decisions.

On request, preview two treatments with the same facts, question and Look before final approval. If the Look is undecided, let the learner select or combine one first. Explain the difference for the reader and let them apply a choice locally or across the set. Sample approval alone leaves the preference and set paper unchanged. Keep the visual round from [0003](0003-sketchnotes-variety.md). If the supplied name matches a saved House style and an image was supplied, say the image went unused. Teaching and paper choices stay out of saved Looks.

### Carry the lesson into the build

**Spec authoring and review** carries the approved outline into the study set's spec through `to-spec`. **Issue planning** uses `to-tickets` to keep one content Issue per Learning objective, even across several pages, followed by an assembly Issue depending on all content Issues. When an objective relies on an earlier explanation, its Issue depends on the Issue that teaches it. Study order alone creates no dependency.

- Keep study order, question, proposed drawings, must-see details, approved sample, fixed rules, density, Look, colour meanings and print choices. Carry the teaching preference, approach, reasons for exceptions and page overrides into each relevant Issue.
- Distinguish stated knowledge, ideas an earlier objective will teach and what this objective must explain. Name each earlier objective. Pair every condition that changes the answer with its approved quote, locator and source revision. Preserve these distinctions from outline through spec to Issue.
- A standalone sample assumes only stated knowledge. For example, knowing branches does not establish what a worktree is. Explain the term with support or use a supported case. Label invented examples as illustrative only when the outcome follows from the sources. Flag missing facts and ask for a source or permission to research. If unresolved, use a supported case or agree a narrower objective.
- Retain the approved version. Repair moved references automatically. Record missing sources or equivalent rewordings and continue with the approved quote while it suffices. Ask when support, meaning or required freshness is uncertain. Show what a changed rule would do before asking to adopt it.
- **Building** uses `builder` or `builder-spec` to link each assumed explanation to a checked earlier page, panel and revision. Confirm it still teaches the idea before use. A plan, mention or sample approval alone is insufficient. Add a brief reminder where confusion could change the answer. If the explanation is missing, stale or now later, teach it locally when sources and space allow. Otherwise hold only the dependent work.
- Keep every decisive condition in each standalone claim, including captions and recaps. If “Deletion committed before the snapshot” cannot fit, use a topic heading such as “Snapshot visibility” and give the full rule in the explanation.

### Draw and fit each page

**Sketchnotes** supplies `inking` to sample authors and **Building**. Use hand-placed SVG for one-off relationships. For recurring compositions, accept compact descriptions of roles, order and words, insert matching symbols and generate ordinary SVG. Use custom art where a repeated layout would hide a condition, distort the method or imply the wrong action. Change order, relationships, labels and placement locally when a comparison becomes a sequence.

Reuse symbols for the same job. An open lock can mean all blockers cleared. A pointing hand selects work and a person carrying it shows ownership. They can share the ticket outline. Prove each new action on a sheet at final size with a blind reading and a separate verdict. Record job, artwork version, rendered size, Look and result. Repeat proof for changed meaning or appearance, ambiguous context or missing evidence. Inspect every placement in context, including after a Look change.

Default to one stock, A4 with 12 mm margins. Letter uses 12.7 mm. Honour explicit print requirements. Try rotation and rearrangement first. Keep a traceable diagram together. Split long lessons between complete cases, repeat the rule where reading resumes and keep conditions beside outcomes.

Propose another size only to preserve a needed comparison, continuous path or connection between condition and explanation. Show the single-stock alternative alongside at target size and explain the cost in zoom, scrolling or paper. Obtain approval for the named page, dimensions, orientation, margins and target screen or compatible printer. Record it in the outline and Issue. Other pages inherit set defaults.

If printer support is uncertain or stock unavailable, refit affected pages to supported paper and recheck them in order. Preserve the approved screen version separately. If splitting loses the relationship, ask the learner to choose screen delivery or a matching printer. Never silently scale or crop.

### Assign work for samples and full builds

Pass relevant excerpts and renders to each role. Leave the conversation behind. With one Model tier, keep the same roles, inputs and checks.

The author already knows the intended answer, so self-review cannot satisfy a required independent check. If the reviewer is unavailable, disclose any self-review to the learner and note it in the set record. Keep the check open and withhold final delivery until an independent reviewer confirms it passes.

| Responsibility | Inputs and authority |
| --- | --- |
| Heavy planner | Use background, objective, question, approved passages, required details and design and print choices. Plan the lesson, structure, reading order and diagram relationships. Own all learner-facing words and revisions. |
| Standard artist | Draw or repair actions from the specified relationships, exact labels, space, Look and relevant symbols. Flag conflicts. |
| Scripts | Use approved parts, positions or layout rules, fonts and print settings. Generate routine artwork and files, place predictable elements, wrap text, render, check geometry and assemble in order. |
| Light placement | Only where rules leave a choice, position approved parts within constraints. Preserve exact text, type size, meaning and reading order. |
| Standard reader and inspector | Give each the separate inputs below. The reader explains what the drawing teaches. The inspector checks that explanation against the lesson and routes faults. |

Measure labels in the chosen font and size before rendering. Wrap unchanged words within the allotted lines. On failure, report the label and available space. Allow light one placement attempt, then recheck. Route remaining drawing faults to standard and structure or wording changes to heavy. For a misleading caption, give heavy the caption, source rule and counterexample. Ask the learner if the sources leave the rule unclear.

### Verify what the learner receives

1. **Every render.** Check label fit, ink collisions, dimensions and margins mechanically. Check each sample proposal against its passage, required details, spelling, legibility, density, cues and design choices at agreed size. Prove new icons. Give the selected or combined sample the full page review before final approval.
2. **Reading.** Give a fresh reader only the study question and the objective's rendered pages in order. Record their first answer, how they traced each essential step through words and drawings, and anything unexplained. Only then provide verified earlier pages for declared dependencies and record what they needed. The sample must stand alone. For a blind icon read supply only the proof sheet.
3. **Inspection.** A fresh inspector compares the answer and renders with approved passages, must-see details, icon jobs, teaching choices, overrides and applicable rules. Test every decisive condition with a case that changes the answer. Check standalone claims, labels, spelling, arrows, symbols, reading order and cues in colour and greyscale at delivery size. Pass when the reader can trace the answer and the inspector can substantiate every step.
4. **Assembly.** Open every merged PDF and render every sheet from it. Match each verified page exactly once in study order. Check count, oriented dimensions within one PDF point, positive safe area, actual ink against all four approved margins and clipping. Reject unapproved sizes or margins. Reuse visual inspection only for an identical reviewed render at the same size in unchanged reading context. Inspect changed or uncertain matches and transitions at actual print size or in the target viewport at fit page and fit width. Compare lettering and density with the sample. Send faults back to the content Issue, recheck and assemble again.

**After four unsuccessful rounds**, pause with the work open and list the faults. The learner may authorize more attempts or explicitly accept cosmetic faults only. Errors, missing explanations, misleading cues, unreadable text, missing pages and wrong order block delivery. List each accepted fault and its effect by page in the set record and delivery message, outside the PDF. Renew acceptance if the fault or its effect changes.

### Resume and revise

Link every content Issue to one durable record beside the set outside Scratch. Include approved sample and fixed rules, teaching and print choices, sources, page order, verified dependencies, approvals, open work and check results. Save full review replies once. Link each verdict, reasons, fixes and approval to fingerprints of the relevant sources, question, earlier explanations, artwork, rules, renders, order and PDF. Record the original evidence and how each reuse or recovery was matched. Each reused Verify step must prove eligibility in the current run. Record the comparison and linked verdict. Repeat the check if matching fails. Two recorded replies alone establish only their presence.

Keep documented older approvals when the record identifies the version, even without a fingerprint. Repeat missing, stale or inconclusive checks. Recover choices only from that approved version, including its sample HTML. Ask about conflicting or unknown settings and pause only affected work. Start with edited pages and their dependencies. Close all evidence gaps before delivery.

Preserve existing orientations, paper, margins, teaching choices and fixed Look across personal style edits. Use Auto for unplanned work without a preference. A new set using an old House style still needs its own sample approval. Keep editable SVG and prove embedded symbols that lack evidence. Convert only on a separate copy when necessary, compare renders at delivery size and retain the original.

| Revision | Evidence to renew |
| --- | --- |
| Spelling only | Log the fix, render, check mechanically and inspect against the approved version. Keep the reader's answer and approval if meaning and layout hold. |
| Changed cause or condition | Check the source and both outcomes. Repeat reading and inspection for the affected objective and all dependent answers, drawings and recaps, even unchanged recaps. Keep independent results. |
| New icon meaning | Draw and prove the new action separately. Keep the original for its old job. Review the changed explanation in context. |
| Resize or split | Recheck margins, lettering, arrows and greys at actual size. Reprove changed icons. Retain the reader's answer only if inspection confirms the same path, cues and relationships. Splits, changed paths and uncertainty require fresh reading. |

Renew sample approval whenever its meaning, layout, Look or print choices change.

### Measure savings

Target **100× fewer gross tokens** independently from first request through saved sample and from first request through verified PDF. The second total includes the first. Divide original median gross tokens by candidate median for the same case and milestone. Establish matched baselines for each design path. The single recorded winter heat-pump run at `62f26e4` gives these illustrative budgets for its saved House style only.

| Milestone | Gross | Excluding cache reads | Output | 100× ceiling |
| --- | ---: | ---: | ---: | ---: |
| Saved sample | 2,391,213 | 135,853 | 21,479 | 23,912 |
| Verified PDF | 10,480,931 | 680,355 | 90,447 | 104,809 |

Apply the earlier token and render audits' counting method. Reconcile fresh input, cache reads, reported cache writes and output including reasoning once per response. Include setup, growing history, handoffs, all agents, retries, failures, revisions and reviews. Deduplicate repeated events, nested totals and cache fields already in input. Charge reusable setup to first use and show repeat use separately. Report individual runs and medians for gross tokens, tokens excluding reads, price and elapsed time separately. Mark missing measures unknown. Claim savings only for fully measured milestones. A complete sample can stand alone.

Measure changes separately, in order. First reduce repeated context in production and review, starting with saving each review directly instead of transcribing it again at the same tier. Then prevent redraws and retries. Finally shorten page descriptions to missing text, relationships and corrections. Include symbol setup, lookup, generation, correction and proof. Measure the shortest passing output. Test skipping deterministic placement calls separately from changing tiers.

Trim repetition and decorative variety while preserving the agreed Look and meaningful cues. Ask before removing optional worked examples or reducing design choices. Preserve review confidence for meaning and readability even if the learner offers to waive checks. Revert cuts that introduce factual errors, required omissions, misleading visuals, unreadable pages or a confirmed decline in Mastery. Keep smaller verified gains and report the achieved factor and shortfall at each milestone.

## Testing Decisions

### One public workflow

Start with `/starterkit:sketchnotes` or its Codex equivalent. Follow the actual approvals, spec, Issues, fresh-session build, revisions and assembly. Exercise **Sketchnotes**, **Ideas and interviews**, **Spec authoring and review**, **Issue planning** and **Building** through these handoffs. Use **Plugin tooling** to drive real turns and capture evidence. Follow the rendered acceptance cases in [0001](0001-sketchnotes.md), [0002](0002-sketchnotes-house-style.md) and [0003](0003-sketchnotes-variety.md), including the existing mixed-orientation and margin checks. For 0001 test 3, record the unaided answer first, then allow verified earlier pages for declared dependencies. Samples must stand alone. Judge transcripts, saved decisions, rendered results, usage records and learner responses. An agent's success report alone earns no credit.

After each prototype compare the changed step once on the same fixed input in both versions and replay relevant failures. Fix failures before expanding. One pair screens a change. For workflow-wide changes and before release run **three matched pairs per case** through both milestones. Compare with the last release for regressions and rerun the original at `62f26e4` under matching conditions for the 100× target.

| Case | Required observations |
| --- | --- |
| Winter heat pump | Replay the locked novice script unchanged. Use the saved `bold-marker` House style, A4, 12 mm margins and 60 to 150 words per page. Accept the first compliant choices. Verify one sample and a PDF showing both transfers, compression in order and reversal when the warmer side changes. |
| Builder scheduling | Start fresh. Compare three Looks and structures on one passage. Borrow another proposal's title treatment. Preview two teaching methods in the combined Look and override the set preference for one page. Approve the sample. Verify the combined Look and page override survive the handoff and the set preference stays unchanged. Check that every blocker condition survives through the PDF. |
| Unseen subject | Reserve the subject and reference image until the candidate is frozen. Compare three structures in one Look. Request a specific explanation correction in a multipage set and check dependent drawings and summaries as well as unaffected pages in the revised PDF. |

Freeze inputs, prior knowledge, objectives, required details, print choices, design history, assets, replies, expected results, scoring evidence, primary measure and milestone before running. Pair runs by number in advance. Use fresh fixtures with the same harness, tools and settings per pair. Hold tiers fixed for instruction changes and instructions fixed for tier changes. Keep keys and unfamiliar questions outside agent inputs.

Check each output against the source, approvals and applicable delivery requirements. Replay the four revision cases, the missing worktree definition, the incomplete deletion recap and the misleading selection gesture. Exercise an overlong label, an approved wide sheet, an unapproved margin change and unavailable stock. Resume an older set without chat after a personal style edit and with an unproved embedded symbol. Verify the original survives, independent pages proceed and missing evidence is restored before delivery.

During the Builder scheduling case, make the independent inspector unavailable for one revised page. Have the author report that the page passes. Verify that the learner sees the self-review disclosure, the set record shows an open inspection and the builder withholds the final PDF. Resume with a fresh inspector. Verify that delivery proceeds only after the inspector approves the revised page and all other required checks pass.

Count attempted product failures, including failed revisions. Replace invalid setups or runs that missed the planned situation once. Keep invalid evidence separate. If the replacement is invalid, revise the plan and start fresh.

### Test Mastery with learners

Before releasing changes to what learners see or study, test both versions with real learners. Identical output can pass with mechanical checks and review. For each subject, pretest the basic rule and record prior exposure separately. Ask when work with one blocker can start and where winter heat comes from. A correct explanation qualifies as returning for that subject. Otherwise classify as novice. Include both levels in both subjects and the unseen case.

Randomly assign five learners per version, subject and level, one version per learner per subject. The two-version pilot covers 60 subject attempts. Select which runs supply study material before scoring, with the same allocation across versions. Score blind to version.

Immediately after study, without notes or the diagram, award one point each for an explanation in the learner's own words, a complete correct prediction on an unfamiliar case and reasoning that justifies it. Score independently and report each component. **Mastery requires 3/3 per Learning objective.** Replace any familiar question with an equivalent unseen case.

| Held-out case | Expected explanation, prediction and reasoning |
| --- | --- |
| A merges while C has an open upstream blocker and independent B is running | All local blockers must merge and upstream blockers resolve. C waits and B continues. A cleared only one blocker and B depends on neither. |
| Outdoor air stays at 0 °C while the coil changes from -5 °C to +5 °C | Cold refrigerant absorbs heat outside and compression raises its temperature enough to release heat indoors. Heat flows from air to coil, then coil to air, because the warmer side switches. |
| Unseen subject | Prepare an equivalent three-part key before the run. |

Repeat unaided after seven days with a fresh equivalent case. Report delayed components separately. Missing follow-up means unknown retention. Only learner responses support learning claims. The pilot alone cannot establish equivalence.

### Decide what to keep

- Require every applicable quality check. When learner testing applies, require immediate Mastery for **at least 4 of 5 learners per objective and level**. Iterate below that threshold. Investigate isolated misses. Repeat any decline against the last release once with fresh groups, including 5/5 to 4/5. Revert a repeated decline and hold mixed results for investigation. Never average a loss away.
- Require a repeatable gain against the last release. A learning gain needs higher Mastery on the chosen objective and level in two independent groups. An efficiency gain needs a lower median on the chosen measure and milestone and lower values in at least two of three pairs. Report benefiting cases and trade-offs. Keep the previous release on a tie.
- For instruction comparisons, **Teaching and authoring** applies the [Skill Eval method](0010-skill-eval-method.md) separately. Use standard tier and three valid runs per task per version. Use the repo drivers one turn per call, Claude Code first. Repeat proposed cuts in Codex, one Codex turn at a time. A cut needs both harnesses to support it regardless of release gains.
- Preserve baselines, reusable inputs, approval scripts, keys, version references, tool settings, commands, anonymized scores, verdicts and shareable examples in `docs/evals/sketchnotes/`. Record asset hashes and originating runs. Keep raw logs, individual replies and unused cases private. Retire exposed unseen cases. Save the smallest input, expectation and evidence for each confirmed failure. Replay against the failing version and fix, then include it in relevant prototype checks.

## Out of Scope

Completing the Builder study set or publishing a course. Builder supplies a regression case and its sample still awaits approval.

## Further Notes

Five historical runs covered separate stages on different inputs. Cache reads dominated usage, and output alone exceeded the entire 100× budget for the historical sample and three content builds. The complete heat-pump run used scripted approvals and took 42 minutes 19 seconds. Its price is unknown. The teaching trials recorded preferences and the drawing trial measured source bytes. Neither establishes learning gains or whole-run savings.

Retrieve the design map with `git show 4e548bd:improvement-starterkit/.scratch/sketchnotes-improvements/map.md`. The adjacent `issues/` and `baseline/` folders at that revision hold all 15 resolved Decision tickets and the locked baseline.
