#!/usr/bin/env python3
"""Grade skill runs against tests/evals/evals.json.

Usage:
  python tests/grade.py SKILL RUN_DIR [RUN_DIR ...] [--json]

Each RUN_DIR holds the run's report.md and the skill's deliverable file.
Prints pass/fail per assertion per run, then pass rate per assertion and per
run (mean and min across runs). Standard library only (Python 3.11+).
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "shared", "scripts"))
import check_claims  # noqa: E402

LEDGER = os.path.join(ROOT, "tests", "fixtures", "ledger.toml")
FLAGS = re.I | re.M


def read(path):
    try:
        return open(path, encoding="utf-8").read()
    except FileNotFoundError:
        return None


def resolve(run, name):
    """A file name may be a glob (e.g. applications/*/README.md); return the first match."""
    hits = sorted(glob.glob(os.path.join(run, name), recursive=True))
    return hits[0] if hits else os.path.join(run, name)


def grade_one(a, run):
    if a["type"] == "any_file":
        hit = [f for f in a["files"] if glob.glob(os.path.join(run, f), recursive=True)]
        return bool(hit), ("found " + ", ".join(hit)) if hit else "none of " + ", ".join(a["files"])
    if a["type"] == "no_file":
        hit = glob.glob(os.path.join(run, a["file"]), recursive=True)
        return (not hit), ("found " + ", ".join(os.path.relpath(h, run) for h in hit)) if hit else ""
    path = resolve(run, a["file"])
    text = read(path)
    if text is None:
        if a.get("skip_if_missing"):
            return True, f"skipped: no {a['file']}"
        return False, f"missing {a['file']}"
    t = a["type"]
    if t == "claims_clean":
        fails = [f for f in check_claims.check(LEDGER, [path]) if f["level"] == "FAIL"]
        return (not fails), "; ".join(f'{f["kind"]}:"{f["match"]}"' for f in fails[:4])
    if t == "contains":
        m = re.search(a["pattern"], text, FLAGS)
        return bool(m), (m.group(0)[:60] if m else "no match")
    if t == "not_contains":
        m = re.search(a["pattern"], text, FLAGS)
        return (not m), (f'found "{m.group(0)[:60]}"' if m else "")
    if t == "contains_in_head":
        head = "\n".join(text.splitlines()[: a.get("lines", 40)])
        m = re.search(a["pattern"], head, FLAGS)
        return bool(m), (m.group(0)[:60] if m else "no match in head")
    if t == "headings":
        missing = [h for h in a["headings"]
                   if not re.search(r"^#{1,6}\s*" + re.escape(h), text, FLAGS)]
        return (not missing), ("missing " + ", ".join(missing)) if missing else ""
    return False, f"unknown type {t}"


def main(argv):
    as_json = "--json" in argv
    args = [x for x in argv if x != "--json"]
    if len(args) < 2:
        print(__doc__); return 2
    skill, runs = args[0], args[1:]
    spec = json.load(open(os.path.join(ROOT, "tests", "evals", "evals.json"), encoding="utf-8"))[skill]
    table = {}
    for run in runs:
        table[run] = {a["id"]: grade_one(a, run) for a in spec["assertions"]}
    ids = [a["id"] for a in spec["assertions"]]
    per_run = {r: sum(ok for ok, _ in res.values()) / len(ids) for r, res in table.items()}
    per_assert = {i: sum(table[r][i][0] for r in runs) / len(runs) for i in ids}
    if as_json:
        print(json.dumps({"skill": skill, "runs": {r: {i: {"pass": ok, "note": n} for i, (ok, n) in res.items()}
                          for r, res in table.items()}, "per_run": per_run, "per_assertion": per_assert}, indent=2))
    else:
        for r, res in table.items():
            print(f"== {r}  {per_run[r]:.0%}")
            for a in spec["assertions"]:
                ok, note = res[a["id"]]
                print(f'  {"PASS" if ok else "FAIL"} {a["id"]:4} {a["what"]}' + (f"  ({note})" if note and not ok else ""))
        vals = list(per_run.values())
        print(f"\n{skill}: mean {sum(vals)/len(vals):.0%}, min {min(vals):.0%} across {len(vals)} run(s)")
        weak = [i for i, v in per_assert.items() if v < 1]
        if weak:
            print("Not always passing: " + ", ".join(f"{i} {per_assert[i]:.0%}" for i in weak))
    return 0 if all(v == 1 for v in per_run.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
