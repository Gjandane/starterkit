"""Run one order review with an explicit input for each narrow sample."""
import sys
from pathlib import Path

args = sys.argv[1:]
if args not in (["broad"], ["narrow", "A"], ["narrow", "B"]):
    sys.exit("Usage: python review.py broad | narrow A | narrow B")

label = Path("label.txt").read_text(encoding="utf-8").strip()
if args == ["narrow", "A"]:
    label = label.upper()
print(args[0], label)
sys.exit(label != "cancelled")
