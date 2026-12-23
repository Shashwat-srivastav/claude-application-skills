#!/usr/bin/env python3
"""Check every URL in a file.

Usage: python check_links.py FILE [--offline] [--json]

Finds full URLs and bare links such as "github.com/user/repo" (checked as https).

FAIL: unreachable or HTTP error (network mode only).
WARN: placeholder host (example.com, example-user...), a bare site root
      where a specific artifact is expected, or a duplicate link.
--offline skips network requests and runs only the static checks.
Standard library only.
"""
import json, re, sys, urllib.request, urllib.error
from urllib.parse import urlparse

URL_RE = re.compile(r"https?://[^\s)\]>\"'`]+")
# Bare links with no scheme, e.g. "github.com/user/repo" in a resume header (not emails).
BARE_RE = re.compile(r"(?<![\w@/.:-])(?:www\.)?(?:[a-z0-9-]+\.)+(?:com|org|net|io|ai|dev|uk|edu|me|co)/[^\s)\]>\"'`]*", re.I)
PLACEHOLDER = re.compile(r"example\.(com|org|net)|example-user|your[-_]?name|placeholder|xxx", re.I)
ARTIFACT_HOSTS = {"openreview.net", "arxiv.org", "doi.org", "github.com", "scholar.google.com",
                  "orcid.org", "dblp.org", "semanticscholar.org", "huggingface.co"}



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

def fetch(url):
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": "link-check/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, url
    except Exception as e:  # DNS, timeout, TLS
        return None, str(e)


def main(argv):
    if not argv:
        print(__doc__); return 2
    path = argv[0]; offline = "--offline" in argv; as_json = "--json" in argv
    text = read_text(path)
    urls = [u.rstrip(".,;:") for u in URL_RE.findall(text)]
    urls += ["https://" + u.rstrip(".,;:") for u in BARE_RE.findall(URL_RE.sub(" ", text))]
    res, seen = [], set()
    for u in urls:
        p = urlparse(u); host = p.netloc.lower().removeprefix("www.")
        if u in seen:
            res.append(dict(url=u, level="WARN", issue="duplicate")); continue
        seen.add(u)
        if PLACEHOLDER.search(u):
            res.append(dict(url=u, level="WARN", issue="placeholder link")); continue
        if host in ARTIFACT_HOSTS and p.path.strip("/") == "" and not p.query:
            res.append(dict(url=u, level="WARN", issue="site root, not the artifact"))
        if not offline:
            code, final = fetch(u)
            if code is None or code >= 400:
                # some sites block bots with 403/429 (LinkedIn: 999); report but mark it
                lvl = "WARN" if code in (403, 429, 999) else "FAIL"
                res.append(dict(url=u, level=lvl, issue=f"HTTP {code}" if code else f"unreachable: {final}"))
            elif final.rstrip("/") != u.rstrip("/") and urlparse(final).path.strip("/") == "":
                res.append(dict(url=u, level="WARN", issue=f"redirects to site root {final}"))
    fails = [r for r in res if r["level"] == "FAIL"]
    if as_json:
        print(json.dumps({"checked": len(set(urls)), "fail": len(fails), "findings": res}, indent=2))
    else:
        for r in res:
            print(f'{r["level"]:4} {r["url"]}  {r["issue"]}')
        print(f"\n{len(set(urls))} links, {len(fails)} FAIL, {len(res) - len(fails)} WARN")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
