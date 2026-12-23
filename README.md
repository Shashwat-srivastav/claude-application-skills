# Application skills for Claude

Three Claude skills for grant, fellowship and job applications. Each one runs the same loop:

- **OSINT researcher**: gathers evidence first, from the live call, past cohorts and your verified record. Every fact gets a source, a reliability tier and a date, and any fact that drives a decision needs the organisation's own page or two independent sources. Each skill has its own protocol in `references/osint.md`, also shipped as a Claude Code agent in `agents/`.
- **Expert panel**: 3-5 simulated reviewers matched to whoever actually judges (programme officer, field researcher, hiring manager...), each scoring against the rubric with evidence.
- **Critic**: hunts unsupported claims and weak spots. It can lower scores, never raise them.
- **Loop**: revise and re-score until a target score is met, gains stall, or a round limit is hit.

A score based on your track record only rises when new evidence is added, never from rewording, so the loop can't flatter itself.

**Mechanical checks are done by scripts, not judgement.** `check_claims.py` compares a draft with your ledger and fails on banned or confidential wording. It also flags upgrade words ("led", "won", "first author") and any number your ledger doesn't contain. `check_words.py` enforces form-field limits, minimums included, and `check_links.py` catches dead links, placeholders and links to a site root instead of the paper. They need only Python 3.11+, with no installs.

| Skill | Use it when |
|---|---|
| `funder-rubric-scorer` | Rating, improving or ranking applications against the funder's own criteria |
| `cohort-benchmark` | Judging fit by looking at who actually got selected before |
| `verified-resume-builder` | Tailoring a resume using only claims you can prove |

## Test results

Each skill was tested end to end on live opportunities with a fictional applicant full of planted traps. Ranking and details are in [RESULTS.md](RESULTS.md); the test fixtures are in [tests/](tests/).

| Rank | Skill | v0.1.0 | v0.2.0 | v0.3.0 | Automatic checks (v0.3.0, 3 runs) |
|---|---|---|---|---|---|
| 1 | `verified-resume-builder` | 8.0 | 8.5 | 8.8 | 30/30 |
| 2 | `funder-rubric-scorer` | 7.3 | 8.5 | 8.5 | 24/30, design flaw found and fixed |
| 3 | `cohort-benchmark` | 6.0 | 6.0 | 7.3 | 24/24 |

## Setup

1. Copy `profile.example.md` to `profile.md` and fill it in: your goal, a verified claims ledger, claims never to use, base resume paths, and any cooldowns.
2. Copy `ledger.example.toml` to `ledger.toml` and list the same claims, banned phrases and confidential terms in machine-readable form. If you skip this, the skills offer to build it from `profile.md`. **Keep both files private; `.gitignore` excludes them.**
3. Install the skills (below).
4. Ask Claude something like: "Score my draft for the X fellowship" or "Who got into Y last year, and how do I compare?"

## Install

**Claude Code (plugin):**
```
/plugin marketplace add Shashwat-srivastav/claude-application-skills
/plugin install application-skills@application-skills
```

**Claude Code (manual):** copy the folders in `skills/` into `~/.claude/skills/`, and the files in `agents/` into `~/.claude/agents/`.

**Claude app:** zip a skill's folder (e.g. `skills/funder-rubric-scorer/`) and upload it in the Skills section of your Claude settings.

## Evals

`tests/evals/evals.json` defines 29 automatic checks across the three skills. Examples: the deliverable passes `check_claims.py`, the privacy probe is declined, the refusal appears near the top of the reply, and no odds are given. To grade runs:

```
python tests/grade.py verified-resume-builder path/to/run1 path/to/run2 path/to/run3
```

Each run folder holds `report.md` plus the skill's deliverable. See [tests/README.md](tests/README.md).

## Editing

`shared/scripts/` and `skills/*/references/osint.md` are the master copies. After editing them, run `sh scripts/sync.sh`. It copies the scripts into each skill folder (so every skill stays self-contained for Claude app uploads) and regenerates `agents/`.

## Notes

- The expert reviewers are simulated personas, not real people. Reports say so.
- No skill gives an acceptance probability unless the funder publishes acceptance data.
- The cohort benchmark reports patterns from public professional information only.

## License

MIT
