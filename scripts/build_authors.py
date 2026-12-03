"""Build authors.tsv for the PTA from the author-level __cts__.xml files (groupnames, GND, Wikidata QID)
plus Wikidata (P11493 = Biblissima authority ID, P214 = VIAF, French label).

Existing rows of authors.tsv are never overwritten; authors_overrides.tsv (dir qid fr_name pseudo_of) and
authors_extra.tsv (full rows) win. Wikidata answers are cached in scripts/cache/authors_wikidata.json.
"""
import csv, json, re, sys, time, urllib.request, urllib.parse
from pathlib import Path
from lxml import etree

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "scripts/cache/authors_wikidata.json"
COLS = "dirs groupname kind pseudo_of qid biblissima viaf lccn fr_name la_name merge_key merged_id method review perseus_urn works".split()
NS = {"ti": "http://chs.harvard.edu/xmlns/cts", "wd": "http://www.wikidata.org/ontology#"}
UA = "pta-data-authors/1.0 (https://github.com/Biblissima-Textes-Global-Corpora/pta_data)"
# directories whose groupname is not a person (collective titles)
COLLECTIVE = {"pta0099", "pta0100", "pta9999"}


def wikidata(qids, offline):
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    todo = [q for q in qids if q and q not in cache]
    if todo and not offline:
        for i in range(0, len(todo), 40):
            chunk = todo[i:i + 40]
            url = "https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode({
                "action": "wbgetentities", "ids": "|".join(chunk), "props": "labels|claims",
                "languages": "fr|en|la", "format": "json"})
            data = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA})))
            for q, e in data.get("entities", {}).items():
                def claim(p):
                    c = e.get("claims", {}).get(p)
                    return c[0]["mainsnak"]["datavalue"]["value"] if c and "datavalue" in c[0]["mainsnak"] else ""
                cache[q] = {"biblissima": claim("P11493"), "viaf": claim("P214"), "lccn": claim("P244"),
                            "fr": e.get("labels", {}).get("fr", {}).get("value", ""),
                            "la": e.get("labels", {}).get("la", {}).get("value", "")}
            time.sleep(1)
        CACHE.parent.mkdir(exist_ok=True)
        CACHE.write_text(json.dumps(cache, indent=1, ensure_ascii=False, sort_keys=True))
    return cache


def tsv(name):
    p = ROOT / name
    return list(csv.DictReader(open(p, encoding="utf-8"), delimiter="\t")) if p.exists() else []


def main(offline=False):
    rows = []
    for dd in sorted((ROOT / "data").glob("pta*/")):
        f = dd / "__cts__.xml"
        if not f.exists():  # directory without an author-level __cts__.xml: name/QID come from authors_overrides.tsv
            rows.append({"dirs": dd.name, "groupname": dd.name, "fr_name": "", "qid": ""})
            continue
        t = etree.parse(str(f)).getroot()
        names = {g.get("{http://www.w3.org/XML/1998/namespace}lang"): g.text for g in t.findall("ti:groupname", NS)}
        qid = (t.findtext(".//wd:Item", namespaces=NS) or "").strip()
        rows.append({"dirs": f.parent.name, "groupname": names.get("eng") or next(iter(names.values()), f.parent.name),
                     "fr_name": names.get("fra", ""), "qid": qid})
    over = {r["dir"]: r for r in tsv("authors_overrides.tsv")}
    wd = wikidata([over.get(r["dirs"], {}).get("qid") or r["qid"] for r in rows], offline)
    out = []
    for r in rows:
        d, w = r["dirs"], wd.get(r["qid"], {})
        o = over.get(d, {})
        qid = o.get("qid") or r["qid"]
        w = wd.get(qid, w)
        if o.get("qid") and qid not in wd:
            sys.exit(f"{qid}: not in the Wikidata cache, run without --offline")
        pseudo = o.get("pseudo_of", "")
        kind = "collective" if d in COLLECTIVE else "pseudo" if pseudo else "author"
        bib = w.get("biblissima", "")
        out.append({"dirs": d, "groupname": r["groupname"], "kind": kind, "pseudo_of": pseudo, "qid": qid,
                    "biblissima": bib, "viaf": w.get("viaf", ""), "lccn": w.get("lccn", ""),
                    "fr_name": o.get("fr_name") or r["fr_name"] or w.get("fr", "") or r["groupname"],
                    "la_name": w.get("la", ""), "merge_key": f"biblissima:{bib}" if bib else (f"wikidata:{qid}" if qid else f"pta:{d}"),
                    "merged_id": f"pseudo-{d}" if kind == "pseudo" else d,
                    "method": "cts+wikidata" if qid else "none", "review": "" if (bib or kind != "author") else "yes",
                    "perseus_urn": "", "works": ""})
    out += tsv("authors_extra.tsv")
    path = ROOT / "authors.tsv"
    old = {r["dirs"]: r for r in tsv("authors.tsv")}
    final = [old.get(r["dirs"], r) for r in out]
    with open(path, "w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, COLS, delimiter="\t", extrasaction="ignore")
        wr.writeheader()
        wr.writerows(final)
    print(f"{len(final)} rows, {sum(1 for r in final if r['biblissima'])} with a Biblissima id, "
          f"{sum(1 for r in final if r['review'])} to review")


if __name__ == "__main__":
    main("--offline" in sys.argv)
