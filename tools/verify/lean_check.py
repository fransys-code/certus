#!/usr/bin/env python3
"""Certus Lean checker: decide, with a tool and not with the agent's word, whether Lean declarations
are proved without escape hatches, and print what a fidelity auditor must read.

Subcommands (Python standard library only; needs `lake`/`lean` on PATH, e.g. via elan):

  check     build a Lean project and check declarations
  freeze    record the SHA-256 of statement files validated by a human (.certus/frozen-specs)
  frozen    verify the frozen statement files
  fidelity  recompute the verdict of a fidelity-auditor report (FIDELITY.md)

check, step by step (each step is PASS, FAIL, WARN or SKIPPED in the report):

  1. toolchain   `lake env lean --version` >= --min-lean (default 4.35.0: Lean kernel soundness
                 bugs were fixed up to v4.32.1 and six more found after it in 2026; Lean 4.35 also
                 ships `lake comparator` / `lake check`).
  2. frozen      statement files listed in .certus/frozen-specs still have their recorded hash.
  3. comparator  `lake comparator --json` if the project has a comparator.json (or --comparator-config)
                 AND the command exists AND bubblewrap is installed; runs BEFORE the build, as
                 comparator wants a project not yet built. Otherwise reported SKIPPED with the reason
                 (FAIL with --require-comparator). --comparator-bin runs the archived standalone
                 leanprover/comparator binary instead (`lake env <bin> <config>`).
  4. build       `lake build` (skip with --no-build).
  5. inspect     elaborate a generated file importing the modules, and for each declaration:
                 `#print axioms` equivalent (Lean.collectAxioms), the transitive dependencies inside
                 the project, attributes implemented_by / extern / csimp, unsafe / partial.
  6. axioms      only propext, Classical.choice, Quot.sound (+ --allow-axiom); sorryAx and the
                 auxiliary axioms of native_decide are refused.
  7. sources     the source range of every dependency inside the project is scanned (comments and
                 strings removed) for sorry, admit, native_decide, decide +native, axiom,
                 implemented_by, extern, csimp, unsafe, ofReduceBool, trustCompiler, skipKernelTC.
                 The same tokens elsewhere in the project are WARN only (a Challenge file has sorry
                 by design).
  8. challenge   with --challenge-module (or comparator.json's challenge_module) and the comparator
                 SKIPPED: weak fallback comparison of the fully explicit pretty-printed statements
                 and of the definitions they use, challenge vs solution. Not a substitute for
                 comparator; reported as such.

It also prints the elaborated statement (`#check` form and fully explicit form, coercions shown as
functions) and every project definition the statement uses (`#print` form), without any proof:
`--audit-out FILE` writes this packet in Markdown for the fidelity-auditor agent.

Exit codes: 0 every step PASS (or SKIPPED/WARN), 1 a step FAILED, 2 usage or environment error.

Examples:
  lean_check.py check --project lean/ --decl Solution:main_theorem --audit-out AUDIT.md
  lean_check.py check --project lean/ --decl main_theorem --module Solution --json
  lean_check.py freeze lean/Challenge.lean --by "A. Human"     # after human validation
  lean_check.py fidelity FIDELITY.md
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile

MIN_LEAN = "4.35.0"
STANDARD_AXIOMS = ("propext", "Classical.choice", "Quot.sound")
# never accepted, even with --allow-axiom: they mean "not proved" or "trust the compiler"
FORBIDDEN_AXIOMS = ("sorryAx", "Lean.ofReduceBool", "Lean.ofReduceNat", "Lean.trustCompiler", "ofReduceBool",
                    "ofReduceNat", "trustCompiler")
FROZEN_REL = os.path.join(".certus", "frozen-specs")
SPEC_BASENAMES = ("Challenge", "Spec")
SKIP_DIRS = {".lake", "lake-packages", ".git", "build", ".certus"}

# Tokens refused in the source of any declaration the checked one depends on.
FORBIDDEN = [
    ("sorry", r"\bsorry\b"),
    ("admit", r"\badmit\b"),
    ("native_decide", r"\bnative_decide\b"),
    ("decide +native", r"\bdecide\s*\+\s*native\b|\bdecide\s*\(\s*config\s*:=\s*\{[^}]*native"),
    ("axiom", r"(?<![\w.])axiom\s+[\w.«»]+"),
    ("implemented_by", r"\bimplemented_by\b"),
    ("extern", r"@\[[^\]]*\bextern\b"),
    ("csimp", r"\bcsimp\b"),
    ("unsafe", r"\bunsafe\b"),
    ("ofReduceBool", r"\bofReduceBool\b"),
    ("trustCompiler", r"\btrustCompiler\b"),
    ("skipKernelTC", r"\bskipKernelTC\b"),
]
# Tokens that do not break a proof by themselves but deserve the auditor's eye when in the project.
SUSPICIOUS = [
    ("metaprogramming", r"^\s*(elab|macro|macro_rules|syntax|initialize|builtin_initialize|run_cmd|run_elab|run_meta)\b"),
    ("#eval", r"^\s*#eval\b"),
    ("debug option", r"set_option\s+debug\."),
]


# --------------------------------------------------------------------------- small helpers

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_version(text):
    """'Lean (version 4.37.0, x86_64...)' or 'leanprover/lean4:v4.37.0-rc1' -> (4, 37, 0)."""
    m = re.search(r"(?:version\s+|:v|^v?)(\d+)\.(\d+)\.(\d+)", text.strip())
    if not m:
        return None
    return tuple(int(x) for x in m.groups())


def version_str(v):
    return ".".join(str(x) for x in v) if v else "?"


def strip_lean_comments(src):
    """Blank out comments (nested /- -/, --) and string literals, keeping newlines and columns."""
    out, i, n, depth = [], 0, len(src), 0
    while i < n:
        c = src[i]
        two = src[i:i + 2]
        if depth:
            if two == "/-":
                depth += 1
                out.append("  ")
                i += 2
            elif two == "-/":
                depth -= 1
                out.append("  ")
                i += 2
            else:
                out.append("\n" if c == "\n" else " ")
                i += 1
        elif two == "/-":
            depth = 1
            out.append("  ")
            i += 2
        elif two == "--":
            j = src.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i))
            i = j
        elif c == '"' and (i == 0 or src[i - 1] != "'"):
            j = i + 1
            while j < n and src[j] != '"':
                j += 2 if src[j] == "\\" else 1
            seg = src[i:j + 1]
            out.append("".join("\n" if ch == "\n" else " " for ch in seg))
            i = j + 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def scan_source(src, patterns=FORBIDDEN, lines=None):
    """[(line, label, text)] for patterns found in code (not comments/strings).
    `lines`: optional (first, last) 1-based inclusive range."""
    clean = strip_lean_comments(src).splitlines()
    raw = src.splitlines()
    hits = []
    lo, hi = (1, len(clean)) if lines is None else lines
    for k in range(max(lo, 1), min(hi, len(clean)) + 1):
        for label, pat in patterns:
            if re.search(pat, clean[k - 1]):
                hits.append((k, label, raw[k - 1].strip()[:160]))
    return hits


def module_map(project):
    """{module name: absolute path} for the project's own .lean files."""
    mods = {}
    for root, dirs, files in os.walk(project):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        for f in files:
            if not f.endswith(".lean") or f in ("lakefile.lean",):
                continue
            rel = os.path.relpath(os.path.join(root, f), project)[:-5]
            mods[rel.replace(os.sep, ".")] = os.path.join(root, f)
    return mods


