"""Offline checks for resumed Codex chats.
Covers: skills/engineering/retro/sessions.py skills/engineering/retro/SKILL.md
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/engineering/retro/sessions.py"
CHAT = "aaaaaaaa-1111-4111-8111-111111111111"
OTHER = "bbbbbbbb-2222-4222-8222-222222222222"


class Records(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)

    def command(self, *args):
        return subprocess.run([sys.executable, "-I", str(SCRIPT), *map(str, args)],
                              env=dict(os.environ, CODEX_HOME=str(self.home)), capture_output=True, text=True, encoding="utf-8")

    def record(self, store, name, chat):
        path = self.home / store / f"rollout-{name}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"type": "session_meta", "payload": {"id": chat}}) + "\n" +
                        json.dumps({"type": "message", "text": CHAT}) + "\n", encoding="utf-8")
        return path

    def test_resume(self):
        first = self.record("sessions/2026/01", f"01-{CHAT}", CHAT)
        second = self.record("archived_sessions", f"02-{CHAT}_{OTHER}", CHAT)
        self.record("sessions", f"03-{OTHER}", OTHER)
        result = self.command("codex", f"codex://threads/{CHAT}")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [str(first), str(second)])
        self.assertEqual(self.command("add", "--session", second).stdout.strip(), f"**Sessions:** {CHAT}")

    def test_no_match(self):
        self.record("sessions", f"01-{CHAT}", OTHER)
        result = self.command("codex", CHAT)
        self.assertEqual(result.returncode, 1)
        self.assertIn(CHAT, result.stderr)
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
