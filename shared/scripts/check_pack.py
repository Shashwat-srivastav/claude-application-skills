#!/usr/bin/env python3
"""Validate an evidence pack before any skill uses it.

Usage: python check_pack.py PACK_DIR [--today YYYY-MM-DD] [--json]

A pack is a folder holding:
  ledger.toml     verified claims, never-use phrases, confidential terms (required)
  history.toml    past applications and locks (optional)
  profile.md      goals, required resume sections, base resume paths (optional)
  research/*.md   saved research, each with a "checked: YYYY-MM-DD" line near the top (optional)
  answers/*.md    the applicant's own past answers (optional; check them with check_claims.py before reuse)

FAIL (exit 1): ledger missing or unparsable, a claim without text, duplicate claim ids,
  a never_use entry without a phrase, every claim still unreviewed, history.toml unparsable, an application without
  org or date, an unknown outcome, a lock without a valid "until" date.
WARN: unreviewed claims (ignored until approved), a claim without proof or url, a placeholder url, a claim last verified over
  365 days ago, a never_use entry without "correct", research older than 14 days
  (re-check before relying on it), a research file with no "checked:" date.
Standard library only (Python 3.11+).
"""
import datetime as dt, glob, json, os, re, sys, tomllib

OUTCOMES = {"accepted", "advanced", "waitlisted", "rejected", "closed", "withdrawn", "pending", "drafted"}
PLACEHOLDER = re.compile(r"example\.(com|org)|example-user|your_id|YOUR_|TODO|\bxxx\b", re.I)
RESEARCH_MAX_DAYS = 14
CLAIM_MAX_DAYS = 365


def as_date(v):
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    if isinstance(v, str):
        m = re.search(r"\d{4}-\d{2}-\d{2}", v)
        if m:
            return dt.date.fromisoformat(m.group(0))
    return None


def check(pack, today):
    out = []
    add = lambda level, where, msg: out.append(dict(level=level, where=where, msg=msg))
    lp = os.path.join(pack, "ledger.toml")
    if not os.path.exists(lp):
        add("FAIL", "ledger.toml", "missing: every skill needs it")
    else:
        try:
            led = tomllib.load(open(lp, "rb"))
        except tomllib.TOMLDecodeError as e:
            led = None
            add("FAIL", "ledger.toml", f"cannot parse: {e}")
        if led is not None:
            claims = led.get("claim", [])
            if not claims:
                add("FAIL", "ledger.toml", "no [[claim]] entries")
            seen = set()
            for i, c in enumerate(claims, 1):
                cid = c.get("id") or f"claim #{i}"
                if not c.get("text", "").strip():
                    add("FAIL", cid, "claim has no text")
                if not c.get("id"):
                    add("WARN", cid, "claim has no id (writers cite claims by id)")
                elif c["id"] in seen:
                    add("FAIL", cid, "duplicate claim id")
                seen.add(c.get("id"))
                if str(c.get("status", "")).lower() == "unreviewed":
                    continue
                if not (c.get("proof") or c.get("url")):
                    add("WARN", cid, "no proof or url: the claim cannot be audited")
                if c.get("url") and PLACEHOLDER.search(c["url"]):
                    add("WARN", cid, f"placeholder url: {c['url']}")
                lv = as_date(c.get("last_verified"))
                if lv and (today - lv).days > CLAIM_MAX_DAYS:
                    add("WARN", cid, f"last verified {lv}, over {CLAIM_MAX_DAYS} days ago")
            pending = [c.get("id", "?") for c in claims if str(c.get("status", "")).lower() == "unreviewed"]
            pending_nu = [x for x in led.get("never_use", []) if str(x.get("status", "")).lower() == "unreviewed"]
            if pending_nu:
                add("WARN", "ledger.toml", f"{len(pending_nu)} proposed never-use entr(y/ies) only warn until approved")
            ids = {c.get("id") for c in claims}
            for c in claims:
                if c.get("replaces") and c["replaces"] not in ids:
                    add("WARN", c.get("id", "?"), f"replaces unknown claim '{c['replaces']}'")
            if pending:
                add("WARN", "ledger.toml", f"{len(pending)} unreviewed claim(s) are ignored until approved: run build_pack.py review PACK")
            if claims and len(pending) == len(claims):
                add("FAIL", "ledger.toml", "every claim is unreviewed: approve some before drafting (build_pack.py review PACK)")
            for i, n in enumerate(led.get("never_use", []), 1):
                if not n.get("phrase"):
                    add("FAIL", f"never_use #{i}", "no phrase")
                elif not n.get("correct"):
                    add("WARN", f"never_use '{n['phrase']}'", "no 'correct' wording to offer instead")
            if not led.get("never_use"):
                add("WARN", "ledger.toml", "no [[never_use]] entries")
    hp = os.path.join(pack, "history.toml")
    if os.path.exists(hp):
        try:
            h = tomllib.load(open(hp, "rb"))
        except tomllib.TOMLDecodeError as e:
            h = None
            add("FAIL", "history.toml", f"cannot parse: {e}")
        if h is not None:
            for i, a in enumerate(h.get("application", []), 1):
                where = f"application #{i} ({a.get('org', '?')})"
                if not a.get("org"):
                    add("FAIL", where, "no org")
                if not as_date(a.get("date")):
                    add("FAIL", where, "no valid date (YYYY-MM-DD)")
                if str(a.get("outcome", "")).lower() not in OUTCOMES:
                    add("FAIL", where, f"outcome '{a.get('outcome')}' is not one of {sorted(OUTCOMES)}")
            for i, lk in enumerate(h.get("lock", []), 1):
                if not as_date(lk.get("until")):
                    add("FAIL", f"lock #{i} ({lk.get('org', '?')})", "no valid 'until' date")
    else:
        add("WARN", "history.toml", "missing: skills fall back to Locks and history in profile.md")
    for rp in sorted(glob.glob(os.path.join(pack, "research", "*.md"))):
        head = "".join(open(rp, encoding="utf-8").readlines()[:12])
        m = re.search(r"^\s*checked:\s*(\d{4}-\d{2}-\d{2})", head, re.M | re.I)
        name = os.path.relpath(rp, pack)
        if not m:
            add("WARN", name, "no 'checked: YYYY-MM-DD' line: treat as stale")
        else:
            age = (today - dt.date.fromisoformat(m.group(1))).days
            if age > RESEARCH_MAX_DAYS:
                add("WARN", name, f"checked {age} days ago: re-check before relying on it")
    return out


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    today = dt.date.today()
    if "--today" in argv:
        v = argv[argv.index("--today") + 1]
        today = dt.date.fromisoformat(v)
        args.remove(v)
    if len(args) != 1 or not os.path.isdir(args[0]):
        print(__doc__)
        return 1
    res = check(args[0], today)
    fails = sum(r["level"] == "FAIL" for r in res)
    if "--json" in argv:
        print(json.dumps(dict(pack=args[0], findings=res, fails=fails), indent=1))
    else:
        for r in res:
            print(f"{r['level']:4}  {r['where']}: {r['msg']}")
        warns = len(res) - fails
        print(f"RESULT: {'FAIL' if fails else 'PASS'} ({fails} FAIL, {warns} WARN)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
