#!/usr/bin/env python3
"""Search MathOverflow and Math Stack Exchange through the Stack Exchange API 2.3.

No key needed (300 requests/day per IP); set STACKEXCHANGE_KEY for 10 000/day.
Read only: Certus never drafts an answer to post there (MathOverflow allows AI only for
form, math.SE forbids it).

  mathoverflow.py "unit distance graph chromatic"             both sites, by relevance
  mathoverflow.py "Heilbronn triangle" --site mo --unanswered  open questions only
  mathoverflow.py "tag:co.combinatorics planar" --sort votes
  mathoverflow.py --question 12345 --site mo                   one question with its answers' scores

Every word must match (title, body or answers); if nothing comes back, drop a word or try --title.
"""
import argparse
import gzip
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

API = "https://api.stackexchange.com/2.3"
UA = "certus-tools/0.3 (+https://github.com/fransys-code/certus)"
SITES = {"mo": "mathoverflow", "mse": "math"}


def get(path, params):
    params = dict(params)
    if os.environ.get("STACKEXCHANGE_KEY"):
        params["key"] = os.environ["STACKEXCHANGE_KEY"]
    url = API + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
    except urllib.error.HTTPError as e:  # the API puts its error in a gzipped JSON body
        raw = e.read()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    data = json.loads(raw)
    if "error_id" in data:
        raise RuntimeError("%s: %s" % (data.get("error_name"), data.get("error_message")))
    return data


def date(ts):
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d")


def show(q, site):
    title = html.unescape(q.get("title", ""))
    state = "accepted" if q.get("accepted_answer_id") else ("answered" if q.get("is_answered") else "OPEN")
    print("%s  %s" % (date(q["creation_date"]), title))
    print("   [%s] %s | score %d | %d answer(s) | %s | last activity %s" % (
        SITES.get(site, site) if site in SITES else site, state, q.get("score", 0), q.get("answer_count", 0),
        ",".join(q.get("tags", [])), date(q.get("last_activity_date", q["creation_date"]))))
    print("   " + q.get("link", ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split("\n\n", 2)[2],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("query", nargs="?", help='words; "tag:t1;t2 words" restricts to tags')
    ap.add_argument("--site", choices=["mo", "mse", "both"], default="both")
    ap.add_argument("-n", type=int, default=8, help="results per site (default 8)")
    ap.add_argument("--sort", choices=["relevance", "votes", "creation", "activity"], default="relevance")
    ap.add_argument("--title", action="store_true", help="match the words in titles only")
    ap.add_argument("--unanswered", action="store_true", help="only questions without an accepted answer")
    ap.add_argument("--question", type=int, help="show one question (and its answers) by id")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    sites = ["mo", "mse"] if a.site == "both" else [a.site]
    try:
        if a.question:
            site = sites[0]
            q = get("/questions/%d" % a.question, {"site": SITES[site], "filter": "default"})["items"]
            ans = get("/questions/%d/answers" % a.question, {"site": SITES[site], "sort": "votes", "order": "desc"})
            if a.json:
                print(json.dumps({"question": q, "answers": ans["items"]}, indent=2))
                return 0
            for item in q:
                show(item, site)
            for x in ans["items"]:
                print("   answer %s score %d%s  https://%s/a/%d" % (
                    date(x["creation_date"]), x["score"], " (accepted)" if x.get("is_accepted") else "",
                    "mathoverflow.net" if site == "mo" else "math.stackexchange.com", x["answer_id"]))
            return 0
        if not a.query:
            ap.error("give a query or --question")
        tags, words = "", a.query
        m = re.match(r"\s*tag:(\S+)\s*(.*)", a.query)
        if m:
            tags, words = m.group(1), m.group(2)
        out = {}
        for site in sites:
            params = {"site": SITES[site], "order": "desc", "sort": a.sort, "pagesize": max(1, min(a.n, 100))}
            if words:
                params["title" if a.title else "q"] = words
            if tags:
                params["tagged"] = tags
            if a.unanswered:
                params["accepted"] = "False"
            out[site] = get("/search/advanced", params)
    except Exception as e:
        print("mathoverflow: request failed: %s" % e, file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(out, indent=2))
        return 0
    quota = None
    for site, data in out.items():
        items = data.get("items", [])
        quota = data.get("quota_remaining", quota)
        print("%s: %d result(s)%s for %r" % (SITES[site], len(items), " (more exist)" if data.get("has_more") else "",
                                             a.query))
        for q in items:
            print()
            show(q, site)
        print()
    if quota is not None and quota < 50:
        print("(Stack Exchange quota left today: %d; set STACKEXCHANGE_KEY for more)" % quota)
    return 0


if __name__ == "__main__":
    sys.exit(main())