def run(cmd, cwd, timeout):
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except FileNotFoundError:
        return None, "", "command not found: %s" % cmd[0]
    except subprocess.TimeoutExpired:
        return "timeout", "", "no answer after %ss" % timeout


def tail(text, k=8):
    return "\n".join(text.strip().splitlines()[-k:])


# --------------------------------------------------------------------------- frozen statements

def find_frozen(start):
    """Nearest .certus/frozen-specs at or above `start`, or None."""
    d = os.path.abspath(start)
    while True:
        p = os.path.join(d, FROZEN_REL)
        if os.path.isfile(p):
            return p
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent


def read_frozen(path):
    """[(sha256, relpath)] from a frozen-specs file (sha256sum format, '#' comments)."""
    entries = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            m = re.match(r"^([0-9a-f]{64})\s+\*?(.+)$", line)
            if m:
                entries.append((m.group(1), m.group(2).strip()))
    return entries


def check_frozen(path):
    """[(relpath, 'OK'|'CHANGED'|'MISSING')] relative to the directory holding .certus/."""
    base = os.path.dirname(os.path.dirname(path))
    res = []
    for h, rel in read_frozen(path):
        full = os.path.join(base, rel)
        if not os.path.isfile(full):
            res.append((rel, "MISSING"))
        else:
            res.append((rel, "OK" if sha256_file(full) == h else "CHANGED"))
    return res


def freeze(files, by, root):
    path = os.path.join(root, FROZEN_REL)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    entries = dict((rel, h) for h, rel in read_frozen(path)) if os.path.isfile(path) else {}
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    lines = []
    for f in files:
        rel = os.path.relpath(os.path.abspath(f), root)
        if rel.startswith(".."):
            raise ValueError("%s is outside %s" % (f, root))
        entries[rel] = sha256_file(f)
        lines.append("# %s frozen %s, validated by %s" % (rel, stamp, by))
    old = ""
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as fh:
            old = "".join(l for l in fh if l.startswith("#"))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("# Certus frozen statements (sha256sum format). Edit/Write on these files is refused by\n"
                 "# the Certus PreToolUse hook. Only a human unfreezes: remove the line, edit, re-validate,\n"
                 "# re-freeze with tools/verify/lean_check.py freeze FILE --by NAME.\n" if not old else old)
        for l in lines:
            fh.write(l + "\n")
        for rel in sorted(entries):
            fh.write("%s  %s\n" % (entries[rel], rel))
    return path


# --------------------------------------------------------------------------- fidelity report

FIDELITY_ITEMS = ["quantifiers", "parameters", "junk-values", "coercions", "conventions",
                  "definitions", "core", "satisfiable", "strength", "boundary"]
