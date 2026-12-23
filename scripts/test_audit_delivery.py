"""Run with python scripts/test_audit_delivery.py
Covers: skills/engineering/wayfinder/STAKEHOLDER-AUDIT.md skills/engineering/wayfinder/check_audit.py skills/productivity/interview/SKILL.md skills/engineering/wayfinder/SKILL.md skills/engineering/to-spec/SKILL.md skills/engineering/to-tickets/SKILL.md skills/engineering/prototype/SKILL.md skills/engineering/builder/SKILL.md skills/engineering/builder-spec/SKILL.md skills/engineering/code-review/SKILL.md skills/productivity/handoff/SKILL.md skills/engineering/rundown/SKILL.md skills/engineering/ship/SKILL.md skills/engineering/guide/SKILL.md
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILLS = Path(__file__).resolve().parents[1] / "skills"
GUIDE = SKILLS / "engineering/wayfinder/STAKEHOLDER-AUDIT.md"
CHECK = GUIDE.with_name("check_audit.py")


class AuditDelivery(unittest.TestCase):
    def test_routes(self):
        for skill in ["productivity/interview","engineering/wayfinder","engineering/to-spec","engineering/to-tickets","engineering/prototype","engineering/builder","engineering/builder-spec","engineering/code-review","productivity/handoff","engineering/rundown","engineering/ship","engineering/guide"]:
            path = SKILLS / skill / "SKILL.md"
            line, = [s for s in path.read_text(encoding="utf-8").splitlines()
                     if "STAKEHOLDER-AUDIT.md#" in s]
            link, title = line.split("](")[1].split(")")[0].split("#")
            self.assertEqual((path.parent / link).resolve(), GUIDE)
            self.assertIn("## " + title.capitalize() + "\n", GUIDE.read_text(encoding="utf-8"))

    def test_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            def run(*args, ok=True):
                result = subprocess.run([sys.executable, "-I", str(CHECK), *args],
                                        cwd=tmp, text=True, capture_output=True)
                self.assertEqual(result.returncode == 0, ok, result.stderr + result.stdout)
                return result.stdout + result.stderr

            root = Path(tmp)
            deck = root / "briefing slides"
            deck.write_bytes(b"v1")
            (root / "report").write_bytes(b"v1")
            record = root / "record.json"
            bundle = json.loads(run("fingerprint", "report", deck.name))
            self.assertEqual(bundle, json.loads(run("fingerprint", deck.name, "report")))
            run("fingerprint", "report", "./report", ok=False)
            def save():
                record.write_text(json.dumps(bundle), encoding="utf-8")

            save()
            self.assertIn("executive", run("draft", record.name, ok=False))
            for role in ("executive", "operations", "auditor", "technical", "privacy", "approval"):
                if role == "technical":
                    run("draft", record.name)
                    self.assertNotIn("human", run("status", record.name))
                    self.assertIn("privacy", run("release", record.name, ok=False))
                (root / role).write_bytes(b"test evidence")
                bundle["reviews"][role] = {"bundle": bundle["bundle"], "evidence": role}
                save()
            run("release", record.name)
            for role in tuple(bundle["reviews"]):
                with self.subTest(missing=role):
                    receipt = bundle["reviews"].pop(role)
                    save()
                    self.assertIn(role, run("release", record.name, ok=False))
                    bundle["reviews"][role] = receipt
            bundle["reviews"]["privacy"]["evidence"] = "report"
            save()
            self.assertIn("privacy", run("release", record.name, ok=False))
            bundle["reviews"]["privacy"]["evidence"] = "privacy"
            bundle["reviews"]["approval"]["bundle"] = "older"
            save()
            self.assertIn("approval", run("release", record.name, ok=False))
            deck.write_bytes(b"v2")
            self.assertIn(deck.name, run("status", record.name, ok=False))


if __name__ == "__main__":
    unittest.main()
