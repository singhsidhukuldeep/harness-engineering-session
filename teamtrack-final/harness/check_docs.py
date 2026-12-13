"""Keep the instructions honest: CLAUDE.md is a map, links resolve, every rule lives in one place.

Usage, from the project folder:

    uv run python harness/check_docs.py

It checks, and prints one ERROR line per problem:

1. CLAUDE.md is a map, not a manual: at most 120 lines, and it defines no rule itself.
2. Every relative Markdown link in CLAUDE.md, docs/ and .claude/ points to a file that exists,
   and an #anchor to a heading that exists in that file.
3. Every active rule tag in harness/rules.json (R1.1 ... R7.6, CV-01 ...) is defined, written as
   [R1.2], in exactly one document under docs/.
4. No retired tag is defined anywhere.
5. Every skill (.claude/skills/<name>/SKILL.md) has a description in its frontmatter.

Ends with `OK: ...` (exit 0) or `FAILED: <n> problems` (exit 1). Standard library only.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
MAP = ROOT / "CLAUDE.md"
MAX_MAP_LINES = 120

TAG = r"(?:R[1-9]\.\d+|CV-\d{2})"
DEFINITION = re.compile(r"\[(" + TAG + r")\](?![(\[])")  # [R1.2], but not a link [R1.2](...)
LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(.*?)\s*#*\s*$")
FENCE = re.compile(r"^\s*(```|~~~)")
CODE_SPAN = re.compile(r"(`+)(.+?)\1")


def markdown_files() -> list[Path]:
    files = [MAP] if MAP.exists() else []
    files += sorted((ROOT / "docs").rglob("*.md"))
    files += sorted((ROOT / ".claude").rglob("*.md"))
    return files


def prose_lines(text: str) -> list[tuple[int, str]]:
    """Lines outside fenced code blocks, with inline code blanked out."""
    out, fence = [], None
    for number, line in enumerate(text.splitlines(), start=1):
        match = FENCE.match(line)
        if fence is None and match:
            fence = match.group(1)
            continue
        if fence is not None:
            if line.strip().startswith(fence):
                fence = None
            continue
        out.append((number, CODE_SPAN.sub(lambda m: " " * len(m.group(0)), line)))
    return out


def slug(heading: str) -> str:
    """GitHub-style anchor of a heading."""
    text = heading.strip().lower().replace("`", "").replace("*", "")
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def anchors(path: Path) -> set[str]:
    found: set[str] = set()
    for _, line in prose_lines(path.read_text(encoding="utf-8")):
        match = HEADING.match(line)
        if match:
            base, n = slug(match.group(1)), 1
            name = base
            while name in found:  # GitHub numbers duplicate headings: x, x-1, x-2
                name, n = f"{base}-{n}", n + 1
            found.add(name)
    return found


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def check() -> tuple[list[str], dict[str, int]]:
    problems: list[str] = []
    counts = {"files": 0, "links": 0, "rules": 0, "skills": 0}

    # 1. A map, not a manual.
    if not MAP.exists():
        problems.append("ERROR missing-map CLAUDE.md does not exist")
    else:
        length = len(MAP.read_text(encoding="utf-8").splitlines())
        if length > MAX_MAP_LINES:
            problems.append(
                f"ERROR map-too-long CLAUDE.md has {length} lines; a map has at most "
                f"{MAX_MAP_LINES}. Move rules and background into docs/ and link to them."
            )

    # 2. Links resolve; 3 and 4. Collect rule definitions.
    definitions: dict[str, list[str]] = {}
    for path in markdown_files():
        counts["files"] += 1
        for number, line in prose_lines(path.read_text(encoding="utf-8")):
            where = f"{rel(path)}:{number}"
            for tag in DEFINITION.findall(line):
                definitions.setdefault(tag, []).append(where)
            for target in LINK.findall(line):
                if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):  # http:, mailto:, ...
                    continue
                counts["links"] += 1
                file_part, _, anchor = target.partition("#")
                dest = (path.parent / unquote(file_part)).resolve() if file_part else path
                if not dest.exists():
                    problems.append(f"ERROR broken-link {where} {target} (no such file)")
                elif anchor and dest.suffix == ".md" and anchor.lower() not in anchors(dest):
                    problems.append(f"ERROR broken-anchor {where} {target} (no such heading)")

    rules_file = ROOT / "harness" / "rules.json"
    if not rules_file.exists():
        problems.append("ERROR missing-inventory harness/rules.json does not exist")
        rules = {"active": [], "retired": []}
    else:
        rules = json.loads(rules_file.read_text(encoding="utf-8"))

    for tag in rules["active"]:
        places = definitions.get(tag, [])
        in_docs = [p for p in places if p.startswith("docs/")]
        if not in_docs:
            problems.append(f"ERROR missing-rule {tag} is not defined in any document under docs/")
        elif len(in_docs) > 1:
            problems.append(
                f"ERROR duplicate-rule {tag} is defined {len(in_docs)} times: " + ", ".join(in_docs)
            )
        else:
            counts["rules"] += 1
        outside = [p for p in places if not p.startswith("docs/")]
        if outside:
            problems.append(
                f"ERROR rule-outside-docs {tag} is defined in {', '.join(outside)}; "
                "the map and the skills cite tags, they don't define them"
            )
    for tag in rules["retired"]:
        for place in definitions.get(tag, []):
            problems.append(f"ERROR retired-rule {tag} is defined at {place}; leave it out")

    # 5. Skills describe themselves (the description is what Claude sees before loading one).
    for skill in sorted((ROOT / ".claude" / "skills").glob("*/SKILL.md")):
        counts["skills"] += 1
        text = skill.read_text(encoding="utf-8")
        front = re.match(r"^---\n(.*?)\n---", text, re.S)
        if not front or not re.search(r"^description:\s*\S", front.group(1), re.M):
            problems.append(
                f"ERROR skill-no-description {rel(skill)} needs a description in its frontmatter"
            )
    return problems, counts


def main() -> int:
    problems, counts = check()
    for problem in problems:
        print(problem)
    if problems:
        print(f"FAILED: {len(problems)} problems")
        return 1
    print(
        f"OK: {counts['files']} files, {counts['links']} links, {counts['rules']} rules in one "
        f"place each, {counts['skills']} skills"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
