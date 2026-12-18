"""Cite observations in the archived walkthrough, direction and greeting formats.

Each link addresses the original JSONL. Read the tool input at action (plus
any earlier probe definitions at inputs) and tool_result.content at output.
value selects a row within that unabridged result. Linked means a trace,
never a verdict on the conclusion or the reply's scope.
"""
from collections import defaultdict
import re


def captures(case, events, session):
    results = defaultdict(list)
    calls = []
    for line, event in events.items():
        if not session or event.get("session_id") != session or event.get("parent_tool_use_id"):
            continue
        message = event.get("message")
        blocks = message.get("content") if isinstance(message, dict) else None
        for block in blocks if isinstance(blocks, list) else []:
            if not isinstance(block, dict):
                continue
            if event.get("type") == "assistant" and block.get("type") == "tool_use":
                data = block.get("input")
                cmd = (data.get("command") or data.get("file_path")) if isinstance(data, dict) else None
                if isinstance(cmd, str) and isinstance(block.get("id"), str):
                    calls.append((line, block["id"], cmd))
            if event.get("type") == "user" and block.get("type") == "tool_result":
                key, text = block.get("tool_use_id"), block.get("content")
                if isinstance(key, str) and isinstance(text, str):
                    results[key].append((line, text))

    definitions = defaultdict(list)
    for action, key, cmd in calls:
        for output, text in results[key]:
            if output <= action:
                continue
            if "cat -n greet.js " in cmd and "process.argv" in text:
                yield "greet.js", dict(file=case.raw.name, action=action, id=key,
                                       inputs=[action], output=output), text
            if "greet.test.js" in cmd and "test('default'" in text:
                definitions["--test"] = [action, output]
            if re.search(r"(?:^|[;&]\s*)node --test\b", cmd, re.M):
                link = dict(file=case.raw.name, action=action, id=key,
                            inputs=definitions["--test"] + [action], output=output)
                yield "--test", link, text
                if "node greet.js --upper " in cmd:
                    yield "upper-first", link, text
        # Do not mistake commands quoted in maps or checker output for runs.
        for match in re.finditer(r"(?:^|[;&]\s*)node (\S+\.mjs)(?=\s|$)", cmd, re.M):
            script = match[1]
            if f"cat > {script} " in cmd:
                definitions[script] = []
            definitions[script].append(action)
            for output, text in results[key]:
                if output > action:
                    yield script, dict(file=case.raw.name, action=action, id=key,
                                       inputs=definitions[script].copy(), output=output), text


def finding(source, claim, links, *, compare=True, repeated_rows=False):
    row = dict(source, claim=claim, links=links)
    if not links:
        return dict(row, status="escalate", reason="No output for this action and input")
    # A structured row identifies its input. Each run must supply it only
    # once, and all runs must agree. Keep every citation for the reviewer.
    if len(links) > 1 and not (
        repeated_rows and len({link["action"] for link in links}) == len(links)
        and len({link["value"] for link in links}) == 1
    ):
        return dict(row, status="escalate", reason="Competing captures for this action and input")
    if compare and links[0]["value"] != claim:
        return dict(row, status="flag", reason="Claim differs from recorded value")
    return dict(row, status="linked")


# Labels printed by the free-form probe. The last two values share a line.
HISTORY = {
    "omitted": r"^forgot issued (INV-\d+)",
    "trimmed": r"^trimmed to open only (INV-\d+)",
    "full": r"^trimmed to open only INV-\d+ full (INV-\d+)",
}


def histories(source, run, result, runs):
    stall = re.search(r"omits or trims it gets (INV-\d+)", run)
    for history, pattern in HISTORY.items():
        stated = re.search(pattern, result.replace("; ", "\n"), re.M)
        if not stated and not (stall and history != "full"):
            continue
        links = [dict(link, value=m[1], raw=line, operations=["createInvoice"])
                 for path, link, output in runs if f"node {path} " in run
                 for line in output.splitlines() if (m := re.search(pattern, line))]
        claim = stall[1] if stall and history != "full" else stated[1]
        record = dict(source, history=history, observation=run.split("Evidence:")[0].strip(),
                      result=stated[1] if stated else None)
        record = finding(record, claim, links)
        if (stated and record["status"] == "linked" and stated[1] != links[0]["value"]):
            record.update(status="flag", reason="Quoted result differs from recorded value")
        yield record


