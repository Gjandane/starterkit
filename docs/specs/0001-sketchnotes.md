Status: shipped
Reviewed: 2026-11-24

# Sketchnotes

## Problem Statement

A learner may have a topic in mind or several Markdown files to study. They need to see how a difficult passage will look on paper before committing to a whole set of illustrated notes. For a long topic, they also need to resume work without reconstructing their source choices or explaining the design again.

## Solution

Start `/sketchnotes` with a topic or Markdown files. The skill interviews the learner, proposes what to draw for each Learning objective, and shows three layouts of the same passage. Once the learner chooses a design, the saved sample and interview decisions guide the spec, Issues and build. The finished set is one print-ready PDF in study order.

## User Stories

1. As a learner starting with a topic, I want a sourced outline so that I can see what the notes will cover and where the information comes from.
2. As a learner bringing one or more Markdown files, I want to approve outside research before it fills a gap so that I control which material I study.
3. As a learner, I want to describe what I already know, my study goal and details I need to see so that the Learning objectives fit my needs.
4. As a learner, I want a proposed drawing for each objective so that I can judge whether it explains what I need to learn.
5. As a learner, I want to set visual preferences, information density and paper requirements before seeing samples so that I can judge a realistic page.
6. As a learner, I want to compare three layouts of the same difficult passage at my chosen density so that I can see which one helps me understand it.
7. As a learner, I want to select a layout, combine elements or request another pass so that the spec records a design I have seen and approved.
8. As a learner resuming in a fresh session, I want the approved sample, source passages and design decisions available with my Issue so that the next pages fit the same set.
9. As a learner studying a complex objective, I want several images when the material needs them so that labels and explanations remain readable on paper.
10. As a learner, I want each objective checked against its sources and its study question so that I can rely on its pages to explain the answer.
11. As a learner building across sessions, I want the build commands in dependency order so that I can pick up the next Issue.
12. As a learner printing the notes, I want one PDF with every objective in study order so that I can print the set without sorting pages or losing details at the margins.

## Implementation Decisions

- **Teaching and authoring** owns the learner-facing `/sketchnotes` entry point. For a topic, use Investigation to research it and present a sourced outline. For Markdown input, work from the supplied files and ask the learner before consulting other sources to fill a gap.
- **Ideas and interviews** records the study goal, prior knowledge, must-see details, preferred density and visual choices for each run. For every Learning objective, propose a drawing and identify the study question its pages should answer.
- Set the paper requirements before prototyping. Default to A4 with printer-safe margins. Accept Letter or the learner's print-shop requirements. The model chooses portrait or landscape to suit the material.
- Sketchnotes renders three layouts of the same difficult passage at the chosen density and paper size. The prototype skill in **Investigation** presents them for comparison. Let the learner pick one, combine elements into a revised sample or request another pass. Save the approved image where a fresh build session can open it. Record its location and the design decisions in the finished interview log.
- The learner invokes `/to-spec` on the log, then `/to-tickets` on the resulting spec. **Spec authoring and review** records each Learning objective in study order with its proposed drawing and must-see details.
- **Issue planning** creates one content Issue per Learning objective, even when that objective takes several images or pages. Copy the objective's study position, proposed drawing and must-see details into its Issue. Include the source passages, approved sample location, design choices, study question and verification steps specific to the objective. Once Issues exist, offer the rundown with human-invoked build commands in dependency order.
- **Building** takes one Issue in a fresh session. Preserve the approved lettering, colors and density. Choose the diagram structure for the objective, adding images as needed. Check facts against the passages, inspect labels and layout at print size, and answer the study question from the finished pages.
- Each completed content Issue lists its page files in reading order. The final assembly Issue depends on every content Issue. Assemble one PDF using the spec's objective order and each Issue's page order. Account for every objective and its pages, then inspect the output at its intended dimensions for clipping and readable labels. Save the final PDF outside effort scratch and record its location in the assembly Issue.

## Testing Decisions

Use one end-to-end acceptance scenario through the public `/sketchnotes` command. Run it twice, once with a topic and once with supplied Markdown. Judge the outline, rendered samples, handoffs and finished pages. The prototype skill's visual comparison and the builder's runnable Issue checks provide existing patterns.

1. For the topic run, follow citations from the outline to the material they support. For the Markdown run, supply two files with a known gap, decline outside research and check that the outline respects that choice.
2. Give a study goal, a must-see detail and a density preference. Use default A4 in one run and request Letter in the other. Compare the three renderings at the intended dimensions. All three must explain the same difficult passage at the requested density. Request a change, then approve a sample and check that the spec handoff records that version.
3. Follow the human-invoked spec and Issue handoffs. Use the rundown to start one Learning objective Issue in a fresh session with no prior chat. Choose an objective that needs several images. Check the resulting pages against the Issue's source passages and approved sample, inspect the labels at print size, then answer the study question using those pages alone.
4. Complete the assembly Issue and open the PDF at its specified paper size. Match its pages to the objectives in study order. Check that each must-see detail is present, labels are readable and nothing clips at the margins.

## Out of Scope

The interview parked no items.

## Further Notes

The approved sample belongs to one learner's study set. Each new run starts its own design interview.
