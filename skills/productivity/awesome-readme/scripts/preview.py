"""Render one draft README beside its eventual links and images."""

import argparse
import re
import shutil
import subprocess
from html import unescape
from pathlib import Path
from tempfile import NamedTemporaryFile


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file: data: https: http:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>README preview</title>
<style>
* { box-sizing: border-box; }
body { margin: auto; max-width: 920px; padding: clamp(16px, 5vw, 48px); color: #1f2328;
       background: white; font: 16px/1.55 system-ui, sans-serif; overflow-wrap: break-word; }
h1, h2 { line-height: 1.25; border-bottom: 1px solid #d1d9e0; padding-bottom: .3em; }
img { max-width: 100%; height: auto; }
a { color: #0969da; }
pre, code { background: #f6f8fa; border-radius: 6px; }
code { padding: .15em .3em; }
pre { padding: 16px; overflow-x: auto; }
pre code { padding: 0; }
table { display: block; overflow-x: auto; border-collapse: collapse; }
th, td { border: 1px solid #d1d9e0; padding: .35em .8em; }
</style></head><body><main>"""


def render(draft):
    pandoc = shutil.which("pandoc")
    if pandoc:
        result = subprocess.run(
            [pandoc, "--from=gfm", "--to=html5", str(draft)],
            check=True, stdout=subprocess.PIPE, encoding="utf-8",
        )
        return result.stdout

    try:
        import mistune
    except ImportError:
        raise SystemExit("Preview needs Pandoc or Python with Mistune 3.") from None
    if mistune.__version__.split(".")[0] != "3":
        raise SystemExit("Preview needs Pandoc or Python with Mistune 3.")

    class Headings(mistune.HTMLRenderer):
        def __init__(self):
            super().__init__(escape=False)
            self.ids = set()

        def heading(self, text, level, **attrs):
            label = unescape(re.sub(r"<[^>]+>", "", text)).lower()
            stem = re.sub(r"[^\w -]", "", label).replace(" ", "-")
            anchor = stem
            number = 0
            while anchor in self.ids:
                number += 1
                anchor = f"{stem}-{number}"
            self.ids.add(anchor)
            return super().heading(text, level, id=anchor)

    markdown = mistune.create_markdown(
        renderer=Headings(), plugins=["table", "strikethrough", "task_lists", "url", "footnotes"]
    )
    return markdown(draft.read_text(encoding="utf-8-sig"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("draft", type=Path)
    parser.add_argument("repo_root", type=Path)
    args = parser.parse_args()
    body = render(args.draft.resolve())
    with NamedTemporaryFile(
        mode="w", dir=args.repo_root.resolve(), prefix="readme-preview-",
        suffix=".html", encoding="utf-8", delete=False,
    ) as page:
        page.write(PAGE + body + "</main></body></html>\n")
    print(page.name)


if __name__ == "__main__":
    main()
