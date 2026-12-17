"""List the other unshipped builds in this effort's plan, in plan order."""
import argparse
import re
from pathlib import Path


def plan(log, group=None):
    with log.open(encoding="utf-8-sig") as lines:
        status = next(lines, "").strip()
        for line in lines:
            if line.startswith("## "):
                break
            if not line.startswith("Plan:"):
                continue
            if group and not line.startswith(f"Plan: {group} "):
                return
            match = re.fullmatch(r"Plan: (\S+) ([1-9]\d*) (\S.*)", line.strip())
            if not match:
                raise ValueError(f"{log}: expected Plan: <slug> <number> <title>")
            return match[1], int(match[2]), match[3], status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("effort", type=Path)
    effort = parser.parse_args().effort
    current = effort / "interview-log.md"
    try:
        if not current.is_file() or not (own := plan(current)):
            return
        builds = []
        for log in effort.parent.glob("*/interview-log.md"):
            if log != current and (entry := plan(log, own[0])):
                _, order, title, status = entry
                if status == "Status: open":
                    command = f"interview-with-docs {log.as_posix()}"
                elif status in ("Status: waiting", "Status: done"):
                    command = f"rundown {log.parent.as_posix()}"
                else:
                    raise ValueError(f"{log}: missing or invalid interview status")
                builds.append((order, title, command))
        for _, title, command in sorted(builds):
            print(f"{title}: {command}")
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
