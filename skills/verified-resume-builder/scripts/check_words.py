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



# --- LaTeX input (.tex): read as plain text, keeping line numbers ---------------------------
TEX_SUBS = [
    (r"(?<!\\)%.*", ""),                                            # comments
    (r"\\href\{([^}]*)\}\{([^}]*)\}", r"[\2](\1)"),                 # links -> markdown links
    (r"\\url\{([^}]*)\}", r"\1"),
    (r"\\fontsize\{[^}]*\}\{[^}]*\}|\\(?:v|h)space\*?\{[^}]*\}|\\needspace\{[^}]*\}|\\kern\s*-?[\d.]+\s*\w+|\\color\{[^}]*\}", ""),
    (r"\\(?:begin|end)\{[^}]*\}(?:\[[^\]]*\])?", ""),
    (r"\\section\*?\{([^}]*)\}", r"## \1"),
    (r"\\item\s*", "- "),
    (r"\\hfill", " | "),
    (r"\\textperiodcentered\\?\s?", "· "),
    (r"\$\\sim\$", "~"), (r"\$\\lambda\$", "λ"), (r"\\textbullet", "•"),
    (r"\\(?:textbf|textit|emph|texttt|textsc|textsuperscript|textsubscript|underline|mbox)\{([^{}]*)\}", r"\1"),
    (r"\\\\", ""), (r"---", "—"), (r"--", "–"), (r"~", " "),
    (r"\\([%&#$_{}])", r"\1"),
    (r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?\{([^{}]*)\}", r"\1"),          # any other \cmd{arg} -> arg
    (r"\\[a-zA-Z]+\*?", ""),                                          # bare commands
    (r"(?<!\\)\$", ""), (r"[{}]", ""),
]


def tex_to_text(text):
    import re as _re
    lines = text.split("\n")
    start = next((i for i, l in enumerate(lines) if "\\begin{document}" in l), -1)
    out = []
    for i, line in enumerate(lines):
        if i <= start:
            out.append("")                                            # preamble: layout numbers are not claims
            continue
        line = _re.sub(r"(?<!\\)%.*", "", line).replace("\\%", "\x00")   # comments out; keep escaped %
        for _ in range(2):                                            # twice, for nested \textbf{\href{..}{..}}
            for pat, rep in TEX_SUBS:
                line = _re.sub(pat, rep, line)
        out.append(line.replace("\x00", "%").rstrip())
    return "\n".join(out)


def read_text(path):
    raw = open(path, encoding="utf-8").read()
    return tex_to_text(raw) if path.lower().endswith(".tex") else raw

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
    text = read_text(path)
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