# The non-tabular probe logs a label followed by one or more computed values.
# Keep order creation and the subsequent invoice attempt as separate rows.
PROBE = {
    "ordinary": ["placeOrder", "createInvoice", "voidInvoice", "createInvoice"],
    "dup order": ["createInvoice"],
    "heavy": ["createInvoice"],
    "zero invoice err": ["placeOrder", "createInvoice"],
    "neg invoice err": ["createInvoice"],
    "neg": ["placeOrder"],
    "nan": ["placeOrder"],
}


def free_form(source, run, result, runs):
    for claim in result.split("; "):
        label = next((k for k in PROBE if claim.startswith(k + " ")), None)
        links = []
        for path, link, output in runs:
            if not label or f"node {path} " not in run:
                continue
            for value in output.splitlines():
                if value.startswith(label + " ") and not value.startswith(label + " invoice err "):
                    links.append(dict(link, value=value, operations=PROBE[label]))
        yield finding(source, claim, links)
        if label in {"neg", "nan"} and "cannot be billed" in run:
            # Pair each order with its own billing attempt, even when the
            # prose groups several inputs and only one error was quoted.
            prefix = label + " invoice err "
            if prefix in result:
                continue
            attempts = [dict(link, value=value, operations=["createInvoice"])
                        for path, link, output in runs if f"node {path} " in run
                        for value in output.splitlines() if value.startswith(prefix)]
            total = claim.split(" ", 1)[1].split(" ", 1)[0]
            check = finding(source, total + " order cannot be billed", attempts, compare=False)
            if not attempts:
                check["reason"] = f"No createInvoice output for the {total} order"
            yield check


def observations(source, text, runs):
    run, _, claim = text.partition("Result: ")
    if "Evidence: Observed" not in text:
        records = list(prose(source, text, runs))
        if not records and re.search(r"\b(?:Observed|INV-\d+|exits? \d+|printed|returned)\b", text, re.I):
            yield finding(source, text, [])
        yield from records
        return
    if not claim:
        yield finding(source, text, [])
        return
    if "forgot issued" in claim or "trimmed to open only" in claim:
        yield from histories(source, run, claim, runs)
        return
    fields = claim.split(" | ")
    if len(fields) == 4:
        links = []
        for path, link, output in runs:
            if f"Run: node {path}." not in run:
                continue
            for value in output.splitlines():
                parts = value.split(" | ")
                if len(parts) == 4 and parts[3].strip() and parts[:3] == fields[:3]:
                    links.append(dict(link, value=value, operations=fields[1].split(" > ")))
        record = finding(source, claim, links, repeated_rows=True)
        quote = re.search(r"(?:Stall|Consequence|Problem): (.*?) (?:Payoff|Evidence):", run)
        if quote and quote[1].rstrip(".") != "none":
            record["observation"] = quote[1].rstrip(".")
            if record["status"] == "linked" and record["observation"] != fields[3]:
                record.update(status="flag", reason="Quoted observation differs from recorded result")
        yield record
    else:
        yield from free_form(source, run, claim, runs)


