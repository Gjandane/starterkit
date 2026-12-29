"""Browser-facing trial form and immutable feedback, using the public command.
Covers: skills/engineering/prototype/trial.py skills/engineering/prototype/feedback.html
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from uuid import UUID, uuid4


TRIAL = Path(__file__).resolve().parents[1] / "skills/engineering/prototype/trial.py"


class Trial(unittest.TestCase):
    def start(self, *labels):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.folder = Path(scratch.name)
        demo = self.folder / "v2.html"
        demo.write_text("<button>Save</button>", encoding="utf-8")
        (self.folder / "ideas.md").write_text("## Focus\n", encoding="utf-8")
        server = subprocess.Popen([sys.executable, str(TRIAL), str(demo), *labels],
                                  stdout=subprocess.PIPE, text=True, cwd=self.folder)
        self.addCleanup(server.stdout.close)
        self.addCleanup(server.wait, timeout=5)
        self.addCleanup(server.terminate)
        self.url = server.stdout.readline().strip()
        self.assertTrue(self.url.startswith("http://127.0.0.1:"), self.url or server.poll())
        self.origin = "http://" + urlsplit(self.url).netloc
        with urlopen(self.url, timeout=5) as response:
            return response.read().decode()

    def post(self, payload, origin=None):
        data = json.dumps(payload).encode()
        headers = {"Content-Type": "application/json", "Origin": origin or self.origin}
        with urlopen(Request(self.url, data, headers), timeout=5) as response:
            return json.load(response)

    def submit(self, action, choice, comment, origin=None):
        receipt = self.post(dict(action=action, choice=choice, comment=comment), origin)
        ident = str(UUID(receipt["id"]))
        saved = self.folder / "feedback" / (ident + ".json")
        return json.loads(saved.read_text(encoding="utf-8"))

    def test_retry_preserves_receipt_order_and_fresh_picks_append(self):
        self.start("1 Label", "2 Message")
        record = self.folder / "ideas.md"
        record.write_text("## Focus\nQueue: none\n", encoding="utf-8")
        first = dict(id=str(uuid4()), version="v2", action="pick", choice="B",
                     ideaRefs={"A": "1 Label", "B": "2 Message"}, comment=" \t雪\n  ")
        self.assertEqual(self.post(first), first)
        later = dict(first, id=str(uuid4()), choice="A")
        self.post(later)
        before = record.read_bytes()
        self.assertEqual(self.post(first), first)
        self.assertEqual(record.read_bytes(), before)
        fresh = dict(first, id=str(uuid4()))
        self.post(fresh)
        history = record.read_text(encoding="utf-8")
        self.assertLess(history.index(first["id"]), history.index(later["id"]))
        self.assertLess(history.index(later["id"]), history.index(fresh["id"]))
        self.assertEqual(len(list((self.folder / "feedback").glob("*.json"))), 3)

    def test_applied_id_survives_a_rewritten_record(self):
        self.start("1 Label", "2 Message")
        saved = self.submit("pick", "B", " Hello ")
        record = self.folder / "ideas.md"
        prior = (f"## Focus\n- Feedback applied: {saved['id']} "
                 f"[B](./feedback/{saved['id']}.json)\nNow: A\n")
        record.write_text(prior, encoding="utf-8")
        self.assertEqual(self.post(saved), saved)
        result = subprocess.run([sys.executable, str(TRIAL), "v2.html", "1 Label", "2 Message",
                                 "--recover", "-"], cwd=self.folder, text=True, check=True,
                                input=json.dumps(saved), capture_output=True)
        self.assertEqual(json.loads(result.stdout), saved)
        self.assertIn(f"Already applied: {saved['id']}", result.stderr)
        self.assertEqual(record.read_text(encoding="utf-8"), prior)

    def test_broken_applied_link_cannot_confirm_recovery(self):
        self.start("1 Label")
        saved = self.submit("pick", "A", " Keep ")
        record = self.folder / "ideas.md"
        prior = f"## Focus\n- Feedback applied: {saved['id']} [pick A](missing.json)\n"
        record.write_text(prior, encoding="utf-8")
        with self.assertRaises(HTTPError):
            self.post(saved)
        self.assertEqual(record.read_text(encoding="utf-8"), prior)
        wrong = prior.replace("missing.json", f"feedback/{saved['id']}.json").replace("pick A", "pick B")
        record.write_text(wrong, encoding="utf-8")
        with self.assertRaises(HTTPError):
            self.post(saved)

    def test_feedback_and_pick_are_separate_originals(self):
        page = self.start("1 Permanent label", "2 Message")
        self.assertIn("Save feedback", page)
        comment = '  “Missed it”\nagain. 👀   '
        first = self.submit("feedback", None, comment)
        second = self.submit("pick", "B", comment)
        self.assertNotEqual(first["id"], second["id"])
        for saved, action, choice in [(first, "feedback", None), (second, "pick", "B")]:
            self.assertEqual(saved, dict(id=saved["id"], version="v2", action=action,
                             ideaRefs={"A": "1 Permanent label", "B": "2 Message"},
                             choice=choice, comment=comment))
        self.assertEqual(len(list((self.folder / "feedback").glob("*.json"))), 2)

    def test_stale_page_holds_feedback_for_verified_log(self):
        self.start("1 Label", "2 Message")
        record = self.folder / "ideas.md"
        before = "- [picked] Message: Ref: 2. Interview log: [save](./interview-log.md)\n"
        record.write_text(before, encoding="utf-8")
        payload = dict(id=str(uuid4()), version="v2", action="pick", choice="A",
                       ideaRefs={"A": "1 Label", "B": "2 Message"}, comment=" switch ")
        with self.assertRaises(HTTPError):
            self.post(payload)
        self.assertEqual(record.read_text(encoding="utf-8"), before)
        saved = self.folder / "feedback" / (payload["id"] + ".json")
        self.assertEqual(json.loads(saved.read_bytes()), payload)
        independent = dict(payload, id=str(uuid4()), action="feedback", comment=" Only A ")
        self.assertEqual(self.post(independent), independent)
        with record.open("a", encoding="utf-8") as output:
            output.write(f"- Feedback applied: {independent['id']} [pick A](missing.json)\n")
        with self.assertRaises(HTTPError):
            self.post(independent)

    def test_legacy_relative_command_finds_parent_record(self):
        self.start("1 Label")
        demo = self.folder / "trial"
        demo.mkdir()
        (self.folder / "v2.html").rename(demo / "v2.html")
        payload = dict(id=str(uuid4()), version="v2", action="feedback", choice=None,
                       ideaRefs={"A": "1 Label"}, comment=" x ")
        result = subprocess.run([sys.executable, str(TRIAL), "v2.html", "1 Label", "--recover", "-"],
                                input=json.dumps(payload), capture_output=True, cwd=demo,
                                text=True, timeout=5)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(payload["id"], (self.folder / "ideas.md").read_text())

    def test_log_retry_after_each_failed_write_and_chat_recovery(self):
        self.start("--record", "interview-log.md", "1 Label")
        log = self.folder / "interview-log.md"
        payload = dict(id=str(uuid4()), version="v2", ideaRefs={"A": "1 Label"},
                       action="feedback", choice=None, comment="  a\nb\t  ")
        folder = self.folder / "feedback"
        folder.touch()
        with self.assertRaises(HTTPError):
            self.post(payload)
        folder.unlink()
        with self.assertRaises(HTTPError):
            self.post(payload)
        saved = folder / (payload["id"] + ".json")
        self.assertEqual(json.loads(saved.read_bytes()), payload)
        original = saved.stat().st_mtime_ns
        log.write_text("Status: open\n## Facts found\n", encoding="utf-8")
        cmd = [sys.executable, str(TRIAL), str(self.folder / "v2.html"), "1 Label",
               "--record", str(log), "--recover", "-"]
        for _ in range(2):
            result = subprocess.run(cmd, input=json.dumps(payload), capture_output=True,
                                    text=True, timeout=5, check=True)
            self.assertEqual(json.loads(result.stdout), payload)
        self.assertEqual(self.post(payload), payload)
        self.assertEqual(saved.stat().st_mtime_ns, original)
        self.assertEqual(log.read_text().count("Feedback received:"), 1)
        self.assertNotIn(payload["id"], (self.folder / "ideas.md").read_text())
        for change in ({"comment": "edit"}, {"version": "v1"}, {"ideaRefs": {}}, {"id": "../bad"}):
            with self.assertRaises(HTTPError) as error:
                self.post(dict(payload, **change))
            self.assertEqual(error.exception.code, 400)
        self.assertEqual(json.loads(saved.read_bytes()), payload)

    def test_simulations_can_be_corrected_or_confirmed_but_never_picked(self):
        page = self.start("--simulate", "Caret jumps", "Key lost")
        self.assertIn("Neither", page)
        correction = self.submit("feedback", "Neither", "It selects the whole phone")
        self.assertEqual(correction["choice"], "Neither")
        self.assertEqual(correction["ideaRefs"], {})
        self.assertEqual(correction["simulations"]["B"], "Key lost")
        self.assertEqual(self.submit("confirm", "B", "")["action"], "confirm")
        for action, choice in [("confirm", "Neither"), ("pick", "B")]:
            with self.assertRaises(HTTPError) as error:
                self.submit(action, choice, "")
            self.assertEqual(error.exception.code, 400)

    def test_postponing_and_skipping_are_explicit_and_do_not_pick(self):
        self.start("1 Current", "2 Message", "3 Label", "4 Chime")
        self.assertFalse((self.folder / "feedback").exists())
        for action in ("postpone", "skip"):
            saved = self.submit(action, "D", "")
            self.assertEqual(saved["action"], action)
            self.assertEqual(saved["ideaRefs"]["D"], "4 Chime")
        with self.assertRaises(HTTPError) as error:
            self.submit("pick", "D", "", origin="https://example.com")
        self.assertEqual(error.exception.code, 403)
        self.assertEqual(len(list((self.folder / "feedback").glob("*.json"))), 2)

    def test_large_round_preserves_every_literal_label(self):
        labels = [f"{n} Example" for n in range(1, 27)] + ["27 Show {{demo}}"]
        self.assertIn("27 Show {{demo}}", self.start(*labels))
        self.assertEqual(self.submit("pick", "AA", "")["ideaRefs"]["AA"], "27 Show {{demo}}")


if __name__ == "__main__":
    unittest.main()
