"""Exercise the Autopilot suite's write guard during a concurrent edit.
Covers: scripts/test_autopilot.py
"""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import test_autopilot as suite


class Isolation(unittest.TestCase):
    def test_concurrent_edit(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "skills/engineering/autopilot-builder"
            source.mkdir(parents=True)
            (source / "SKILL.md").write_text("before")
            with patch.object(suite, "SKILL", source):
                with suite.isolated_plugin():
                    before = suite.skill_files()
                    (source / "SKILL.md").write_text("after")
                    self.assertEqual(suite.skill_files(), before, "a checkout edit was blamed on the script")
                    (suite.SKILL / "SKILL.md").write_text("unexpected write")
                    self.assertNotEqual(suite.skill_files(), before, "the script's own write escaped detection")
                self.assertEqual(suite.SKILL, source)
                self.assertEqual((source / "SKILL.md").read_text(), "after")


if __name__ == "__main__":
    unittest.main()
