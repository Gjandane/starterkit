"""Count whitespace-delimited words in whole files or in one passage of a file,
the count a spec's Growth budget uses (with no anchors it equals `wc -w`).
Usage: python scripts/count-words.py <file> [start-anchor [end-anchor]]
       python scripts/count-words.py <file> <file>...
  start-anchor  count from this text, included
  end-anchor    count up to this text, left out; searched after the start
                anchor. Without it the passage runs to the end of the file.
One file or passage prints its count alone. When every argument is an existing
file, each prints as `<count> <file>`, then `<sum> total`.
A missing file, a missing anchor or an anchor that matches more than once
exits 1 with one line naming the file and the anchor: a silent first match
is how two counters came to disagree. The file is read as UTF-8.
"""
import os
import sys


def fail(message):
    print(message, file=sys.stderr)
    sys.exit(1)


def find_once(text, anchor, start, path):
    """Index of the one match of anchor in text at or after start."""
    first = text.find(anchor, start)
    if first < 0:
        fail(f"{path}: anchor not found (nor is it a file): {anchor!r}")
    if text.find(anchor, first + 1) >= 0:
        fail(f"{path}: anchor matches more than once: {anchor!r}")
    return first


def read(path):
    try:
        with open(path, encoding="utf-8", newline="") as handle:
            return handle.read()
    except OSError:
        fail(f"{path}: cannot read file")
    except UnicodeDecodeError:
        fail(f"{path}: not UTF-8")


def main(argv):
    if argv in (["-h"], ["--help"]):
        print(__doc__.strip())
        return
    if not argv:
        fail("usage: count-words.py <file> [start-anchor [end-anchor]] | <file> <file>... (--help for more)")
    if len(argv) > 3 or (len(argv) > 1 and all(map(os.path.isfile, argv))):
        counts = [len(read(path).split()) for path in argv]
        for count, path in zip(counts, argv):
            print(count, path)
        print(sum(counts), "total")
        return
    path = argv[0]
    text = read(path)
    begin = find_once(text, argv[1], 0, path) if len(argv) > 1 else 0
    end = len(text)
    if len(argv) > 2:
        end = find_once(text, argv[2], begin + len(argv[1]), path)
    print(len(text[begin:end].split()))


if __name__ == "__main__":
    main(sys.argv[1:])
