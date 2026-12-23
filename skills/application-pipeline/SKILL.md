---
name: application-pipeline
description: Use when asked to prepare, or check readiness for, a whole application to a named job, fellowship, programme or grant (history check, research, cohort, draft or resume, independent review, submission checklist), or to run the application skills together end to end.
---

# Application pipeline

Run one application from target to submission-ready package, using one shared evidence pack so each stage reads the same facts and no stage re-researches what another already found. Stages hand over files, not memory.

This skill coordinates **funder-rubric-scorer**, **cohort-benchmark** and **verified-resume-builder**, and uses **evidence-pack-builder** to create the pack when there isn't one. If one of them isn't installed, say so, skip its stage and mark the package incomplete.

## The evidence pack

One private folder, by default `evidence/` next to `profile.md`, or the folder that holds `ledger.toml`. Never commit it.

| File | What it holds | Who writes it |
|---|---|---|
| `ledger.toml` | verified claims, never-use phrases, confidential terms (see `ledger.example.toml`) | the applicant, drafted by evidence-pack-builder |
| `history.toml` | past applications and locks such as reapply cooldowns (see `history.example.toml`) | evidence-pack-builder from a tracker; the pipeline proposes new entries |
| `profile.md` | goals, base resume paths, required resume sections | the applicant |
| `research/<target>.md` | saved research on a funder, role or cohort, starting with `checked: YYYY-MM-DD` | the OSINT stages |
| `answers/*.md` | the applicant's own past answers, exactly as they wrote them, one file per application | the applicant |

Past answers are the applicant's own text, so under an AI-use ban they are the only text a skill may score. Before any of it is reused, run `check_claims.py` on it against today's ledger: old answers often hold claims the ledger has since corrected. Never present a past answer as new writing, and never stitch answers together for the applicant under a ban; point to the parts worth reusing and the lines that must change.

Research older than 14 days is re-checked before use: the live page is re-read, and anything that changed is noted. Facts about the applicant come only from `ledger.toml`; research files never add claims about the applicant.

## Quick mode

If the applicant asks for a quick package, follow [references/quick-mode.md](references/quick-mode.md):
- Stages 0 and 1 run unchanged.
- Stage 2 reads the target page only.
- Stage 3 skips the cohort benchmark.
- Stage 4 runs each routed skill in its own quick mode.
- Stage 5 is skipped.

The package README starts with the quick-mode line, and its status is at most `READY AFTER APPLICANT REVIEW (quick mode)`.

## Stages

Run them in order. Each stage writes its output into `applications/<target>/` and names the files it read.

0. **Pack check.** If there is no `ledger.toml`, run the **evidence-pack-builder** skill first (or follow its steps): the pipeline cannot check claims without a ledger. Then run `python scripts/check_pack.py PACK`. Any FAIL stops the pipeline: show it and say how to fix it (for "every claim is unreviewed", show `REVIEW.md` and ask for approval). Show the WARNs and carry on.
1. **History and locks.** Run `python scripts/check_history.py PACK "<target>"`.
   - Exit 2 (an active lock): stop. Report the lock, its source and the first date the applicant may apply. Continue only if the applicant says the lock doesn't apply, and record that they said so.
   - Prior applications: list them at the top of the package with their outcome and any feedback, and make the next stages address that feedback.
   - Also check the target's own page for limits the history can't know: a one-application-per-cycle rule, a reapply rule, eligibility by location or career stage.
2. **Research.** If `research/<target>.md` exists and is under 14 days old, use it. Otherwise run the matching OSINT researcher (`funder-osint` for a fellowship, programme or grant, `role-osint` for a job) and save its evidence ledger to `research/<target>.md` with today's date on the `checked:` line. Record the deadline both in the target's own time zone and in the applicant's, from `profile.md`.
3. **Route.** Decide what the target needs, from its real form:
   - **Written answers or a statement** (most fellowships, grants, programmes, and jobs with screening questions): funder-rubric-scorer, one run per answer field.
   - **A resume or CV**: verified-resume-builder.
   - **Both**: both, sharing the same research file.
   - **A past cohort exists** (fellowships and programmes): cohort-benchmark in light mode, as funder-rubric-scorer defines it, before drafting.

   Write the route and the reason into the package.
4. **Draft.** Run the routed skills, passing the pack and the research file so they don't repeat the research. Respect each skill's own rules, including AI-use bans: under a ban, the package holds `feedback.md` and an outline, never replacement prose for submission.
5. **Independent review.** After the drafting skills finish, run the two reviewers on each deliverable. Give them only the inputs their protocols list; never give them the drafting rounds or panel scores.
   - **Evidence auditor** ([references/evidence-auditor.md](references/evidence-auditor.md); in Claude Code, the `evidence-auditor` agent): on every deliverable. FAIL or PASS WITH FIXES sends the deliverable back to the writer, with at most 2 re-audits.
   - **Blind reviewer** ([references/blind-reviewer.md](references/blind-reviewer.md); in Claude Code, the `blind-reviewer` agent): on each application text and resume. Apply its inflation rule.

   Where subagents aren't available, run each reviewer as a separate pass that reads only its listed inputs from files, and say in the package that the review was not independent.
6. **Package.** Write `applications/<target>/README.md`:
   - **Status line**: `READY TO SUBMIT`, `READY AFTER APPLICANT EDITS` (under an AI-use ban, or with open gaps only the applicant can close) or `NOT READY` (a failed gate, an unresolved audit FAIL, or an active lock).
   - **History**: prior applications and locks from stage 1.
   - **Deadline**: in both time zones, with its source.
   - **Checklist**: every form field, with its limit and the file that answers it, plus the uploads the form asks for.
   - **Scores**: the panel total and the blind total for each deliverable.
   - **Audit**: the auditor's verdict, and anything still unresolved.
   - **Applicant to do**: what only the applicant can do (write in their own voice, get a referee, add proof to the ledger).
   - **Ledger proposals**: every proposal the stages recorded, with the one-line reply format.
   - **Proposed history entry**: a `[[application]]` block with `outcome = "Drafted"`, for the applicant to add to `history.toml`. The applicant changes it to `"Pending"` once they submit. The pipeline never records an application as submitted.
   - `Checked:` the files and pages read, by stage.

## Ledger proposals

When the researcher or the evidence auditor lists ledger proposals, record each one with `build_pack.py propose` and end the report with a **Ledger proposals** section, following [references/ledger-proposals.md](references/ledger-proposals.md). A proposal is never used in this run's deliverable unless the applicant approves it during the run.

## Rules

- Never submit anything, and never fill in a live form. The applicant submits.
- One target per run. For several targets, rank them first with funder-rubric-scorer's ranking mode, then run the pipeline on each chosen target.
- Never give numeric odds of acceptance.
- If two stages disagree on a fact (a deadline, a word limit, a criterion), stop and re-check the source, then record which source won and why.
- Keep the stage outputs. The package must show how each conclusion was reached.
