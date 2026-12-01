"""
Lists every place outside section 6.5 where the final report's PDF uses a word about testing,
quality assurance or feedback (testing belongs only in section 6.5). Each hit must be judged:
names of real product features (for example the "audit log") are fine.

Usage:  python docs/report/final/scripts/check_words.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pymupdf

PDF = Path(__file__).resolve().parent.parent / "HAVEN-Final-Report.pdf"
WORDS = re.compile(
    r"\b(test|tests|testing|tested|tester|QA|quality assurance|feedback|surveys?|UAT|"
    r"continuous integration|Playwright|Vitest|pgTAP|coverage|staging)\b",
    re.I,
)
CI = re.compile(r"\bCI\b")  # case-sensitive: "ci" inside words is not a hit


def main() -> int:
    doc = pymupdf.open(PDF)
    texts = [p.get_text() for p in doc]
    first = next(i for i, t in enumerate(texts) if re.search(r"^Chapter 1\s*$", t, re.M))
    start = next(i for i in range(first, len(texts)) if re.search(r"^6\.5 Testing\s*$", texts[i], re.M))
    end = next(i for i in range(start, len(texts)) if re.search(r"^6\.6 Maintenance\s*$", texts[i], re.M))
    hits = 0
    for i, t in enumerate(texts):
        if start <= i < end:
            continue
        page = str(i - first + 1) if i >= first else f"prelim {i}"
        for line in t.splitlines():
            for m in list(WORDS.finditer(line)) + list(CI.finditer(line)):
                hits += 1
                print(f"p. {page}: {m.group(0)!r} in: {line.strip()}")
    print(f"{hits} hit(s) outside section 6.5 (pages {start - first + 1}-{end - first} excluded)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
