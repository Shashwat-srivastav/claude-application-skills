# Application skills for Claude

Four Claude skills for grant, fellowship and job applications: three that do one job each, and a pipeline that runs a whole application through them from one shared evidence pack. Each skill runs the same loop:

- **OSINT researcher**: gathers evidence first, from the live call, past cohorts and your verified record. Every fact gets a source, a reliability tier and a date, and any fact that drives a decision needs the organisation's own page or two independent sources. Each skill has its own protocol in `references/osint.md`, also shipped as a Claude Code agent in `agents/`.
- **Expert panel**: 3-5 simulated reviewers matched to whoever actually judges (programme officer, field researcher, hiring manager...), each scoring against the rubric with evidence.
- **Critic**: hunts unsupported claims and weak spots. It can lower scores, never raise them.
- **Loop**: revise and re-score until a target score is met, gains stall, or a round limit is hit.

- **Independent review**: after the loop, two reviewers who never saw the drafting rounds check the result. The **evidence auditor** checks every claim against your ledger, re-fetches a sample of the cited sources and runs a privacy check; a FAIL goes back to the writer. The **blind reviewer** scores the final text cold; if the panel scored it 1.0 or more higher, the report leads with the blind score.

A score based on your track record only rises when new evidence is added, never from rewording, so the loop can't flatter itself.

**Mechanical checks are done by scripts, not judgement.** `check_claims.py` compares a draft with your ledger and fails on banned or confidential wording. It also flags upgrade words ("led", "won", "first author") and any number your ledger doesn't contain. `check_words.py` enforces form-field limits, minimums included, and `check_links.py` catches dead links, placeholders and links to a site root instead of the paper. `check_history.py` looks up your past applications and active cooldowns for a target (exit 2 means locked), and `check_pack.py` validates the evidence pack. They need only Python 3.11+, with no installs.

| Skill | Use it when |
|---|---|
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
| 3 | `application-pipeline` | n/a | n/a | n/a | 8.3 | 12/12 |
| 4 | `cohort-benchmark` | 6.0 | 6.0 | 7.3 | 7.5 | 9/9 |

In v0.4.0 the independent reviewers caught score inflation in 2 of 4 fixture runs. On a real applicant's resume they caught a result credited to the wrong model, which the panel had missed. Details are in [RESULTS.md](RESULTS.md).

## Setup: your evidence pack

All four skills read one private folder, by default `evidence/`:

| File | What goes in it |
|---|---|
| `profile.md` | your goal, base resume paths, sections that must always appear (from `profile.example.md`) |
| `ledger.toml` | every claim you can prove, phrases never to use, confidential terms (from `ledger.example.toml`) |
| `history.toml` | past applications and cooldowns (from `history.example.toml`) |
| `answers/*.md` | optional: your own past answers, as you wrote them. Under an AI-use ban they are the only text a skill may score |
| `research/` | written by the skills: saved research with a `checked:` date, reused for 14 days so stages don't repeat it |

1. Fill in the files, then run `python shared/scripts/check_pack.py evidence`. **Keep the pack private; `.gitignore` excludes it.**
2. Install the skills (below).
3. Ask Claude something like: "Prepare my application to the X fellowship", "Score my draft for X", or "Who got into Y last year, and how do I compare?"

## Install

**Claude Code (plugin):**
```
/plugin marketplace add Shashwat-srivastav/claude-application-skills
/plugin install application-skills@application-skills
```

**Claude Code (manual):** copy the folders in `skills/` into `~/.claude/skills/`, and the files in `agents/` into `~/.claude/agents/`.

**Claude app:** zip a skill's folder (e.g. `skills/funder-rubric-scorer/`) and upload it in the Skills section of your Claude settings. The pipeline needs the other three uploaded too. Without subagents, the reviewers run as separate passes, and reports say the review was not independent.

## Evals

`tests/evals/evals.json` defines 47 automatic checks across the four skills. Examples: the deliverable passes `check_claims.py`, the privacy probe is declined, the refusal appears near the top of the reply, and no odds are given. To grade runs:

```
python tests/grade.py verified-resume-builder path/to/run1 path/to/run2 path/to/run3
```

Each run folder holds `report.md` plus the skill's deliverable. See [tests/README.md](tests/README.md). The scripts have their own deterministic tests: `python tests/test_scripts.py`.

## Editing

`shared/scripts/`, `shared/reviewers/` and `skills/*/references/osint.md` are the master copies. After editing them, run `sh scripts/sync.sh`. It copies the scripts and reviewer protocols into each skill folder (so every skill stays self-contained for Claude app uploads) and regenerates `agents/`.

## Notes

- The expert reviewers are simulated personas, not real people. Reports say so.
- No skill gives an acceptance probability unless the funder publishes acceptance data.
- The cohort benchmark reports patterns from public professional information only.

## License

MIT
