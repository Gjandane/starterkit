Status: shipped
Amends: [0001 Sketchnotes](0001-sketchnotes.md)

# Sketchnotes house style

## Problem Statement

A learner who has approved a sketchnote design has to choose a layout again for every subject. The previous sample shows how one passage was drawn, but a builder in a fresh worktree may lack that sample and needs enough guidance to illustrate a different operation.

## Solution

Let the learner name a House style, approve one sample drawn from the new subject, and carry the approved drawing and print rules into every content Issue. Each page gets the composition its study question needs.

## User Stories

1. As a returning learner, I want to name my House style so that I can start a new subject without repeating design choices.
2. As a learner who forgets a style name, I want to see the available choices together so that I can select one or start fresh in one reply.
3. As a first-time learner, I want to bring a reference image or explore three layouts so that I can discover a design worth saving.
4. As the learner who approved the original design, I want its principles available on my next run so that I can use it immediately.
5. As a learner, I want to judge a sample of the hardest passage so that I can see whether the style explains unfamiliar material.
6. As a learner, I want to adjust the current set and choose when to update my saved style so that a local correction stays local.
7. As a learner, I want paper, density and colour meanings to suit the current set so that the pages fit my printer and subject.
8. As a reader, I want each required operation drawn and each recurring icon to keep its meaning so that I can trace the answer through the page.
9. As a reader printing in greyscale, I want symbols and distinguishable tones so that I can still tell colour roles apart.
10. As a builder starting in a fresh worktree, I want the Issue to identify the approved rules and drawing tools so that I can illustrate the next objective independently.
11. As a learner resuming an unfinished set, I want later edits to my personal style to leave the set's approved rules intact so that its pages still belong together.
12. As a learner printing the finished set, I want readable labels and the agreed margins so that I can study the diagrams at actual size.

## Implementation Decisions

### Choosing and saving a House style

**Teaching and authoring** accepts a style name or a reference image through the sketchnotes command. **Setup and navigation** describes both design paths in the guide.

| Input | Behaviour |
| --- | --- |
| Name matches a saved style | Use it immediately. Skip the design interview and three-layout round. |
| Requested name unavailable, or saved styles exist and none was selected | In one question, offer the available names and a fresh design. With one available style, offer that name and a fresh design. |
| Reference image alone | Use the image to guide a fresh design. |
| No saved style, requested name or reference | Follow the design interview and three-layout comparison in spec 0001. |

**Ideas and interviews** records the study goal, Learning objectives and run-specific choices. On the reuse path, once the learner approves the outline, **Teaching and authoring** chooses its hardest passage and renders one new sample. The learner can approve it or request a revision to that sample before the spec handoff.

Store each named House style as a user-level file of drawing principles. As part of implementation, create the original learner's first personal style from their already-approved design. Other learners can save a named style after sample approval. Apply corrections to the current run without a save prompt. Update a saved style only on explicit request.

### Drawing and printing

| Owner of a choice | What it controls |
| --- | --- |
| House style | Ink, lettering, shadows, arrow treatment and the appearance of colour cues. The original learner's style includes uneven outlines, hatched lettering and offset black shadows. |
| Study set | Paper dimensions, margins, density and what each colour means for this subject. Pair colour roles with symbols and distinct grey values. Use a cue only where its meaning applies. |
| Page | Structure, orientation and drawings. The approved sample illustrates one passage. Its panel arrangement places no constraint on another page. |

**Building** depicts every concept or operation needed to answer the study question, including unfamiliar technologies. Several concepts can share a diagram if the reader can trace each role. For each new icon, identify its job, draw an object or action that explains it, then inspect the new icons together on a visual proof sheet before page use. Reuse an icon only for the same concept.

The plugin supplies drawing tools, licensed fonts with their licences, and a checker. Give the tools explicit style and print inputs. Discover an available Chrome or Edge installation for rendering. Check for drawing ink crossing label text, then inspect the page at print size for spelling, legibility and meaning. Assembly uses the set's paper dimensions and margins and respects each page's orientation.

### Handoff to a fresh worktree

**Spec authoring and review** records the approved rules and print choices for the study set. Keep a fixed copy outside effort scratch where a fresh worktree can access it. Later edits to the learner's user-level file apply only to runs that select those edits.

**Issue planning** includes the set's fixed rules and references to its drawing tools, fonts and checker in each content Issue alongside the study question, source passages and must-see details from spec 0001. The rundown identifies and launches that Issue using its durable resources. **Building** uses those explicit inputs to draw and assemble pages. The handoff must work in a fresh session without the sample HTML, original artwork or prior chat.

## Testing Decisions

Use the public `/starterkit:sketchnotes` command and follow its handoffs, as in spec 0001. Judge the transcript, the rendered pages and what a reader can explain from them.

1. Supply two independently written PostgreSQL index passages about different operations. Select the original learner's House style and approve the outline. Check the transcript for at most one design-selection question, one new sample for approval from the hardest passage, and zero three-layout rounds. An explicitly named available style requires zero selection questions.
2. Have the learner compare that sample privately with the original approved PNG for ink, lettering, colour cues and arrows. Record their judgment. If they request a local correction, check the revised sample and confirm the saved personal style still has its previous rules.
3. Follow the spec and Issue handoffs. In a fresh worktree and session, give the builder only the second content Issue and its referenced style resources, including the approved rules and plugin tools. Exclude the original artwork and prior chat. Check the proof sheet and page. A reader must be able to explain the second operation from its own drawings, trace each required concept and distinguish the colour roles in greyscale.
4. Run the ink-on-label check and inspect the output at actual print size for spelling and meaning. Confirm that the PDF uses the set's paper and margins and that labels remain legible.
5. Once, start the same command with a clean profile and no reference. Confirm the learner gets the design interview and three layouts.

## Out of Scope

- Checking outline quotations against their cited lines belongs to the separate source-accuracy change.
- Detecting host rules for generated HTML and proposing ignore entries belongs to the separate output-management change.

## Further Notes

Keep all material taken from private chapters and reference posters out of the plugin. Public examples require independently authored subject matter and artwork. The learner uses the original PNG privately for comparison.
