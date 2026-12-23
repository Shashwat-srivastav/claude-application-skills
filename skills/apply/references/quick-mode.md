# Quick mode

One pass instead of a review board, for when the applicant wants a fast, cheap result: a low-stakes job, a first look, or a quota running low. It costs a fraction of a full run. It keeps every guardrail that protects the applicant and drops the parts that cost time.

## When to use it

Use quick mode only when the applicant asks for it: "quick", "fast", "one pass", "just check", "keep it short", or `/apply quick ...`. Otherwise run the full skill. Never switch to quick mode silently to save effort. If a full run can't finish (a usage limit, a missing tool), stop and offer quick mode instead.

## What stays (never dropped)

- **Pack and history.** `check_pack.py` and `check_history.py` run first, exactly as in full mode. An active lock (exit 2) still stops the run.
- **Ledger rules.** Only approved ledger claims; the base-vs-ledger table, near-miss upgrades, confidential terms and exact wording all apply. Unproven claims the applicant asks for are still refused in the reply.
- **Script checks** on the deliverable: `check_claims.py` (any FAIL blocks delivery), `check_words.py` for form fields, `check_links.py`. Paste their output.
- **The live page.** Read the posting or call itself, confirm it is open (if only a saved copy is available, use it and say the open status was not re-checked live), quote the criteria or the 5 to 8 screening requirements with the source line, record the deadline, and check for an AI-use policy. Under a ban, quick mode still delivers feedback, never replacement prose.

## What changes

| Full mode | Quick mode |
|---|---|
| OSINT researcher: call, FAQ, past awards, team signals, footprint check | Read the target page only (plus the FAQ if the page links one). Saved `research/` under 14 days old is still reused |
| Expert panel of 3 to 5 plus a critic | One reviewer pass that scores each criterion with evidence and acts as the critic (it can lower, never raise). It uses the full mode's criteria and anchors, and its score is the round score |
| Loop of up to 4 or 5 rounds | Round 0 (the first tailored draft, as in full mode), one revision, re-score once |
| Evidence auditor and blind reviewer | Not run |
| Cohort benchmark (light) | Not run |
| Ledger proposals from research | Only if the target page itself shows a fact from the applicant's own public work |

## Report

- First line: `QUICK MODE: one pass, no independent review.`
- Label every score "single-pass estimate". Never compare it with full-mode scores.
- Keep the deliverable as its own file, as in full mode.
- End with one line offering the full review: "For an independent audit and blind score, ask for the full review." In the pipeline, a quick package can be at most `READY AFTER APPLICANT REVIEW (quick mode)`, never `READY TO SUBMIT`.
