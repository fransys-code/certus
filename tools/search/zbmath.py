#!/usr/bin/env python3
"""Search zbMATH Open (https://api.zbmath.org, no key, data CC BY-SA 4.0).

Prints one block per document: year, authors, title, source, Zbl number, DOI/arXiv links,
MSC codes, and the first lines of the review when there is one.

The query uses the zbMATH Open search syntax, e.g.
  zbmath.py "neighbourly polyhedra"
  zbmath.py "au:Erdos & ti:unit distances" -n 5
  zbmath.py "py:2024-2026 & ti:Heilbronn"         (py = publication year, ti = title, au = author)
  zbmath.py --id 0541.05012                        (one document by Zbl number)
"""
import argparse
import json
import re
import sys
import urllib.parse
import urllib.request

API = "https://api.zbmath.org/v1/document"
UA = "certus-tools/0.3 (+https://github.com/fransys-code/certus)"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def clean(s, n=None):
    s = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s or "")).strip()
    return s if n is None or len(s) <= n else s[: n - 1] + "…"


def show(doc, review_chars):
    title = (doc.get("title") or {}).get("title") or "(no title)"
    authors = "; ".join(a.get("name", "") for a in (doc.get("contributors") or {}).get("authors", []))
    src = (doc.get("source") or {}).get("source", "")
    links = [l.get("url") or l.get("identifier") for l in doc.get("links") or [] if l.get("type") in ("doi", "arxiv")]
    msc = ", ".join(m.get("code", "") for m in doc.get("msc") or [])
    print("%s  %s" % (doc.get("year") or "????", clean(title)))
    print("   %s" % (authors or "(no authors)"))
    print("   %s | Zbl %s | %s" % (clean(src), doc.get("identifier"), doc.get("zbmath_url") or ""))
    if links:
        print("   " + " ".join(links))
    if msc:
        print("   MSC " + msc)
    if review_chars:
        for c in doc.get("editorial_contributions") or []:
            if c.get("text") and "contents unavailable" not in c["text"]:
                print("   > " + clean(c["text"], review_chars))
                break


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 epilog=__doc__.split("\n\n", 2)[2],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("query", nargs="?", help="zbMATH Open search string")
    ap.add_argument("-n", type=int, default=10, help="number of results (default 10, max 100)")
    ap.add_argument("--page", type=int, default=0)
    ap.add_argument("--id", help="fetch one document by Zbl number (e.g. 0541.05012) or zbMATH id")
    ap.add_argument("--review", type=int, default=240, help="characters of review to print (0 = none)")
    ap.add_argument("--json", action="store_true", help="raw JSON")
    a = ap.parse_args()
    if not a.query and not a.id:
        ap.error("give a query or --id")
    try:
        if a.id:
            q = "an:" + a.id if "." in a.id else None
            url = (API + "/_search?" + urllib.parse.urlencode({"search_string": q, "page": 0, "results_per_page": 1})
                   if q else API + "/" + urllib.parse.quote(a.id))
        else:
            url = API + "/_search?" + urllib.parse.urlencode(
                {"search_string": a.query, "page": a.page, "results_per_page": max(1, min(a.n, 100))})
        data = get(url)
    except Exception as e:  # network or HTTP error: say it, do not pretend "nothing found"
        print("zbmath: request failed: %s" % e, file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return 0
    res = data.get("result")
    docs = res if isinstance(res, list) else ([res] if res else [])
    total = (data.get("status") or {}).get("nr_total_results", len(docs))
    print("zbMATH Open: %s result(s)%s" % (total, "" if a.id else " for %r" % a.query))
    for d in docs:
        print()
        show(d, a.review)
    return 0


if __name__ == "__main__":
    sys.exit(main())
