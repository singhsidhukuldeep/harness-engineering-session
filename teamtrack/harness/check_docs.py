#!/usr/bin/env python3
"""Check that the split of CLAUDE.md keeps every rule.

Run from anywhere:  python3 harness/check_docs.py
Prints one line per problem and exits 1; prints one OK line and exits 0 when clean.

A rule is *defined* on a list line that starts with its tag in square brackets,
e.g. "- [R1.2] ...". A retired definition carries "(retired" right after the tag.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_LINES = 120
TAG = r"R\d\.\d+|CV-\d+"
DEF = re.compile(rf"^\s*[-*]\s*\[({TAG})\]\s*(\(retired)?")
LINK = re.compile(r"(?<!\!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
HEADING = re.compile(r"^#{1,6}\s+(.*?)\s*#*\s*$")


def md_files(folder):
    d = ROOT / folder
    return sorted(d.rglob("*.md")) if d.is_dir() else []


def rel(p):
    return str(p.relative_to(ROOT))


def body_lines(path):
    """(number, text) of lines outside fenced code blocks."""
    fenced = False
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            continue
        if not fenced:
            yield n, line


def slug(text):
    text = re.sub(r"[`*_]", "", text).strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def anchors(path):
    seen, out = {}, set()
    for _, line in body_lines(path):
        m = HEADING.match(line)
        if m:
            s = slug(m.group(1))
            k = seen.get(s, 0)
            seen[s] = k + 1
            out.add(s if k == 0 else f"{s}-{k}")
    return out


def main():
    problems = []
    rules = json.loads((ROOT / "harness" / "rules.json").read_text(encoding="utf-8"))
    active, retired = set(rules["active"]), set(rules["retired"])
    claude = ROOT / "CLAUDE.md"
    docs = md_files("docs")
    scanned = [claude] + docs + md_files(".claude")

    n = len(claude.read_text(encoding="utf-8").splitlines())
    if n > MAX_LINES:
        problems.append(f"CLAUDE.md is {n} lines; the limit is {MAX_LINES}")

    # links
    links = 0
    for f in scanned:
        for ln, line in body_lines(f):
            for target in LINK.findall(line):
                if re.match(r"^[a-z][a-z0-9+.-]*:", target):  # http:, mailto:, ...
                    continue
                links += 1
                path, _, frag = target.partition("#")
                dest = f if not path else (f.parent / path).resolve()
                if not dest.exists():
                    problems.append(f"{rel(f)}:{ln}: link to missing file: {target}")
                elif frag and dest.suffix == ".md" and frag.lower() not in anchors(dest):
                    problems.append(f"{rel(f)}:{ln}: link to missing heading: {target}")

    # definitions
    defined = {}  # tag -> set of docs files defining it as active
    for f in scanned:
        for ln, line in body_lines(f):
            m = DEF.match(line)
            if not m:
                continue
            tag, is_retired = m.group(1), bool(m.group(2))
            if tag in retired and not is_retired:
                problems.append(f"{rel(f)}:{ln}: retired rule [{tag}] has come back")
            if tag in active and f in docs and not is_retired:
                defined.setdefault(tag, set()).add(rel(f))

    for tag in rules["active"]:
        where = sorted(defined.get(tag, ()))
        if len(where) == 0:
            problems.append(f"active rule [{tag}] is not defined in any document under docs")
        elif len(where) > 1:
            problems.append(
                f"active rule [{tag}] is defined in {len(where)} documents under docs: "
                f"{', '.join(where)}"
            )

    if problems:
        print("\n".join(f"FAIL {p}" for p in problems))
        print(f"{len(problems)} problem(s)")
        return 1
    print(f"OK: CLAUDE.md {n} lines, {len(active)} active and {len(retired)} retired rules, "
          f"{links} links checked in {len(scanned)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
