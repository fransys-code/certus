#!/usr/bin/env python3
"""Search the OEIS (https://oeis.org, no key) and print matching sequences concisely.

  oeis.py 1,2,5,14,42,132            terms (in order; gaps allowed with spaces: "1 2 5 _ 42")
  oeis.py "Catalan"                  words, or any OEIS search syntax ("keyword:conj", "author:Sloane")
  oeis.py A000108 --full             one sequence with comments, formulas and references

Search the first terms with and without your new term, and with an offset shifted by one: a
sequence often appears under a different indexing.
"""
import argparse
import json
import re
import sys
import urllib.parse
import urllib.request

UA = "certus-tools/0.3 (+https://github.com/fransys-code/certus)"


def search(q, start=0):
    url = "https://oeis.org/search?" + urllib.parse.urlencode({"q": q, "fmt": "json", "start": start})
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    # The endpoint returns a list of sequences (or null); older versions wrapped it in {"results": ...}.
    if isinstance(data, dict):
        return data.get("results") or [], data.get("count")
    return data or [], None


def null_reason(q):
    """The JSON endpoint answers null both for "no match" and "too many": ask the text format."""
    url = "https://oeis.org/search?" + urllib.parse.urlencode({"q": q, "fmt": "text"})
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        head = r.read(2000).decode("utf-8", "replace")
    return "too many" if "too many" in head.lower() else "none"


def aid(seq):
    return "A%06d" % int(seq["number"])


def short(s, n):
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[: n - 1] + "…"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split("\n\n", 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("query", help="terms, words, an A-number, or OEIS search syntax")
    ap.add_argument("-n", type=int, default=8, help="max sequences to print (default 8; the API pages by 10)")
    ap.add_argument("--full", action="store_true", help="print comments, formulas, references and links")
    ap.add_argument("--json", action="store_true", help="raw JSON")
    a = ap.parse_args()
    q = a.query.strip()
    if re.fullmatch(r"[\d\s,_\-]+", q) and "," not in q and " " in q.strip():
        q = ",".join(q.split())  # "1 2 5 14" -> "1,2,5,14"
    if re.fullmatch(r"[aA]\d{1,6}", q):
        q = "id:A%06d" % int(q[1:])
    try:
        seqs, count = [], None
        start = 0
        while len(seqs) < a.n:
            page, count = search(q, start)
            if not page:
                break
            seqs += page
            start += len(page)
            if len(page) < 10:
                break
    except Exception as e:
        print("oeis: request failed: %s" % e, file=sys.stderr)
        return 2
    seqs = seqs[: a.n]
    if a.json:
        print(json.dumps(seqs, indent=2, ensure_ascii=False))
        return 0
    if not seqs:
        try:
            why = null_reason(q)
        except Exception:
            why = "unknown"
        if why == "too many":
            print("OEIS: too many matches for %r; give more terms or words" % a.query)
        else:
            print("OEIS: no match for %r (a statement about this search, not about the sequence)" % a.query)
        return 0
    if count is None:
        print("OEIS: %d sequence(s) shown for %r (best matches first; -n for more)" % (len(seqs), a.query))
    else:
        print("OEIS: %s match(es) for %r, %d shown" % (count, a.query, len(seqs)))
    for s in seqs:
        print()
        print("%s  %s" % (aid(s), short(s.get("name", ""), 200)))
        print("   data: %s" % short(s.get("data", ""), 120))
        print("   keywords: %s | offset %s | https://oeis.org/%s" % (s.get("keyword", ""), s.get("offset", ""), aid(s)))
        if a.full:
            for field in ("comment", "formula", "reference", "link", "xref"):
                for line in (s.get(field) or [])[:6]:
                    print("   %s: %s" % (field, short(re.sub(r"<[^>]+>", "", line), 200)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