CRITICAL_ITEMS = {"quantifiers", "parameters", "definitions", "core", "satisfiable", "strength"}
NA_ALLOWED = {"junk-values", "coercions", "conventions"}
RESULTS = {"OK", "RESERVATION", "FAIL", "N/A"}
VERDICTS = ("FAITHFUL", "FAITHFUL_WITH_RESERVATIONS", "UNFAITHFUL")


def parse_fidelity(text):
    """Parse a FIDELITY.md written by the fidelity-auditor agent."""
    rep = {"stated": None, "statement_file": None, "statement_sha256": None, "rows": {}, "errors": []}
    body = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    for key, pat in (("stated", r"^\s*\**Verdict\**\s*:\s*\**`?([A-Z_]+)`?"),
                     ("statement_file", r"^\s*\**Lean statement file\**\s*:\s*`?([^`\n]+?)`?\s*$"),
                     ("statement_sha256", r"^\s*\**Lean statement sha256\**\s*:\s*`?([0-9a-f]{64})`?")):
        m = re.search(pat, body, flags=re.M | re.I)
        if m:
            rep[key] = m.group(1).strip()
    header = None
    for line in body.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            if header is not None and rep["rows"]:
                break
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        low = [c.lower() for c in cells]
        if header is None:
            if "item" in low and "result" in low:
                header = {"item": low.index("item"), "result": low.index("result"),
                          "note": low.index("note") if "note" in low else None}
            continue
        if all(re.fullmatch(r":?-+:?", c) for c in cells if c):
            continue
        if len(cells) <= max(header["item"], header["result"]):
            continue
        item = cells[header["item"]].strip("`* ").lower()
        result = cells[header["result"]].strip("`* ").upper()
        note = cells[header["note"]].strip() if header["note"] is not None and header["note"] < len(cells) else ""
        if item in rep["rows"]:
            rep["errors"].append("item %s appears twice" % item)
        rep["rows"][item] = {"result": result, "note": note}
    if header is None:
        rep["errors"].append("no fidelity table (columns Item and Result)")
    return rep


def fidelity_verdict(rep):
    """Deterministic verdict from the table, following the rules of agents/fidelity-auditor.md."""
    reasons, fails, reservations = [], [], []
    for item in FIDELITY_ITEMS:
        row = rep["rows"].get(item)
        if row is None:
            fails.append(item)
            reasons.append("%s: missing row" % item)
            continue
        r, note = row["result"], row["note"].strip(" -—")
        if r not in RESULTS:
            fails.append(item)
            reasons.append("%s: result %r is not one of OK, RESERVATION, FAIL, N/A" % (item, r))
        elif r == "FAIL":
            fails.append(item)
            reasons.append("%s: FAIL" % item)
        elif r == "N/A":
            if item not in NA_ALLOWED or not note:
                fails.append(item)
                reasons.append("%s: N/A not allowed here (or no note)" % item)
        elif r == "RESERVATION":
            if item in CRITICAL_ITEMS:
                fails.append(item)
                reasons.append("%s: critical item, a reservation counts as FAIL" % item)
            elif not note:
                fails.append(item)
                reasons.append("%s: reservation without a note" % item)
            else:
                reservations.append(item)
        elif r == "OK" and item == "satisfiable" and not re.search(r"witness|témoin|example|instance", note, re.I):
            fails.append(item)
            reasons.append("satisfiable: OK needs an explicit witness in the note")
    unknown = sorted(set(rep["rows"]) - set(FIDELITY_ITEMS))
    if unknown:
        reasons.append("extra rows ignored: " + ", ".join(unknown))
    if fails or rep["errors"]:
        v = "UNFAITHFUL"
    elif reservations:
        v = "FAITHFUL_WITH_RESERVATIONS"
    else:
        v = "FAITHFUL"
    return v, rep["errors"] + reasons


def check_fidelity_file(path, base=None):
    """Return {ok, verdict, stated, problems, statement_file}. ok means FAITHFUL, the stated verdict
    equals the computed one, and the audited statement file still has the audited hash."""
    with open(path, encoding="utf-8", errors="replace") as f:
        rep = parse_fidelity(f.read())
    verdict, problems = fidelity_verdict(rep)
    problems = list(problems)
    if rep["stated"] not in VERDICTS:
        problems.append("no 'Verdict:' line with FAITHFUL, FAITHFUL_WITH_RESERVATIONS or UNFAITHFUL")
    elif rep["stated"] != verdict:
        problems.append("stated verdict %s but the table gives %s" % (rep["stated"], verdict))
    base = base or os.path.dirname(os.path.abspath(path))
    if not rep["statement_file"] or not rep["statement_sha256"]:
        problems.append("'Lean statement file:' and 'Lean statement sha256:' lines are required")
    else:
        sf = os.path.join(base, rep["statement_file"])
        if not os.path.isfile(sf):
            problems.append("audited statement file not found: %s" % rep["statement_file"])
        elif sha256_file(sf) != rep["statement_sha256"]:
            problems.append("%s changed since the audit (sha256 differs): audit again" % rep["statement_file"])
    ok = verdict == "FAITHFUL" and rep["stated"] == verdict and not [
        p for p in problems if not p.startswith("extra rows")]
    return {"ok": ok, "verdict": verdict, "stated": rep["stated"], "problems": problems,
            "statement_file": rep["statement_file"]}


