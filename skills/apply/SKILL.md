---
name: apply
description: "Single entry point for any application (job, fellowship, grant, programme): routes to the right skill, checks history and locks first, or shows a status overview when given nothing. Typed as /apply."
argument-hint: "[quick] [url or name of the opportunity] [what you want, optional]"
disable-model-invocation: true
---

The applicant typed: `/apply $ARGUMENTS`

You are the single entry point to the application skills. The applicant should never need to know which skill does what. Pick the route yourself, say in one line which skill you're using and why, then do it. Don't ask them to confirm the route.

**Scripts** are in this skill's `scripts/` folder: run them as `python scripts/<script>`.

## 1. Find the evidence pack

The pack is `evidence/` in the working folder, or the folder that holds `ledger.toml`.
- **No pack, and the route is outcome or a pack update:** go straight to that route. Both create the pack files they need.
- **No pack, any other route** (including an `evidence/` folder with no `ledger.toml`): say that a one-time setup comes first (about 10 minutes, and every later application reuses it). Run the **evidence-pack-builder** skill, then come back to this request. If the applicant refuses, run the routed skill anyway. Each skill says what it does without a ledger (it asks for the key facts, or works only from the text it is given), and its report says no claims could be checked.
- **Pack exists:** go to step 2.

## 2. No arguments: status overview

Run `build_pack.py status PACK` and show its output. Then suggest the single most useful next step, chosen in this order:
1. an open package with the nearest deadline;
2. claims waiting for review;
3. an application whose outcome should be in by now (for example, Pending for over 6 weeks: "heard back from X?").

Stop there.

## 3. With arguments: route

Read the request, and the target page if a URL was given. The table is in priority order: **use the first row that fits**, even when a later row also fits (scoring a draft for a grant is funder-rubric-scorer, not the pipeline).

| The request is about… | Run |
|---|---|
| A result: "got rejected / accepted / an interview at X" | the **outcome** skill |
| Updating their record: "add my new job", "here's my new resume" | **evidence-pack-builder** (update mode) |
| Several targets, or "which should I apply to?" | **funder-rubric-scorer** ranking mode, then offer the pipeline for the chosen ones |
| "Who got in?", "do I fit?", "how do I compare?" | **cohort-benchmark** |
| A draft to score or improve (a file is named or attached) | **funder-rubric-scorer** |
| A job posting where the only material is a resume, with no screening questions | **verified-resume-builder** |
| Any other single target: a fellowship, grant, programme, or a job with application questions | **application-pipeline** (it routes the rest itself) |

The pipeline is the default only when no earlier row fits. If you can't tell whether a job wants only a resume, read the posting; if you still can't tell, use the pipeline.

**Quick mode.** If the request says "quick", "fast", "one pass" or "just check" (for example `/apply quick <link>`), run the routed skill in quick mode ([references/quick-mode.md](references/quick-mode.md)) and say so in the one-line route. Never choose quick mode yourself. If a full run stops early (usage limit, missing tool), offer to finish in quick mode.

## 4. History check

Run it before any work on a route aimed at one specific opportunity: the pipeline, the resume builder, draft scoring. In a ranking, run it for each candidate, and mark a locked target "not eligible until <date>" instead of ranking it. Skip it for outcome, pack updates, status and cohort research. Without a pack it can't run; say so in one line.

Run `check_history.py PACK "<target>"`. If it exits with code 2 (an active lock), stop. Show the lock and the first date the applicant may apply, and continue only if they say the lock doesn't apply.

## 5. End

- End every routed run with the hand-over that the skill defines.
- After a pipeline, resume, scoring or ranking run, add one line on how to record the result later: `/outcome <org> <result>` (or just tell Claude the result).
- Never submit anything for the applicant.
