"""Print every citable reference of a TEI file (default tree), one per line. Run in its own process (Saxon)."""
import sys
from dapytains.tei.document import Document


def walk(units):
    for u in units:
        yield u.ref
        yield from walk(u.children)


r = Document(sys.argv[1]).get_reffs()
print("\n".join(walk(r.members if hasattr(r, "members") else r)))
