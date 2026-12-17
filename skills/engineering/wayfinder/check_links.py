"""Check local Markdown links against the files staged for a Wayfinder commit."""
import argparse
import posixpath
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote


LINK = re.compile(r'\]\(\s*(?:<([^>]+)>|((?:[^()\s]|\([^()]*\))+))')
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")


def links(text):
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        if fence:
            if fence.fullmatch(line):
                fence = None
            continue
        opening = FENCE.match(line)
        if opening:
            marker = opening[1]
            fence = re.compile(r" {0,3}%s{%d,}\s*" % (marker[0], len(marker)))
            continue
        line = re.sub(r"(`+).*?\1", "", line)
        for match in LINK.finditer(line):
            target = match[1] or match[2]
            if re.match(r"([a-zA-Z][\w+.-]*:|//)", target) and not re.match(
                    r"(?i)(file:|[a-z]:[/\\])", target):
                continue
            path = unquote(re.split(r"[?#]", target, 1)[0])
            if path:
                yield number, path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--without", type=Path, help="simulate Ship removing this effort folder")
    parser.add_argument("sources", type=Path, nargs="+")
    args = parser.parse_args()
    root = Path(subprocess.check_output(
        ["git", "rev-parse", "--show-toplevel"]).decode().strip()).resolve()
    # Read the index, including staged edits, even when the worktree differs.
    files = set(subprocess.check_output(
        ["git", "ls-files", "-z", "--cached"], cwd=root).decode().split("\0"))
    files.discard("")
    if args.without:
        prefix = args.without.resolve().relative_to(root).as_posix() + "/"
        files = {name for name in files if not name.startswith(prefix)}
    errors = []
    for source in args.sources:
        try:
            name = source.resolve().relative_to(root).as_posix()
        except ValueError:
            parser.error(f"{source} is outside the repository")
        if name not in files:
            errors.append(f"{source}: source is absent from the Git index")
            continue
        text = subprocess.check_output(["git", "cat-file", "blob", ":" + name], cwd=root).decode()
        for line, path in links(text):
            target = posixpath.normpath(posixpath.join(posixpath.dirname(name), path))
            if target != "." and target not in files and not any(
                    f.startswith(target + "/") for f in files):
                reason = f"would be missing after shipping {args.without}" if args.without else "is absent from the Git index"
                errors.append(f"{source}:{line}: {path} {reason}")
    if errors:
        sys.exit("\n".join(errors))


if __name__ == "__main__":
    main()