# --------------------------------------------------------------------------- Lean inspection

META_TEMPLATE = r"""
import Lean
open Lean Meta Elab Command

def certusTargets : Array Name := #[__TARGETS__]
def certusProjectModules : Array Name := #[__MODULES__]

#eval show CommandElabM Unit from do
  let env ← getEnv
  let modOf (n : Name) : Option Name :=
    (env.getModuleIdxFor? n).map fun i => env.header.moduleNames[i.toNat]!
  let inProject (n : Name) : Bool := match modOf n with
    | some m => certusProjectModules.contains m
    | none => false
  let pp (e : Expr) (explicit : Bool) : CommandElabM String := liftTermElabM do
    let f ← if explicit then
        withOptions (fun o => (o.setBool `pp.coercions false).setBool `pp.explicit true) (ppExpr e)
      else ppExpr e
    return toString f
  let kindOf : ConstantInfo → String
    | .defnInfo _ => "def" | .thmInfo _ => "theorem" | .axiomInfo _ => "axiom"
    | .opaqueInfo _ => "opaque" | .quotInfo _ => "quot" | .inductInfo _ => "inductive"
    | .ctorInfo _ => "constructor" | .recInfo _ => "recursor"
  let info (n : Name) : CommandElabM Json := do
    let some ci := env.find? n | return Json.mkObj [("name", toJson n), ("error", "unknown")]
    let rng ← liftCoreM (findDeclarationRanges? n)
    let mut fields : List (String × Json) := [("name", toJson n), ("kind", toJson (kindOf ci)),
      ("module", toJson ((modOf n).map toString)), ("type", toJson (← pp ci.type false)),
      ("unsafe", toJson ci.isUnsafe), ("partial", toJson ci.isPartial),
      ("extern", toJson (isExtern env n)),
      ("implemented_by", toJson ((Compiler.implementedByAttr.getParam? env n).map toString)),
      ("csimp", toJson (Compiler.hasCSimpAttribute env n))]
    if let some r := rng then
      fields := fields ++ [("line", toJson r.range.pos.line), ("end_line", toJson r.range.endPos.line)]
    if let .defnInfo d := ci then
      fields := fields ++ [("value", toJson (← pp d.value false))]
    if let .inductInfo d := ci then
      let mut cs : Array Json := #[]
      for c in d.ctors do
        if let some cc := env.find? c then
          cs := cs.push (Json.mkObj [("name", toJson c), ("type", toJson (← pp cc.type false))])
      fields := fields ++ [("constructors", Json.arr cs)]
    return Json.mkObj fields
  -- transitive closure inside the project; `stmtOnly` never enters the proof of a theorem
  let closure (roots : Array Name) (stmtOnly : Bool) : Array Name := Id.run do
    let mut seen : NameSet := {}
    let mut todo := roots
    let mut proj : Array Name := #[]
    while h : todo.size > 0 do
      let n := todo.back
      todo := todo.pop
      if seen.contains n then continue
      seen := seen.insert n
      let some ci := env.find? n | continue
      if !inProject n then continue
      proj := proj.push n
      let mut es := #[ci.type]
      match ci with
      | .thmInfo d => if !stmtOnly then es := es.push d.value
      | .defnInfo d => es := es.push d.value
      | .opaqueInfo d => es := es.push d.value
      | .inductInfo d => for c in d.ctors do todo := todo.push c
      | .ctorInfo d => todo := todo.push d.induct
      | .recInfo d => todo := todo.push d.getMajorInduct
      | _ => pure ()
      for e in es do
        for c in e.getUsedConstants do
          if !seen.contains c then todo := todo.push c
    return proj
  let mut out : Array Json := #[]
  for n in certusTargets do
    let some ci := env.find? n | do
      out := out.push (Json.mkObj [("name", toJson n), ("error", "unknown declaration")])
      continue
    let axs ← liftCoreM (collectAxioms n)
    let mut depInfo : Array Json := #[]
    for d in closure #[n] false do depInfo := depInfo.push (← info d)
    let mut stmtDefs : Array Json := #[]
    for d in closure #[n] true do
      if d != n then stmtDefs := stmtDefs.push (← info d)
    let mut extNames : Array Json := #[]
    for d in ci.type.getUsedConstants do
      if !inProject d then
        if let some c := env.find? d then
          extNames := extNames.push (Json.mkObj [("name", toJson d), ("type", toJson (← pp c.type false))])
    out := out.push (Json.mkObj [("name", toJson n), ("kind", toJson (kindOf ci)),
      ("module", toJson ((modOf n).map toString)),
      ("statement", toJson (← pp ci.type false)), ("statement_explicit", toJson (← pp ci.type true)),
      ("axioms", toJson axs), ("dependencies", Json.arr depInfo),
      ("statement_definitions", Json.arr stmtDefs), ("statement_external_constants", Json.arr extNames)])
  IO.println "CERTUS-JSON-BEGIN-__NONCE__"
  IO.println (Json.compress (Json.arr out))
  IO.println "CERTUS-JSON-END-__NONCE__"
"""


