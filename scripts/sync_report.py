"""Markdown body for the upstream-sync pull request.

    python scripts/sync_report.py <base-ref> [<upstream-ref>]
"""
import csv
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout


def main():
    base = sys.argv[1]
    up = sys.argv[2] if len(sys.argv) > 2 else "upstream/master"
    changes = [l.split("\t") for l in git("diff", "--name-status", f"{base}...{up}", "--", "data").splitlines() if l]
    kinds = Counter(c[0][0] for c in changes)
    tei = [c for c in changes if c[-1].endswith(".xml") and not c[-1].endswith("__cts__.xml") and "-eng" not in c[-1]]
    new_dirs = sorted({c[-1].split("/")[1] for c in changes if c[0].startswith("A") and c[-1].count("/") == 2 and c[-1].endswith("__cts__.xml")})
    rows = list(csv.DictReader(open(ROOT / "authors.tsv", encoding="utf-8"), delimiter="\t"))
    todo = [r for r in rows if r["review"] or (r["kind"] == "author" and not r["biblissima"])]
    import corpus
    up = corpus.load()["upstream"]
    out = [f"Automated sync with [{up.split('github.com/')[-1]}]({up}).", ""]
    out += ["## Upstream changes", f"- {kinds.get('A', 0)} files added, {kinds.get('M', 0)} modified, {kinds.get('D', 0)} deleted under `data/`",
            f"- {len(tei)} of them are Latin editions (re-converted: P4→P5, `citeStructure` from `cRefPattern`)", ""]
    if new_dirs:
        out += ["## New author directories", *[f"- `data/{d}`" for d in new_dirs], ""]
    out += ["## Needs a human"]
    out += [f"- [ ] `authors.tsv`: **{r['merged_id']}** ({r['groupname']}) — {'review: ' + r['method'] if r['review'] else 'no Biblissima id'}" for r in todo] or ["- nothing flagged in `authors.tsv`"]
    reports = ROOT / "reports" / "no_refsdecl.tsv"
    if reports.exists():
        bad = [l.split("\t") for l in reports.read_text().splitlines() if l and "-eng" not in l.split("\t")[0]]
        out += [f"- [ ] `{b[0]}`: {b[1]}" for b in bad]
    out += ["", "Merge once `scripts/check_catalog.py` is green (the sync job runs it and says so below)."]
    print("\n".join(out))


if __name__ == "__main__":
    main()
