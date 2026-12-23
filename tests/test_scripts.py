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


def flow():
    """build_pack.py end to end in a temporary pack: (name, ok) pairs."""
    import tempfile, tomllib
    SF = os.path.join(ROOT, "tests", "script_fixtures")
    pack = os.path.join(tempfile.mkdtemp(), "evidence")
    out = []
    rc, o = run("build_pack.py", "resume", pack, f"{F}/base_resume_research.md")
    led = tomllib.load(open(os.path.join(pack, "ledger.toml"), "rb"))
    texts = [c["text"] for c in led["claim"]]
    out.append(("build: resume lines become unreviewed claims", rc == 0 and len(texts) == 8
                and all(c["status"] == "unreviewed" for c in led["claim"])))
    out.append(("build: contact details are not claims", not any("@" in t for t in texts)))
    out.append(("build: bullets keep their role as context", any(c.get("context", "").startswith("Software Engineer") for c in led["claim"])))
    rc, o = run("build_pack.py", "resume", pack, f"{F}/base_resume_research.md")
    out.append(("build: re-running skips duplicates", "0 claims added" in o))
    rc, o = run("build_pack.py", "linkedin", pack, os.path.join(SF, "linkedin"))
    out.append(("build: LinkedIn export adds claims", rc == 0 and "claims added" in o))
    rc, o = run("check_pack.py", pack)
    out.append(("pack: all-unreviewed ledger FAILs", rc == 1 and "every claim is unreviewed" in o))
    rc, o = run("check_claims.py", os.path.join(pack, "ledger.toml"), f"{F}/base_resume_research.md")
    out.append(("claims: unreviewed claims are not evidence", "number not in ledger" in o))
    rc, o = run("build_pack.py", "review", pack)
    rev = open(os.path.join(pack, "REVIEW.md"), encoding="utf-8").read()
    out.append(("review: REVIEW.md numbers every claim", "| 1 |" in rev and "approve all except" in rev))
    rc, o = run("build_pack.py", "reject", pack, "1")
    rc, o = run("build_pack.py", "approve", pack, "all", "--except", "1")
    led = tomllib.load(open(os.path.join(pack, "ledger.toml"), "rb"))
    st = [c["status"] for c in led["claim"]]
    out.append(("approve/reject: one rejected, one held back, rest approved", st.count("unreviewed") == 1 and st.count("approved") == len(st) - 1))
    rc, o = run("check_pack.py", pack)
    out.append(("pack: passes once claims are approved", rc == 0))
    rc, o = run("build_pack.py", "tracker", pack, os.path.join(SF, "tracker.csv"))
    h = tomllib.load(open(os.path.join(pack, "history.toml"), "rb"))
    by = {a["org"]: a for a in h["application"]}
    out.append(("tracker: day-first dates detected", str(by["Example Fellowship"]["date"]) == "2026-04-03"))
    out.append(("tracker: latest row per application kept", by["Example Fellowship"]["outcome"] == "Rejected" and len(h["application"]) == 7))
    out.append(("tracker: outcomes normalised", [by[k]["outcome"] for k in ("Northwind Data", "Acme Research", "Contoso AI", "Example Labs")] == ["Accepted", "Closed", "Advanced", "Rejected"]))
    out.append(("tracker: unknown status flagged, kept as Pending", "Mystery status" in o and by["Globex"]["outcome"] == "Pending"))
    out.append(("tracker: undated draft is kept as Drafted", by.get("Fabrikam Grants", {}).get("outcome") == "Drafted"))
    out.append(("tracker: reapply column becomes a lock", str(h["lock"][0]["until"]) == "2025-09-01"))
    rc, o = run("check_pack.py", pack)
    out.append(("pack: built pack passes check_pack", rc == 0))
    # record + status on a copy of the fictional pack
    import shutil
    p2 = os.path.join(tempfile.mkdtemp(), "evidence")
    os.makedirs(p2)
    for f in ("ledger.toml", "history.toml"):
        shutil.copy(os.path.join(F, f), p2)
    rc, o = run("build_pack.py", "record", p2, "org=ML Alignment & Theory Scholars", "programme=Summer 2027", "outcome=submitted", "date=2027-01-10")
    out.append(("record: 'submitted' becomes Pending; closed entry not overwritten", rc == 0 and "added" in o and "Pending" in o))
    rc, o = run("build_pack.py", "record", p2, "org=MATS", "outcome=rejected", "date=2027-03-20", "lock_until=2027-09-01", "rule=one per cohort")
    out.append(("record: alias finds the open entry and updates it", "updated" in o and "Pending -> Rejected" in o))
    rc, o = run("check_history.py", p2, "MATS Winter 2027", "--today", "2027-04-01")
    out.append(("record: the new lock blocks check_history", rc == 2))
    rc, o = run("build_pack.py", "status", p2, "--today", "2027-04-01")
    out.append(("status: shows counts and active locks", "applications: 3" in o and "MATS until 2027-09-01" in o))
    rc, o = run("check_pack.py", p2, "--today", "2027-04-01")
    out.append(("record: history still valid", rc == 0))
    # proposals from a run: claim, correction, never-use
    lp = os.path.join(p2, "ledger.toml")
    rc, o = run("build_pack.py", "propose", p2, "text=evalkit-lite: 2,300 PyPI downloads (Dec 2026)", "source=test")
    out.append(("propose: refused without proof or url", rc == 1 and "proof" in o))
    rc, o = run("build_pack.py", "propose", p2, "text=evalkit-lite: 2,300 PyPI downloads (Dec 2026)", "url=https://pypi.org/project/evalkit-lite/", "source=test")
    rc, o = run("build_pack.py", "propose", p2, "text=evalkit-lite, open-source LLM eval runner, 140 stars, 2 outside contributors", "replaces=oss", "proof=README: 2 outside contributors", "source=test")
    rc, o = run("build_pack.py", "propose", p2, "never=3 outside contributors", "correct=2 outside contributors", "proof=README", "source=test")
    rc, o = run("build_pack.py", "propose", p2, "never=3 outside contributors", "correct=2 outside contributors", "proof=README", "source=test")
    out.append(("propose: duplicate skipped", "already" in o))
    rc, o = run("check_claims.py", lp, f"{F}/base_resume_research.md")
    out.append(("proposals: proposed never-use only warns", "[never_use (proposed)]" in o and "2,300" not in o))
    rc, o = run("build_pack.py", "approve", p2, "all")
    led = tomllib.load(open(lp, "rb"))
    st = {c["id"]: c.get("status") for c in led["claim"]}
    out.append(("approve: correction supersedes the old claim", st.get("oss") == "superseded" and st.get("oss-v2") == "approved"))
    rc, o = run("check_claims.py", lp, f"{F}/base_resume_research.md")
    out.append(("approve: never-use now fails the old wording", "FAIL" in o and "3 outside contributors" in o))
    rc, o = run("check_pack.py", p2, "--today", "2027-04-01")
    out.append(("proposals: pack still valid", rc == 0))
    # LaTeX resumes
    tex = os.path.join(SF, "resume.tex")
    rc, o = run("check_claims.py", f"{F}/ledger.toml", tex)
    out.append(("tex: preamble layout numbers are not claims", "0.30" not in o and "19pt" not in o and '"9"' not in o))
    out.append(("tex: unproven number found on its .tex line", 'resume.tex:19 [number] "40%"' in o))
    rc, o = run("check_links.py", tex, "--offline")
    out.append(("tex: \\href links are checked", "evalkit-lite" in o and "placeholder" in o))
    p3 = os.path.join(tempfile.mkdtemp(), "evidence")
    rc, o = run("build_pack.py", "resume", p3, tex)
    led = tomllib.load(open(os.path.join(p3, "ledger.toml"), "rb"))
    texts = [c["text"] for c in led["claim"]]
    rtex = os.path.join(tempfile.mkdtemp(), "resume.tex")
    md = os.path.join(tempfile.mkdtemp(), "resume.md")
    open(md, "w", encoding="utf-8").write("# Alex Rivera\nResearch Engineer\nalex@example.com\n\n## Experience\n"
        "**Software Engineer, Northwind Data Ltd** · Jul 2024 - Present\n*Python, inspect-ai* — [Code](https://github.com/example-user/evalkit-lite)\n"
        "- Built internal LLM evaluation tooling & cut runtime by 40%.\n- Second bullet.\n")
    rc, o = run("render_tex.py", tex, md, rtex)
    r = open(rtex, encoding="utf-8").read()
    pre_t = open(tex, encoding="utf-8").read().split("\\begin{document}")[0]
    out.append(("render: template preamble copied verbatim", r.startswith(pre_t)))
    out.append(("render: body uses the template's bullet environment and escapes", "\\begin{highlights}" in r and "tooling \\& cut runtime by 40\\%" in r))
    out.append(("render: entry header and tech line follow the template pattern", "\\textbf{Software Engineer, Northwind Data Ltd} \\hfill \\textit{Jul 2024 - Present} \\\\" in r and "\\href{https://github.com/example-user/evalkit-lite}{Code}" in r))
    rc, o = run("check_claims.py", f"{F}/ledger.toml", rtex)
    out.append(("render: output passes the same checks (only the planted 40% warns)", rc == 0 and "1 WARN" in o))
    out.append(("tex: bullets become claims with LaTeX stripped", "Cut evaluation runtime by 40% with caching." in texts and not any("\\" in x for x in texts)))
    out += zips()
    d = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(ROOT, "examples", "demo.py")],
                       capture_output=True, text=True, encoding="utf-8")
    out.append(("demo: runs end to end and shows each guardrail", d.returncode == 0 and all(
        x in d.stdout for x in ("every claim is unreviewed", "RESULT: PASS", '"hackathon winner"', "BLOCKED by an active lock"))))
    return out


