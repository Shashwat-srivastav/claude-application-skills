#!/usr/bin/env python3
"""Look up prior applications and active locks for a target in history.toml.

Usage: python check_history.py PACK_DIR_OR_HISTORY.toml "TARGET" [--today YYYY-MM-DD] [--json]

TARGET is free text, e.g. "MATS Summer 2027" or "Example Labs Research Engineer".
An entry matches when its org (or one of its aliases) appears in TARGET, or
TARGET appears in its org or programme. Matching ignores case and punctuation.

Prints every prior application to that org, oldest first, and every lock.
Exit 2 if a lock is still active on the given day (blocked), exit 1 if the file
is missing or invalid, otherwise exit 0. Standard library only (Python 3.11+).
"""
import datetime as dt, json, os, re, sys, tomllib



def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s).lower()).strip()


def as_date(v):
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    if isinstance(v, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", v.strip()):
        return dt.date.fromisoformat(v.strip())
    return None


def history_path(p):
    return os.path.join(p, "history.toml") if os.path.isdir(p) else p


def load(p):
    with open(history_path(p), "rb") as f:
        return tomllib.load(f)


def matches(entry, target):
    t = f" {norm(target)} "
    names = [entry.get("org", ""), *entry.get("aliases", [])]
    for n in names:
        n = norm(n)
        if len(n) >= 3 and f" {n} " in t:
            return True
    hay = f" {norm(entry.get('org', ''))} {norm(entry.get('programme', ''))} "
    return len(t.strip()) >= 3 and t in hay


def lookup(path, target, today):
    h = load(path)
    apps = [a for a in h.get("application", []) if matches(a, target)]
    apps.sort(key=lambda a: as_date(a.get("date")) or dt.date.min)
    locks = []
    for lk in h.get("lock", []):
        if not matches(lk, target):
            continue
        until = as_date(lk.get("until"))
        locks.append(dict(lk, until=str(until) if until else lk.get("until"),
                          active=bool(until and until >= today)))
    return apps, locks


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    as_json = "--json" in argv
    today = dt.date.today()
    if "--today" in argv:
        today = dt.date.fromisoformat(argv[argv.index("--today") + 1])
        args.remove(argv[argv.index("--today") + 1])
    if len(args) != 2:
        print(__doc__)
        return 1
    path, target = args
    if not os.path.exists(history_path(path)):
        print(f"MISSING: {history_path(path)} not found. Fall back to Locks and history in profile.md.")
        return 1
    try:
        apps, locks = lookup(path, target, today)
    except (tomllib.TOMLDecodeError, OSError) as e:
        print(f"INVALID: {e}")
        return 1
    active = [lk for lk in locks if lk["active"]]
    if as_json:
        print(json.dumps(dict(target=target, today=str(today), applications=apps, locks=locks,
                              blocked=bool(active)), default=str, indent=1))
    else:
        print(f"History for '{target}' (as of {today}):")
        if not apps:
            print("  No prior applications recorded.")
        for a in apps:
            bits = [str(a.get("date", "?")), a.get("org", "?"), a.get("programme", ""),
                    a.get("outcome", "?"), (f"stage: {a['stage']}" if a.get("stage") else "")]
            print("  - " + " | ".join(b for b in bits if b))
            if a.get("notes"):
                print(f"      note: {a['notes']}")
        for lk in locks:
            state = "ACTIVE" if lk["active"] else "expired"
            print(f"  LOCK {state}: {lk.get('org')} - {lk.get('rule', '')} until {lk.get('until')}"
                  + (f" (source: {lk['source']})" if lk.get("source") else ""))
        print("RESULT: " + ("BLOCKED by an active lock" if active else
                            f"no active lock; {len(apps)} prior application(s)"))
    return 2 if active else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
