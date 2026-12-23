#!/usr/bin/env python3
"""Check a draft or resume against a verified-claims ledger (ledger.toml).

Usage: python check_claims.py LEDGER.toml FILE [FILE ...] [--json] [--skip-struck]

--skip-struck ignores text inside ~~strikethrough~~. Feedback files use it to quote
the applicant's problem lines, so a FAIL that remains is in recommended wording.

FAIL (exit 1):
  never_use    a phrase or variant from [[never_use]] appears
  confidential a term from [confidential].terms appears
WARN (exit 0, review needed):
  upgrade      an upgrade word (led, won, winner, first author...) that no
               ledger claim uses
  number       a number or percentage that no ledger claim contains
Link targets, URLs, emails and phone numbers are skipped by the WARN checks
(but still checked for never_use and confidential terms).
Standard library only (Python 3.11+).
"""
import json, re, sys, tomllib

UPGRADE_WORDS = [
    r"\bled\b", r"\blead(?:ing)?\b", r"\bheaded\b", r"\bspearheaded\b", r"\bowned\b",
    r"\bwon\b", r"\bwinner\b", r"\bwinning\b", r"\bchampion\b", r"\bfirst[- ]place\b",
    r"\bfirst[- ]author\b", r"\blead author\b", r"\bfirst[- ]class\b", r"\bdistinction\b",
    r"\btop \d+\s*%?", r"\baward(?:ed)?\b", r"\bbest\b", r"\bpioneer(?:ed)?\b",
    r"\bfounded\b", r"\bmanaged a team\b", r"\bteam of \d+\b",
]
# Link targets, bare URLs, emails and phone numbers are not claims: they are blanked
# (same length, so line numbers hold) before the upgrade-word and number checks.
MASK_RE = re.compile(r"\]\([^)\s]*\)|https?://\S+|\b[\w.+-]+@[\w-]+\.[\w.]+|\+?\d[\d -]{8,}\d")
NUM_RE = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)?\s*(?:%|x\b|k\b|m\b)?", re.I)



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

def norm(s):
    return re.sub(r"\s+", " ", s.lower().replace("–", "-").replace("—", "-")).strip()


def load(path):
    with open(path, "rb") as f:
        led = tomllib.load(f)
    # Unreviewed or rejected claims (drafted by build_pack.py, not yet approved) are not evidence.
    claims = [c for c in led.get("claim", []) if str(c.get("status", "")).lower() not in ("unreviewed", "rejected", "superseded")]
    corpus = norm(" ".join(c.get("text", "") + " " + " ".join(c.get("allowed", [])) for c in claims))
    return led, claims, corpus


def line_of(text, idx):
    return text.count("\n", 0, idx) + 1


def check(ledger_path, files, skip_struck=False):
    led, claims, corpus = load(ledger_path)
    ledger_nums = {n.strip().replace(",", "") for n in NUM_RE.findall(corpus)}
    conf_terms = led.get("confidential", {}).get("terms", [])
    findings = []
    for fp in files:
        text = read_text(fp)
        if skip_struck:  # blank struck-through quotes, same length so line numbers hold
            text = re.sub(r"~~.+?~~", lambda m: " " * len(m.group(0)), text, flags=re.S)
        low = norm(text) if False else text.lower()
        for item in led.get("never_use", []):
            proposed = str(item.get("status", "")).lower() == "unreviewed"   # not yet approved: warn only
            if str(item.get("status", "")).lower() == "rejected":
                continue
            for ph in [item["phrase"], *item.get("variants", [])]:
                for m in re.finditer(r"(?<!\w)" + re.escape(ph.lower()) + r"(?!\w)", low):
                    findings.append(dict(file=fp, line=line_of(text, m.start()), level="WARN" if proposed else "FAIL",
                        kind="never_use (proposed)" if proposed else "never_use", match=text[m.start():m.end()],
                        fix=item.get("correct", "remove")))
        for term in conf_terms:
            for m in re.finditer(r"(?<!\w)" + re.escape(term.lower()) + r"(?!\w)", low):
                findings.append(dict(file=fp, line=line_of(text, m.start()), level="FAIL",
                    kind="confidential", match=text[m.start():m.end()], fix="remove"))
        masked = MASK_RE.sub(lambda m: " " * len(m.group(0)), text)
        for pat in UPGRADE_WORDS:
            for m in re.finditer(pat, masked.lower()):
                word = m.group(0)
                if norm(word) in corpus:
                    continue
                findings.append(dict(file=fp, line=line_of(text, m.start()), level="WARN",
                    kind="upgrade", match=text[m.start():m.end()],
                    fix="no ledger claim uses this word; check it is not an upgrade"))
        for m in NUM_RE.finditer(masked):
            raw = m.group(0).strip()
            core = raw.replace(",", "")
            bare = re.sub(r"[^\d.]", "", core)
            if not bare or core in ledger_nums or bare in {re.sub(r"[^\d.]", "", n) for n in ledger_nums}:
                continue
            if re.fullmatch(r"(19|20)\d\d", bare):  # years are checked by the critic, not here
                continue
            findings.append(dict(file=fp, line=line_of(text, m.start()), level="WARN",
                kind="number", match=raw, fix="number not in ledger; prove it or remove it"))
    # de-duplicate overlapping never_use hits
    seen, out = set(), []
    for f in findings:
        key = (f["file"], f["line"], f["kind"], f["match"].lower())
        if key not in seen:
            seen.add(key); out.append(f)
    return out


def main(argv):
    as_json = "--json" in argv
    skip = "--skip-struck" in argv
    args = [a for a in argv if a not in ("--json", "--skip-struck")]
    if len(args) < 2:
        print(__doc__); return 2
    res = check(args[0], args[1:], skip_struck=skip)
    fails = [f for f in res if f["level"] == "FAIL"]
    if as_json:
        print(json.dumps({"fail": len(fails), "warn": len(res) - len(fails), "findings": res}, indent=2))
    else:
        for f in res:
            print(f'{f["level"]:4} {f["file"]}:{f["line"]} [{f["kind"]}] "{f["match"]}" -> {f["fix"]}')
        print(f"\n{len(fails)} FAIL, {len(res) - len(fails)} WARN")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
