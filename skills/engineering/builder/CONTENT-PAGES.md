# Sketchnote content pages

Work from the Issue, its spec and the set folder's `style.json`, `principles.md` and `print.json`. They are the set's approved rules, whatever a saved House style says now, so use them unchanged. They are also the only style input: except for the older Issue below, leave the sample image and its sources closed. Where the two differ, `principles.md` outranks the `inking` example. Keep the Issue's density and colour roles.

For an older Issue, find the set folder beside the approved sample. Recover a missing `style.json` or `print.json` from the sample's HTML into this objective's folder. If any required rules file is still missing, stop before drawing. Name the file and leave the Issue open without a commit.

Choose the structure and orientation of each page to show the answer to the study question, and add pages until every label reads at print size. Draw every concept or operation that the answer needs, unfamiliar technologies included, as a drawing that shows what it does. Several can share one diagram whose parts each trace. Every page has its own panel arrangement and drawings: the approved sample shows the rules on one passage only.

Load the `inking` skill. Take the icons through its proof sheet, then draw, render and check each page with it. Save each page source as `<set folder>/<NN>-<slug>/page-<n>.src.html`, which renders to `page-<n>.html` and its PNG beside it. The set folder sits outside Scratch because `/ship` deletes Scratch. `<NN>` is the objective's number as two digits, and `<slug>` is a short kebab-case name for it.

Check the rendered pages in rounds. Open every PNG, and a greyscale copy of it. Then run a **round**: two fresh sub-agents on the `standard` tier (the model and effort `docs/agents/model-tiers.md` at the git root maps it to), the reader and then the inspector, or both parts yourself where there are none. Copy the two briefs below, word for word, to the top of `<NN>-<slug>/checks.md`. Each sub-agent's prompt is its brief from there, word for word, plus the paths of the files it gets:

- The **reader** gets only the PNGs and the study question. It answers from the drawings, naming the one that shows each step, and lists every drawing it cannot explain.
- The **inspector** gets the PNGs and their greyscale copies, the reader's answer, the Issue, its passages, `icons.md` and the three rules files. It returns kept, broken or not applicable, with the evidence, for each of these: every must-see detail drawn and covered by the reader's answer; every bullet of `principles.md` on every panel; every fact and spelling against its passage; every icon against `icons.md`; every colour cue with its symbol, inside its role and distinct in grey. Not applicable is only for a bullet of `principles.md` that the page's panel count or orientation cannot hold, with the reason. It also rules each drawing the reader cannot explain a page fault, or a source limit where explaining it takes a fact that no passage gives, quoting the passage line that stops short.

Paste both replies into `checks.md` whole, as they returned: under `## Round <n>`, the reader's below a `Reader:` line and the inspector's below an `Inspector:` line, then your fixes. After pasting a round's replies, and before that round's fixes, run `ink.py rounds` on the objective's `checks.md` and `icons.md`: a reply it names as missing comes from its sub-agent now, on the pages as they are.

The verdicts are the inspector's: fix every page fault and every broken verdict, re-render, and run another full round with new sub-agents. Any later edit to a page takes a round too. Done when `ink.py check` exits 0 on every page, `ink.py rounds` exits 0 on both records, and the latest round in `checks.md` has no page fault and no broken verdict.

After four unsuccessful proof sheet or page rounds, stop with the Issue open. Leave the work uncommitted and its boxes unticked. Ask one question naming the outstanding faults. A delegated implementer returns that question in its stopped report. The user can authorize more rounds or accept the listed faults. Record accepted faults in Build notes.

When writing Build notes, add a separate `## Pages` section to the same Issue. List the page `.html` files in reading order, one repo-relative path per line. The list is outside the five-note limit.
