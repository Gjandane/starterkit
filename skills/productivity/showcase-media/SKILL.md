---
name: showcase-media
description: Prepare a README visual or LinkedIn attachment when a project demo, architecture diagram or milestone image needs to be found, captured or reused.
---

# Showcase media

Start with the claim the reader should see, the destination and the requested format. Take these from the calling workflow or ask for the missing choice when invoked directly. Finish with a usable file and a description of what it actually shows.

1. **Find a match.** For a repo, follow image references in the root README and relevant docs. Check their media folders and other existing demo assets, including files the README does not yet link. For a personal milestone, start with the file or credential the user supplied. Open each promising candidate. Compare its visible labels, result or credential details with the current source. Reuse a suitable file at its existing path. For an attachment, resolve a remote-only image to an available local original or obtain a usable copy.

2. **Fill a gap.** When an existing visual is stale, name what changed and offer a fresh capture, a supplied replacement or text. Honor a choice already made in the brief. When a capture is wanted and a suitable file is missing, use a current source. Keep capture scripts, recordings and frames in a temporary directory unique to this run.

   | Subject | What to produce |
   | --- | --- |
   | UI or CLI | Run the actual example with demo data. For a UI, use the project's browser harness or a screenshot tool at the resulting screen. For a CLI, capture the terminal or render the invoked command and its actual stdout in a monospace image. Crop to the action and result. |
   | Motion | Record the real interaction, trim idle time and encode a looping GIF. Keep the start, the action and the final state readable at display size. |
   | Architecture | Trace the relevant components and connections in code and project docs. Draw only that path and export a diagram the destination can display. |
   | Certificate or milestone | Use the supplied image, document or issuer's credential page. For a certificate, preserve the name of the award and issuer in any crop. |

   For example, convert a trimmed recording with `ffmpeg -i demo.mp4 -vf "fps=10,split[a][b];[a]palettegen[p];[b][p]paletteuse" -loop 0 demo.gif`. Choose a new output filename if the path already exists.

   If the source or capture tool is unavailable, explain the missing piece. Offer a supplied replacement, a fresh capture when the source is available, or text. Follow the user's choice before returning to the draft.

3. **Save for reuse.** For new repo files, use the existing documentation media folder or `docs/media/` if none exists. If a README needs a local image from outside the repo, copy it there once so the link works in a fresh clone. Give new files descriptive names such as `filter-orders.gif`. Keep originals intact when cropping or exporting another format. For new personal milestone files, use the folder the user chose. Create a folder only when writing a file.

4. **Verify and return.** Open the final file at its intended size. Check the visible claim and legibility, including the full loop for a GIF. Return the file path and concise alt text. For a README, give a portable repo-relative reference. For a post, give the exact local attachment path. When the user chose text, return that choice to the caller.
