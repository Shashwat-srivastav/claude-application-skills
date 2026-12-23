---
name: outcome
description: "Use when the applicant reports an application result or step: submitted, applied, got an interview, advanced, rejected, accepted, waitlisted, withdrew, or never heard back. Records it in the evidence pack history and adds any reapply lock."
argument-hint: "<org> <result> [details: date, programme, feedback]"
---

The applicant reported: $ARGUMENTS (or, when not typed as a command, the result they described)

Record one result in the evidence pack's `history.toml`. This takes them one line now and saves research before every later application.

1. **Parse the request.**
   - **org** is required.
   - **outcome** is one of Accepted, Advanced, Waitlisted, Rejected, Closed, Withdrawn, Pending or Drafted:
     - "submitted" or "applied" means Pending;
     - "interview" or "next round" means Advanced;
     - "ghosted" or "no reply" means Closed.
   - Also take the **date** (today if none is given), the **programme** or role, the **stage** reached and any **feedback**.
   - If the org or the result is missing, ask for it once, briefly.
2. **Record it.** Run `python scripts/build_pack.py record PACK org="…" outcome=… [programme="…"] [date=YYYY-MM-DD] [stage="…"] [notes="feedback…"]`. It updates the open application for that org, matching on aliases ("MATS" finds "ML Alignment & Theory Scholars"), or adds a new one. Show the line it prints.
3. **On Rejected or Withdrawn, find the reapply rule.**
   - First check whether the applicant quoted one (for example "can reapply in 6 months").
   - Otherwise read the org's own FAQ or careers page. Use one search, and quote the rule.
   - If a rule applies, run `record` again with `lock_until=YYYY-MM-DD rule="…" source="<url or 'rejection email'>"`. Only record a lock that is quoted from a source.
   - If no rule is published, say so, and add no lock.
4. **On Accepted:** congratulate them in one line, and offer to add the result to the ledger as a claim (it goes in as unreviewed, like any other).
5. **On feedback:** save it in `notes`, and say which ledger claim or skill it bears on next time. For example, "wanted more independent research" bears on the research claims.
6. **Finish:** run `build_pack.py status PACK` and show only the lines that changed.
