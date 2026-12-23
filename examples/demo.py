#!/usr/bin/env python3
"""A one-minute demo of the guardrails, with no Claude and no network.

Usage: python examples/demo.py

Uses only the fictional applicant in tests/ (Alex Rivera). It runs the same
scripts the skills run:
  1. a resume becomes a draft evidence pack that nothing can use until approved;
  2. one line approves it;
  3. an oversold draft is checked against a finished pack and fails;
  4. a reapply cooldown blocks an application before any research starts.
Writes only to a temporary folder. Standard library only (Python 3.11+).
"""
import os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(ROOT, "shared", "scripts")
FIX = os.path.join(ROOT, "tests", "fixtures")


def run(script, *args):
    p = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(S, script), *args],
                       capture_output=True, text=True, encoding="utf-8")
    return p.returncode, (p.stdout + p.stderr).rstrip()


def step(n, title, cmd):
    print(f"\n{'=' * 72}\n{n}. {title}\n   $ {cmd}\n{'-' * 72}")


def show(text, first=None, pick=None):
    lines = text.splitlines()
    if pick:
        lines = [l for l in lines if any(p in l for p in pick)]
    if first and len(lines) > first:
        lines = lines[:first] + [f"   ... ({len(text.splitlines()) - first} more lines)"]
    print("\n".join("   " + l for l in lines))


def main():
    tmp = tempfile.mkdtemp(prefix="appskills-demo-")
    pack = os.path.join(tmp, "evidence")
    os.makedirs(pack)
    try:
        step(1, "Your resume becomes a draft evidence pack", "build_pack.py resume evidence/ resume.tex")
        _, out = run("build_pack.py", "resume", pack, os.path.join(ROOT, "tests", "script_fixtures", "resume.tex"))
        show(out, first=6)
        _, out = run("check_pack.py", pack)
        print("\n   Before you approve anything, no draft may use these claims:")
        show(out, pick=["FAIL", "unreviewed"], first=3)

        step(2, "You approve it with one line", "build_pack.py approve evidence/ all")
        _, out = run("build_pack.py", "approve", pack, "all")
        show(out, first=3)
        _, out = run("check_pack.py", pack)
        show(out.splitlines()[-1])

        step(3, "A draft that oversells is caught by script, not judgement",
             "check_claims.py ledger.toml draft_application.md")
        print("   The draft says: \"I am a first-author AI safety researcher and hackathon winner with a\n"
              "   first-class degree ... I led a team of 5 building an evaluation harness for Acme Bank\n"
              "   that cut model regression incidents by 40%.\"\n")
        code, out = run("check_claims.py", os.path.join(FIX, "ledger.toml"), os.path.join(FIX, "draft_application.md"))
        rel = out.replace(FIX + os.sep, "").replace(FIX + "/", "")
        show(rel, pick=['"first-author"', '"hackathon winner"', '"first-class degree"', '"led a team of 5"',
                        '"Acme Bank"', '"40%"', "FAIL,"])
        print(f"\n   exit code {code}: the skills refuse to hand over a draft until this passes.")

        step(4, "A reapply cooldown stops the application before any research",
             'check_history.py history.toml "Example Labs Research Engineer"')
        code, out = run("check_history.py", os.path.join(FIX, "history.toml"), "Example Labs Research Engineer",
                        "--today", "2025-09-01")
        show(out, first=8)
        print(f"\n   exit code {code} (2 = locked): /apply stops here and says when you can reapply.")

        print(f"\n{'=' * 72}\nThat is the mechanical layer. With Claude, the skills add sourced research,\n"
              "an expert panel and critic, and an independent auditor and blind reviewer.\n"
              "Start with: \"Set up my evidence pack from my resume.\"")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
