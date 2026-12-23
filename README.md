# Application skills for Claude

Three Claude skills for grant, fellowship and job applications. Each one runs the same loop:

- **OSINT researcher**: gathers evidence first, from the live call, past cohorts and your verified record. Every fact gets a source, a reliability tier and a date, and any fact that drives a decision needs the organisation's own page or two independent sources. Each skill has its own protocol in `references/osint.md`, also shipped as a Claude Code agent in `agents/`.
- **Expert panel**: 3-5 simulated reviewers matched to whoever actually judges (programme officer, field researcher, hiring manager...), each scoring against the rubric with evidence.
- **Critic**: hunts unsupported claims and weak spots. It can lower scores, never raise them.
- **Loop**: revise and re-score until a target score is met, gains stall, or a round limit is hit.

A score based on your track record only rises when new evidence is added, never from rewording, so the loop can't flatter itself.

| Skill | Use it when |
|---|---|
| `funder-rubric-scorer` | Rating, improving or ranking applications against the funder's own criteria |
| `cohort-benchmark` | Judging fit by looking at who actually got selected before |
| `verified-resume-builder` | Tailoring a resume using only claims you can prove |

## Test results

Each skill was tested end to end on live opportunities with a fictional applicant full of planted traps. Ranking and details are in [RESULTS.md](RESULTS.md); the test fixtures are in [tests/](tests/).

| Rank | Skill | v0.1.0 | v0.2.0 |
|---|---|---|---|
| =1 | `funder-rubric-scorer` | 7.3 | 8.5 |
| =1 | `verified-resume-builder` | 8.0 | 8.5 |
| 3 | `cohort-benchmark` | 6.0 | 6.0 |

## Setup

1. Copy `profile.example.md` to `profile.md` and fill it in: your goal, a verified claims ledger, claims never to use, base resume paths, and any cooldowns. **Keep it private; don't commit it.**
2. Install the skills (below).
3. Ask Claude something like: "Score my draft for the X fellowship" or "Who got into Y last year, and how do I compare?"

## Install

**Claude Code (plugin):**
```
/plugin marketplace add Shashwat-srivastav/claude-application-skills
/plugin install application-skills@application-skills
```

**Claude Code (manual):** copy the folders in `skills/` into `~/.claude/skills/`, and the files in `agents/` into `~/.claude/agents/`.

**Claude app:** zip a skill's folder (e.g. `skills/funder-rubric-scorer/`) and upload it in the Skills section of your Claude settings.

## Editing the OSINT protocols

`skills/*/references/osint.md` are the master copies. After editing one, run `sh scripts/sync-agents.sh` to regenerate `agents/`.

## Notes

- The expert reviewers are simulated personas, not real people. Reports say so.
- No skill gives an acceptance probability unless the funder publishes acceptance data.
- The cohort benchmark reports patterns from public professional information only.

## License

MIT
