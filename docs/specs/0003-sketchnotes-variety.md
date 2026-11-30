Status: shipped
Reviewed: 2026-11-25
Amends: [0001 Sketchnotes](0001-sketchnotes.md) and [0002 Sketchnotes house style](0002-sketchnotes-house-style.md)

# Sketchnotes variety

## Problem Statement

A learner choosing a fresh design sees three arrangements of the same passage, all drawn with the same palette, lettering and ink. Reusing `bold-marker` repeats a winding path, alternating panel tints and a banner on every panel, even when the passage calls for a side-by-side comparison.

## Solution

For a fresh design, ask what must stay fixed. Show three Looks and page structures for the same passage. A reference image supplies one Look to try in three structures. Naming a House style gives the learner one sample in its familiar Look, arranged to explain the new passage. Render every sample at the agreed print size and density.

## User Stories

1. As a learner, I want to name any fixed choices once so that I can leave the other design choices open until I see them on paper.
2. As a learner, I want three fresh samples of the same passage with visibly different palettes, lettering, ink and layouts so that I can choose a design by seeing what it explains.
3. As a returning learner, I want fresh proposals to differ from my saved styles and earlier samples so that a new subject gives me a real choice.
4. As a learner bringing a reference image, I want to compare three structures in its Look so that I can judge which arrangement suits my passage.
5. As a learner reusing a House style, I want familiar lettering and colours in a structure suited to the subject so that I can recognise the style and follow the explanation.
6. As a learner who likes parts of two proposals, I want to choose a base and name what to borrow so that I can approve the combined result.
7. As a learner requesting another pass, I want to keep a Look I like or see three new ones so that I can revise the part I am still deciding.
8. As a learner printing in greyscale, I want each colour role to have a symbol and a distinguishable tone so that I can read its meaning on paper.
9. As a learner printing at home, I want tints confined to panels and drawings unless I request coloured paper so that the page background uses no ink.
10. As a learner choosing lettering, I want to judge new label and title faces on a printed specimen so that I can check their width and readability at actual size.

## Prerequisites

Before the variety build, **inking** adds three new open-licence label faces and three new open-licence title faces. The learner approves them from a printed specimen sheet. The learner previously rejected condensed lettering. Use the existing fills.

## Implementation Decisions

### Choosing a sample

**Teaching and authoring** owns the design round in `/starterkit:sketchnotes`. A **Look** consists of the palette, lettering, ink, shadows, arrows and cue treatment. **Structure** means the page layout. Add Look to the glossary during the build.

| Learner's input | Samples for approval |
| --- | --- |
| Fresh design | **Ideas and interviews** asks "What must stay fixed?" in place of separate lettering, palette and drawing-style questions. Carry the answer into all three proposals. Vary the rest of the Look, including shadows, and the structure. A learner who wants a new colour scheme starts here. |
| Reference image | Take the Look from the image. If any two cue colours are fewer than 30 grey levels apart, adjust their lightness until every pair is at least 30 levels apart. Show the adjusted palette to the learner and wait for approval before using it. Draw the same passage in three different structures with the resulting Look. |
| Named House style | Keep its Look and render one sample. Choose a structure that fits the passage, such as a sequence, comparison, cycle or diagram of parts. Compare it with this style's last approved sample in the repo. Choose a different structure when one fits. When only the previous structure fits, keep it and tell the learner why. |

Agree on each colour role's meaning and symbol before assigning colours. Each proposal assigns its own palette to those roles. Use white paper with tints confined to panels and drawings unless the learner requests coloured paper.

### Comparing proposals

Apply these checks to fresh proposals. Honour the learner's fixed choices across all three and exempt those choices from the corresponding variety checks. A reference image fixes the whole Look.

| Comparison | Required difference |
| --- | --- |
| Each pair in a fresh round | Different structures, different title treatments and different ink weights. The two palettes share at most one cue colour and have different main colours. |
| Each fresh proposal against every saved House style and every approved sample in this repo | Differ in at least two of main colour, title treatment and ink weight, subject to the learner's fixed choices. |

Judge main colour by the area it occupies on the rendered page. Count panel tints, exclude black and white, and compare the largest colour by name. A title treatment is the combination of face and fill. Ink widths must differ by at least 0.2 mm to count as different. In every palette, the grey values of any two cues in use must be at least 30 apart.

### Revising, saving and reusing a design

- To combine proposals, take one Look as the base, apply the elements the learner names from the others, and show the revised sample for approval. For another fresh pass, draw three new Looks. Each must differ from every Look already shown in this design session. If the learner keeps one Look, vary only the three structures.
- On approval, record the House style name if any, the Look and the structure in the approved sample's folder. For older sets, read the saved rules and open the approved image. Use the existing personal House styles and repo-local samples for comparisons without creating a user-level history file.
- Keep the ownership table in spec 0002. The House style owns the Look, the set owns print choices and colour meanings, and each page owns its structure. The House style template may name a structure only as an option.
- At build time, update the learner's saved `bold-marker` style as explicitly requested. Make the winding path, rotating panel tints and banner on every panel optional. Retain the ink, lettering, shadows, arrow weight and colours. Existing study sets keep the rules their learner approved.
- **Setup and navigation** updates the guide's illustrated study notes flow to describe the fresh, reference-image and House style choices.

## Testing Decisions

Use one public entry point, `/starterkit:sketchnotes`, following the rendered-sample and learner checks in specs 0001 and 0002. Use independently written passages. Judge the conversation, proposal files, rendered pages and prints.

1. Start fresh. Compare each pair against the round's checks and each proposal against earlier Looks. Ask the learner whether the three feel different. Choose one proposal's Look and another's title treatment. Approve the revised sample. Check that the saved image and recorded Look show the chosen combination and that the folder identifies the structure and House style if any.
2. Start fresh in the same repo on another subject. Compare all three proposals with the first approved sample and other earlier Looks. Ask the learner whether any feels like the first sample. All three must feel different from it.
3. Reuse `bold-marker` on a new passage that supports a different structure. Compare the single sample with the style's last approved sample in the repo. The learner should recognise the House style and see a new layout suited to the passage.
4. Supply a reference image with two cue colours fewer than 30 grey levels apart. Check that the learner sees the adjusted colours before they appear in a sample and that every pair is now at least 30 levels apart. Approve the palette, then inspect the three renderings. All three must use the approved colours, preserve the rest of the reference Look and show different structures.
5. Print each approved sample in greyscale at its intended size. Have the learner identify the roles from the page. They must be able to distinguish each one.

## Out of Scope

Variety between pages within one study set. Issues 04 and 05 of the House style effort already let each page choose its structure under the set's approved rules.

## Further Notes

Start the build after Issue 06 of the House style effort. Both efforts edit sketchnotes and the guide. Issues 04 through 06 carry the approved rules to builders under spec 0002.
