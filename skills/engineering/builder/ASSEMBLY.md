# Study-set PDF assembly

Read the spec's objective order and every content Issue's `## Pages`. A content Issue that is unresolved or has no `## Pages` stops the skill: name it and leave the Issue open.

Make the **page list**: the objectives in the spec's study order, each with its one content Issue, then each objective's pages in its Issue's order. Every objective has an Issue, every path in the list exists and appears once, and no `page-<n>.html` in a `<NN>-<slug>/` folder is missing from it. A missing Issue, a duplicate or a stray file goes to the user as one question.

Load the `inking` skill. Run `assemble` on the page list with `--print` the set's `print.json`, `--out <set folder>/study-set.pdf`, outside Scratch, and `--renders` a new temporary folder. A set without a `print.json` gets one in that folder, written from the sample's HTML. When `assemble` stops for a missing package or browser, tell the user what to install.

Open each render beside its page PNG: each must-see detail is shown, each label is whole, readable and spelled right, and every colour fill is present.

This Issue edits no page. A fault that `assemble` lists or a render shows goes to the user as one question naming the page, the fault and its content Issue, where the fix takes a check round: commit nothing and leave the Issue open.

Done when `assemble` exits 0 and every render passes.

When writing Build notes, add a separate `## PDF` section to the same Issue. Write the final PDF's repo-relative path on one line, outside the five-note limit.
