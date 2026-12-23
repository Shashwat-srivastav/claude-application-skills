#!/usr/bin/env python3
"""Word counts per section, checked against limits.

Usage:
  python check_words.py FILE                       # count each Markdown section
  python check_words.py FILE --limit 400           # whole file must be <= 400
  python check_words.py FILE --field "Q1=200-400" --field "Q2=-300"
    --field matches a heading (case-insensitive substring) to MIN-MAX words.
Exit 1 if any limit fails. Standard library only.
"""
import re, sys


def sections(text):
    parts, cur, buf = [], "(top)", []
    for line in text.splitlines():
        m = re.match(r"^#{1,6}\s+(.*)", line)
        if m:
            parts.append((cur, "\n".join(buf))); cur, buf = m.group(1).strip(), []
        else:
            buf.append(line)
    parts.append((cur, "\n".join(buf)))
    return [(h, b) for h, b in parts if b.strip() or h != "(top)"]


def words(s):
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)  # link text only
    return len(re.findall(r"[A-Za-z0-9][\w'\-/.%]*", s))


def main(argv):
    if not argv:
        print(__doc__); return 2
    path, rest = argv[0], argv[1:]
    text = open(path, encoding="utf-8").read()
    limit, fields = None, []
    i = 0
    while i < len(rest):
        if rest[i] == "--limit": limit = int(rest[i + 1]); i += 2
        elif rest[i] == "--field":
            name, rng = rest[i + 1].rsplit("=", 1)
            lo, _, hi = rng.partition("-")
            fields.append((name.lower(), int(lo) if lo else 0, int(hi) if hi else 10**9)); i += 2
        else: i += 1
    secs, ok = sections(text), True
    total = words(text)
    for h, b in secs:
        print(f"{words(b):6}  {h}")
    print(f"{total:6}  TOTAL")
    if limit is not None and total > limit:
        print(f"FAIL total {total} > limit {limit}"); ok = False
    for name, lo, hi in fields:
        hit = [(h, words(b)) for h, b in secs if name in h.lower()]
        if not hit:
            print(f"FAIL no section matching '{name}'"); ok = False; continue
        for h, n in hit:
            if not lo <= n <= hi:
                print(f"FAIL '{h}' has {n} words, needs {lo}-{hi if hi < 10**9 else 'any'}"); ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
