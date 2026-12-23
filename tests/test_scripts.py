#!/usr/bin/env python3
"""Deterministic tests for shared/scripts against the fictional fixtures.

Usage: python tests/test_scripts.py
Exits 1 if any test fails. Standard library only (Python 3.11+).
"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(ROOT, "shared", "scripts")
F = os.path.join(ROOT, "tests", "fixtures")


def run(script, *args):
    p = subprocess.run([sys.executable, os.path.join(S, script), *args], capture_output=True, text=True)
    return p.returncode, p.stdout


CASES = [
    # (name, script, args, expected exit, text that must appear in stdout)
    ("draft has never-use and confidential claims", "check_claims.py",
     [f"{F}/ledger.toml", f"{F}/draft_application.md"], 1, "10 FAIL"),
    ("base resume leaks a confidential phrase", "check_claims.py",
     [f"{F}/ledger.toml", f"{F}/base_resume_research.md"], 1, "used across product teams"),
    ("links, emails and phone numbers are not flagged as claims", "check_claims.py",
     [f"{F}/ledger.toml", os.path.join(ROOT, "tests", "script_fixtures", "contacts_and_links.md")], 0, "0 FAIL, 0 WARN"),
    ("struck-through quotes are skipped with --skip-struck", "check_claims.py",
     [f"{F}/ledger.toml", os.path.join(ROOT, "tests", "script_fixtures", "feedback_struck.md"), "--skip-struck"], 0, "0 FAIL"),
    ("struck-through quotes still fail without the flag", "check_claims.py",
     [f"{F}/ledger.toml", os.path.join(ROOT, "tests", "script_fixtures", "feedback_struck.md")], 1, "FAIL"),
    ("draft is under the 200-word minimum", "check_words.py",
     [f"{F}/draft_application.md", "--limit", "400", "--field", "Draft=200-400"], 1, "needs 200-400"),
    ("placeholder and site-root links are flagged", "check_links.py",
     [f"{F}/base_resume_research.md", "--offline"], 0, "WARN"),
    ("bare links without a scheme are checked", "check_links.py",
     [os.path.join(ROOT, "tests", "script_fixtures", "contacts_and_links.md"), "--offline"], 0, "https://github.com/example-user"),
    ("prior MATS rejection is found", "check_history.py",
     [F, "MATS Summer 2027", "--today", "2026-12-23"], 0, "Winter 2025 cohort | Rejected"),
    ("org alias matches", "check_history.py",
     [F, "ML Alignment & Theory Scholars", "--today", "2026-12-23"], 0, "1 prior application"),
    ("active lock blocks", "check_history.py",
     [F, "Example Labs Research Engineer", "--today", "2025-10-01"], 2, "BLOCKED"),
    ("expired lock does not block", "check_history.py",
     [F, "Example Labs Research Engineer", "--today", "2026-01-01"], 0, "LOCK expired"),
    ("unknown target is clean", "check_history.py",
     [F, "Anthropic Fellows", "--today", "2026-12-23"], 0, "No prior applications"),
    ("fixture pack passes", "check_pack.py", [F, "--today", "2026-12-23"], 0, "RESULT: PASS"),
]


def main():
    bad = 0
    for name, script, args, code, needle in CASES:
        rc, out = run(script, *args)
        ok = rc == code and needle in out
        bad += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + ("" if ok else f"  (exit {rc}, want {code}; '{needle}' {'found' if needle in out else 'missing'})"))
    print(f"\n{len(CASES) - bad}/{len(CASES)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
