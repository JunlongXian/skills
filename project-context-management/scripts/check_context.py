#!/usr/bin/env python3
"""Read-only document inventory and simple local Markdown link checks."""
import argparse
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

DEFAULT = ("AGENTS.md", "README.md", "HANDOFF.md")
LINK = re.compile(r"\]\(\s*(?:<([^>]+)>|([^\s)]+))\s*\)")
HEADING = re.compile(r"^ {0,3}(#{1,6})(?:\s+(?:\d+[.、)）]\s*)?(.*))?$")
TASK_TITLES = {"active task", "current task", "当前任务", "当前主任务"}


def check_tasks(name, lines):
    """Check visible HANDOFF sections without inferring a task from a checkpoint."""
    tasks = 0
    has_stop = False
    pending = None
    for number, line in lines:
        heading = HEADING.match(line)
        if not heading:
            if line.strip():
                pending = None
            continue

        level = len(heading[1])
        title = (heading[2] or "").strip().casefold()
        is_task = title in TASK_TITLES
        is_stop = title == "当前停点"
        if pending and (level <= pending[0] or is_task or is_stop):
            print(f"WARN {name}:{pending[1]} empty task section")
            pending = None
        if is_task:
            tasks += 1
            pending = (level, number)
        elif is_stop:
            has_stop = True

    if pending:
        print(f"WARN {name}:{pending[1]} empty task section")
    if not tasks and has_stop:
        print(f"WARN {name}: checkpoint-only format (当前停点), verify current task manually")
    elif tasks != 1:
        print(f"WARN {name}: {tasks} recognized task headings, review manually")


def inspect(root, files):
    errors = total = links = 0
    for name in dict.fromkeys(files):
        try:
            if Path(name).is_absolute() or Path(name).suffix.lower() != ".md":
                raise ValueError("use a relative .md path")
            path = (root / name).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise ValueError("missing or outside project")
            data = path.read_bytes()
            lines = data.decode("utf-8-sig").splitlines()
        except (OSError, RuntimeError, ValueError) as exc:
            print(f"ERROR {name}: {type(exc).__name__} (check path or encoding)")
            errors += 1
            continue
        total += len(data)
        print(f"{name}: {len(data)} bytes, {len(lines)} lines")
        handoff_lines = [] if path.name.lower() == "handoff.md" else None
        fence = None
        for i, line in enumerate(lines, 1):
            marker = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
            if marker:
                if fence is None:
                    fence = marker[1]
                elif marker[1].startswith(fence) and not line[marker.end():].strip():
                    fence = None
                continue
            if fence:
                continue
            if handoff_lines is not None:
                handoff_lines.append((i, line))
            for match in LINK.finditer(re.sub(r"`[^`]*`", "", line)):
                try:
                    url = urlsplit(match[1] or match[2])
                    if url.scheme or url.netloc or not url.path or url.path.startswith("/"):
                        continue
                    links += 1
                    target = (path.parent / unquote(url.path)).resolve()
                    if not target.is_relative_to(root) or not target.exists():
                        raise ValueError()
                except (OSError, RuntimeError, ValueError):
                    print(f"ERROR {name}:{i} unresolved or out-of-scope link")
                    errors += 1
        if handoff_lines is not None:
            check_tasks(name, handoff_lines)
    print(f"total_bytes={total} links={links} errors={errors}")
    return int(bool(errors))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("files", nargs="*", default=DEFAULT)
    args = parser.parse_args()
    if not args.root.is_dir():
        parser.error("project root must be a directory")
    raise SystemExit(inspect(args.root.resolve(), args.files))