def lean_name(n):
    """Lean name literal. Refuses anything that could escape the «» quoting or the backtick literal
    (the name ends up inside generated Lean source)."""
    if not n or re.search(r"[«»`\"\\\s()\[\]{}:;,]", n) or ".." in n or n.startswith(".") or n.endswith("."):
        raise ValueError("unsafe Lean name: %r" % n)
    parts = n.split(".")
    return "`" + ".".join("«%s»" % p if not re.fullmatch(r"[A-Za-z_][\w']*", p) else p for p in parts)


def build_meta(imports, targets, project_modules, nonce="0"):
    for m in imports:
        lean_name(m)  # same safety rule for imported module names
    head = "".join("import %s\n" % m for m in imports)
    return head + META_TEMPLATE.replace("__TARGETS__", ", ".join(lean_name(t) for t in targets)) \
        .replace("__MODULES__", ", ".join(lean_name(m) for m in project_modules)).replace("__NONCE__", nonce)


def parse_meta_output(stdout, nonce="0"):
    """The JSON block between the per-run markers; None if absent or if the marker appears more than
    once (project code printing a forged block)."""
    begin, end = "CERTUS-JSON-BEGIN-" + nonce, "CERTUS-JSON-END-" + nonce
    if stdout.count(begin) != 1 or stdout.count(end) != 1:
        return None
    m = re.search(re.escape(begin) + r"\s*\n(.*?)\n\s*" + re.escape(end), stdout, flags=re.S)
    if not m:
        return None
    return json.loads(m.group(1))


def inspect(project, imports, targets, project_modules, timeout):
    """Run the generated Lean file through `lake env lean`; return (decls or None, error text)."""
    tmpdir = tempfile.mkdtemp(prefix="certus-lean-")
    try:
        f = os.path.join(tmpdir, "CertusInspect.lean")
        with open(f, "w", encoding="utf-8") as fh:
            nonce = secrets.token_hex(16)
            fh.write(build_meta(imports, targets, project_modules, nonce))
        code, out, err = run(["lake", "env", "lean", f], project, timeout)
        decls = parse_meta_output(out, nonce) if code == 0 else None
        if decls is None:
            return None, "lake env lean failed (%s): %s" % (code, tail(out + "\n" + err))
        return decls, ""
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


# --------------------------------------------------------------------------- analysis (pure)

def analyse_decl(d, allowed_axioms, sources):
    """Problems for one inspected declaration. `sources`: {module: source text}."""
    problems = []
    if d.get("error"):
        return ["%s: %s" % (d["name"], d["error"])]
    for ax in d.get("axioms", []):
        never = (ax in FORBIDDEN_AXIOMS or "native_decide" in ax or "nativeDecide" in ax
                 or ax.split(".")[-1] in ("ofReduceBool", "ofReduceNat", "trustCompiler"))
        if ax in allowed_axioms and not never:  # --allow-axiom can never admit these
            continue
        if ax == "sorryAx":
            problems.append("uses sorry (sorryAx in #print axioms)")
        elif "native_decide" in ax or ax in ("Lean.ofReduceBool", "Lean.ofReduceNat", "Lean.trustCompiler"):
            problems.append("uses native_decide / the compiler (axiom %s)" % ax)
        else:
            problems.append("non-standard axiom %s" % ax)
    for dep in d.get("dependencies", []):
        where = "%s (%s:%s)" % (dep["name"], dep.get("module"), dep.get("line", "?"))
        if dep.get("kind") == "axiom":
            problems.append("depends on axiom %s" % where)
        if dep.get("implemented_by"):
            problems.append("@[implemented_by %s] on %s" % (dep["implemented_by"], where))
        if dep.get("extern"):
            problems.append("@[extern] on %s" % where)
        if dep.get("csimp"):
            problems.append("@[csimp] on %s" % where)
        if dep.get("unsafe"):
            problems.append("unsafe declaration %s" % where)
        if dep.get("partial"):
            problems.append("partial (opaque) definition %s" % where)
        src = sources.get(dep.get("module"))
        if src is not None and dep.get("line"):
            for line, label, text in scan_source(src, FORBIDDEN, (dep["line"], dep.get("end_line", dep["line"]))):
                problems.append("%s in source of %s, line %d: %s" % (label, dep["name"], line, text))
    seen, uniq = set(), []
    for p in problems:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    return uniq


def statement_signature(d):
    """What a weak challenge/solution comparison looks at."""
    defs = sorted((x["name"], x.get("type"), x.get("value"), json.dumps(x.get("constructors")))
                  for x in d.get("statement_definitions", []))
    return d.get("statement_explicit"), defs


