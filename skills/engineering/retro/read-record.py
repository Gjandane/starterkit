#!/usr/bin/env python3
"""Print a session record (Claude Code .jsonl or Codex rollout .jsonl) as one
line per message, tool call or tool result, each prefixed with its record line
number. Writes nothing: output goes to stdout only.

Usage: read-record.py RECORD [--from N] [--to N] [--find REGEX]
                      [--text N] [--call N] [--result N] [--max BYTES]
--from/--to  keep only record lines N..M
--find       keep only entries whose printed line matches REGEX
--text/--call/--result  characters kept per message / tool call / tool result
             (defaults 600 / 400 / 250; 0 keeps everything)
--max        bytes to print before stopping between two record lines
             (default 28000, about what one tool call shows; 0 prints on)

When the record goes on, the last line is `more: --from N`: run it again from
there. An attachment printed before with the same text, such as a reminder the
harness repeats every turn, is left out, and a line at the end counts those.

A session that changes its working folder (a worktree, say) goes on in a second
record under that folder's name. When a later copy exists, the first line names it.
"""
import argparse, errno, io, json, os, re, sys


def cut(s, n):
    s = " ".join(str(s).split())
    return s if not n or len(s) <= n else s[:n] + f"... [{len(s)} chars]"


def blocks_text(content):
    if isinstance(content, str):
        return content
    out = []
    for b in content or []:
        if isinstance(b, dict):
            out.append(b.get("text") or b.get("output") or "")
    return " ".join(out)


def claude(d):
    if d.get("type") == "attachment":
        # The skill listing (missed-trigger evidence) arrives as an attachment.
        a = d.get("attachment") or {}
        body = a.get("content")
        if not isinstance(body, str):
            body = json.dumps({k: v for k, v in a.items() if k != "type"}, ensure_ascii=False)
        yield "attachment", a.get("type", "") + " " + body
        return
    if d.get("type") not in ("user", "assistant"):
        return
    msg = d.get("message") or {}
    content = msg.get("content")
    if isinstance(content, str):
        content = [{"type": "text", "text": content}]
    for b in content or []:
        k = b.get("type")
        if k == "text":
            yield d["type"], b.get("text", "")
        elif k == "tool_use":
            yield "call", b.get("name", "") + " " + json.dumps(b.get("input"), ensure_ascii=False)
        elif k == "tool_result":
            yield "result", blocks_text(b.get("content"))
        elif k == "server_tool_use":  # a tool the API runs itself, such as the advisor
            yield "call", b.get("name", "") + " " + json.dumps(b.get("input"), ensure_ascii=False)
        elif k and k.endswith("_tool_result"):
            c = b.get("content")
            yield "result", f"{c.get('type', k)} {c.get('text', '')}" if isinstance(c, dict) else f"{k} {blocks_text(c)}"


def codex(d):
    if d.get("type") != "response_item":
        return
    p = d.get("payload") or {}
    k = p.get("type")
    if k == "message" and p.get("role") in ("user", "assistant", "developer"):
        yield p["role"], blocks_text(p.get("content"))
    elif k == "function_call":
        yield "call", p.get("name", "") + " " + str(p.get("arguments", ""))
    elif k == "custom_tool_call":
        yield "call", p.get("name", "") + " " + str(p.get("input", ""))
    elif k in ("function_call_output", "custom_tool_call_output"):
        yield "result", blocks_text(p.get("output"))
    elif k == "agent_message":
        yield "agent", blocks_text(p.get("content"))


def newer_copy(record):
    """The latest record of the same session beside this one's folder, if it is later than this one."""
    path = os.path.abspath(record)
    name, store = os.path.basename(path), os.path.dirname(os.path.dirname(path))
    try:
        copies = [os.path.join(d.path, name) for d in os.scandir(store) if d.is_dir()]
        latest = max((c for c in copies if os.path.isfile(c)), key=os.path.getmtime, default=path)
        return latest if os.path.getmtime(latest) > os.path.getmtime(path) else None
    except OSError:
        return None


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("record")
    a.add_argument("--from", dest="lo", type=int, default=1)
    a.add_argument("--to", dest="hi", type=int, default=10**12)
    a.add_argument("--find")
    a.add_argument("--text", type=int, default=600)
    a.add_argument("--call", type=int, default=400)
    a.add_argument("--result", type=int, default=250)
    a.add_argument("--max", type=int, default=28000)
    o = a.parse_args()
    out = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
    rx = re.compile(o.find) if o.find else None
    limit = {"call": o.call, "result": o.result}
    later = newer_copy(o.record)
    try:
        if later:
            out.write(f"WARNING this record stops early. The same session goes on in {later}: read that one.\n")
        emit(o, out, rx, limit)
    except OSError as e:
        # The reader closed the pipe (`| head`): Windows raises EINVAL, others EPIPE.
        if e.errno not in (errno.EPIPE, errno.EINVAL):
            raise
        # Point stdout at the null device so the final flush cannot raise again.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())


def emit(o, out, rx, limit):
    size, seen, repeats, more = 0, {}, {}, ""
    with open(o.record, encoding="utf-8", errors="replace") as f:
        for n, line in enumerate(f, 1):
            if n > o.hi:
                break
            if n < o.lo and '"attachment"' not in line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            rows, again = [], []
            for kind, text in (codex(d) if "payload" in d else claude(d)):
                row = f"{n} {kind.upper()} {cut(text, limit.get(kind, o.text))}"
                if rx is not None and not rx.search(row):
                    continue
                if kind == "attachment" and seen.setdefault(text, n) != n:
                    again.append((text.split(" ", 1)[0], seen[text]))
                else:
                    rows.append(row + "\n")
            if n < o.lo:
                continue
            add = sum(len(row.encode("utf-8", "replace")) for row in rows)
            if o.max and size and size + add > o.max:
                more = f"more: --from {n}\n"
                break
            size += add
            out.writelines(rows)
            for name, first in again:
                count, start = repeats.get(name, (0, first))
                repeats[name] = count + 1, min(start, first)
    for name, (count, first) in repeats.items():
        out.write(f"left out: {count} repeat{'s' * (count > 1)} of {name} (first at line {first})\n")
    out.write(more)


if __name__ == "__main__":
    main()
