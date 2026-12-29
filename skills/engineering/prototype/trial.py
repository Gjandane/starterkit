"""Serve one offline trial and save original submissions beside it."""
import argparse
import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import string
import sys
from tempfile import NamedTemporaryFile
from urllib.parse import quote, unquote
from uuid import UUID, uuid4


def letter(number):
    result = ""
    while number:
        number, index = divmod(number - 1, 26)
        result = string.ascii_uppercase[index] + result
    return result


def submission(data, metadata, decision):
    """Bind both pasted answers and browser posts to the original page."""
    action, choice, comment = data["action"], data["choice"], data["comment"]
    refs = metadata.get("simulations", metadata["ideaRefs"])
    optional = (None, "Neither") if "simulations" in metadata else (None,)
    if not isinstance(comment, str) or action not in (decision, "feedback", "skip", "postpone"):
        raise ValueError("Invalid feedback")
    if choice not in refs and (action == decision or choice not in optional):
        raise ValueError("Invalid choice")
    # Older pages send only these three fields.
    if set(data) == {"action", "choice", "comment"}:
        return dict(id=str(uuid4()), **metadata, **data)
    ident = data["id"]
    if not isinstance(ident, str) or str(UUID(ident)) != ident:
        raise ValueError("Invalid submission ID")
    expected = dict(id=ident, **metadata, action=action, choice=choice, comment=comment)
    if data != expected:
        raise ValueError("Check the original version and labels")
    return expected


def handed_off(lines, receipt):
    """An older page can still point to the map after its trial entered Interview."""
    refs = receipt["ideaRefs"]
    if not refs:
        return False
    labels = refs.values()
    if receipt["action"] != "pick" and receipt["choice"] in refs:
        labels = [refs[receipt["choice"]]]
    numbers = {label.split()[0] for label in labels if label.strip()}
    for row in lines:
        match = re.search(r": Ref:\s*(\d+)\b", row)
        legacy = not match and any(label.partition(" ")[2] and label.partition(" ")[2] in row for label in labels)
        if ((match and match[1] in numbers) or legacy) and "Interview log:" in row:
            return True
    return False


def verify_owner(folder, record, lines, receipt):
    # The original page can outlive a move to another group.
    maps = {parent / "ideas.md" for parent in (folder.parent, folder.parent.parent)}
    if record.name == "ideas.md":
        maps.add(record)
    else:
        for row in lines:
            for url in re.findall(r"\]\(([^)#]*ideas\.md)(?:#[^)]*)?\)", row):
                linked = (record.parent / unquote(url)).resolve()
                if not linked.is_file():
                    raise ValueError("Check missing linked ideas map")
                maps.add(linked)
    for path in maps:
        if not path.is_file():
            continue
        rows = lines if path.resolve() == record.resolve() else path.read_text(encoding="utf-8-sig").splitlines()
        for row in rows:
            if ("[interviewed]" in row and "Interview log:" not in row
                    and handed_off([row + " Interview log:"], receipt)):
                raise ValueError("Check missing Interview log link")
            if "Interview log:" not in row:
                continue
            simulation = not receipt["ideaRefs"] and folder.parent.name + "/" in row
            if not simulation and not handed_off([row], receipt):
                continue
            link = re.search(r"Interview log:\s*\[[^]]*\]\(([^)#]+)", row)
            if link:
                group = re.search(r"Interview log:\s*\[([^]]+)\]", row)[1]
                section = re.search(r"(?ms)^### " + re.escape(group) + r"[ \t]*\n(.*?)(?=^## |\Z)", "\n".join(rows))
                if section:
                    efforts = re.findall(r"Interview effort:\s*\[[^]]*\]\(([^)#]+)", section[1].split("\n### ", 1)[0])
                    if len(efforts) != 1 or (path.parent / unquote(efforts[0])).resolve() != record.parent.resolve():
                        raise ValueError("Conflicting Interview effort for " + group)
            if not link or (path.parent / unquote(link[1])).resolve() != record.resolve():
                raise ValueError("Resume with the owning Interview log")