def audit_packet(decls, project, lean_version):
    """Markdown for the fidelity auditor: statements and definitions, never proofs."""
    out = ["# Lean statements to audit", "",
           "Generated by tools/verify/lean_check.py (Lean %s, project %s). Proofs are deliberately absent." % (
               lean_version, project), ""]
    for d in decls:
        out.append("## `%s`" % d["name"])
        if d.get("error"):
            out += ["", "Error: " + d["error"], ""]
            continue
        out += ["", "Module: `%s`. Kind: %s." % (d.get("module"), d.get("kind")), "",
                "Statement (`#check`):", "", "```lean", d["statement"], "```", "",
                "Fully explicit (implicit arguments, instances, coercions shown as functions):", "",
                "```lean", d["statement_explicit"], "```", ""]
        defs = d.get("statement_definitions", [])
        out.append("### Project definitions used by the statement (`#print`)")
        out.append("")
        if not defs:
            out += ["None: the statement uses only library constants.", ""]
        for x in defs:
            body = "%s %s : %s" % (x.get("kind"), x["name"], x.get("type"))
            if x.get("value") is not None:
                body += " :=\n  " + x["value"]
            for c in x.get("constructors") or []:
                body += "\n  | %s : %s" % (c["name"], c["type"])
            flags = [k for k in ("implemented_by", "extern", "csimp", "unsafe", "partial") if x.get(k)]
            out += ["```lean", body, "```"]
            if flags:
                out.append("Attributes: " + ", ".join(flags))
            out.append("")
        ext = d.get("statement_external_constants", [])
        if ext:
            out += ["### Library constants in the statement", ""]
            out += ["- `%s : %s`" % (x["name"], x["type"].replace("\n", " ")) for x in ext]
            out.append("")
    return "\n".join(out)


# --------------------------------------------------------------------------- check command

def step(report, name, status, detail=""):
    report["steps"].append({"step": name, "status": status, "detail": detail})


