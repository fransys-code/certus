#!/usr/bin/env python3
"""Has an AI lab or a public catalogue already touched this problem? One call, public data, no key.

Sources (downloaded once a day into ~/.cache/certus, --refresh to force):
  - teorth/erdosproblems  data/problems.yaml: status, Lean status, OEIS ids, forum proof claims
  - teorth/erdosproblems wiki "AI contributions to Erdős problems" (frozen by its authors on
    30 Jun 2026: absence there says nothing about later work)
  - google-deepmind/formal-conjectures: file tree (ErdosProblems/, OEIS/, Mathoverflow/,
    Wikipedia/, Arxiv/, Paper/ ...)
  - openai/math CONTENTS.md: the 752 manuscripts in 380 result families

  known_results.py erdos 333 [1 2 ...]     status of Erdős problems, AI-wiki rows, Lean files
  known_results.py oeis A000108             Erdős problems citing it + formal-conjectures OEIS file
  known_results.py mo 10799                 formal-conjectures file for a MathOverflow question
  known_results.py search "unit distance"   words in formal-conjectures paths and in openai/math
                                            (+ full-text code search when GITHUB_TOKEN is set)

A hit means "look closer", a miss means "not in these catalogues": neither settles novelty
(see the novelty-check skill for the rest of the search).
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

UA = "certus-tools/0.3 (+https://github.com/fransys-code/certus)"
ERDOS_YAML = "https://raw.githubusercontent.com/teorth/erdosproblems/main/data/problems.yaml"
AI_WIKI = "https://raw.githubusercontent.com/wiki/teorth/erdosproblems/AI-contributions-to-Erd%C5%91s-problems.md"
AI_WIKI_PAGE = "https://github.com/teorth/erdosproblems/wiki/AI-contributions-to-Erd%C5%91s-problems"
FC_TREE = "https://api.github.com/repos/google-deepmind/formal-conjectures/git/trees/main?recursive=1"
FC_BLOB = "https://github.com/google-deepmind/formal-conjectures/blob/main/"
OAI_CONTENTS = "https://raw.githubusercontent.com/openai/math/main/CONTENTS.md"
OAI_BLOB = "https://github.com/openai/math/blob/main/"
CACHE = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "certus")
TTL = 24 * 3600


def fetch(url, name, refresh=False, headers=None):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not refresh and os.path.exists(path) and time.time() - os.path.getmtime(path) < TTL:
        with open(path, encoding="utf-8") as f:
            return f.read()
    h = {"User-Agent": UA}
    h.update(headers or {})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=60) as r:
            text = r.read().decode("utf-8", "replace")
    except Exception as e:
        if os.path.exists(path):  # stale cache beats nothing; say so
            print("(%s: %s; using cached copy from %s)" % (name, e, time.strftime(
                "%Y-%m-%d", time.localtime(os.path.getmtime(path)))), file=sys.stderr)
            with open(path, encoding="utf-8") as f:
                return f.read()
        raise
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return text


def gh_headers():
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    return {"Authorization": "Bearer " + tok} if tok else {}


# ---------- sources ----------

def erdos_blocks(refresh):
    text = fetch(ERDOS_YAML, "erdos-problems.yaml", refresh)
    blocks = {}
    for b in re.split(r"(?m)^(?=- number:)", text):
        m = re.match(r'- number:\s*"?(\d+)"?', b)
        if m:
            blocks[m.group(1)] = b.rstrip()
    return blocks


def wiki_rows(n, refresh):
    text = fetch(AI_WIKI, "erdos-ai-wiki.md", refresh)
    pat = re.compile(r"^\|\s*\[\[%s\]\]" % re.escape(n))
    rows = []
    for line in text.splitlines():
        if pat.match(line):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            rows.append(" | ".join(cells[1:5]))
    return rows


def fc_paths(refresh):
    data = json.loads(fetch(FC_TREE, "formal-conjectures-tree.json", refresh, gh_headers()))
    if data.get("truncated"):
        print("(formal-conjectures tree truncated by the GitHub API: path search is partial)", file=sys.stderr)
    return [t["path"] for t in data.get("tree", []) if t["path"].endswith(".lean")]


def oai_families(refresh):
    text = fetch(OAI_CONTENTS, "openai-math-CONTENTS.md", refresh)
    fams = []
    for b in re.split(r"(?m)^(?=\*\*\d{3}\. )", text):
        m = re.match(r"\*\*(\d{3})\. (.+?)\*\*", b)
        if not m:
            continue
        pdf = re.search(r"\]\((preprints/[^)]+)\)", b)
        fams.append({"id": m.group(1), "title": m.group(2).strip().rstrip("."), "text": b,
                     "pdf": OAI_BLOB + pdf.group(1) if pdf else ""})
    return fams


def code_search(words, repo):
    if not gh_headers():
        return None
    q = urllib.parse.quote("%s repo:%s" % (words, repo))
    req = urllib.request.Request("https://api.github.com/search/code?per_page=10&q=" + q,
                                 headers=dict({"User-Agent": UA, "Accept": "application/vnd.github+json"}, **gh_headers()))
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    return [i["html_url"] for i in data.get("items", [])]


# ---------- commands ----------

def cmd_erdos(nums, a):
    blocks = erdos_blocks(a.refresh)
    paths = set(fc_paths(a.refresh))
    for n in nums:
        n = n.lstrip("#")
        print("Erdős #%s  https://www.erdosproblems.com/%s" % (n, n))
        b = blocks.get(n)
        if b:
            for line in b.splitlines()[1:]:
                if line.strip():
                    print("   " + line.rstrip())
        else:
            print("   not in teorth/erdosproblems problems.yaml")
        fc = "FormalConjectures/ErdosProblems/%s.lean" % n
        print("   formal-conjectures: %s" % (FC_BLOB + fc if fc in paths else "no file " + fc))
        rows = wiki_rows(n, a.refresh)
        print("   AI wiki (frozen 30 Jun 2026): %s" % ("%d row(s)" % len(rows) if rows else "no row"))
        for r in rows:
            print("     - " + r)
        print()


def cmd_oeis(ids, a):
    blocks = erdos_blocks(a.refresh)
    paths = set(fc_paths(a.refresh))
    for s in ids:
        num = int(re.sub(r"\D", "", s))
        aid = "A%06d" % num
        print("%s  https://oeis.org/%s" % (aid, aid))
        hits = [n for n, b in blocks.items() if re.search(r'"%s"' % aid, b)]
        print("   Erdős problems citing it: %s" % (", ".join("#" + h for h in hits) if hits else "none"))
        fc = "FormalConjectures/OEIS/%d.lean" % num
        print("   formal-conjectures: %s" % (FC_BLOB + fc if fc in paths else "no file " + fc))
        print()


def cmd_mo(ids, a):
    paths = set(fc_paths(a.refresh))
    for q in ids:
        fc = "FormalConjectures/Mathoverflow/%s.lean" % q
        print("MathOverflow %s  https://mathoverflow.net/questions/%s" % (q, q))
        print("   formal-conjectures: %s" % (FC_BLOB + fc if fc in paths else "no file " + fc))


def cmd_search(words, a):
    terms = [w.lower() for w in words.split()]
    squash = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
    hits = [p for p in fc_paths(a.refresh) if all(squash(t) in squash(p) for t in terms)]
    print("formal-conjectures, file paths containing %r: %d" % (words, len(hits)))
    for p in hits[: a.n]:
        print("   " + FC_BLOB + p)
    fams = [f for f in oai_families(a.refresh) if all(t in f["text"].lower() for t in terms)]
    print("openai/math result families mentioning %r: %d" % (words, len(fams)))
    for f in fams[: a.n]:
        print("   %s. %s" % (f["id"], re.sub(r"\$`?|`?\$", "", f["title"])[:150]))
        if f["pdf"]:
            print("      " + f["pdf"])
    for repo in ("google-deepmind/formal-conjectures", "openai/math"):
        try:
            res = code_search(words, repo)
        except Exception as e:
            print("code search in %s failed: %s" % (repo, e))
            continue
        if res is None:
            print("full-text search in %s: set GITHUB_TOKEN (or search on github.com)" % repo)
            break
        print("full-text matches in %s: %d shown" % (repo, len(res)))
        for u in res:
            print("   " + u)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split("\n\n", 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["erdos", "oeis", "mo", "search"])
    ap.add_argument("args", nargs="+")
    ap.add_argument("-n", type=int, default=15, help="max hits printed per source (search)")
    ap.add_argument("--refresh", action="store_true", help="ignore the one-day cache")
    a = ap.parse_args()
    try:
        if a.what == "erdos":
            cmd_erdos(a.args, a)
        elif a.what == "oeis":
            cmd_oeis(a.args, a)
        elif a.what == "mo":
            cmd_mo(a.args, a)
        else:
            cmd_search(" ".join(a.args), a)
    except Exception as e:
        print("known_results: request failed: %s" % e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
