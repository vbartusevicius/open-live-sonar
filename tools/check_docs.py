#!/usr/bin/env python3
"""Guard the documentation rules from AGENTS.md: size and line length, ADR index, and relative links.

    python3 tools/check_docs.py
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_AGENTS_BYTES = 12 * 1024
MAX_LINE = 120


def check_agents(errors: list) -> None:
    path = ROOT / "AGENTS.md"
    size = path.stat().st_size
    if size > MAX_AGENTS_BYTES:
        errors.append(f"AGENTS.md is {size} bytes (> {MAX_AGENTS_BYTES})")
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if len(line) > MAX_LINE:
            errors.append(f"AGENTS.md:{number} has {len(line)} chars (> {MAX_LINE})")


def check_adr_index(errors: list) -> None:
    folder = ROOT / "docs" / "decisions"
    index = (folder / "README.md").read_text(encoding="utf-8")
    listed = set(re.findall(r"^\| (\d{4}) \|", index, flags=re.M))
    files = {p.name[:4] for p in folder.glob("[0-9][0-9][0-9][0-9]-*.md")}
    for number in sorted(files - listed):
        errors.append(f"ADR {number} exists but is not in docs/decisions/README.md")
    for number in sorted(listed - files):
        row = re.search(rf"^\| {number} \|.*$", index, flags=re.M).group(0)
        if "Reserved" not in row:
            errors.append(f"ADR {number} is indexed but has no file")


def check_paths(errors: list) -> None:
    """Backticked repo paths in docs must exist unless the docs mark them as planned."""
    planned = ("bench/", "dsp/", "fpga/", "head/", "client/", "sim/", "hardware/", "mechanical/", "spec/",
               "test-data/", "tools/replay", "docs/protocol.md")
    for doc in [ROOT / "AGENTS.md", *sorted((ROOT / "docs").rglob("*.md"))]:
        for ref in re.findall(r"`((?:docs|tools)/[^`\s]+)`", doc.read_text(encoding="utf-8")):
            ref = ref.split("#")[0].rstrip("/")
            if ref.startswith(planned) or "*" in ref or "<" in ref:
                continue
            if not (ROOT / ref).exists():
                errors.append(f"{doc.relative_to(ROOT)} references missing path {ref}")


def main() -> int:
    errors: list = []
    check_agents(errors)
    check_adr_index(errors)
    check_paths(errors)
    for error in errors:
        print(error)
    print("docs OK" if not errors else f"{len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
