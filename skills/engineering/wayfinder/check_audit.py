"""Bind audit reviews to one exact set of deliverables. Run from the project root."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

DRAFT = ("executive", "operations", "auditor")
RELEASE = DRAFT + ("technical", "human", "privacy", "approval")


def fingerprint(files):
    hashes = {}
    seen = set()
    for name in files:
        path = Path(name)
        resolved = path.resolve(strict=True)
        if resolved in seen or not path.is_file() or path.stat().st_size == 0:
            raise ValueError(f"duplicate, empty or invalid file: {name}")
        seen.add(resolved)
        digest = hashlib.sha256()
        with path.open("rb") as source:
            for block in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(block)
        hashes[name] = digest.hexdigest()
    payload = json.dumps(hashes, sort_keys=True).encode()
    return {"files": hashes, "bundle": hashlib.sha256(payload).hexdigest(), "reviews": {}}


def check(record, stage):
    data = json.loads(record.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or not isinstance(data.get("files"), dict) or not data["files"]:
        raise ValueError("expected a nonempty files map")
    actual = fingerprint(data["files"])
    stale = [name for name, digest in actual["files"].items() if data["files"][name] != digest]
    if stale or actual["bundle"] != data.get("bundle"):
        raise ValueError("stale bundle: " + ", ".join(stale or ["file list or digest changed"]))
    reviews = data.get("reviews")
    if not isinstance(reviews, dict):
        raise ValueError("expected a reviews map")
    outputs = {Path(name).resolve() for name in actual["files"]} | {record.resolve()}
    missing = []
    for key in (DRAFT if stage == "draft" else RELEASE):
        receipt = reviews.get(key)
        if not isinstance(receipt, dict) or receipt.get("bundle") != actual["bundle"]:
            missing.append(f"{key} (missing or stale review)")
            continue
        name = receipt.get("evidence")
        path = Path(name) if isinstance(name, str) else None
        if not path or not path.is_file() or path.resolve() in outputs or path.stat().st_size == 0:
            missing.append(f"{key} (missing independent evidence file)")
    if missing:
        print("Pending: " + ", ".join(missing))
        return 0 if stage == "status" else 1
    print(f"{stage}: current files and receipts. Inspect results and approvals separately.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("fingerprint", "draft", "status", "release"))
    parser.add_argument("paths", nargs="+")
    args = parser.parse_args()
    if args.stage == "fingerprint":
        print(json.dumps(fingerprint(args.paths), indent=2))
        return 0
    if len(args.paths) != 1:
        parser.error("expected one review record")
    return check(Path(args.paths[0]), args.stage)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        sys.exit(str(error))
