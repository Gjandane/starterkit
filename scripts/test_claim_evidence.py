"""Regression cases for independent captures and partial test coverage.
Covers: scripts/offline_check_claims.py
"""
import unittest

from offline_check_claims import observations, prose


class Evidence(unittest.TestCase):
    def test_argument_order(self):
        text = "`--upper` works with and without a name, in either order."
        suite = ("--test", {"inputs": [13, 16, 20]}, "ℹ pass 7\nℹ fail 0")
        linked, missing = prose({}, text, [suite])
        self.assertEqual(linked["status"], "linked")
        self.assertNotIn("either order", linked["claim"])
        self.assertEqual(missing["claim"], "upper before a name")
        self.assertEqual(missing["status"], "escalate")

    def test_compare_each_input_across_runs(self):
        row = "variant | createInvoice | no history | INV-0001"
        text = f"Evidence: Observed. Run: node probe.mjs. Result: {row}"
        def run(action, output):
            return ("probe.mjs", {"action": action, "output": action + 1}, output)

        for second, expected in [(row, "linked"), (row.replace("0001", "0002"), "escalate")]:
            with self.subTest(second=second):
                result, = observations({}, text, [run(39, row), run(45, second)])
                self.assertEqual(result["status"], expected)
                self.assertEqual(len(result["links"]), 2)
        duplicate, = observations({}, text, [run(39, row + "\n" + row)])
        self.assertEqual(duplicate["status"], "escalate")
        wrong = row.replace("0001", "0003")
        mismatch, = observations({}, text, [run(39, wrong), run(45, wrong)])
        self.assertEqual(mismatch["status"], "flag")


if __name__ == "__main__":
    unittest.main()