def cmd_check(a):
    project = os.path.abspath(a.project)
    report = {"project": project, "lean_version": None, "steps": [], "declarations": [], "ok": False}
    if not os.path.isdir(project) or not (os.path.exists(os.path.join(project, "lakefile.toml"))
                                          or os.path.exists(os.path.join(project, "lakefile.lean"))):
        print("lean_check: %s is not a Lake project (no lakefile)" % project, file=sys.stderr)
        return 2, report
    if not shutil.which("lake"):
        print("lean_check: `lake` not on PATH (install elan: https://github.com/leanprover/elan)", file=sys.stderr)
        return 2, report
    mods = module_map(project)
    targets, imports = [], list(a.module or [])
    for spec in a.decl:
        if ":" in spec:
            mod, name = spec.split(":", 1)
            if mod not in imports:
                imports.append(mod)
            targets.append(name)
        else:
            targets.append(spec)
    if not imports:
        imports = [m for m in sorted(mods) if m.split(".")[-1] not in SPEC_BASENAMES]
    for m in imports:
        if m not in mods:
            print("lean_check: module %s not found in %s" % (m, project), file=sys.stderr)
            return 2, report

    # 1. toolchain
    code, out, err = run(["lake", "env", "lean", "--version"], project, 600)
    v = parse_version(out) if code == 0 else None
    report["lean_version"] = version_str(v)
    minv = max(parse_version(a.min_lean) or (0, 0, 0), parse_version(MIN_LEAN))  # can raise the floor, not lower it
    if v is None:
        step(report, "toolchain", "FAIL", "cannot read the Lean version: %s" % tail(out + err, 3))
    elif v < minv:
        step(report, "toolchain", "FAIL", "Lean %s < %s (2026 kernel soundness fixes; pin a newer "
             "lean-toolchain)" % (version_str(v), version_str(minv)))
    else:
        step(report, "toolchain", "PASS", "Lean %s >= %s" % (version_str(v), a.min_lean))

    # 2. frozen statements
    fpath = find_frozen(a.claim_dir or project)
    if fpath:
        res = check_frozen(fpath)
        bad = ["%s %s" % (rel, s) for rel, s in res if s != "OK"]
        step(report, "frozen", "FAIL" if bad else "PASS",
             ("; ".join(bad) if bad else "%d frozen file(s) unchanged" % len(res)) + " (%s)" % fpath)
    else:
        step(report, "frozen", "SKIPPED", "no .certus/frozen-specs: the statement was never frozen")

    # 3. comparator (before the build)
    cfg = a.comparator_config or os.path.join(project, "comparator.json")
    challenge_module = a.challenge_module
    comparator_done = False
    if os.path.isfile(cfg):
        try:
            with open(cfg) as fh:
                challenge_module = challenge_module or json.load(fh).get("challenge_module")
        except (OSError, ValueError):
            pass
        why = None
        if a.no_comparator:
            why = "disabled by --no-comparator"
        elif a.comparator_bin:
            cmd = ["lake", "env", a.comparator_bin, os.path.abspath(cfg)]
        else:
            hc, _, _ = run(["lake", "comparator", "--help"], project, 120)
            if hc != 0:
                why = "this Lake has no `lake comparator` (Lean >= 4.35 needed)"
            elif not shutil.which("bwrap"):
                why = "bubblewrap (bwrap) not installed: `lake comparator` refuses to run unsandboxed"
            cmd = ["lake", "comparator", "--json", "--config", os.path.abspath(cfg)] + (
                ["--paranoid"] if a.paranoid else [])
        if why is None:
            if os.path.isdir(os.path.join(project, ".lake")):
                report.setdefault("notes", []).append(
                    "comparator ran on a project with an existing .lake: for the final run use a fresh clone")
            code, out, err = run(cmd, project, a.timeout)
            if code == 0:
                step(report, "comparator", "PASS", "accepted: " + " ".join(cmd[:3]))
                comparator_done = True
            elif code is None:  # never started: the binary is missing
                why = "could not start: %s" % tail(out + err, 3)
            else:  # launched, then rejected, crashed or timed out: never a silent skip
                step(report, "comparator", "FAIL", "comparator %s: %s" % (
                    "rejected" if code == 1 else "ended with %s" % code, tail(out + err, 6)))
        if why is not None:
            step(report, "comparator", "FAIL" if a.require_comparator else "SKIPPED", why)
    else:
        step(report, "comparator", "FAIL" if a.require_comparator else "SKIPPED",
             "no comparator.json in the project (Challenge/Solution layout not set up)")

    # 4. build
    if a.no_build:
        step(report, "build", "SKIPPED", "--no-build")
    else:
        code, out, err = run(["lake", "build"], project, a.timeout)
        if code == 0:
            nsorry = len(re.findall(r"declaration uses `?sorry`?", out + err))
            step(report, "build", "PASS", "lake build OK" + (
                "; %d declaration(s) with sorry somewhere in the project" % nsorry if nsorry else ""))
        else:
            step(report, "build", "FAIL", "lake build exit %s: %s" % (code, tail(out + err)))
            return finish(report, a)

    # 5-7. inspect, axioms, sources
    decls, err = inspect(project, imports, targets, sorted(mods), a.timeout)
    if decls is None:
        step(report, "inspect", "FAIL", err)
        return finish(report, a)
    step(report, "inspect", "PASS", "imports: " + ", ".join(imports))
    sources = {}
    for m, p in mods.items():
        with open(p, encoding="utf-8", errors="replace") as fh:
            sources[m] = fh.read()
    allowed = (set(STANDARD_AXIOMS) | set(a.allow_axiom or [])) - set(FORBIDDEN_AXIOMS)
    dep_lines = {}
    for d in decls:
        probs = analyse_decl(d, allowed, sources)
        d["problems"] = probs
        report["declarations"].append(d)
        step(report, "decl %s" % d["name"], "FAIL" if probs else "PASS",
             "; ".join(probs) if probs else "axioms: %s" % (", ".join(d.get("axioms", [])) or "none"))
        for dep in d.get("dependencies", []):
            if dep.get("line"):
                dep_lines.setdefault(dep.get("module"), set()).update(
                    range(dep["line"], dep.get("end_line", dep["line"]) + 1))
    elsewhere = []
    for m, src in sorted(sources.items()):
        for line, label, text in scan_source(src, FORBIDDEN + SUSPICIOUS):
            if line not in dep_lines.get(m, ()):
                elsewhere.append("%s:%d %s" % (os.path.relpath(mods[m], project), line, label))
    if elsewhere:
        step(report, "project scan", "WARN", "outside the checked declarations: " + "; ".join(elsewhere[:20])
             + (" …" if len(elsewhere) > 20 else ""))
    else:
        step(report, "project scan", "PASS", "no escape hatch anywhere in the project sources")

    # 8. weak challenge comparison
    if challenge_module and not comparator_done:
        if challenge_module not in mods:
            step(report, "challenge", "FAIL", "challenge module %s not found" % challenge_module)
        else:
            cdecls, err = inspect(project, [challenge_module], targets, sorted(mods), a.timeout)
            if cdecls is None:
                step(report, "challenge", "FAIL", err)
            else:
                cmap = {d["name"]: d for d in cdecls}
                diffs = []
                for d in decls:
                    c = cmap.get(d["name"])
                    if c is None or c.get("error"):
                        diffs.append("%s absent from %s" % (d["name"], challenge_module))
                    elif statement_signature(c) != statement_signature(d):
                        diffs.append("%s: statement or definitions differ from %s" % (d["name"], challenge_module))
                step(report, "challenge", "FAIL" if diffs else "PASS",
                     "; ".join(diffs) if diffs else "weak comparison (pretty-printed statements and "
                     "definitions identical to %s); not a substitute for lake comparator" % challenge_module)
    if a.audit_out:
        with open(a.audit_out, "w", encoding="utf-8") as fh:
            fh.write(audit_packet(decls, project, report["lean_version"]) + "\n")
        report["audit_packet"] = os.path.abspath(a.audit_out)
    return finish(report, a)


def finish(report, a):
    report["ok"] = all(s["status"] in ("PASS", "SKIPPED", "WARN") for s in report["steps"]) and bool(
        report["declarations"]) and all(not d.get("problems") for d in report["declarations"])
    return (0 if report["ok"] else 1), report