def save_feedback(folder, record, receipt):
    """Verify the original before recording it. A retry may find either write complete."""
    folder.mkdir(exist_ok=True)
    ident = receipt["id"]
    path = folder / (ident + ".json")
    if not path.exists():
        # Publish only complete files. A racing recovery cannot overwrite the winner.
        with NamedTemporaryFile(dir=folder, delete=False) as temp:
            pending = Path(temp.name)
        try:
            pending.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
            if os.name == "nt":
                pending.rename(path)  # Windows refuses an existing destination.
            else:
                os.link(pending, path)
        except FileExistsError:
            pass
        finally:
            pending.unlink(missing_ok=True)
    if json.loads(path.read_text(encoding="utf-8")) != receipt:
        raise ValueError("Submission ID already used for different feedback")

    link = quote(Path(os.path.relpath(path, record.parent)).as_posix())
    label = receipt["action"] + (" " + receipt["choice"] if receipt["choice"] else "")
    line = f"- Feedback received: {ident} [{label}](<{link}>)"
    # Serialize the check and append across the server, other versions and chat.
    with record.open("r+b") as output:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(output.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(output, fcntl.LOCK_EX)
        lines = output.read().decode("utf-8-sig").splitlines()
        verify_owner(folder, record, lines, receipt)
        markers = (f"- Feedback applied: {ident}", f"- Feedback received: {ident}")
        links = {f"({link})", f"(<{link}>)", f"(./{link})", f"(<./{link}>)"}
        labels = {label}
        if receipt["action"] == "pick":
            labels.add(receipt["choice"])
        states = set()
        for row in lines:
            row = row.strip()
            if row.startswith(markers):
                prefix, _, entry = row.partition(" [")
                caption, _, target = entry.partition("]")
                if prefix not in markers or caption not in labels or target not in links:
                    raise ValueError("Check the action and feedback link for this submission")
                states.add(prefix)
        if states:
            return markers[0] in states
        output.seek(0, os.SEEK_END)
        output.write(("\n" + line + "\n").encode("utf-8"))
    if line not in record.read_text(encoding="utf-8").splitlines():
        raise OSError("Feedback record update failed")
    return False


def run(demo, labels, simulate, record, recover):
    refs = {letter(i): label for i, label in enumerate(labels, 1)}
    metadata = dict(version=demo.stem, ideaRefs={} if simulate else refs)
    if simulate:
        metadata["simulations"] = refs
    folder = demo.parent / "feedback"
    decision = "confirm" if simulate else "pick"
    if recover:
        data = json.load(sys.stdin) if recover == "-" else json.loads(Path(recover).read_bytes())
        if "id" not in data:
            raise ValueError("Missing original submission ID")
        receipt = submission(data, metadata, decision)
        if save_feedback(folder, record, receipt):
            print(f"Already applied: {receipt['id']}. Ignore this replay. Keep later picks.", file=sys.stderr)
        print(json.dumps(receipt))
        return
    template = Path(__file__).with_name("feedback.html").read_text(encoding="utf-8")
    options = "".join(f'<option value="{key}">{key} · {html.escape(label)}</option>'
                      for key, label in refs.items())
    page = string.Template(template).substitute(
        decision=decision, kind="Simulation" if simulate else "Interactive trial",
        neither='<option>Neither</option>' if simulate else "",
        version=html.escape(demo.stem), options=options,
        metadata=html.escape(json.dumps(metadata)),
        demo=html.escape(demo.read_text(encoding="utf-8")))
    route = "/" + secrets.token_urlsafe(24)

    class Trial(BaseHTTPRequestHandler):
        def valid(self):
            return self.headers.get("Host") == address and self.path == route

        def send(self, content_type, body):
            data = body.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", content_type + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "same-origin")
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; script-src 'unsafe-inline'; "
                             "style-src 'unsafe-inline'; frame-src 'self'; img-src data:; "
                             "connect-src 'self'; frame-ancestors 'none'; form-action 'none'")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if not self.valid():
                return self.send_error(404)
            self.send("text/html", page)

        def do_POST(self):
            if not self.valid() or self.headers.get("Origin") != "http://" + address:
                return self.send_error(403)
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 1048576 or self.headers.get_content_type() != "application/json":
                    return self.send_error(400)
                data = json.loads(self.rfile.read(size))
                receipt = submission(data, metadata, decision)
                save_feedback(folder, record, receipt)
            except (ValueError, KeyError, TypeError):
                return self.send_error(400)
            except OSError:
                return self.send_error(500)
            self.send("application/json", json.dumps(receipt))

    with ThreadingHTTPServer(("127.0.0.1", 0), Trial) as server:
        address = f"127.0.0.1:{server.server_port}"
        print(f"http://{address}{route}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("demo", type=Path, help="Versioned, self-contained HTML file")
    parser.add_argument("labels", nargs="+", help="Number and name of each idea in letter order")
    parser.add_argument("--simulate", action="store_true", help="Confirm a reported experience only")
    parser.add_argument("--record", type=Path, help="Active ideas.md or interview-log.md")
    parser.add_argument("--recover", metavar="JSON", help="Retry a copied answer from a file or - for stdin")
    args = parser.parse_intermixed_args()
    args.demo = args.demo.absolute()
    if not args.record:
        candidates = [parent / name for parent in (args.demo.parent, args.demo.parent.parent)
                      for name in ("ideas.md", "interview-log.md") if (parent / name).is_file()]
        if len(candidates) != 1:
            parser.error("Specify the active --record")
        args.record = candidates[0]
    if args.record.name not in ("ideas.md", "interview-log.md"):
        parser.error("Expected ideas.md or interview-log.md")
    try:
        run(**vars(args))
    except (OSError, KeyError, ValueError, TypeError) as error:
        parser.error(f"Not saved: {error}")
