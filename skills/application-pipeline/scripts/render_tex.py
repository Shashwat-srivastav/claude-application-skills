#!/usr/bin/env python3
"""Render a Markdown resume into the applicant's own LaTeX template.

Usage: python render_tex.py TEMPLATE.tex RESUME.md OUT.tex

The template's preamble and header block (everything before its first \\section) are copied
verbatim, except the title line ({\\large ...}), which takes the resume's second line. The body
is written with the template's own building blocks: its bullet environment (the one wrapping
\\item, e.g. "highlights"), "\\textbf{Title} \\hfill \\textit{dates}" entry headers, an italic
tech line, and \\needspace/\\vspace between entries when the template uses them.

Markdown it understands (what the resume skills write):
  # Name / title line / contact line      -> the template's header (kept)
  ## Section                              -> \\section{Section}
  **Entry title** · dates  (or " | dates") -> entry header
  *tech, tools* — [Code](url) · [DOI](url) -> italic tech line with \\href links
  - bullet                                -> \\item in the template's bullet environment
  other lines                             -> paragraphs
Inline: **bold**, *italic*, [text](url), — – · ~ λ; LaTeX specials are escaped.
Check the result with check_claims.py / check_links.py (they read .tex), then compile.
Standard library only (Python 3.11+).
"""
import re, sys

LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")


def esc(s):
    s = s.replace("\\", r"\textbackslash{}")
    for a, b in (("&", r"\&"), ("%", r"\%"), ("#", r"\#"), ("_", r"\_"), ("$", r"\$")):
        s = s.replace(a, b)
    return s


def inline(s):
    links = []
    def keep(m):
        links.append(r"\href{%s}{%s}" % (m.group(2).replace("%", r"\%").replace("#", r"\#"), esc(m.group(1))))
        return f"\x00{len(links) - 1}\x00"
    s = LINK.sub(keep, s)
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", s)
    s = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"\\textit{\1}", s)
    s = s.replace(" — ", " --- ").replace("—", "---").replace("–", "--")
    s = re.sub(r"\s*·\s*", r" \\textperiodcentered\\ ", s)
    s = re.sub(r"~(?=\d)", r"$\\sim$", s).replace("λ", r"$\lambda$").replace("≈", r"$\approx$")
    s = re.sub(r"\b([A-Z])\. (?=[A-Z])", r"\1.~", s)          # initials: V. Gaur -> V.~Gaur
    return re.sub("\x00(\\d+)\x00", lambda m: links[int(m.group(1))], s)


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 1
    tpl, md_path, out_path = argv
    t = open(tpl, encoding="utf-8").read()
    md = open(md_path, encoding="utf-8").read().replace("\r", "").split("\n")
    doc = t.find("\\begin{document}")
    first_sec = t.find("\\section", doc) if doc >= 0 else -1     # the preamble may mention \section too
    if doc < 0 or first_sec < 0:
        print("template needs \\begin{document} and at least one \\section")
        return 1
    head = t[:first_sec].rstrip() + "\n"
    env = re.search(r"\\begin\{(\w+)\}\s*\n\s*\\item", t[first_sec:])
    env = env.group(1) if env else "itemize"
    spacing = "\\needspace" in t[first_sec:]
    # title line: the resume's second non-empty line replaces the template's {\large ...}
    lines = [l for l in md if l.strip()]
    if len(lines) > 1 and not lines[1].startswith("#") and not re.search(r"@|https?:|\]\(|\+?\d[\d ()-]{8,}", lines[1]):
        head = re.sub(r"(\{\\large )[^}\n]*(\})", lambda m: m.group(1) + inline(lines[1].strip()) + m.group(2), head, count=1)
    body, in_list, entries_in_section = [], False, 0
    started = False
    for line in md:
        s = line.rstrip()
        if s.startswith("## "):
            started = True
        if not started:
            continue                                   # name, title and contact block: the template's header
        if not s.strip():
            continue
        is_item = bool(re.match(r"\s*[-*•] ", s))         # "* " is a bullet; "*italic*" has no space
        if in_list and not is_item:
            body.append(f"\\end{{{env}}}")
            in_list = False
        if s.startswith("## "):
            body += ["", f"\\section{{{esc(s[3:].strip())}}}"]
            entries_in_section = 0
            continue
        if is_item:
            if not in_list:
                body.append(f"\\begin{{{env}}}")
                in_list = True
            body.append("    \\item " + inline(re.sub(r"^\s*[-*•]\s+", "", s)))
            continue
        m = re.match(r"^\*\*(.+?)\*\*\s*(?:·|\|)\s*(.+)$", s)
        if m:                                           # entry header with dates
            if entries_in_section:
                body.append("")
                if spacing:
                    body += ["\\needspace{6\\baselineskip}", "\\vspace{0.05cm}"]
            elif spacing:
                body += ["", "\\needspace{6\\baselineskip}"]
            entries_in_section += 1
            body.append(f"\\textbf{{{inline(m.group(1))}}} \\hfill \\textit{{{inline(m.group(2).strip())}}}")
            continue
        if s.startswith("*") and not s.startswith("**") and body and "\\hfill" in body[-1]:
            body[-1] += " \\\\"                          # tech line under an entry header
            body.append(inline(s))
            continue
        body.append(inline(s))
    if in_list:
        body.append(f"\\end{{{env}}}")
    out = head + "\n".join(body).lstrip("\n") + "\n\n\\end{document}\n"
    open(out_path, "w", encoding="utf-8").write(out)
    n_sec = sum(l.startswith("\\section") for l in body)
    n_item = sum("\\item" in l for l in body)
    print(f"wrote {out_path}: {n_sec} sections, {n_item} bullets, bullet environment '{env}'")
    print("Next: check_claims.py and check_links.py on the .tex, then compile (pdflatex) and compare page count with the template.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
