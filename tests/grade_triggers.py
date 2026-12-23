#!/usr/bin/env python3
"""Grade a skill-trigger run against tests/evals/triggers.json.

Usage: python tests/grade_triggers.py ANSWERS.md [ANSWERS2.md ...]
ANSWERS.md holds a table with rows "| id | skill |" (the skill name, or "none").
Prints accuracy on train, held-out test and overall, then every miss.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(paths):
    spec = json.load(open(os.path.join(ROOT, "tests", "evals", "triggers.json"), encoding="utf-8"))
    cases = {c["id"]: c for c in spec["cases"]}
    names = spec["candidates"] + ["none"]
    for p in paths:
        got = {}
        for line in open(p, encoding="utf-8"):
            m = re.match(r"\s*\|\s*(\d+)\s*\|\s*([^|]+?)\s*\|", line)
            if m and int(m.group(1)) in cases:
                low = m.group(2).lower()
                hit = next((n for n in names if n in low), low.strip("` "))
                got[int(m.group(1))] = hit
        score = {"train": [0, 0], "test": [0, 0]}
        misses = []
        for i, c in cases.items():
            ok = got.get(i) in c["accept"]
            score[c["split"]][0] += ok
            score[c["split"]][1] += 1
            if not ok:
                misses.append(f"  #{i} [{c['split']}] {c['text'][:70]!r}: got {got.get(i)}, want {'/'.join(c['accept'])}")
        tot = [score["train"][0] + score["test"][0], score["train"][1] + score["test"][1]]
        print(f"== {p}\n  train {score['train'][0]}/{score['train'][1]}   held-out test {score['test'][0]}/{score['test'][1]}   all {tot[0]}/{tot[1]}")
        print("\n".join(misses) if misses else "  no misses")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) if len(sys.argv) > 1 else print(__doc__))
