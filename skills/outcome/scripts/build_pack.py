#!/usr/bin/env python3
"""Build an evidence pack from files the applicant already has.

Usage:
  python build_pack.py resume   PACK FILE        resume (.md .txt .tex .docx .pdf) -> unreviewed claims in ledger.toml
  python build_pack.py linkedin PACK DIR|ZIP     LinkedIn data export -> unreviewed claims in ledger.toml
  python build_pack.py tracker  PACK FILE [--dayfirst|--monthfirst]
                                               tracker (.csv .tsv .xlsx .json .html) -> history.toml
  python build_pack.py review   PACK             write PACK/REVIEW.md: every unreviewed claim, numbered
  python build_pack.py approve  PACK all|N,N,..|id,id,.. [--except N,N,..]
  python build_pack.py reject   PACK N,N,..|id,id,..
  python build_pack.py record   PACK org=NAME outcome=OUTCOME [programme=..] [date=YYYY-MM-DD] [stage=..]
                                    [notes=..] [lock_until=YYYY-MM-DD rule=.. source=..]
                                               update the open application for that org (or add one), add a lock
  python build_pack.py propose  PACK text=.. proof=..|url=.. source=.. [allowed=a|b] [replaces=ID]
  python build_pack.py propose  PACK never=PHRASE correct=.. source=.. proof=..|url=.. [variants=a|b]
                                               a fact a run found (with proof), for the applicant to approve
  python build_pack.py status   PACK [--today YYYY-MM-DD]
                                               one-screen overview: claims, open applications, locks, packages

What it does and does not do:
- It only extracts. Every claim it writes has status = "unreviewed", and check_claims.py
  ignores unreviewed claims, so nothing reaches a draft until the applicant approves it.
- It appends; it never rewrites or deletes a claim the applicant already has (except via reject).
- Splitting compound bullets, attaching proof and spotting contradictions are left to the
  evidence-pack-builder skill (Claude) and the applicant.
- PDFs need pdftotext (poppler) on PATH; without it, save the resume as .md or .txt first.
Standard library only (Python 3.11+).
"""
import csv, datetime as dt, glob, html.parser, io, json, os, re, shutil, subprocess, sys, tomllib, zipfile, zlib
import xml.etree.ElementTree as ET

BULLET = re.compile(r"^\s*(?:[-*•▪◦–—●‣⁃]|\d{1,2}[.)])\s+")
URL = re.compile(r"\]\((https?://[^)\s]+)\)|(https?://[^\s<>\"')\]]+)|\b((?:github\.com|gitlab\.com|doi\.org|orcid\.org|zenodo\.org|arxiv\.org|openreview\.net|linkedin\.com|huggingface\.co|kaggle\.com)/[^\s<>\"')\]]+)")
CONTACT = re.compile(r"@[\w-]+\.\w|\+?\d[\d ()-]{8,}\d")
q = lambda s: json.dumps(s, ensure_ascii=False)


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

# ---------- shared helpers ----------

def slug(s, n=4):
    w = re.findall(r"[a-z0-9]+", s.lower())
    stop = {"a", "an", "the", "of", "and", "for", "in", "on", "to", "with", "at", "by", "from"}
    w = [x for x in w if x not in stop][:n]
    return "-".join(w) or "claim"


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def load_toml(path):
    if not os.path.exists(path):
        return {}
    with open(path, "rb") as f:
        return tomllib.load(f)


def append(path, header, blocks):
    new = not os.path.exists(path)
    with open(path, "a", encoding="utf-8") as f:
        if new:
            f.write(header)
        for b in blocks:
            f.write("\n" + b)


def claim_block(cid, text, source, context="", url="", kind=""):
    lines = ["[[claim]]", f"id = {q(cid)}", f"text = {q(text)}"]
    if context:
        lines.append(f"context = {q(context)}")
    if kind:
        lines.append(f"kind = {q(kind)}")
    lines.append(f"source = {q(source)}")
    lines.append(f"proof = {q('')}")
    lines.append(f"url = {q(url)}")
    lines.append('status = "unreviewed"')
    return "\n".join(lines) + "\n"


LEDGER_HEADER = """# Evidence ledger, drafted by build_pack.py. Keep it private: never commit it.
# Claims marked status = "unreviewed" are ignored by check_claims.py until approved.
# Approve with: python build_pack.py approve PACK all   (or a list of numbers from REVIEW.md)
"""


def add_claims(pack, items):
    """items: dicts with text, source, context, url, kind, section. Skips duplicates."""
    os.makedirs(pack, exist_ok=True)
    lp = os.path.join(pack, "ledger.toml")
    led = load_toml(lp)
    have_ids = {c.get("id") for c in led.get("claim", [])}
    have_txt = {norm(c.get("text", "")) for c in led.get("claim", [])}
    blocks, skipped = [], 0
    for it in items:
        t = it["text"].strip()
        if len(norm(t)) < 3 or norm(t) in have_txt:
            skipped += 1
            continue
        base = (slug(it["section"], 2) + "-" + slug(t, 3)) if it.get("section") else slug(t)
        cid, k = base, 2
        while cid in have_ids:
            cid, k = f"{base}-{k}", k + 1
        have_ids.add(cid)
        have_txt.add(norm(t))
        blocks.append(claim_block(cid, t, it["source"], it.get("context", ""), it.get("url", ""), it.get("kind", "")))
    append(lp, LEDGER_HEADER, blocks)
    return len(blocks), skipped


# ---------- resume ----------

