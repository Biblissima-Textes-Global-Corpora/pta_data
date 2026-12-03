"""The fix-up XSL makes every cataloged edition valid against schema/cllg-tei.rng without changing text or citations.

The XSL is not applied to the repository: each edition is transformed into a temporary copy.

    pip install saxonche lxml pytest dapytains==1.0.0rc5
    pytest tests/                       # whole corpus (about 5 minutes: Dapytains reference check)
    pytest tests/ -k "quirks"           # fixture only
    CLLG_FILES=pta0003 pytest tests/    # only the editions whose path contains the string
"""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from lxml import etree
from saxonche import PySaxonProcessor

ROOT = Path(__file__).resolve().parent.parent
XSL = ROOT / "xsl" / "cllg-tei-fixup.xsl"
RNG = ROOT / "schema" / "cllg-tei.rng"
TEI = "http://www.tei-c.org/ns/1.0"
NS = {"t": TEI}


def editions():
    catalog = (ROOT / "pta.xml").read_text(encoding="utf-8")
    flt = os.environ.get("CLLG_FILES", "")
    return [ROOT / f for f in re.findall(r'filepath="([^"]+)"', catalog) if flt in f]


FILES = editions()
FIXTURE = ROOT / "tests" / "fixtures" / "quirks.xml"


@pytest.fixture(scope="session")
def rng():
    return etree.RelaxNG(etree.parse(str(RNG)))


@pytest.fixture(scope="session")
def out_dir(tmp_path_factory):
    return tmp_path_factory.mktemp("fixed")


@pytest.fixture(scope="session")
def fixed(out_dir):
    """{source: (once, twice)} - the XSL applied once and twice, one Saxon process for all the documents."""
    result = {}
    with PySaxonProcessor(license=False) as proc:
        xslt = proc.new_xslt30_processor().compile_stylesheet(stylesheet_file=str(XSL))
        for i, src in enumerate(FILES + [FIXTURE]):
            once = out_dir / f"{i}-once.xml"
            twice = out_dir / f"{i}-twice.xml"
            once.write_text(xslt.transform_to_string(source_file=str(src)), encoding="utf-8")
            twice.write_text(xslt.transform_to_string(source_file=str(once)), encoding="utf-8")
            result[src] = (once, twice)
    return result


VARIANTS = ("rdg", "rdgGrp", "witDetail")  # the XSL keeps only the main reading (app/lem)


def norm_text(path, main_reading=False):
    root = etree.parse(str(path)).getroot()
    if main_reading:
        for app in root.xpath("//t:app", namespaces=NS):  # the XSL outputs the lem content only: no formatting whitespace of the app itself
            if not (app.text or "").strip():
                app.text = None
            for child in app:
                if not (child.tail or "").strip():
                    child.tail = None
        for v in root.xpath("//t:*[" + " or ".join(f"self::t:{n}" for n in VARIANTS) + "]", namespaces=NS):
            tail = v.tail or ""
            prev = v.getprevious()
            if prev is not None:
                prev.tail = (prev.tail or "") + tail
            else:
                v.getparent().text = (v.getparent().text or "") + tail
            v.getparent().remove(v)
    return " ".join("".join(root.find("t:text", NS).itertext()).split())


def c14n(path):
    return etree.tostring(etree.parse(str(path)), method="c14n")


def schematron_problems(doc):
    """The CLLG rules of the schema that RelaxNG cannot express (XPath 1.0 versions)."""
    t = lambda xp: doc.xpath(xp, namespaces=NS)
    problems = []
    if t("//t:encodingDesc[not(t:refsDecl)]"):
        problems.append("encodingDesc without refsDecl")
    if t("//t:refsDecl[not(t:citeStructure)]"):
        problems.append("refsDecl without citeStructure")
    if t("//t:citeStructure[not(@match and @use)]"):
        problems.append("citeStructure needs @match and @use")
    if t("//t:citeStructure[not(parent::t:citeStructure)][not(starts-with(@match,'/'))]"):
        problems.append("outer citeStructure @match must start with /")
    if t("//t:citeStructure[parent::t:citeStructure][starts-with(@match,'/')]"):
        problems.append("nested citeStructure @match must be relative")
    if t("//t:body/t:div[not(@type)]"):
        problems.append("top-level div without @type")
    if t("//*[@subtype and not(@type)]"):
        problems.append("@subtype without @type")
    if t("//t:lg[not(.//t:l or .//t:lg or .//t:gap)]"):
        problems.append("lg without l")
    ids = set(t("//@xml:id"))
    for who in t("//t:sp/@who"):
        if " " not in who and who.lstrip("#") not in ids:
            problems.append(f"sp/@who {who} does not resolve")
    return problems


def refs(path):
    p = subprocess.run([sys.executable, str(ROOT / "tests" / "refs_of.py"), str(path)], capture_output=True, text=True, timeout=900)
    assert p.returncode == 0, p.stderr.strip().splitlines()[-1:]
    return p.stdout.split()


def ids(paths):
    return [str(p.relative_to(ROOT)) for p in paths]


# ---------------------------------------------------------------- the fixture (one quirk per rule)
def test_fixture_is_invalid_before(rng):
    assert not rng.validate(etree.parse(str(FIXTURE))), "the fixture must exercise the XSL"


def test_fixture_is_valid_after(rng, fixed):
    once, _ = fixed[FIXTURE]
    doc = etree.parse(str(once))
    assert rng.validate(doc), [str(e) for e in rng.error_log][:5]
    assert not schematron_problems(doc)
    x = lambda xp: doc.xpath(xp, namespaces=NS)
    assert x("//t:titleStmt/t:respStmt[t:resp='Sponsor']/t:orgName") and not x("//t:sponsor | //t:authority")
    assert x("//t:publicationStmt/*[1][self::t:publisher]")                       # publisher first
    assert x("//t:language/@ident = 'lat'") and x("//t:foreign/@xml:lang = 'grc'")
    assert x("//t:gap/@reason = 'omitted'") and x("//t:date[@when='0596']")
    assert x("//t:encodingDesc/t:p[normalize-space()='Keyboarded.']")              # information kept


# ---------------------------------------------------------------- every cataloged edition of the catalog
@pytest.mark.parametrize("src", FILES, ids=ids(FILES))
def test_valid_after_fixup(src, rng, fixed):
    doc = etree.parse(str(fixed[src][0]))
    assert rng.validate(doc), [f"line {e.line}: {e.message}" for e in rng.error_log][:5]
    assert not schematron_problems(doc)


@pytest.mark.parametrize("src", FILES, ids=ids(FILES))
def test_text_is_unchanged(src, fixed):
    assert norm_text(fixed[src][0]) == norm_text(src, main_reading=True)


@pytest.mark.parametrize("src", FILES, ids=ids(FILES))
def test_idempotent(src, fixed):
    once, twice = fixed[src]
    assert c14n(once) == c14n(twice)


@pytest.fixture(scope="session")
def all_refs(fixed):
    """Citable references before and after, computed in parallel (one Dapytains process per file)."""
    jobs = [(s, p) for s in FILES for p in (s, fixed[s][0])]
    with ThreadPoolExecutor(4) as ex:
        out = list(ex.map(lambda j: refs(j[1]), jobs))
    return {(s, p): r for (s, p), r in zip(jobs, out)}


@pytest.mark.parametrize("src", FILES, ids=ids(FILES))
def test_citations_are_unchanged(src, fixed, all_refs):
    before, after = all_refs[(src, src)], all_refs[(src, fixed[src][0])]
    assert before, "no citable reference before"
    assert before == after
