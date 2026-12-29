"""What the fake claude does in test_autopilot_triage.py, which names this file in FAKE_MORE. A session that triages answers with
triage.json beside the recorded calls: what it says of each Issue, by its file's name. It says nothing of any other Issue. `ran` holds the commands that it
ran, each with its output, which its stream then shows, and `does` commands that it runs indeed. With `limit` there it hits the usage limit, with `breaks` it fails, and with `waits` it first waits for the file `go`.
A value that is a list is what it says each time it is asked, the last one from then on. The Rundown's session hits it while the file `rundown.limit` is there, and waits while `rundown.waits` is. Any other session is left to fake_needs.py."""
import json
import re
import runpy
import subprocess
import time
from pathlib import Path


def act(fake):
    if fake.prompt.startswith("/starterkit:rundown") and fake.calls.with_name("rundown.limit").exists():
        fake.cut_off(minutes=120)
    while fake.prompt.startswith("/starterkit:rundown") and fake.calls.with_name("rundown.waits").exists():
        fake.say({"type": "system", "subtype": "status"})
        time.sleep(0.2)
    if "reviews" not in json.loads(fake.option("--json-schema") or "{}").get("properties", {}):
        return runpy.run_path(str(Path(__file__).with_name("fake_needs.py")))["act"](fake)
    stored = fake.calls.with_name("triage.json")
    here = json.dumps(Path.cwd().as_posix())[1:-1]  # for a path from the root of the disk
    known = json.loads(stored.read_text(encoding="utf-8").replace("{here}", here)) if stored.exists() else {}
    if known.pop("limit", False):
        fake.cut_off(minutes=120)
    if known.pop("breaks", False):
        raise SystemExit(1)
    while known.get("waits") and not fake.calls.with_name("go").exists():
        fake.say({"type": "system", "subtype": "status"})
        time.sleep(0.2)
    for path, text in known.pop("writes", {}).items():  # what a check leaves in the folder that the session works in
        Path(path).write_text(text, encoding="utf-8")
    for command in known.pop("does", []):  # what it does there, for real
        subprocess.run(command, check=True, capture_output=True)
    for n, (command, output) in enumerate(known.pop("ran", {}).items()):
        fake.say({"type": "assistant", "message": {"model": "fake", "content": [{"type": "tool_use", "id": f"r{n}", "name": "Bash", "input": {"command": command}}]}})
        fake.say({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"r{n}", "content": output}]}})
    reviews = []
    for path, stem in re.findall(r"^- `([^`]*/issues/([^`/]+)\.md)`", fake.prompt, re.M):
        said = known.get(stem)
        if isinstance(said, list):
            before = sum(1 for n in range(9) if fake.calls.with_name(f"{stem} {n}.once").exists())
            fake.once(f"{stem} {before}")
            said = said[min(before, len(said) - 1)]
        if said == "limit":
            fake.cut_off(minutes=120)
        if said:
            reviews.append({"issue": path, **said})
    fake.end(data={"reviews": reviews})