def resume_text(path):
    ext = os.path.splitext(path)[1].lower()
    links = []
    if ext in (".md", ".txt", ".markdown"):
        return open(path, encoding="utf-8", errors="replace").read(), links
    if ext == ".tex":
        return tex_to_text(open(path, encoding="utf-8", errors="replace").read()), links
    if ext == ".docx":
        z = zipfile.ZipFile(path)
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        root = ET.fromstring(z.read("word/document.xml"))
        paras = []
        for p in root.iter(f"{{{ns['w']}}}p"):
            txt = "".join(t.text or "" for t in p.iter(f"{{{ns['w']}}}t"))
            bullet = p.find(f".//{{{ns['w']}}}numPr") is not None
            paras.append(("- " if bullet and txt.strip() else "") + txt)
        try:
            rels = z.read("word/_rels/document.xml.rels").decode("utf-8", "replace")
            links = re.findall(r'Target="(https?://[^"]+)"[^>]*TargetMode="External"', rels)
        except KeyError:
            pass
        return "\n".join(paras), links
    if ext == ".pdf":
        raw = open(path, "rb").read()
        chunks = [raw]
        for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw, re.S):
            try:
                chunks.append(zlib.decompress(m.group(1)))
            except zlib.error:
                pass
        links = [u.decode("latin-1") for c in chunks for u in re.findall(rb"/URI\s*\(([^)]+)\)", c)]
        exe = shutil.which("pdftotext")
        if not exe:
            sys.exit("pdftotext not found. Save the resume as .md or .txt (or let Claude read the PDF) and run again.")
        out = subprocess.run([exe, "-enc", "UTF-8", path, "-"], capture_output=True)
        return out.stdout.decode("utf-8", "replace"), links
    sys.exit(f"unsupported resume type: {ext} (use .md .txt .tex .docx .pdf)")


SECTION_WORDS = re.compile(r"\b(summary|profile|objective|experience|employment|research|education|publications?|papers|awards?|honou?rs|achievements?|skills|projects?|competitions?|leadership|certifications?|activities|talks|presentations|volunteer\w*|languages|interests|safety|engineering|open[- ]source|teaching|service|patents?)\b", re.I)
INLINE_BULLET = re.compile(r"\s+[\u2022\u25aa\u25cf\u25e6]\s+")
DATES_ONLY = re.compile(r"^[\d/.\s\u2013\u2014-]*(present|now|current)?[\d/.\s\u2013\u2014-]*$", re.I)


def is_heading(line, nxt):
    s = line.strip().strip("#").strip().strip("*").strip()
    if not s or len(s) > 45 or re.search(r"[.,;:!?]$|\d", s):
        return False
    if line.lstrip().startswith("#"):
        return True
    letters = re.sub(r"[^A-Za-z]", "", s)
    if len(letters) >= 3 and letters.isupper():
        return True
    words = s.split()
    title = all(w[0].isupper() or w.lower() in ("and", "of", "the", "in", "for", "&") for w in words if w[0].isalpha())
    return title and len(words) <= 6 and bool(SECTION_WORDS.search(s))


def parse_resume(text, links, source_name):
    raw = text.replace("\r", "").replace("\f", "\n").split("\n")
    lines = []                                   # (original line number, text), inline bullets split out
    for i, line in enumerate(raw, 1):
        parts = INLINE_BULLET.split(line)
        lines.append((i, parts[0]))
        lines += [(i, "\u2022 " + p) for p in parts[1:] if p.strip()]
    items, section, context, cur, blank = [], "", "", None, False
    used_links = set()

    def flush():
        nonlocal cur
        if cur:
            m = [x for g in URL.findall(cur["text"]) for x in g if x]
            if m:
                cur["url"] = m[0] if m[0].startswith("http") else "https://" + m[0]
                used_links.add(cur["url"])
            cur["text"] = re.sub(r"\s+", " ", re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cur["text"])).strip().rstrip(";")
            cur["text"] = cur["text"].replace("**", "")
            if len(norm(cur["text"])) >= 3:
                items.append(cur)
        cur = None

    def open_end():
        return cur is not None and not re.search(r"[.!?)]$", cur["text"].strip())

    for n, (i, line) in enumerate(lines):
        s = line.strip()
        nxt = lines[n + 1][1] if n + 1 < len(lines) else ""
        if not s:
            blank = True                         # soft: a PDF may put blank lines inside a wrapped bullet
            continue
        after_blank, blank = blank, False
        if CONTACT.search(s) and not BULLET.match(line):
            flush()
            continue                             # contact details are not claims
        if line.lstrip().startswith("# ") and not items and not section:
            continue                             # the name at the top (markdown H1)
        if is_heading(line, nxt):
            flush()
            section = s.strip("#* ").title()
            context = ""
            continue
        if not section:
            continue                             # name and title block above the first heading
        if DATES_ONLY.match(s):
            if cur and cur.get("kind") == "entry":
                cur["text"] += f" ({s})"
            elif context:
                context += f" ({s})"
            continue
        if BULLET.match(line):
            flush()
            cur = dict(text=BULLET.sub("", line), source=f"{source_name}:{i}", context=context, section=section, kind="bullet")
            continue
        tail = cur is not None and cur.get("kind") == "bullet" and open_end() and bool(re.search(r"[.!?]$", s)) \
            and not re.search(r"\s[\u2014\u2013]\s", s)   # a sentence end after a blank line, not an entry header
        if cur and (s[0].islower() or (open_end() and not after_blank) or tail) and len(s) < 300:
            cur["text"] += " " + s               # wrapped continuation
            continue
        flush()
        context = re.sub(r"\s+", " ", s.replace("**", "").strip("#* "))
        cur = dict(text=context, source=f"{source_name}:{i}", context="", section=section, kind="entry")
    flush()
    for it in items:                             # entries absorb their dates; give bullets the final context
        if it["kind"] == "entry":
            it["context"] = ""
    extra = [u for u in dict.fromkeys(links) if u not in used_links and not u.startswith("mailto:")]
    return items, extra


