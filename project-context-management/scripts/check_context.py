#!/usr/bin/env python3
"""Read-only document inventory and simple local Markdown link checks."""
import argparse
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

DEFAULT = ("AGENTS.md", "README.md", "HANDOFF.md")
LINK = re.compile(r"\]\(\s*(?:<([^>]+)>|([^\s)]+))\s*\)")
TASK = re.compile(r"^#{1,6}\s+(?:\d+[.、)]\s*)?(?:active task|当前任务|当前主任务)\s*$", re.I)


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
        tasks = 0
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
            tasks += bool(TASK.match(line))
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
        if path.name.lower() == "handoff.md" and tasks != 1:
            print(f"WARN {name}: {tasks} recognized task headings, review manually")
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
