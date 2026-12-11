---
name: awesome-readme
description: Turn a repo's root README into a quick introduction for visitors, with an optional web preview, screenshots or GIFs.
disable-model-invocation: true
---

# Awesome README

1. **Prepare the interview.** Read the current root `README.md`, if present, and the repo's instructions for editing it. Identify what a visitor can do, one example that demonstrates it and the existing material people rely on. Use the relevant examples, commands or source to check claims. For architecture, follow the project's context pointers to `ARCHITECTURE.md` and relevant decisions if available. For an optimization, find the measurement and its comparison before proposing a number.

2. **Agree on the brief.** Load the `interview` skill. Use the preparation above in place of Orient. Keep this interview in chat without an Interview log or Context doc edits. Recommend a first impression for a specific reader, backed by the example you found. Settle what they should understand or try, whether to lead with capabilities, architecture or both, and what must carry over. Choose text only, screenshots, a short GIF or a mix. Ask what each visual should show and whether the user wants a web preview. Carry forward choices the user already made. Draft once the user confirms the brief.

3. **If the brief calls for visuals.** Load the `showcase-media` skill. Use the returned files and alt text in the draft. A text-only brief skips this step.

4. **Draft the root Markdown.** Open with what the project lets the reader do. Show the agreed example early and give a working next step. Use an existing demo or a self-contained quick start the visitor can copy from the README. Put architectural detail at the depth the reader chose. Place each visual beside the claim it supports. Carry over required sections, links, credits and useful setup details. Include a star invitation when it fits the agreed call to action.

5. **Preview when requested.** Follow [PREVIEW.md](./PREVIEW.md) to render the draft as one GitHub-style web page. Give the user the preview to inspect. Revise the Markdown and render it again after feedback. Wait for approval of the displayed version before writing the root README. When the user skipped the preview, proceed with the agreed draft.

6. **Write and check.** Create or update the root `README.md` with the final Markdown. If the original changed while the user reviewed the draft, reconcile their edits and preview the revised version when applicable. Check that local links, section anchors and image paths resolve from the root, and that the quick start matches the current repo. Rerun the command behind each count or tree claim, fix the number, and report those commands to the user. Write no regenerate command into the README. Return the README path and any media paths.
