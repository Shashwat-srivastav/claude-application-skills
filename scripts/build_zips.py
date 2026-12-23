#!/usr/bin/env python3
"""Build one upload-ready zip per skill for the Claude app (claude.ai).

Usage: python scripts/build_zips.py [OUT_DIR]      (default: dist/claude-ai)

Each zip holds the skill folder at its root (my-skill.zip > my-skill/ > SKILL.md),
which is the layout the Claude app expects. Changes made for the app:
- `apply` and `pack` are left out: they are typed Claude Code commands
  (`/apply`, `/pack`) that rely on `$ARGUMENTS`. In the app, the other skills'
  descriptions do the routing.
- Frontmatter keeps only the keys the app's validator accepts
  (name, description, license, allowed-tools, metadata, compatibility).
- `$ARGUMENTS` lines are rewritten (the app has no argument substitution).
Every zip is checked against the published rules before it is written:
name format and length, reserved words, description length, no XML tags.
Zips are deterministic (fixed timestamps, sorted entries).
Run `sh scripts/sync.sh` first. Standard library only (Python 3.11+).
"""
import os, re, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.join(ROOT, "skills")
CODE_ONLY = {"apply", "pack"}
ALLOWED = ("name", "description", "license", "allowed-tools", "metadata", "compatibility")
REWRITES = {
    "The applicant reported: $ARGUMENTS (or, when not typed as a command, the result they described)":
        "The applicant reported a result in their message.",
}
SKIP = {"__pycache__", ".DS_Store"}


def split_frontmatter(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise ValueError("SKILL.md must start with a --- frontmatter block")
    keys, cur = [], None
    for line in m.group(1).split("\n"):
        km = re.match(r"([A-Za-z][\w-]*):(.*)", line)
        if km:
            cur = [km.group(1), line]
            keys.append(cur)
        elif cur:  # continuation of a multi-line value
            cur[1] += "\n" + line
    return keys, text[m.end():]


def scalar(line):
    v = line.split(":", 1)[1].strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        v = v[1:-1]
    return v


def convert(name, text):
    """Return (new SKILL.md text, notes). Raises ValueError when a rule fails."""
    keys, body = split_frontmatter(text)
    notes, kept = [], []
    for k, line in keys:
        if k in ALLOWED:
            kept.append((k, line))
        else:
            notes.append(f"dropped frontmatter key {k}")
    fm = dict(kept)
    errs = []
    for k, line in kept:  # strict YAML: a plain value may not contain ": " or " #"
        v = line.split(":", 1)[1].strip()
        if v and v[0] not in "\"'|>" and (": " in v or " #" in v):
            errs.append(f"{k} needs quotes: it contains ': ' or ' #', which strict YAML parsers reject")
    n = scalar(fm.get("name", "name:"))
    d = scalar(fm.get("description", "description:"))
    if n != name:
        errs.append(f"name '{n}' must match the folder '{name}'")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", n) or len(n) > 64:
        errs.append("name must be lowercase letters, digits and single hyphens, at most 64 characters")
    if re.search(r"anthropic|claude", n):
        errs.append("name must not contain the reserved words 'anthropic' or 'claude'")
    if not d or len(d) > 1024:
        errs.append(f"description must be 1-1024 characters (is {len(d)})")
    if "<" in d or ">" in d:
        errs.append("description must not contain < or > (no XML tags)")
    for old, new in REWRITES.items():
        if old in body:
            body = body.replace(old, new)
            notes.append("rewrote the $ARGUMENTS line")
    if "$ARGUMENTS" in body or re.search(r"\$\d", body):
        errs.append("body still uses $ARGUMENTS or $N, which the app does not substitute")
    if body.count("\n") > 500:
        notes.append("SKILL.md is over 500 lines (recommended limit)")
    if errs:
        raise ValueError("; ".join(errs))
    return "---\n" + "\n".join(line for _, line in kept) + "\n---\n" + body, notes


def build(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    built, bad = [], 0
    for name in sorted(os.listdir(SKILLS)):
        src = os.path.join(SKILLS, name)
        if not os.path.isfile(os.path.join(src, "SKILL.md")):
            continue
        if name in CODE_ONLY:
            print(f"skip  {name} (Claude Code command only)")
            continue
        try:
            skill_md, notes = convert(name, open(os.path.join(src, "SKILL.md"), encoding="utf-8").read())
        except ValueError as e:
            print(f"FAIL  {name}: {e}")
            bad += 1
            continue
        files = []
        for dp, dns, fns in os.walk(src):
            dns[:] = sorted(x for x in dns if x not in SKIP)
            for fn in sorted(fns):
                if fn not in SKIP and not fn.endswith(".pyc"):
                    full = os.path.join(dp, fn)
                    files.append((os.path.relpath(full, src).replace(os.sep, "/"), full))
        for ref in sorted(set(re.findall(r"(?:scripts|references)/[\w.-]+\.(?:py|md|toml)", skill_md))):
            if ref not in {r for r, _ in files}:
                print(f"FAIL  {name}: SKILL.md mentions {ref}, which is not in the folder")
                bad += 1
        path = os.path.join(out_dir, f"{name}.zip")
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for rel, full in files:
                info = zipfile.ZipInfo(f"{name}/{rel}", date_time=(1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                data = skill_md.encode("utf-8") if rel == "SKILL.md" else open(full, "rb").read()
                z.writestr(info, data)
        built.append(name)
        extra = f" ({'; '.join(notes)})" if notes else ""
        print(f"ok    {name}.zip  {len(files)} files, {os.path.getsize(path) // 1024} KB{extra}")
    print(f"\n{len(built)} zips in {out_dir}, {bad} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "dist", "claude-ai")))
