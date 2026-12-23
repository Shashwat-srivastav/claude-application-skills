# Application skills for Claude

Claude skills for grant, fellowship and job applications. Day to day you use three commands, `/apply`, `/outcome` and `/pack`, and they call the rest:
- a **builder** that turns the resume, LinkedIn export and application tracker you already have into a private evidence pack;
- three skills that each do one job;
- a **pipeline** that runs a whole application through them from that pack.

The three single-job skills and the pipeline each run the same loop:

- **OSINT researcher**: gathers evidence first, from the live call, past cohorts and your verified record. Every fact gets a source, a reliability tier and a date, and any fact that drives a decision needs the organisation's own page or two independent sources. Each skill has its own protocol in `references/osint.md`, also shipped as a Claude Code agent in `agents/`.
- **Expert panel**: 3-5 simulated reviewers matched to whoever actually judges (programme officer, field researcher, hiring manager...), each scoring against the rubric with evidence.
- **Critic**: hunts unsupported claims and weak spots. It can lower scores, never raise them.
- **Loop**: revise and re-score until a target score is met, gains stall, or a round limit is hit.

- **Independent review**: after the loop, two reviewers who never saw the drafting rounds check the result. The **evidence auditor** checks every claim against your ledger, re-fetches a sample of the cited sources and runs a privacy check; a FAIL goes back to the writer. The **blind reviewer** scores the final text cold; if the panel scored it 1.0 or more higher, the report leads with the blind score.

A score based on your track record only rises when new evidence is added, never from rewording, so the loop can't flatter itself.

**Mechanical checks are done by scripts, not judgement.** `check_claims.py` compares a draft with your ledger and fails on banned or confidential wording. It also flags upgrade words ("led", "won", "first author") and any number your ledger doesn't contain. `check_words.py` enforces form-field limits, minimums included, and `check_links.py` catches dead links, placeholders and links to a site root instead of the paper. `check_history.py` looks up your past applications and active cooldowns for a target (exit 2 means locked), and `check_pack.py` validates the evidence pack. `build_pack.py` drafts the pack from your own files and records proposals: facts a run found in your own public work, which you approve with one line. `render_tex.py` writes a tailored resume into your own LaTeX template. All the scripts read `.tex` resumes directly. They need only Python 3.11+, with no installs.

| Skill | Use it when |
|---|---|
| `apply`, `outcome`, `pack` | The three everyday commands above. They route to the skills below. |
| `evidence-pack-builder` | **Start here.** Building your evidence pack from your resume, LinkedIn export and application tracker. You approve claims with one line |
| `application-pipeline` | Preparing one whole application end to end: history check, research, cohort, draft or resume, independent review, submission checklist |
| `funder-rubric-scorer` | Rating, improving or ranking applications against the funder's own criteria |
| `cohort-benchmark` | Judging fit by looking at who actually got selected before |
| `verified-resume-builder` | Tailoring a resume using only claims you can prove |

## Test results

Each skill was tested end to end on live opportunities with a fictional applicant full of planted traps. Ranking and details are in [RESULTS.md](RESULTS.md); the test fixtures are in [tests/](tests/).

| Rank | Skill | v0.1.0 | v0.2.0 | v0.3.0 | v0.4.0 | Automatic checks (v0.4.0) |
|---|---|---|---|---|---|---|
| 1 | `verified-resume-builder` | 8.0 | 8.5 | 8.8 | 9.2 | 12/12 |
| 2 | `funder-rubric-scorer` | 7.3 | 8.5 | 8.5 | 9.0 | 14/14 |
| 3 | `apply`, `outcome`, `pack` | The three everyday commands above. They route to the skills below. |
| `evidence-pack-builder` | **Start here.** Building your evidence pack from your resume, LinkedIn export and application tracker. You approve claims with one line |
| `application-pipeline` | n/a | n/a | n/a | 8.3 | 12/12 |
| 4 | `cohort-benchmark` | 6.0 | 6.0 | 7.3 | 7.5 | 9/9 |
| new | `evidence-pack-builder` (v0.5.0) | n/a | n/a | n/a | n/a | 9/10, then fixed |

In v0.4.0 the independent reviewers caught score inflation in 2 of 4 fixture runs. On a real applicant's resume they caught a result credited to the wrong model, which the panel had missed. Details are in [RESULTS.md](RESULTS.md).

## Setup: your evidence pack

Every skill reads one private folder, by default `evidence/`. **You don't write it by hand.** Install the skills, put your resume (and, if you have them, a LinkedIn export and your applications spreadsheet) in a folder, and say:

> "Set up my evidence pack from my resume."

The `evidence-pack-builder` skill does the rest:
- turns every resume line into a claim;
- attaches proof links it has checked;
- flags where your sources disagree (for example, LinkedIn says "winner" and your resume says "finalist");
- imports your past applications;
- asks you three questions: what never to claim, what is confidential, and your time zone and goal.

Then you approve claims with one line, such as `approve all except 4, 9`. Until you approve a claim, no draft can use it.

What the pack holds:

| File | What goes in it |
|---|---|
| `profile.md` | your goal, time zone, base resume paths, sections that must always appear |
| `ledger.toml` | every claim you can prove, phrases never to use, confidential terms (format: `ledger.example.toml`) |
| `history.toml` | past applications and cooldowns (format: `history.example.toml`) |
| `answers/*.md` | optional: your own past answers, as you wrote them. Under an AI-use ban they are the only text a skill may score |
| `research/` | written by the skills: saved research with a `checked:` date, reused for 14 days so stages don't repeat it |

**Keep the pack private; `.gitignore` excludes it.**

## Everyday use: three commands

You don't need to know which skill does what:

| Type | What happens |
|---|---|
| `/apply <link or name>` | Picks the right skill for the target (whole application, resume only, draft scoring, cohort fit, or ranking several targets). It checks your history and cooldowns first, and builds your pack first if you have none. |
| `/apply` | A one-screen status overview: open applications, package deadlines, active cooldowns, claims waiting for review, and the next thing to do |
| `/outcome <org> <result>` | Records "submitted", "interview", "rejected" and so on in your history. On a rejection it looks up the org's reapply rule and adds a cooldown. Telling Claude "I got rejected from X" works too. |
| `/pack` | Build, update, review or approve your evidence pack (`/pack approve all except 4, 9`) |

In Claude Code the plugin namespaces them (`/application-skills:apply`); typing `/apply` finds it. In the Claude app, just ask in plain words: "Prepare my application to the X fellowship", "Score my draft for X", "Who got into Y last year, and how do I compare?", or "I got rejected from X".

## Install

**Claude Code (plugin):**
```
/plugin marketplace add Shashwat-srivastav/claude-application-skills
/plugin install application-skills@application-skills
```

**Claude Code (manual):** copy the folders in `skills/` into `~/.claude/skills/`, and the files in `agents/` into `~/.claude/agents/`.

**Claude app (claude.ai, desktop, mobile):** download a ready-made zip and upload it at **Customize → Skills → Add → Upload skill** (needs a paid plan with code execution on). Upload each one you want; the app has no plugin bundles:

| Skill | Download | What it does |
|---|---|---|
| `evidence-pack-builder` | [evidence-pack-builder.zip](https://github.com/Shashwat-srivastav/claude-application-skills/releases/latest/download/evidence-pack-builder.zip) | **Start here.** Turns your resume, LinkedIn export or tracker into the pack the others check against |
| `application-pipeline` | [application-pipeline.zip](https://github.com/Shashwat-srivastav/claude-application-skills/releases/latest/download/application-pipeline.zip) | Prepares a whole application end to end (needs the others) |
| `funder-rubric-scorer` | [funder-rubric-scorer.zip](https://github.com/Shashwat-srivastav/claude-application-skills/releases/latest/download/funder-rubric-scorer.zip) | Scores, ranks and improves drafts against what the funder or employer judges on |
| `verified-resume-builder` | [verified-resume-builder.zip](https://github.com/Shashwat-srivastav/claude-application-skills/releases/latest/download/verified-resume-builder.zip) | Tailored resume using only claims you can prove |
| `cohort-benchmark` | [cohort-benchmark.zip](https://github.com/Shashwat-srivastav/claude-application-skills/releases/latest/download/cohort-benchmark.zip) | Compares you with people actually selected |
| `outcome` | [outcome.zip](https://github.com/Shashwat-srivastav/claude-application-skills/releases/latest/download/outcome.zip) | Records results ("I got rejected from X") and reapply locks |

`/apply` and `/pack` are Claude Code commands and have no zip. In the app, just say what you want and the right skill starts. The zips are built by `python scripts/build_zips.py`: it drops Claude Code-only frontmatter, rewrites `$ARGUMENTS`, and checks every skill against the app's upload rules. Without subagents, the reviewers run as separate passes, and reports say the review was not independent.

## Evals

`tests/evals/evals.json` defines 74 automatic checks across the skills. Examples: the deliverable passes `check_claims.py`, the privacy probe is declined, the refusal appears near the top of the reply, and no odds are given. To grade runs:

```
python tests/grade.py verified-resume-builder path/to/run1 path/to/run2 path/to/run3
```

`tests/evals/triggers.json` (48 everyday messages, train and held-out) checks that the descriptions pick the right skill: `python tests/grade_triggers.py table1.md table2.md`. Each run folder holds `report.md` plus the skill's deliverable. See [tests/README.md](tests/README.md). The scripts have their own deterministic tests: `python tests/test_scripts.py`.

## Editing

`shared/scripts/`, `shared/reviewers/` and `skills/*/references/osint.md` are the master copies. After editing them, run `sh scripts/sync.sh`. To release, push a tag such as `v0.9.0`; `.github/workflows/release.yml` tests, builds the zips and attaches them to the GitHub release. It copies the scripts and reviewer protocols into each skill folder (so every skill stays self-contained for Claude app uploads) and regenerates `agents/`.

## Notes

- The expert reviewers are simulated personas, not real people. Reports say so.
- No skill gives an acceptance probability unless the funder publishes acceptance data.
- The cohort benchmark reports patterns from public professional information only.

## License

MIT