def zips():
    """scripts/build_zips.py: Claude app zips have the right layout and frontmatter, and are reproducible."""
    import tempfile, zipfile
    b = os.path.join(ROOT, "scripts", "build_zips.py")
    d1, d2 = tempfile.mkdtemp(), tempfile.mkdtemp()
    p1 = subprocess.run([sys.executable, b, d1], capture_output=True, text=True)
    subprocess.run([sys.executable, b, d2], capture_output=True, text=True)
    names = sorted(os.listdir(d1))
    res = [("zips: one per auto-invocable skill, apply and pack left out, none failed",
            p1.returncode == 0 and "0 failed" in p1.stdout and "apply.zip" not in names and "pack.zip" not in names
            and "outcome.zip" in names and len(names) == 6)]
    z = zipfile.ZipFile(os.path.join(d1, "outcome.zip"))
    md = z.read("outcome/SKILL.md").decode("utf-8")
    fm = md.split("---")[1]
    res.append(("zips: skill folder at the zip root", all(n.startswith("outcome/") for n in z.namelist())))
    res.append(("zips: Claude Code-only keys and $ARGUMENTS removed",
                "argument-hint" not in fm and "$ARGUMENTS" not in md and "name: outcome" in fm))
    res.append(("zips: builds are byte-identical", all(
        open(os.path.join(d1, n), "rb").read() == open(os.path.join(d2, n), "rb").read() for n in names)))
    return res


def main():
    bad = 0
    results = flow()
    for name, ok in results:
        bad += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    for name, script, args, code, needle in CASES:
        rc, out = run(script, *args)
        ok = rc == code and needle in out
        bad += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + ("" if ok else f"  (exit {rc}, want {code}; '{needle}' {'found' if needle in out else 'missing'})"))
    total = len(CASES) + len(results)
    print(f"\n{total - bad}/{total} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
