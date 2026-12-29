"""Print a driven turn's stream (drive-skill.sh or drive-codex.sh,
<workdir>/.drive/turn-*.jsonl) as readable lines: text, full tool calls and full tool results, which the live
output of either driver cuts short or leaves out. Also reads the Codex session
records drive-codex.sh copies beside the log (<workdir>/.drive/rollout-*.jsonl):
the only place a Codex sub-agent shows, as a spawn_agent CALL in the chat's
record, as SUB lines in the sub-agent's own record, and as a SUB line for each
report it sends back to the chat.
Usage: python scripts/read-drive-log.py <log.jsonl> [regex] [--max N] [--calls | --last | --files]
  regex   print only matching lines, case-insensitive, each with its position
  --max   characters kept per call or result (default 2000; 0 keeps all)
  --calls print only the tool calls, each one whole: read these before recording
          what a run did or did not write
  --last  print only the final report: the main agent's text after its last tool
          call, whole and without the line prefix
  --files print one line per main-agent call that names a file or loads a skill,
          in order: what the run had opened when it made a decision. For a shell
          call these are the path-like words before any heredoc
Each line starts with the log line number, MAIN or SUB (a sub-agent), and
TEXT, CALL or RES. Output is UTF-8 whatever the console code page.
"""
import argparse
import json
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
ap = argparse.ArgumentParser(usage=__doc__)
ap.add_argument("log")
ap.add_argument("regex", nargs="?")
ap.add_argument("--max", type=int, default=2000)
mode = ap.add_mutually_exclusive_group()
for name in ("--calls", "--last", "--files"):
    mode.add_argument(name, action="store_true")
args = ap.parse_intermixed_args()
if args.calls or args.last:
    args.max = 0


def blocks(event):
    """Yield (kind, text) for each content block of a stream event."""
    message = event.get("message")
    if not isinstance(message, dict):
        return
    content = message.get("content") or []
    if isinstance(content, str):
        content = [{"type": "text", "text": content}]
    for b in content:
        if not isinstance(b, dict):
            continue
        if b.get("type") == "text":
            yield "TEXT", b["text"]
        elif b.get("type") == "tool_use":
            fields = b.get("input") or {}
            yield "CALL", b.get("name", "?") + " " + "\n".join(
                f"{k}: {v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}" for k, v in fields.items())
        elif b.get("type") == "tool_result":
            out = b.get("content") or ""
            if isinstance(out, list):
                out = "\n".join(x.get("text", "") for x in out if isinstance(x, dict))
            yield "RES", out


def files_named(call):
    """The files a CALL text names, or the skill it loads, in order and once each."""
    tool, _, rest = call.partition(" ")
    if tool == "Skill":
        return re.findall(r"^skill: (.+)$", rest, re.M)
    paths = re.findall(r"^(?:file_path|notebook_path): (.+)$", rest, re.M)
    if not paths:
        words = re.split(r"[\s\"'`;|&<>()=,]+", rest.split("<<")[0])
        paths = [w for w in words if re.search(r"[\w\])}*]\.[A-Za-z]\w{0,5}$", w) and not re.search(r"^\w+://|@", w)]
    return list(dict.fromkeys(paths))


def fields_text(name, fields):
    """A call's name and its fields, one `key: value` per line, as one CALL text."""
    return name + " " + "\n".join(
        f"{k}: {v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}" for k, v in fields.items())


def codex_call(item):
    """The tool and its arguments for a Codex item, as one CALL text."""
    if item.get("type") == "command_execution":
        return "shell " + str(item.get("command", ""))
    fields = {k: v for k, v in item.items() if k not in ("id", "type", "status", "result", "error", "aggregated_output", "exit_code")}
    return fields_text(item.get("type", "?"), fields)


def codex_result(item):
    """The result payload of a completed Codex item."""
    if item.get("type") == "command_execution":
        out = str(item.get("aggregated_output") or "")
        code = item.get("exit_code")
        return out + (f"\n[exit {code}]" if code not in (None, 0) else "")
    out = item.get("result", item.get("error", ""))
    return out if isinstance(out, str) else json.dumps(out, ensure_ascii=False)


def codex_blocks(event, started):
    """Yield (kind, text) for a Codex item event; `started` holds the ids whose CALL was printed."""
    item = event.get("item") or {}
    kind, ident = item.get("type"), item.get("id")
    if event.get("type") == "item.completed" and kind == "agent_message":
        yield "TEXT", item.get("text", "")
    elif kind in (None, "reasoning", "agent_message"):
        return
    else:
        if event.get("type") == "item.started" or ident not in started:
            started.add(ident)
            yield "CALL", codex_call(item)
        if event.get("type") == "item.completed":
            yield "RES", codex_result(item)


def rollout_blocks(payload):
    """Yield (kind, text) for one response_item of a Codex session record."""
    kind = payload.get("type")
    if kind == "message" and payload.get("role") == "assistant":
        for b in payload.get("content") or []:
            if b.get("text"):
                yield "TEXT", b["text"]
    elif kind == "agent_message":
        yield "TEXT", "\n".join(b.get("text", "") for b in payload.get("content") or [])
    elif kind == "function_call":
        try:
            fields = json.loads(payload.get("arguments") or "{}")
        except ValueError:
            fields = {"arguments": payload.get("arguments")}
        yield "CALL", fields_text(payload.get("name", "?"), fields if isinstance(fields, dict) else {"arguments": fields})
    elif kind == "custom_tool_call":
        yield "CALL", f"{payload.get('name', '?')} {payload.get('input', '')}"
    elif kind in ("function_call_output", "custom_tool_call_output"):
        out = payload.get("output", "")
        yield "RES", out if isinstance(out, str) else json.dumps(out, ensure_ascii=False)


report = []
with open(args.log, encoding="utf-8") as f:
    started = set()
    record_who = "MAIN"
    for n, line in enumerate(f, 1):
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "session_meta":
            # A Codex session record: a sub-agent's names the thread that spawned it.
            record_who = "SUB" if (event.get("payload") or {}).get("parent_thread_id") else "MAIN"
            continue
        if event.get("type") == "response_item":
            payload = event.get("payload") or {}
            # A sub-agent's report reaches the chat's record as an agent_message it authored.
            author = payload.get("author")
            who = "SUB" if author and author != "/root" else record_who
            found = rollout_blocks(payload)
        elif event.get("type") in ("item.started", "item.completed"):
            who, found = "MAIN", codex_blocks(event, started)
        elif event.get("type") in ("assistant", "user"):
            who, found = "SUB" if event.get("parent_tool_use_id") else "MAIN", blocks(event)
        else:
            continue
        for kind, text in found:
            if args.last:
                # The text of a loaded skill comes in as a user message: not the agent's words.
                if who == "MAIN" and not (kind == "TEXT" and event.get("type") == "user"):
                    report = report + [text] if kind == "TEXT" else []
                continue
            if args.files:
                if who != "MAIN" or kind != "CALL":
                    continue
                named = files_named(text)
                if not named:
                    continue
                text = f"{text.split(' ')[0]} {'  '.join(named)}"
            if args.calls and kind != "CALL":
                continue
            if args.regex:
                for hit in text.splitlines():
                    if re.search(args.regex, hit, re.I):
                        print(n, who, kind, hit.strip()[: args.max or None])
            else:
                cut = args.max and len(text) > args.max
                print(n, who, kind, text[: args.max] + f" [+{len(text) - args.max} chars]" if cut else text)
if args.last:
    print("\n\n".join(report))
