# Preview the draft

Create a unique temporary directory for this run. Keep the draft and working files there. Run the preview helper from this skill's folder with the first Python interpreter that has access to Pandoc or Mistune 3. Record each HTML path it returns.

```sh
python "<skill folder>/scripts/preview.py" "<draft.md>" "<repo root>"
```

The helper prints a new local HTML path beside the root README so relative links and images resolve there. If neither renderer is available, use the project's own Markdown renderer or another installed GitHub Flavored Markdown renderer on the same draft. If none is available, ask whether to install a renderer for the preview or continue without it.

Check fragment links on the rendered page. If the draft uses a feature the renderer lacks, such as a diagram extension, use a renderer that supports it or agree on a representation that works in both places.

Open the page. Verify that the opening example is visible, the text is legible at a narrow width, and each selected image displays or GIF plays. Share the local HTML path or a reachable local preview URL. Keep it available through review. Use the approved Markdown file as the source for the root README. After writing it, remove the recorded preview files by exact path and the working files from this run. Remove the run directory only when empty.
