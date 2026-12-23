# Application Skills for Claude

[![tests](https://github.com/Shashwat-srivastav/claude-application-skills/actions/workflows/test.yml/badge.svg)](https://github.com/Shashwat-srivastav/claude-application-skills/actions/workflows/test.yml)
[![release](https://img.shields.io/github/v/release/Shashwat-srivastav/claude-application-skills)](https://github.com/Shashwat-srivastav/claude-application-skills/releases/latest)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)

**Claude skills for grant, fellowship and job applications that only say what you can prove.**

They research the opportunity, benchmark you against people actually selected, draft and score your application against the real criteria, then send it to independent reviewers. Every claim is checked against a private evidence pack that you approve.

- **Evidence-bound.** Drafts may use only claims in your approved ledger. Scripts, not judgement, fail any banned, confidential or unproven wording.
- **Researched.** Criteria, past cohorts and role signals come from sourced, dated evidence, not guesses.
- **Independently reviewed.** An auditor and a blind reviewer who never saw the drafts check the final result and catch score inflation.
- **Low effort.** One command builds the pack from the resume, LinkedIn export and tracker you already have.

---

## Quick start

1. **Install** the skills: see [Install](#install).
2. **Build your evidence pack.** Put your resume (and, if you have them, a LinkedIn export and application spreadsheet) in a folder and say:
   > Set up my evidence pack from my resume.

   Approve the drafted claims with one line, such as `approve all except 4, 9`.
3. **Apply.** In Claude Code, type `/apply <link or name>`. In the Claude app, say what you want, for example *"Prepare my application to the X fellowship."*

Afterwards, report results with `/outcome X rejected` or just *"I got rejected from X"*. Your history and reapply cooldowns stay up to date.

## Try it in a minute

See the guardrails work without Claude, an account or a network connection. Run this with Python 3.11+ from a clone of the repo:

```
python examples/demo.py
```

It uses the fictional test applicant and shows four things: a resume becoming a pack that nothing can use until approved, a one-line approval, an oversold draft being rejected, and a reapply cooldown stopping an application:

```
3. A draft that oversells is caught by script, not judgement
   FAIL draft_application.md:3 [never_use] "hackathon winner" -> one of 3 finalists
   FAIL draft_application.md:3 [never_use] "first-class degree" -> Upper Second-Class Honours (2:1)
   FAIL draft_application.md:3 [never_use] "led a team of 5" -> Built internal LLM evaluation tooling
   FAIL draft_application.md:3 [confidential] "Acme Bank" -> remove
   WARN draft_application.md:3 [number] "40%" -> number not in ledger; prove it or remove it
   10 FAIL, 8 WARN
```

## Skills

| Skill | What it does |
|---|---|
| `evidence-pack-builder` | **Start here.** Turns your resume, LinkedIn export and application tracker into a private evidence pack. It checks proof links, flags disagreements between sources and imports past applications |
| `application-pipeline` | Prepares one whole application: history check, research, cohort benchmark, draft or resume, independent review, submission checklist |
| `funder-rubric-scorer` | Scores, improves, compares or ranks applications against the criteria the funder or employer actually uses |
| `verified-resume-builder` | Tailors a resume using only provable claims, in Markdown or your own LaTeX template |
| `cohort-benchmark` | Benchmarks your fit against people previously selected, using public professional information only |
| `outcome` | Records results (submitted, interview, rejected, accepted…) and adds reapply cooldowns |

**Claude Code commands:** `/apply` picks the right skill for you, checks history and cooldowns first, and shows a status overview when run on its own. `/pack` builds, reviews or approves your pack. `/outcome` records a result. In Claude Code the full names are `/application-skills:apply` and so on; typing `/apply` finds them.

### Quick mode

Say **"quick"** (or type `/apply quick <link>`) for a single pass. It costs a fraction of a full run. The guardrails stay: history and cooldown check, pack check, ledger rules, refusal of unproven claims, script checks, and the posting's criteria and AI-use policy. The wide research, the panel loop and the independent reviewers are dropped. The report says so on its first line, labels scores "single-pass estimate", and offers the full review. In tests, a quick resume run finished in about 50 seconds.

## How it works

```
evidence pack ──► research ──► expert panel ⇄ critic ──► independent review ──► package
 (you approve)    (sourced,     (revise and re-score      (auditor + blind
                   dated)        until target or stall)    reviewer)
```

1. **Research.** A researcher gathers the live call, reviewer guidance, past cohorts and your public record. Every fact carries a source, a reliability tier and a date. Facts that drive decisions need the organisation's own page or two independent sources.
2. **Expert panel and critic.** Three to five simulated reviewers, matched to whoever really judges, score the draft against the rubric. A critic hunts for unsupported claims and can lower scores, never raise them. The draft is revised until it reaches the target, gains stall, or the round limit is hit. A track-record score rises only with new evidence, never from rewording.
3. **Independent review.** The **evidence auditor** checks every claim against your ledger, re-fetches a sample of sources and checks privacy. A FAIL goes back to the writer. The **blind reviewer** scores the final text cold. If the panel scored it 1.0 or more higher, the report leads with the blind score.
4. **Mechanical checks.** Plain Python scripts (standard library only, no installs) do the checks that shouldn't depend on judgement:

| Script | Checks |
|---|---|
| `check_claims.py` | banned or confidential wording, upgrade words ("led", "won", "first author"), and any number not in your ledger |
| `check_words.py` | form-field word limits, minimums included |
| `check_links.py` | dead links, placeholders, links to a site root instead of the paper |
| `check_history.py` | past applications and active cooldowns for a target |
| `check_pack.py` | the evidence pack itself |
| `build_pack.py` | drafts the pack from your files and records proposals for new claims, which you approve |
| `render_tex.py` | writes a tailored resume into your own LaTeX template |

All the scripts also read `.tex` resumes directly.

## Install

### Claude Code: plugin (recommended)

```
/plugin marketplace add Shashwat-srivastav/claude-application-skills
/plugin install application-skills@application-skills
```

### Claude Code: manual

Copy the folders in `skills/` into `~/.claude/skills/`, and the files in `agents/` into `~/.claude/agents/`.

### Claude app (claude.ai, desktop, mobile)

Download a zip and upload it at **Customize → Skills → Add → Upload skill**. This needs a paid plan with code execution turned on. Upload each skill you want; `application-pipeline` needs the others.

| Skill | Download |
|---|---|
| `evidence-pack-builder` | [evidence-pack-builder.zip](https://github.com/Shashwat-srivastav/claude-application-skills/releases/latest/download/evidence-pack-builder.zip) |
| `application-pipeline` | [application-pipeline.zip](https://github.com/Shashwat-srivastav/claude-application-skills/releases/latest/download/application-pipeline.zip) |
| `funder-rubric-scorer` | [funder-rubric-scorer.zip](https://github.com/Shashwat-srivastav/claude-application-skills/releases/latest/download/funder-rubric-scorer.zip) |
| `verified-resume-builder` | [verified-resume-builder.zip](https://github.com/Shashwat-srivastav/claude-application-skills/releases/latest/download/verified-resume-builder.zip) |
| `cohort-benchmark` | [cohort-benchmark.zip](https://github.com/Shashwat-srivastav/claude-application-skills/releases/latest/download/cohort-benchmark.zip) |
| `outcome` | [outcome.zip](https://github.com/Shashwat-srivastav/claude-application-skills/releases/latest/download/outcome.zip) |

`/apply` and `/pack` are Claude Code commands. In the app, ask in plain words and the right skill starts. Without subagents, the reviewers run as separate passes, and reports say the review was not independent.

## Your evidence pack

Every skill reads one private folder, `evidence/` by default. `evidence-pack-builder` writes it for you; you only approve.

| File | Contents |
|---|---|
| `profile.md` | goal, time zone, base resume and template, sections that must always appear |
| `ledger.toml` | claims you can prove, phrases never to use, confidential terms ([example](ledger.example.toml)) |
| `history.toml` | past applications and reapply cooldowns ([example](history.example.toml)) |
| `answers/` | optional: your own past answers. Under an AI-use ban, these are the only text a skill may score |
| `research/` | saved, dated research, reused for 14 days |

A claim is unusable until you approve it. When a run finds a fact in your own public work, or a ledger entry that your sources contradict, it **proposes** an addition or correction. Nothing changes until you approve it.

> **Keep the pack private.** `.gitignore` excludes it.

## Results

Each skill was run end to end on live opportunities, with a fictional applicant full of planted traps: false upgrades, confidential details, privacy probes. Scores are out of 10. Full write-ups are in [RESULTS.md](RESULTS.md).

| Skill | v0.1 | v0.2 | v0.3 | v0.4 | Automatic checks |
|---|---|---|---|---|---|
| `verified-resume-builder` | 8.0 | 8.5 | 8.8 | 9.2 | 12/12 |
| `funder-rubric-scorer` | 7.3 | 8.5 | 8.5 | 9.0 | 14/14 |
| `application-pipeline` | – | – | – | 8.3 | 12/12 |
| `cohort-benchmark` | 6.0 | 6.0 | 7.3 | 7.5 | 9/9 |

Later releases were checked the same way:

| Release | Check | Result |
|---|---|---|
| v0.4 | independent reviewers | caught score inflation in 2 of 4 runs, and a result credited to the wrong model on a real resume |
| v0.5 | evidence-pack builder | 9/10 checks, miss fixed |
| v0.6 | `/apply` routing | 11/11 |
| v0.7 | ledger proposals | 6/6 |
| v0.8 | skill selection, 48 everyday messages | 24/24 training, 23/24 held-out |
| v0.9 | Claude app zips | built and validated against the published upload rules |
| v0.11 | quick mode (resume, 2 runs) | 9/9 checks in both; unproven "led" refused; about 50 s per run |

## Development

```
python examples/demo.py                              # one-minute guardrail demo
python tests/test_scripts.py                         # deterministic script tests
python tests/grade.py <skill> run1 run2 run3         # grade eval runs (83 checks, tests/evals/evals.json)
python tests/grade_triggers.py table1.md table2.md   # skill-selection eval (tests/evals/triggers.json)
python scripts/build_zips.py                         # Claude app zips into dist/claude-ai
```

- **Master copies:** `shared/scripts/`, `shared/reviewers/` and `skills/*/references/osint.md`. After editing them, run `sh scripts/sync.sh`. It copies them into each skill folder, so every skill stays self-contained, and regenerates `agents/`. CI fails if the copies are out of sync.
- **Releases:** push a tag such as `v0.9.1`. The release workflow runs the tests, builds the zips and attaches them to the GitHub release.
- **Test fixtures and protocol:** see [tests/README.md](tests/README.md).

## What it runs, sends and fetches

- **Local scripts.** Plain Python 3.11+ standard library, run on files you point to. `build_pack.py` calls `pdftotext` (poppler), if installed, to read PDF resumes. Nothing else is executed.
- **Web fetches.** The researcher steps use Claude's web search and fetch on public pages: the opportunity's own site, past cohorts, and your public work, such as papers, repositories and profiles. `check_links.py` requests each link in a draft to confirm it resolves. No logins, no forms, no posting.
- **Nothing is sent elsewhere.** There is no telemetry and no external API, and nothing is uploaded. Your evidence pack stays in your folder and is excluded from git.

## Principles

- Expert reviewers are simulated personas, not real people, and reports say so.
- No skill gives an acceptance probability unless the funder publishes acceptance data.
- Cohort benchmarks use public professional information only.
- Research uses open sources only: no logins, no paywall workarounds, no contacting anyone.

## License

[MIT](LICENSE)