def format_check(report, with_statements=True):
    lines = ["lean_check: %s (Lean %s)" % (report["project"], report["lean_version"])]
    for s in report["steps"]:
        lines.append("  [%-7s] %s%s" % (s["status"], s["step"], (" - " + s["detail"]) if s["detail"] else ""))
    for n in report.get("notes", []):
        lines.append("  note: " + n)
    if with_statements:
        for d in report["declarations"]:
            if d.get("error"):
                continue
            lines += ["", "  #check %s" % d["name"], "    " + d["statement"].replace("\n", "\n    ")]
            for x in d.get("statement_definitions", []):
                lines.append("    uses %s %s : %s%s" % (x.get("kind"), x["name"], x.get("type"),
                                                       (" := " + x["value"]) if x.get("value") else ""))
    lines.append("  => %s" % ("OK" if report["ok"] else "FAILED"))
    return "\n".join(lines)


# --------------------------------------------------------------------------- CLI

def main(argv=None):
    ap = argparse.ArgumentParser(allow_abbrev=False, description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="See the module docstring (python3 lean_check.py --help-long).")
    ap.add_argument("--help-long", action="store_true", help="print the full documentation")
    sub = ap.add_subparsers(dest="cmd")

    c = sub.add_parser("check", allow_abbrev=False, help="build and check declarations")
    c.add_argument("--project", required=True, help="Lake project root (lakefile + lean-toolchain)")
    c.add_argument("--decl", action="append", required=True,
                   help="declaration to check, `Name` or `Module:Name` (repeatable)")
    c.add_argument("--module", action="append", help="module to import (repeatable); default: the "
                   "modules of Module:Name, else every project module except Challenge/Spec")
    c.add_argument("--allow-axiom", action="append", help="extra permitted axiom (say why in CLAIM.md)")
    c.add_argument("--min-lean", default=MIN_LEAN, help="minimum Lean version (default %(default)s)")
    c.add_argument("--comparator-config", help="comparator JSON (default: <project>/comparator.json)")
    c.add_argument("--comparator-bin", help="standalone leanprover/comparator binary (archived)")
    c.add_argument("--require-comparator", action="store_true", help="FAIL instead of SKIPPED when "
                   "the comparator cannot run")
    c.add_argument("--no-comparator", action="store_true")
    c.add_argument("--paranoid", action="store_true", help="lake comparator --paranoid (all bundled kernels)")
    c.add_argument("--challenge-module", help="module with the frozen statement, for the weak comparison")
    c.add_argument("--claim-dir", help="where to look for .certus/frozen-specs (default: project and parents)")
    c.add_argument("--no-build", action="store_true")
    c.add_argument("--audit-out", help="write the auditor packet (statements + definitions, no proofs)")
    c.add_argument("--timeout", type=float, default=3600, help="per Lean/Lake command, seconds")
    c.add_argument("--json", action="store_true")

    f = sub.add_parser("freeze", allow_abbrev=False, help="record the hash of statement files validated by a human")
    f.add_argument("files", nargs="+")
    f.add_argument("--by", required=True, help="the human who validated the statement")
    f.add_argument("--root", default=".", help="directory holding .certus/ (default: current, next to CLAIM.md)")

    z = sub.add_parser("frozen", allow_abbrev=False, help="verify frozen statement files")
    z.add_argument("--root", default=".")

    v = sub.add_parser("fidelity", allow_abbrev=False, help="recompute the verdict of a FIDELITY.md")
    v.add_argument("report")
    v.add_argument("--json", action="store_true")

    a = ap.parse_args(argv)
    if a.help_long:
        print(__doc__)
        return 0
    if a.cmd == "check":
        code, rep = cmd_check(a)
        if rep.get("project") and (rep["steps"] or code != 2):
            print(json.dumps(rep, indent=2, ensure_ascii=False) if a.json else format_check(rep))
        return code
    if a.cmd == "freeze":
        for p in a.files:
            if not os.path.isfile(p):
                print("lean_check: no such file %s" % p, file=sys.stderr)
                return 2
        try:
            path = freeze(a.files, a.by, os.path.abspath(a.root))
        except ValueError as e:
            print("lean_check: %s" % e, file=sys.stderr)
            return 2
        print("frozen in %s" % path)
        return 0
    if a.cmd == "frozen":
        p = os.path.join(os.path.abspath(a.root), FROZEN_REL)
        if not os.path.isfile(p):
            print("no %s" % p)
            return 1
        res = check_frozen(p)
        for rel, s in res:
            print("  [%-7s] %s" % (s, rel))
        return 0 if all(s == "OK" for _, s in res) else 1
    if a.cmd == "fidelity":
        if not os.path.isfile(a.report):
            print("lean_check: no such file %s" % a.report, file=sys.stderr)
            return 2
        r = check_fidelity_file(a.report)
        if a.json:
            print(json.dumps(r, indent=2, ensure_ascii=False))
        else:
            print("fidelity: computed %s, stated %s" % (r["verdict"], r["stated"]))
            for p in r["problems"]:
                print("  - " + p)
            print("  => %s" % ("FAITHFUL (accepted)" if r["ok"] else "not accepted for 'Lean (faithful)'"))
        return 0 if r["ok"] else 1
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