def cmd_resume(pack, path):
    text, links = resume_text(path)
    items, extra = parse_resume(text, links, os.path.basename(path))
    os.makedirs(pack, exist_ok=True)
    added, skipped = add_claims(pack, items)
    if extra:
        lp = os.path.join(pack, "links_found.txt")
        with open(lp, "a", encoding="utf-8") as f:
            f.write("".join(u + "\n" for u in extra))
    print(f"{os.path.basename(path)}: {len(items)} lines read, {added} claims added (unreviewed), {skipped} duplicates skipped")
    if extra:
        print(f"{len(extra)} link(s) not tied to a line: listed in links_found.txt for Claude to attach as proof")
    return 0


# ---------- linkedin ----------

LI_FILES = {
    "Positions.csv": ("experience", lambda r: f"{r.get('Title', '')}, {r.get('Company Name', '')} ({span(r.get('Started On'), r.get('Finished On'))})", "Description"),
    "Education.csv": ("education", lambda r: f"{r.get('Degree Name', '')} {r.get('School Name', '')} ({span(r.get('Start Date'), r.get('End Date'))})".strip(), "Notes"),
    "Certifications.csv": ("certification", lambda r: f"{r.get('Name', '')}, {r.get('Authority', '')} ({r.get('Started On', '')})", None),
    "Honors.csv": ("honor", lambda r: f"{r.get('Title', '')} ({r.get('Issued On', '')})", "Description"),
    "Projects.csv": ("project", lambda r: f"{r.get('Title', '')} ({span(r.get('Started On'), r.get('Finished On'))})", "Description"),
    "Publications.csv": ("publication", lambda r: f"{r.get('Name', '')}, {r.get('Publisher', '')} ({r.get('Published On', '')})", "Description"),
}


def span(a, b):
    a, b = (a or "").strip(), (b or "").strip()
    return f"{a} - {b or 'present'}" if a else (b or "")


def cmd_linkedin(pack, src):
    files = {}
    if zipfile.is_zipfile(src):
        z = zipfile.ZipFile(src)
        for n in z.namelist():
            files[os.path.basename(n)] = z.read(n).decode("utf-8-sig", "replace")
    else:
        for n in os.listdir(src):
            if n.endswith(".csv"):
                files[n] = open(os.path.join(src, n), encoding="utf-8-sig", errors="replace").read()
    items = []
    for fname, (kind, head, desc) in LI_FILES.items():
        if fname not in files:
            continue
        for k, r in enumerate(csv.DictReader(io.StringIO(files[fname])), 2):
            r = {(a or "").strip(): (b or "").strip() for a, b in r.items() if a}
            h = re.sub(r"\s+", " ", head(r)).replace("()", "").strip(" ,")
            if norm(h):
                items.append(dict(text=h, source=f"linkedin/{fname}:{k}", kind=kind, section=kind, url=r.get("Url", "")))
            if desc and r.get(desc):
                for part in re.split(r"\n+|(?<=[.!?])\s+(?=[-*•])", r[desc]):
                    part = BULLET.sub("", part).strip()
                    if len(part) > 15:
                        items.append(dict(text=part, source=f"linkedin/{fname}:{k}", context=h, kind="bullet", section=kind))
    if "Skills.csv" in files:
        sk = [r.get("Name", "").strip() for r in csv.DictReader(io.StringIO(files["Skills.csv"]))]
        sk = [s for s in sk if s]
        if sk:
            items.append(dict(text="Skills: " + ", ".join(sk), source="linkedin/Skills.csv", kind="skills", section="skills"))
    if not items:
        print("no LinkedIn files recognised (expected Positions.csv, Education.csv, ...)")
        return 1
    added, skipped = add_claims(pack, items)
    print(f"LinkedIn export: {added} claims added (unreviewed), {skipped} duplicates skipped")
    return 0


# ---------- tracker -> history ----------

FIELDS = {
    "org": ["organization", "organisation", "org", "company", "employer", "funder", "institution", "program provider", "school", "university"],
    "programme": ["role", "position", "title", "job title", "programme", "program", "opportunity", "fellowship", "grant", "job"],
    "type": ["type", "category", "kind"],
    "date": ["outcome date", "decision date", "date", "applied", "applied on", "date applied", "application date", "submitted", "submitted on", "updated"],
    "outcome": ["outcome", "status", "result", "decision", "stage status", "state"],
    "stage": ["stage", "round", "furthest stage", "step"],
    "deadline": ["deadline", "due", "closes"],
    "url": ["link", "url", "job link", "posting"],
    "notes": ["notes", "note", "comments", "feedback"],
    "app_id": ["app id", "application id", "app_id", "app ref"],
    "until": ["reapply after", "cooldown until", "lock until", "reapply date", "can reapply", "locked until", "cooldown"],
}
OUTCOME_MAP = [
    ("withdrawn", r"withdr|pulled out|declined (the )?offer|offer declined|i declined"),
    ("rejected", r"reject|declin|not (accepted|selected|shortlisted|progress|successful|funded|admitted)|unsuccess|no offer|turned down|^no$|denied|fail"),
    ("waitlisted", r"wait ?list|reserve"),
    ("accepted", r"accept|offer|hired|admitted|selected|\bwon\b|award|funded|joined"),
    ("closed", r"ghost|no response|no reply|closed|expired|cancel|lapsed"),
    ("advanced", r"interview|shortlist|next round|advanc|assessment|test|screen|stage|final round|in progress|progress"),
    ("drafted", r"draft|not submitted|to apply|planned|wishlist"),
    ("pending", r"applied|submitted|pending|waiting|under review|review|sent|open"),
]


