"""Count whitespace-delimited words in a file or in one passage of it, the
count a spec's Growth budget uses (with no anchors it equals `wc -w`).
Usage: python scripts/count-words.py <file> [start-anchor [end-anchor]]
  start-anchor  count from this text, included
  end-anchor    count up to this text, left out; searched after the start
                anchor. Without it the passage runs to the end of the file.
A missing file, a missing anchor or an anchor that matches more than once
exits 1 with one line naming the file and the anchor: a silent first match
is how two counters came to disagree. The file is read as UTF-8.
"""
import sys


def fail(message):
    print(message, file=sys.stderr)
    sys.exit(1)


def find_once(text, anchor, start, path):
    """Index of the one match of anchor in text at or after start."""
    first = text.find(anchor, start)
    if first < 0:
        fail(f"{path}: anchor not found: {anchor!r}")
    if text.find(anchor, first + 1) >= 0:
        fail(f"{path}: anchor matches more than once: {anchor!r}")
    return first


def main(argv):
    if not 1 <= len(argv) <= 3:
        fail("usage: count-words.py <file> [start-anchor [end-anchor]]")
    path = argv[0]
    try:
        with open(path, encoding="utf-8", newline="") as handle:
            text = handle.read()
    except OSError:
        fail(f"{path}: cannot read file")
    except UnicodeDecodeError:
        fail(f"{path}: not UTF-8")
    begin = find_once(text, argv[1], 0, path) if len(argv) > 1 else 0
    end = len(text)
    if len(argv) > 2:
        end = find_once(text, argv[2], begin + len(argv[1]), path)
    print(len(text[begin:end].split()))


if __name__ == "__main__":
    main(sys.argv[1:])
