"""Upstream defect: a few manuscript transcriptions (pta0001.pta073.pta-MsSyrB/L) declare a cRefPattern on
div[@type='edition'] while the body holds div[@type='transcription']; the derived citeStructure then matches
nothing. Point the citeStructure at the body's real top-level div type. Idempotent; text and citations untouched
(a reference scheme that matched 0 passages now matches the sections)."""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BODY = re.compile(r"<body\b[^>]*>\s*<div\b[^>]*\btype=\"([^\"]+)\"")


def fix(path):
    text = path.read_text(encoding="utf-8")
    m = BODY.search(text)
    if not m or m.group(1) == "edition":
        return False
    old = "/TEI/text/body/div[@type='edition']"
    if old not in text or f"@type='{m.group(1)}'" in text.split("<citeStructure", 1)[-1][:300]:
        return False
    path.write_text(text.replace(old, f"/TEI/text/body/div[@type='{m.group(1)}']"), encoding="utf-8")
    return True


if __name__ == "__main__":
    n = 0
    for p in sorted((ROOT / "data").rglob("*.xml")):
        if p.name != "__cts__.xml" and "transcription" in p.read_text(encoding="utf-8")[-200000:] and fix(p):
            n += 1
            print("fixed", p.relative_to(ROOT))
    print({"fixed": n})