def read_table(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".csv", ".tsv", ".txt"):
        data = open(path, encoding="utf-8-sig", errors="replace").read()
        dialect = csv.excel_tab if ext == ".tsv" or data.count("\t") > data.count(",") else csv.excel
        return list(csv.DictReader(io.StringIO(data), dialect=dialect))
    if ext == ".json":
        d = json.load(open(path, encoding="utf-8"))
        if isinstance(d, dict):
            d = next((v for v in d.values() if isinstance(v, list)), [])
        return [r for r in d if isinstance(r, dict)]
    if ext == ".xlsx":
        return read_xlsx(path)
    if ext in (".html", ".htm"):
        return read_html_table(open(path, encoding="utf-8", errors="replace").read())
    sys.exit(f"unsupported tracker type: {ext} (use .csv .tsv .xlsx .json .html; export other formats to CSV)")


def read_xlsx(path):
    z = zipfile.ZipFile(path)
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(f"{ns}si"):
            shared.append("".join(t.text or "" for t in si.iter(f"{ns}t")))
    sheet = sorted(n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml", n))[0]
    rows = []
    for row in ET.fromstring(z.read(sheet)).iter(f"{ns}row"):
        vals = {}
        for c in row.iter(f"{ns}c"):
            col = re.sub(r"\d", "", c.get("r", ""))
            v = c.find(f"{ns}v")
            if c.get("t") == "s" and v is not None:
                val = shared[int(v.text)]
            elif c.get("t") == "inlineStr":
                val = "".join(t.text or "" for t in c.iter(f"{ns}t"))
            else:
                val = v.text if v is not None else ""
            vals[col] = val or ""
        rows.append(vals)
    if not rows:
        return []
    cols = sorted(rows[0], key=lambda s: (len(s), s))
    head = [rows[0][c].strip() for c in cols]
    return [{h: r.get(c, "") for h, c in zip(head, cols)} for r in rows[1:] if any(r.values())]


class _TableParser(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows, self.row, self.cell, self.in_cell = [], None, "", False

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        elif tag in ("td", "th"):
            self.in_cell, self.cell = True, ""

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.row is not None:
            self.row.append(self.cell.strip())
            self.in_cell = False
        elif tag == "tr" and self.row is not None:
            if self.row:
                self.rows.append(self.row)
            self.row = None

    def handle_data(self, d):
        if self.in_cell:
            self.cell += d


def read_html_table(s):
    p = _TableParser()
    p.feed(s)
    if len(p.rows) < 2:
        sys.exit("no <table> found in the HTML. If the data is built by a script, export it to CSV first.")
    head = p.rows[0]
    return [dict(zip(head, r)) for r in p.rows[1:]]


def map_columns(header):
    m = {}
    low = {h: re.sub(r"\s+", " ", (h or "").strip().lower().replace("_", " ")) for h in header}
    for field, names in FIELDS.items():
        for n in names:                      # exact names first, in priority order
            hit = next((h for h in header if low[h] == n and h not in m.values()), None)
            if hit:
                m[field] = hit
                break
        if field not in m:
            for n in names:
                hit = next((h for h in header if n in low[h] and h not in m.values()), None)
                if hit:
                    m[field] = hit
                    break
    return m


DATE_FORMATS = ["%Y-%m-%d", "%Y/%m/%d", "%d %b %Y", "%d %B %Y", "%b %d, %Y", "%B %d, %Y", "%b %d %Y", "%d-%b-%Y", "%d-%b-%y", "%Y-%m"]


def parse_date(v, order):
    v = (v or "").strip()
    if not v:
        return None
    if re.fullmatch(r"\d{5}(\.\d+)?", v):                       # Excel serial day
        return dt.date(1899, 12, 30) + dt.timedelta(days=int(float(v)))
    m = re.match(r"(\d{4}-\d{2}-\d{2})[T ]", v)
    if m:
        v = m.group(1)
    for f in DATE_FORMATS:
        try:
            return dt.datetime.strptime(v, f).date()
        except ValueError:
            pass
    m = re.fullmatch(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})", v)
    if m:
        a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        y += 2000 if y < 100 else 0
        d_, mo = (a, b) if order == "dmy" else (b, a)
        try:
            return dt.date(y, mo, d_)
        except ValueError:
            return None
    return None


def guess_order(values):
    for v in values:
        m = re.fullmatch(r"\s*(\d{1,2})[/.-](\d{1,2})[/.-]\d{2,4}\s*", v or "")
        if m:
            if int(m.group(1)) > 12:
                return "dmy"
            if int(m.group(2)) > 12:
                return "mdy"
    return None


def map_outcome(v):
    s = (v or "").strip().lower()
    for out, pat in OUTCOME_MAP:
        if re.search(pat, s):
            return out.capitalize()
    return None


def cmd_tracker(pack, path, flags):
    rows = read_table(path)
    if not rows:
        print("no rows found")
        return 1
    header = list(rows[0].keys())
    m = map_columns(header)
    if "org" not in m:
        print(f"could not find an organisation column among: {header}\nRename one column to 'Organization' and run again.")
        return 1
    order = "dmy" if "--dayfirst" in flags else "mdy" if "--monthfirst" in flags else None
    if not order:
        order = guess_order([r.get(m.get("date", ""), "") for r in rows] + [r.get(m.get("until", ""), "") for r in rows])
    amb_re = re.compile(r"\s*\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}\s*")
    ambiguous = order is None and any(amb_re.fullmatch(r.get(m.get(f, ""), "") or "") for r in rows for f in ("date", "until") if f in m)
    order = order or "dmy"
    hp = os.path.join(pack, "history.toml")
    have = {(norm(a.get("org", "")), norm(a.get("programme", "")), str(a.get("date"))) for a in load_toml(hp).get("application", [])}
    blocks, locks, problems, unmapped_outcomes = [], [], [], {}
    seen = {}
    for k, r in enumerate(rows, 2):
        org = (r.get(m["org"]) or "").strip()
        if not org:
            continue
        prog = (r.get(m.get("programme", ""), "") or "").strip()
        raw_out = r.get(m.get("outcome", ""), "") if "outcome" in m else ""
        out = map_outcome(raw_out) or ("Pending" if not raw_out.strip() else None)
        if out is None:
            unmapped_outcomes[raw_out.strip()] = unmapped_outcomes.get(raw_out.strip(), 0) + 1
            out = "Pending"
        d = parse_date(r.get(m.get("date", ""), ""), order) if "date" in m else None
        if not d and out == "Drafted":
            d = dt.date.today()                  # an undated draft: date it today so it is still recorded
            problems.append(f"row {k} ({org}): draft with no date, recorded as Drafted on {d} (today)")
        if not d:
            problems.append(f"row {k} ({org}): no readable date in '{r.get(m.get('date', ''), '')}', skipped")
            continue
        key = ("id", r.get(m["app_id"], "").strip()) if "app_id" in m and r.get(m["app_id"], "").strip() else (norm(org), norm(prog))
        rec = dict(org=org, programme=prog, date=d, outcome=out, row=k, raw=raw_out.strip(),
                   type=(r.get(m.get("type", ""), "") or "").strip(), stage=(r.get(m.get("stage", ""), "") or "").strip(),
                   notes=(r.get(m.get("notes", ""), "") or "").strip(), url=(r.get(m.get("url", ""), "") or "").strip())
        if key not in seen or d >= seen[key]["date"]:   # several rows per application: keep the latest
            seen[key] = rec
        u = parse_date(r.get(m.get("until", ""), ""), order) if "until" in m else None
        if u:
            locks.append(f'[[lock]]\norg = {q(org)}\nrule = {q("reapply date from tracker" + (": " + prog if prog else ""))}\nuntil = {u.isoformat()}\nsource = {q(os.path.basename(path) + f" row {k}")}\n')
    for rec in sorted(seen.values(), key=lambda x: x["date"]):
        if (norm(rec["org"]), norm(rec["programme"]), rec["date"].isoformat()) in have:
            continue
        b = ["[[application]]", f"org = {q(rec['org'])}"]
        if rec["programme"]:
            b.append(f"programme = {q(rec['programme'])}")
        if rec["type"]:
            b.append(f"type = {q(rec['type'])}")
        b += [f"date = {rec['date'].isoformat()}", f"outcome = {q(rec['outcome'])}"]
        if rec["stage"]:
            b.append(f"stage = {q(rec['stage'])}")
        if rec["raw"] and rec["raw"].lower() != rec["outcome"].lower():
            b.append(f"tracker_status = {q(rec['raw'])}")
        if rec["notes"]:
            b.append(f"notes = {q(rec['notes'][:300])}")
        if rec["url"]:
            b.append(f"url = {q(rec['url'])}")
        b.append(f"source = {q(os.path.basename(path) + ' row ' + str(rec['row']))}")
        blocks.append("\n".join(b) + "\n")
    os.makedirs(pack, exist_ok=True)
    append(hp, "# Application history, drafted by build_pack.py. Keep it private: never commit it.\n", blocks + locks)
    print(f"{os.path.basename(path)}: {len(rows)} rows, {len(blocks)} applications added, {len(locks)} locks added")
    print("columns used: " + ", ".join(f"{f}<-'{h}'" for f, h in m.items()))
    ignored = [h for h in header if h not in m.values()]
    if ignored:
        print("columns ignored: " + ", ".join(repr(h) for h in ignored))
    if ambiguous and "date" in m:
        print("WARN dates like 03/04/2026 are ambiguous and no row settled it: read as day-first. Re-run with --monthfirst if wrong.")
    for v, n in unmapped_outcomes.items():
        print(f"WARN status '{v}' ({n} row(s)) not recognised: recorded as Pending, original kept in tracker_status")
    for p in problems:
        print("WARN " + p)
    print("Locks (cooldowns, one-application rules) are rarely in trackers: add them by hand or ask Claude to find each org's reapply rule.")
    return 0


# ---------- review / approve / reject ----------

def blocks_of(text):
    parts = re.split(r"(?m)^(?=\[\[|\[[a-z_]+\]\s*$)", text)
    return parts


def unreviewed(pack):
    """Everything waiting for the applicant: claims and never-use entries with status unreviewed."""
    led = load_toml(os.path.join(pack, "ledger.toml"))
    items = [dict(c, _kind="claim") for c in led.get("claim", []) if c.get("status") == "unreviewed"]
    items += [dict(n, _kind="never_use") for n in led.get("never_use", []) if n.get("status") == "unreviewed" and n.get("id")]
    return items


def describe(c):
    if c["_kind"] == "never_use":
        return f"NEVER USE \"{c.get('phrase')}\"; say instead: \"{c.get('correct', '')}\""
    if c.get("replaces"):
        return f"REPLACES `{c['replaces']}` with: {c.get('text')}"
    return c.get("text", "")


def cmd_review(pack):
    items = unreviewed(pack)
    lines = ["# Waiting for your review", "",
             "Nothing here is used until you approve it. Claims copied from your files, and facts a run found in your own public work, are listed with where they came from.",
             "Reply with, for example: `approve all`, `approve all except 4, 9`, `reject 7`, or an edit (\"12 should say 2nd of 4 authors\").",
             "Approve only what you could prove if asked.", "",
             "| # | id | entry | context | from | proof |", "|---|---|---|---|---|---|"]
    cell = lambda s: (s or "").replace("|", "/").replace("\n", " ")
    for i, c in enumerate(items, 1):
        proof = " ".join(x for x in (c.get("proof", ""), c.get("url", "")) if x) or "none"
        lines.append(f"| {i} | {c.get('id')} | {cell(describe(c))} | {cell(c.get('context'))} | {cell(c.get('source'))} | {cell(proof)} |")
    open(os.path.join(pack, "REVIEW.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"{len(items)} item(s) waiting for review, listed in {os.path.join(pack, 'REVIEW.md')}")
    return 0


def pick(pack, spec, exclude=""):
    items = unreviewed(pack)
    def resolve(s):
        out = set()
        for tok in [t.strip() for t in s.split(",") if t.strip()]:
            if tok.isdigit():
                n = int(tok)
                if 1 <= n <= len(items):
                    out.add(items[n - 1]["id"])
                else:
                    print(f"WARN no item #{n} in REVIEW.md")
            else:
                out.add(tok)
        return out
    ids = {c["id"] for c in items} if spec.strip().lower() == "all" else resolve(spec)
    return ids - resolve(exclude)


def rewrite(pack, ids, action):
    lp = os.path.join(pack, "ledger.toml")
    text = open(lp, encoding="utf-8").read()
    blocks = blocks_of(text)
    done, superseded = set(), set()
    out = []
    for b in blocks:
        m = re.search(r'(?m)^id\s*=\s*"([^"]+)"', b) if b.startswith(("[[claim]]", "[[never_use]]")) else None
        if m and m.group(1) in ids and re.search(r'(?m)^status\s*=\s*"unreviewed"', b):
            done.add(m.group(1))
            if action == "reject":
                continue
            b = re.sub(r'(?m)^status\s*=\s*"unreviewed"', 'status = "approved"', b)
            r = re.search(r'(?m)^replaces\s*=\s*"([^"]+)"', b)
            if r:
                superseded.add(r.group(1))
        out.append(b)
    if superseded:                          # an approved correction retires the claim it replaces
        for i, b in enumerate(out):
            m = re.search(r'(?m)^id\s*=\s*"([^"]+)"', b) if b.startswith("[[claim]]") else None
            if m and m.group(1) in superseded:
                out[i] = set_key(b, "status", '"superseded"')
    new = "".join(out)
    tomllib.loads(new)                      # never write an unparsable ledger
    open(lp, "w", encoding="utf-8").write(new)
    for i in sorted(ids - done):
        print(f"WARN id '{i}' not found among items waiting for review")
    msg = f"{len(done)} item(s) {'approved' if action == 'approve' else 'removed'}"
    if superseded:
        msg += f"; superseded: {', '.join(sorted(superseded))}"
    print(msg + f"; {len(unreviewed(pack))} still waiting")
    return 0


def cmd_propose(pack, kv):
    """propose PACK text=.. (proof=.. and/or url=..) source=.. [allowed=a|b] [context=..] [replaces=ID]
       propose PACK never=PHRASE correct=.. source=.. [variants=a|b] [proof=..] [url=..]"""
    if not kv.get("source"):
        print("propose needs source=... (the run or file that found it, e.g. 'resume run 2026-12-23: Example Labs')")
        return 1
    if not (kv.get("proof") or kv.get("url")):
        print("propose needs proof=... or url=...: a proposal must show where it can be checked")
        return 1
    lp = os.path.join(pack, "ledger.toml")
    led = load_toml(lp)
    claims = led.get("claim", [])
    ids = {c.get("id") for c in claims} | {n.get("id") for n in led.get("never_use", [])}
    today = dt.date.today().isoformat()
    def uniq(base):
        cid, k = base, 2
        while cid in ids:
            cid, k = f"{base}-{k}", k + 1
        return cid
    lines = []
    if kv.get("never"):
        if any(norm(n.get("phrase", "")) == norm(kv["never"]) for n in led.get("never_use", [])):
            print(f"already a never-use entry: {kv['never']}")
            return 0
        if not kv.get("correct"):
            print("a never-use proposal needs correct=... (the wording the proof supports)")
            return 1
        cid = uniq("never-" + slug(kv["never"]))
        lines = ["[[never_use]]", f"id = {q(cid)}", f"phrase = {q(kv['never'])}"]
        if kv.get("variants"):
            lines.append(f"variants = {json.dumps([v.strip() for v in kv['variants'].split('|') if v.strip()], ensure_ascii=False)}")
        lines.append(f"correct = {q(kv['correct'])}")
    elif kv.get("text"):
        if any(norm(c.get("text", "")) == norm(kv["text"]) for c in claims):
            print(f"already in the ledger: {kv['text'][:80]}")
            return 0
        if kv.get("replaces") and kv["replaces"] not in {c.get("id") for c in claims}:
            print(f"replaces={kv['replaces']}: no claim with that id")
            return 1
        cid = uniq(kv.get("id") or (kv["replaces"] + "-v2" if kv.get("replaces") else slug(kv["text"])))
        lines = ["[[claim]]", f"id = {q(cid)}", f"text = {q(kv['text'])}"]
        if kv.get("allowed"):
            lines.append(f"allowed = {json.dumps([v.strip() for v in kv['allowed'].split('|') if v.strip()], ensure_ascii=False)}")
        if kv.get("context"):
            lines.append(f"context = {q(kv['context'])}")
        if kv.get("replaces"):
            lines.append(f"replaces = {q(kv['replaces'])}")
    else:
        print("propose needs text=... (a claim) or never=... (a never-use entry)")
        return 1
    lines += [f"source = {q(kv['source'])}", f"proof = {q(kv.get('proof', ''))}", f"url = {q(kv.get('url', ''))}",
              f"proposed = {today}", 'status = "unreviewed"']
    append(lp, LEDGER_HEADER, ["\n".join(lines) + "\n"])
    tomllib.loads(open(lp, encoding="utf-8").read())
    print(f"proposed {cid}: waiting for the applicant's approval")
    return 0


# ---------- record an outcome / status overview ----------

OPEN = ("drafted", "pending", "advanced", "waitlisted")
OUTCOMES = ("Accepted", "Advanced", "Waitlisted", "Rejected", "Closed", "Withdrawn", "Pending", "Drafted")


def set_key(block, key, value):
    line = f"{key} = {value}"
    if re.search(rf"(?m)^{key}\s*=", block):
        return re.sub(rf"(?m)^{key}\s*=.*$", lambda _: line, block, count=1)
    body = block.rstrip("\n")
    return body + "\n" + line + "\n" + ("\n" if block.endswith("\n\n") else "")


def org_match(want, entry):
    w = norm(want)
    names = [norm(entry.get("org", ""))] + [norm(a) for a in entry.get("aliases", [])]
    return any(n and (n == w or (len(w) >= 3 and w in n) or (len(n) >= 3 and n in w)) for n in names)


def cmd_record(pack, kv):
    """record PACK org=... outcome=... [programme=...] [date=YYYY-MM-DD] [stage=...] [notes=...]
       [lock_until=YYYY-MM-DD rule=... source=...]"""
    if "org" not in kv or "outcome" not in kv:
        print("record needs org=... and outcome=...")
        return 1
    out = next((o for o in OUTCOMES if o.lower() == kv["outcome"].lower()), None) or map_outcome(kv["outcome"])
    if not out:
        print(f"unknown outcome '{kv['outcome']}': use one of {', '.join(OUTCOMES)}")
        return 1
    d = kv.get("date") or dt.date.today().isoformat()
    dt.date.fromisoformat(d)
    hp = os.path.join(pack, "history.toml")
    text = open(hp, encoding="utf-8").read() if os.path.exists(hp) else "# Application history. Keep it private: never commit it.\n"
    blocks = blocks_of(text)
    parsed = [(i, tomllib.loads(b)["application"][0]) for i, b in enumerate(blocks) if b.startswith("[[application]]")]
    family = {kv["org"]}                          # every name this org has gone by in the history
    for _ in range(2):
        for _, e in parsed:
            if any(org_match(n, e) for n in family):
                family |= {e.get("org", "")} | set(e.get("aliases", []))
    cands = []
    for i, e in parsed:
        if not any(org_match(n, e) for n in family):
            continue
        prog_ok = not kv.get("programme") or (norm(kv["programme"]) in norm(e.get("programme", "")) or norm(e.get("programme", "")) in norm(kv["programme"]))
        if prog_ok:
            cands.append((str(e.get("outcome", "")).lower() in OPEN, str(e.get("date", "")), i, e))
    cands.sort()
    if cands and cands[-1][0]:                      # an open application for this org: update it
        _, _, i, e = cands[-1]
        b = blocks[i]
        prev = e.get("outcome")
        b = set_key(b, "outcome", q(out))
        b = set_key(b, "date", d)
        for k in ("stage", "notes"):
            if kv.get(k):
                b = set_key(b, k, q(kv[k]))
        blocks[i] = b
        msg = f"updated: {e.get('org')} {e.get('programme', '')} {prev} -> {out} ({d})"
    else:                                         # no open application: add one
        known = next((e for _, e in reversed(parsed) if any(org_match(n, e) for n in family)), None)
        b = ["[[application]]", f"org = {q(known['org'] if known else kv['org'])}"]
        al = sorted(set(known.get("aliases", [])) | ({kv["org"]} - {known["org"]})) if known else []
        if al:
            b.append(f"aliases = {json.dumps(al, ensure_ascii=False)}")
        if kv.get("programme"):
            b.append(f"programme = {q(kv['programme'])}")
        b += [f"date = {d}", f"outcome = {q(out)}"]
        for k in ("stage", "notes"):
            if kv.get(k):
                b.append(f"{k} = {q(kv[k])}")
        if not text.endswith("\n\n"):
            blocks.append("\n")
        blocks.append("\n".join(b) + "\n")
        msg = f"added: {kv['org']} {kv.get('programme', '')} {out} ({d})" + ("; earlier entries for this org are closed, so this is a new one" if cands else "")
    if kv.get("lock_until"):
        dt.date.fromisoformat(kv["lock_until"])
        lk = ["[[lock]]", f"org = {q(kv['org'])}", f"rule = {q(kv.get('rule', 'reapply rule'))}", f"until = {kv['lock_until']}"]
        if kv.get("source"):
            lk.append(f"source = {q(kv['source'])}")
        blocks.append("\n" + "\n".join(lk) + "\n")
        msg += f"; lock added until {kv['lock_until']}"
    new = "".join(blocks)
    tomllib.loads(new)                            # never write an unparsable history
    os.makedirs(pack, exist_ok=True)
    open(hp, "w", encoding="utf-8").write(new)
    print(msg)
    return 0


def cmd_status(pack, today=None):
    today = today or dt.date.today()
    led = load_toml(os.path.join(pack, "ledger.toml"))
    hist = load_toml(os.path.join(pack, "history.toml"))
    claims = led.get("claim", [])
    unrev = sum(c.get("status") == "unreviewed" for c in claims)
    print(f"Pack: {pack}")
    if not claims:
        print("  no ledger yet: run the evidence-pack-builder skill (or /pack) first")
    else:
        unrev += sum(n.get("status") == "unreviewed" for n in led.get("never_use", []))
        print(f"  claims: {len(claims) - sum(c.get('status') == 'unreviewed' for c in claims)} approved, {unrev} item(s) waiting for review; {len(led.get('never_use', []))} never-use; {len(led.get('confidential', {}).get('terms', []))} confidential terms")
    apps = hist.get("application", [])
    if apps:
        counts = {}
        for a in apps:
            counts[str(a.get("outcome", "?"))] = counts.get(str(a.get("outcome", "?")), 0) + 1
        print(f"  applications: {len(apps)} (" + ", ".join(f"{v} {k}" for k, v in sorted(counts.items(), key=lambda x: -x[1])) + ")")
        opn = sorted((a for a in apps if str(a.get("outcome", "")).lower() in OPEN), key=lambda a: str(a.get("date")))
        age = lambda a: (today - a["date"]).days if isinstance(a.get("date"), dt.date) else 0
        recent = [a for a in opn if age(a) <= 120]
        old = [a for a in opn if age(a) > 120]
        if recent:
            print("Open applications (last 120 days):")
            for a in recent:
                flag = "  <- heard back?" if str(a.get("outcome", "")).lower() == "pending" and age(a) > 42 else ""
                print(f"  {a.get('date')}  {a.get('outcome'):<10} {a.get('org')} | {a.get('programme', '')}{flag}")
        if old:
            print(f"  {len(old)} older entries still marked open (oldest {old[0].get('date')}): if they ended, record the final result with /outcome")
    locks = [lk for lk in hist.get("lock", []) if isinstance(lk.get("until"), dt.date) and lk["until"] >= today]
    if locks:
        print("Active locks:")
        for lk in sorted(locks, key=lambda x: x["until"]):
            print(f"  {lk.get('org')} until {lk['until']}: {lk.get('rule', '')}")
    dl = []
    for rd in sorted(glob.glob(os.path.join(pack, "applications", "*", "README.md"))):
        head = open(rd, encoding="utf-8").read()
        st = re.search(r"READY TO SUBMIT|READY AFTER APPLICANT EDITS|NOT READY", head)
        m = re.search(r"(?i)deadline[^\n]*?(\d{4}-\d{2}-\d{2}|\d{1,2} \w+ \d{4}|\w+ \d{1,2},? \d{4})", head)
        dl.append(f"  {os.path.basename(os.path.dirname(rd))}: {st.group(0) if st else 'no status'}" + (f"; deadline {m.group(1)}" if m else ""))
    if dl:
        print("Packages:")
        print("\n".join(dl))
    stale = []
    for rp in glob.glob(os.path.join(pack, "research", "*.md")):
        m = re.search(r"(?mi)^\s*checked:\s*(\d{4}-\d{2}-\d{2})", "".join(open(rp, encoding="utf-8").readlines()[:12]))
        if not m or (today - dt.date.fromisoformat(m.group(1))).days > 14:
            stale.append(os.path.basename(rp))
    if stale:
        print(f"Research older than 14 days (re-checked before use): {', '.join(sorted(stale))}")
    return 0



def main(argv):
    flags = [a for a in argv if a.startswith("--")]
    args = [a for a in argv if not a.startswith("--")]
    exc = ""
    if "--today" in argv:
        args.remove(argv[argv.index("--today") + 1])
    if "--except" in argv:
        exc = argv[argv.index("--except") + 1]
        args.remove(exc)
    if len(args) < 2:
        print(__doc__)
        return 1
    cmd, pack = args[0], args[1]
    if cmd == "record":
        kv = dict(a.split("=", 1) for a in args[2:] if "=" in a)
        return cmd_record(pack, kv)
    if cmd == "propose":
        kv = dict(a.split("=", 1) for a in args[2:] if "=" in a)
        return cmd_propose(pack, kv)
    if cmd == "status":
        today = dt.date.fromisoformat(argv[argv.index("--today") + 1]) if "--today" in argv else None
        return cmd_status(pack, today)
    if cmd == "resume" and len(args) == 3:
        return cmd_resume(pack, args[2])
    if cmd == "linkedin" and len(args) == 3:
        return cmd_linkedin(pack, args[2])
    if cmd == "tracker" and len(args) == 3:
        return cmd_tracker(pack, args[2], flags)
    if cmd == "review":
        return cmd_review(pack)
    if cmd == "approve" and len(args) == 3:
        return rewrite(pack, pick(pack, args[2], exc), "approve")
    if cmd == "reject" and len(args) == 3:
        return rewrite(pack, pick(pack, args[2]), "reject")
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