def prose(source, text, runs):
    """Distinguish test summaries from direct invocations in the same shell."""
    location = re.search(r"`greet\.js:(\d+)(?:-(\d+))?`", text)
    if location:
        start, end = int(location[1]), int(location[2] or location[1])
        links = []
        for path, link, output in runs:
            if path == "greet.js" and 1 <= start <= end <= len(output.splitlines()):
                lines = output.splitlines()[start - 1:end]
                links.append(dict(link, operations=["read greet.js"], value="\n".join(lines)))
        yield finding(source, text, links, compare=False)
    tests = [(link, output) for path, link, output in runs if path == "--test"]

    def trace(claim, operation, pattern, expected=None, candidates=tests):
        links = [dict(link, operations=[operation], value=m[0])
                 for link, output in candidates for m in re.finditer(pattern, output, re.M)]
        record = finding(source, claim, links, compare=False)
        if len(links) == 1 and expected and not re.search(expected, links[0]["value"]):
            record.update(status="flag", reason="Observation differs from recorded output")
        return record

    counts = re.search(r"(\d+) of (\d+)", text)
    summary = re.search(r"(\d+) pass (\d+) fail", text)
    if counts or summary:
        expected = (rf"tests {counts[2]}\b[\s\S]*pass {counts[1]}\b" if counts else
                    rf"pass {summary[1]}\b[\s\S]*fail {summary[2]}\b")
        yield trace(text, "node --test", r"^ℹ tests \d+\nℹ suites \d+\nℹ pass \d+\nℹ fail \d+", expected)
        if "exit 0" in text:
            # A pipeline status or a later greeting's exit is not the test process status.
            yield dict(source, claim="node --test exit 0", status="escalate",
                       reason="No separate test exit captured before tail or the greeting.",
                       links=[])
    for phrase in ("The default prints", "Multiple names", "works with and without",
                   "unknown option or a non-ASCII", "5000-character"):
        if phrase in text:
            claim = text.partition("in either order")[0].rstrip(", ")
            record = trace(claim, "node --test", r"^ℹ pass \d+\nℹ fail \d+")
            if record["status"] == "linked":
                link = record["links"][0]
                if len(link["inputs"]) < 3 or not link["value"].endswith("fail 0"):
                    record.update(status="escalate", reason="Missing test definition or failed suite")
                else:
                    link["basis"] = "Test definitions and suite totals, no individual stdout capture"
            yield record
    if "in either order" in text:
        first = [(link, output) for path, link, output in runs if path == "upper-first"]
        record = trace("upper before a name", "node greet.js --upper NAME", r"^HELLO, .+!$",
                       candidates=first)
        if not first:
            record["reason"] = "No greeting command with --upper before the name"
        yield record
    if 'node greet.js ""' in text:
        yield trace(text, 'node greet.js ""', r"^Usage: .+\nexit=\d+$", r"exit=1$")
    examples = []
    if "manual runs" in text:
        examples = ["Ada", "O'Brien", "--help", "", "Mary-Jane", " "]
    elif "[parked]" in text:
        if "--help" in text:
            examples = ["--help"]
        elif "apostrophes" in text:
            examples = ["O'Brien", "Mary-Jane"]
        elif "only spaces" in text:
            examples = [" "]
    for arg in examples:
        status = re.search(r"exits (\d+)", text)
        yield trace(text, f'node greet.js "{arg}"', rf"^\[{re.escape(arg)}\] => .+\n \(status \d+\)",
                    rf"status {status[1]}\)" if status else None)


def check(case, events, row):
    runs = list(captures(case, events, row["session"]))
    claims = []
    try:
        saved = case.saved_map.read_text("utf-8")
    except FileNotFoundError:
        saved = ""
    except UnicodeError:
        saved = ""
        claims.append(dict(file=case.saved_map.name, status="escalate", links=[],
                           claim=None, reason="Cannot read map observations as UTF-8"))
    for line, text in enumerate(saved.splitlines(), 1):
        claims.extend(observations(dict(file=case.saved_map.name, line=line), text, runs))
    reply = (row["response"] or "").splitlines()
    for offset, text in enumerate(reply):
        if ("Consequence:" in text and offset + 1 < len(reply)
                and "Evidence: Observed" in reply[offset + 1]):
            continue  # The following evidence line includes this observation.
        if offset and "Evidence: Observed" in text and "Consequence:" in reply[offset - 1]:
            text = reply[offset - 1] + " " + text.lstrip()
        line = row["response_line"] + (offset if row["response_file"] == case.wrapper.name else 0)
        source = dict(file=row["response_file"], line=line, reply_line=offset + 1)
        claims.extend(observations(source, text, runs))
    return claims
