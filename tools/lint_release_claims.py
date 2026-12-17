#!/usr/bin/env python3
"""Reject retired claims and reuse the site's artifact consistency check.

Pass --canonical /path/to/monorepo to verify against the actual artifacts.
Without it, only the website's internal consistency is established.
"""

from __future__ import annotations

import re
import sys
import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SELF = Path(__file__).resolve()
TEXT_SUFFIXES = {".md", ".html", ".txt"}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--canonical', type=Path)
args = parser.parse_args()

retired = {
    "retired workspace count": re.compile(r"\b6" + r"10\s+tests\b", re.I),
    "retired static count": re.compile(r"\b8" + r"0\s+static\b", re.I),
    "retired behavioral step count": re.compile(r"\b3" + r"26\s+steps\b", re.I),
    "retired correctness slogan": re.compile(
        "correct" + r"[- ]by[- ]construction", re.I
    ),
    "retired artifact digest": re.compile(
        "e0242e006597" + "d14d35af26fa5cd6823429295d613a46c8aa8e7c7b1142c98f60",
        re.I,
    ),
}

findings: list[str] = []
for path in sorted(ROOT.rglob("*")):
    if (
        not path.is_file()
        or path.resolve() == SELF
        or ".git" in path.parts
        or path.suffix.lower() not in TEXT_SUFFIXES
    ):
        continue
    text = path.read_text(encoding="utf-8")
    for label, pattern in retired.items():
        for match in pattern.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            findings.append(f"{path.relative_to(ROOT)}:{line}: {label}")

if findings:
    print("release claim lint: FAILED", file=sys.stderr)
    for finding in findings:
        print(f"  - {finding}", file=sys.stderr)
    raise SystemExit(1)

command = [sys.executable, str(SELF.with_name('check_site.py'))]
if args.canonical:
    command += ['--canonical', str(args.canonical)]
result = subprocess.run(command, check=False)
if result.returncode:
    raise SystemExit(result.returncode)
print("release claim lint: OK — retired claims absent; artifact checks above")
