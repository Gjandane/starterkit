"""What the fake claude does in test_needs.py, which names this file in FAKE_MORE. A session that reads what Issues need answers with
findings.json beside the recorded calls: the needs and doubts by Issue, null for an Issue that it leaves out. Any other Issue needs nothing.
With `waits` there it first waits for the file `go`, and with `limit` it hits the usage limit."""
import json
import re
import time


def act(fake):
    if "issues" not in json.loads(fake.option("--json-schema") or "{}").get("properties", {}):
        return
    stored = fake.calls.with_name("findings.json")
    known = json.loads(stored.read_text(encoding="utf-8")) if stored.exists() else {}
    if known.pop("limit", False):
        fake.cut_off(minutes=120)
    while known.get("waits") and not fake.calls.with_name("go").exists():
        fake.say({"type": "system", "subtype": "status"})
        time.sleep(0.2)
    known.pop("waits", None)
    asked = re.findall(r"^- `([^`]*/issues/([^`/]+)\.md)`$", fake.prompt, re.M)
    found = {path: known.get(stem, {"needs": [], "doubts": []}) for path, stem in asked}
    fake.end(data={"issues": [{"issue": path, **what} for path, what in found.items() if what is not None]})
