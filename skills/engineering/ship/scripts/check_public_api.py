#!/usr/bin/env python3
"""Check that every public name added since a base commit appears in the Architecture doc.

  check_public_api.py [--base REV] [--head REV]

Run from inside the project being shipped. Public names are, for Python, the names
added to a package `__init__.py` `__all__` between --base (default: merge-base of
HEAD with the default branch) and --head (default: HEAD), read from git. A base
of `<root commit>^` reads as the empty tree, so every name in the root commit
counts as added. The Architecture doc is read from the working tree: the
backticked path on the `Architecture doc` line of docs/agents/context-docs.md
at the git root, else ARCHITECTURE.md. A name counts as present when it appears
in the doc's `## Public API` section or on a Module's `Interface:` line.

Exit 0: every added name is present, or nothing here can be checked (skip message).
Exit 1: lists each added name absent from the doc; with no doc yet, every added name.
Exit 2: git or usage error.
Python 3.8 or later, standard library only.
"""
import argparse
import ast
import os
import re
import subprocess
import sys


def git(root, *args, check=True, stdin=None):
    r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", input=stdin)
    if check and r.returncode != 0:
        die("git %s failed: %s" % (" ".join(args), r.stderr.strip()))
    return r


def die(msg):
    print("check_public_api: " + msg, file=sys.stderr)
    sys.exit(2)


def default_base(root):
    r = git(root, "symbolic-ref", "--short", "refs/remotes/origin/HEAD", check=False)
    candidates = [r.stdout.strip()] if r.returncode == 0 and r.stdout.strip() else []
    candidates += ["main", "master"]
    for branch in candidates:
        if git(root, "rev-parse", "--verify", "--quiet", branch + "^{commit}", check=False).returncode == 0:
            mb = git(root, "merge-base", "HEAD", branch, check=False)
            if mb.returncode == 0:
                return mb.stdout.strip()
    die("no default branch found (origin/HEAD, main, master); pass --base")


def read_all(source):
    """The literal __all__ of a module source: a set, None when absent, or a str reason."""
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        return "does not parse (%s)" % e.msg
    names = None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            targets, value, op = node.targets, node.value, "="
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets, value, op = [node.target], node.value, "="
        elif isinstance(node, ast.AugAssign) and isinstance(node.op, ast.Add):
            targets, value, op = [node.target], node.value, "+="
        else:
            continue
        if not any(isinstance(t, ast.Name) and t.id == "__all__" for t in targets):
            continue
        try:
            value = ast.literal_eval(value)
        except ValueError:
            return "__all__ is not a literal list"
        if not all(isinstance(v, str) for v in value):
            return "__all__ holds a non-string"
        names = set(value) if op == "=" or names is None else names | set(value)
    return names


def show(root, rev, path):
    r = git(root, "show", "%s:%s" % (rev, path), check=False)
    return r.stdout if r.returncode == 0 else None


def architecture_doc(root):
    ctx = os.path.join(root, "docs", "agents", "context-docs.md")
    if os.path.isfile(ctx):
        with open(ctx, encoding="utf-8") as f:
            m = re.search(r"Architecture doc[^`\n]*`([^`]+)`", f.read())
        if m:
            return m.group(1)
    return "ARCHITECTURE.md"


def documented_text(doc):
    """The doc's `## Public API` section plus every Module `Interface:` line."""
    lines = doc.splitlines()
    parts = [line for line in lines if re.match(r"\s*[-*]\s*Interface:", line)]
    for i, line in enumerate(lines):
        if re.match(r"##\s+Public API\s*$", line, re.I):
            end = next((j for j in range(i + 1, len(lines)) if re.match(r"##\s", lines[j])), len(lines))
            parts += lines[i + 1:end]
            break
    return "\n".join(parts)


def resolve_base(root, base):
    """The base as given, or the empty tree when it is the parent of a root commit."""
    if git(root, "rev-parse", "--verify", "--quiet", base + "^{commit}", check=False).returncode == 0:
        return base
    m = re.fullmatch(r"(.+?)(?:\^1?|~1?)", base)
    if m:
        r = git(root, "rev-list", "--parents", "-n", "1", m.group(1), check=False)
        if r.returncode == 0 and len(r.stdout.split()) == 1:
            return git(root, "hash-object", "-t", "tree", "--stdin", stdin="").stdout.strip()
    die("unknown commit: " + base)


def report(heading, names):
    print(heading)
    for n, p in names:
        print("  %s  (added to __all__ in %s)" % (n, p))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--base", help="base commit (default: merge-base of HEAD with the default branch)")
    ap.add_argument("--head", default="HEAD", help="head commit (default: HEAD)")
    args = ap.parse_args()

    r = git(os.getcwd(), "rev-parse", "--show-toplevel", check=False)
    if r.returncode != 0:
        die("not inside a git repository")
    root = r.stdout.strip()
    if git(root, "rev-parse", "--verify", "--quiet", args.head + "^{commit}", check=False).returncode != 0:
        die("unknown commit: " + args.head)
    base = resolve_base(root, args.base or default_base(root))

    changed = [p for p in git(root, "diff", "--name-only", "-z", base, args.head).stdout.split("\0") if p]
    inits = [p for p in changed if p == "__init__.py" or p.endswith("/__init__.py")]
    if not inits:
        exts = sorted({os.path.splitext(p)[1] or p for p in changed})
        print("Public API check skipped: no Python __init__.py changed between %s and %s; "
              "this check reads only Python __all__ (changed: %s)."
              % (base[:7], args.head, ", ".join(exts) or "nothing"))
        return 0

    added = []  # (name, path)
    for path in inits:
        head_src = show(root, args.head, path)
        if head_src is None:
            continue  # deleted
        now = read_all(head_src)
        if isinstance(now, str):
            print("Public API check skipped %s: %s." % (path, now))
            continue
        if now is None:
            continue
        before_src = show(root, base, path)
        before = read_all(before_src) if before_src is not None else set()
        if not isinstance(before, set):
            before = set()
        added += [(n, path) for n in sorted(now - before)]

    if not added:
        print("Public API check passed: no name added to __all__ between %s and %s." % (base[:7], args.head))
        return 0

    doc_path = architecture_doc(root)
    full = os.path.join(root, doc_path)
    if not os.path.isfile(full):
        report("Public API check failed: no Architecture doc at %s yet; %d added public name(s) to place in it:"
               % (doc_path, len(added)), added)
        return 1
    with open(full, encoding="utf-8") as f:
        text = documented_text(f.read())

    where = "## Public API and Interface: lines"
    missing = [(n, p) for n, p in added if not re.search(r"(?<!\w)%s(?!\w)" % re.escape(n), text)]
    if not missing:
        print("Public API check passed: %d added name(s) all in %s (%s)." % (len(added), doc_path, where))
        return 0
    report("Public API check failed: %d added public name(s) missing from %s (%s):"
           % (len(missing), doc_path, where), missing)
    return 1


if __name__ == "__main__":
    sys.exit(main())
