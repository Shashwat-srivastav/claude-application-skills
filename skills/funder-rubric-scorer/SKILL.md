---
name: funder-rubric-scorer
description: Use when asked to rate, score, rank, critique, improve or compare an application, draft or set of opportunities against what a funder, fellowship or employer judges on.
---

# Funder rubric scorer

Never score or rank by judgement alone. First define the parameters the funder judges on, in its own words, then score against them, then improve the draft in a loop until the score stops rising.

Before starting, read the applicant's `profile.md` (see `profile.example.md` in this repo), including **Locks and history**. If it doesn't exist, ask for the goal and the verified claims, or work only from the draft and say so.

## Roles

Run each role as a separate subagent where your environment supports it, so the critic and experts don't see the writer's reasoning. Otherwise run them as clearly separated passes, and say in the report that the scores come from one context and are not independent.

1. **OSINT researcher** builds the evidence pack by following [references/osint.md](references/osint.md) (in Claude Code it is the `funder-osint` agent). The pack covers:
   - the live call, FAQ, and applicant and reviewer guidance, with criteria quoted and weights stated;
   - a cycle check and what changed since last cycle;
   - recent awards;
   - red flags;
   - an applicant footprint check;
   - the applicant's verified claims from `profile.md`;
   - the draft.

   Every fact has a source, a reliability tier and a date.
2. **Domain expert panel (3 to 5)**: personas matched to who actually judges, e.g. the programme officer, a researcher in the field, a likely mentor, a practitioner, a sceptical outside reviewer. Name each by role, never as a real person. Each scores every criterion out of 10 with the evidence behind it and one fix. They are simulated reviewers; say so in the report.
3. **Critic** is adversarial and scores every criterion itself. It hunts for:
   - unsupported or inflated claims;
   - anything that contradicts the verified claims;
   - confidential details the ledger forbids;
   - the weakest criterion;
   - generic or AI-sounding text;
   - asks from the call that the draft ignores;
   - word-limit breaches.

   The critic can lower scores; it never raises them.
4. **Writer** revises the draft to fix what the panel and critic found. Facts about the applicant come only from the pack. New plan content (methods, milestones) is allowed but marked "for the applicant to confirm".

## Steps

1. **Check the form before the content.** Confirm that the document being scored maps to a real field in the application, and record its word limit. Look for any policy on AI-written text. If no field matches, say so and map the draft to the nearest real fields.
2. **Gates (pass or fail)**: eligibility, word limits, no claims that contradict the ledger, no confidential details, and compliance with the funder's AI-use policy. Report failed gates above the score. A weighted total is not meaningful while a gate fails.
3. **Quote the criteria** in the funder's own words, with the source line. If the page names none, derive them from what the funder says it funds and mark them "inferred".
4. **Set weights**: the funder's own, otherwise yours, each marked "inferred". Weights add to 100%.
5. **Round 0**: each expert scores, and the critic scores separately. Take the panel median per criterion, then apply the disagreement rule below. Show the weighted total and the arithmetic. Round 0 does not count toward the round limit.
6. **Rank the gaps** by weight x shortfall (10 minus score).
7. **Loop**: the writer fixes the top gaps; experts and critic re-score without seeing earlier scores.
8. **Stop** when any of these holds:
   - the target is met (default 8.5/10, or the user's);
   - the total rose by less than 0.2 in each of two consecutive rounds;
   - 5 rounds after Round 0 are done;
   - every remaining gap is one only the applicant can close (their own voice, a new result, a referee).
9. **Report** the gates, the score by round, what changed each round, the final draft, and the gaps that need the applicant.

## AI-use policies

If the funder bans or limits AI-written text, the writer does not deliver replacement prose for submission. It delivers annotated feedback and a structure the applicant writes in their own words. The report says so at the top.

## Anti-inflation rules

- The pack starts with the verified ledger. A record-based score (track record, publications, fit) reflects only evidence in the pack. It can rise when the draft starts using pack evidence it had left out, or when new evidence enters the pack. It never rises from rewording.
- Unproven claims score as absent and are removed from the draft. Claims that **contradict** the ledger are also flagged as integrity risks in the report.
- If panel and critic differ by 3+ points on a criterion, report both and use the lower.
- Never give an acceptance probability unless the funder itself publishes acceptance data. Third-party figures are reported only as "unverified" and never turned into odds.

## Cohort evidence

Use the cohort-benchmark skill in **light mode** here: programme-level facts (cohort size, stated acceptance data, format changes) plus a sample of up to 15 selectees. Run the full benchmark only if the user asks.

## Ranking several applications against each other

Scores from different funders' rubrics can't be compared directly. Define parameters from the applicant's own goal markers in `profile.md`, plus draft strength and what is in their hands before the deadline. Weight them (mark weights as yours), score each application with evidence, and rank by weighted total. Put paid opportunities above unpaid ones on ties, and check each against Locks and history.

## Output rules

- Every number that drives a decision carries its source or an "estimate" label. Anything not re-checked today is labelled "from notes, not re-checked".
- If a page can't be read (an error, a login wall, an empty render), label it "could not read" and don't infer what it says.
- Deliver the improved draft, not only the scores.
- End with a "Checked:" line listing the pages and files read.
