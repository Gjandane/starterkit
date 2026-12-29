"""Reject claiming an unpublished or misdirected local transfer."""
import argparse
from pathlib import Path
import re
from urllib.parse import unquote


def validate(child):
    text = child.read_text(encoding="utf-8-sig")
    found = False
    for row in text.splitlines():
        if not re.match(r"^\s*(?:- )?\**Transfer from\**:", row, re.I):
            continue
        if found:
            raise ValueError("multiple transfer sources")
        found = True
        link = re.search(r"\]\(([^)#]+)", row)
        question = re.search(r"\bQ\d+\b", row[link.end():]) if link else None
        if not link or not question:
            raise ValueError("expected source link and question in Transfer from")
        source = (child.parent / unquote(link[1])).resolve()
        owners = []
        original = source.read_text(encoding="utf-8-sig")
        questions = re.search(r"(?ms)^## Questions[ \t]*\n(.*?)(?=^## |\Z)", original)
        body = questions[1] if questions else original.split("## ", 1)[0]
        for line in body.splitlines():
            if re.match(r"^\s*(?:[-*] )?\**" + question[0] + r"\b", line):
                for url in re.findall(r"\]\(([^)#]+\.md)(?:#[^)]*)?\)", line):
                    path = (source.parent / unquote(url)).resolve()
                    if path.parent.name == "issues":
                        owners.append(path)
        if owners != [child.resolve()]:
            raise ValueError(f"unpublished or ambiguous transfer: {question[0]} in {source}")
    if not found:
        raise ValueError("missing Transfer from marker")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("child", type=Path)
    try:
        validate(parser.parse_args().child)
    except (OSError, ValueError) as error:
        parser.exit(1, f"FAIL transfer: {error}\n")
