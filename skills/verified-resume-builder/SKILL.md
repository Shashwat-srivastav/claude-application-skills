---
name: verified-resume-builder
description: Use when asked for a resume, CV or tailored resume for a job, fellowship or programme, or to fix or improve one, using only claims the applicant can prove. Not for translating or reformatting a CV without changing what it claims.
---

# Verified resume builder

Build from the applicant's own base resume and use only claims in their verified ledger. The base supplies the layout, the order and the links; the ledger decides what is true. Then improve the resume in a loop with an expert panel and a critic.

Read the applicant's **evidence pack** first: the folder holding `ledger.toml`, `history.toml`, `profile.md` and saved `research/` (by default `evidence/`, otherwise the working folder; the application-pipeline skill describes it). From `profile.md` take the base resume paths and the sections that must always appear. Run `python scripts/check_history.py PACK "<employer and role>"` and report prior applications and any active lock (exit 2) before tailoring. If there is no `history.toml`, read **Locks and history** in `profile.md`. If there is no ledger, offer to build one first with the **evidence-pack-builder** skill from the resume itself (each line becomes a claim the applicant approves); never invent or upgrade a claim. Unreviewed claims (`status = "unreviewed"`) are not evidence until the applicant approves them.

If `research/<target>.md` exists and is under 14 days old, start from it, and re-check only that the posting is still open.

## Quick mode

If the applicant asks for a quick or one-pass resume, follow [references/quick-mode.md](references/quick-mode.md). Read the posting only, then pick the base and reconcile it with the ledger exactly as below. Do Round 0 with one reviewer pass that also critiques, make one revision, then compile and run the scripts. The fit check still applies; the independent review is skipped. Otherwise run the full steps below.

## Roles

Run as separate subagents where your environment supports it; otherwise as separate passes.

1. **OSINT researcher** follows [references/osint.md](references/osint.md) (in Claude Code it is the `role-osint` agent). It:
   - finds the posting on the employer's own site and confirms it is open today;
   - quotes the 5 to 8 requirements the role actually screens on;
   - gathers the team's public signals and the patterns among past hires;
   - builds a table matching each resume claim to its proof.
2. **Domain expert panel (3 to 4)**: personas matched to the screen, e.g. the recruiter doing a 10-second scan, the hiring manager, a senior engineer or researcher on the team. Each scores out of 10 on four things: match to the stated requirements, strength of proof for the role's lane, clarity in a 10-second scan, and credibility. Use these anchors:
   - 9 to 10: clearly above the bar;
   - 7: meets it;
   - 5: partial;
   - 3 or below: missing.

   A persona's score is the mean of its four criteria, and the round score is the median across personas. The fit check uses the median of the "match to the stated requirements" scores. Simulated reviewers; say so.
3. **Critic** checks every line against the ledger. It flags unproven or inflated claims, confidential details, missing links, missing required sections, mixed signals across lanes, and layout problems.
4. **Writer** revises by reordering and rewording proof the applicant already has. It never invents.

## Steps

1. **Pick the base**: the newest base resume closest to the role's lane. Keep the header (name and contact details) as it is. Then reconcile every other line with the ledger, using **Base resume vs ledger** below.
2. **Round 0**: tailor to one lane; the panel scores; the critic audits. Round 0 does not count toward the round limit.
3. **Fit check**: if the Round 0 match to the required items is below 5, tell the user the role is a stretch, name the missing requirements, and suggest the kind of role that fits better. Still deliver the tailored resume if they want it.
4. **Loop**: fix the top gaps and re-score without seeing earlier scores. Stop when any of these holds:
   - the target is met (default 8.5, or the user's);
   - the gain was under 0.2 in each of the last two rounds;
   - 4 rounds after Round 0 are done;
   - the remaining gaps need new evidence from the applicant.
5. **Compile and check** the output in whatever format it takes (PDF, Word, Markdown). Nothing may run off the page. Then run the scripts in this skill's `scripts/` folder (Python 3.11+, no installs) on the resume text, and paste their output into the hand-over:
   - `python scripts/check_claims.py ledger.toml RESUME`: any FAIL blocks delivery, and every WARN must be proven from the ledger or removed.
   - `python scripts/check_links.py RESUME`: every link must resolve to the specific artifact, not a site root. Add `--offline` when there is no network.

   If there is no `ledger.toml`, build one with the evidence-pack-builder skill (or from the ledger in `profile.md`, see `ledger.example.toml`) and get the applicant's approval before using it. If Python isn't available, run the checks by hand and say so.
6. **Independent review.** Hand `resume.md` to two reviewers who never saw the rounds. Run each as its own subagent with only the inputs its protocol lists; where subagents aren't available, run separate passes from files and say the review was not independent.
   - **Evidence auditor** ([references/evidence-auditor.md](references/evidence-auditor.md); in Claude Code, the `evidence-auditor` agent): checks every line against the ledger and re-fetches a sample of the posting facts. FAIL or PASS WITH FIXES goes back to the writer, with at most 2 re-audits. Anything unresolved goes at the top of the hand-over under "Audit: unresolved".
   - **Blind reviewer** ([references/blind-reviewer.md](references/blind-reviewer.md); in Claude Code, the `blind-reviewer` agent): scores the resume against the posting's screening requirements, weighted equally unless the posting ranks them. Compare it with the panel's final median **match** score (the same requirements), not the round score, which also counts clarity and credibility. If the panel's match median is 1.0 or more above the blind score, lead with the blind score and re-run the fit check with it.
7. **Deliver** the resume as its own file, in the template's format (`resume.tex` for a LaTeX template, otherwise `resume.md` or the applicant's format), separate from the hand-over report, with the score by round, the blind score, the audit verdict and what changed.

## Ledger proposals

When the researcher or the evidence auditor lists ledger proposals, record each one with `build_pack.py propose` and end the report with a **Ledger proposals** section, following [references/ledger-proposals.md](references/ledger-proposals.md). A proposal is never used in this run's deliverable unless the applicant approves it during the run.

## Output format: the applicant's template

If `profile.md` names a `resume_template` (LaTeX, Word or Markdown), every tailored resume is written in that file's format. Without one, use the base resume's format.
- **Fastest route:** write the tailored resume as Markdown (`resume.md`), then run `python scripts/render_tex.py TEMPLATE.tex resume.md resume.tex`. It copies the template's preamble and header, swaps in the title line, and writes the body with the template's own commands. Check the result by eye against the rules below.
- **Copy the frame verbatim.** For LaTeX that means everything before `\begin{document}`, the header block (name, title line, contact links) and the closing lines. Only the body content changes.
- **Write the body with the template's own building blocks**, at the same density:
  - its section command (`\section{...}`);
  - its bullet environment (for example `highlights` with `\item`);
  - entry headers in its pattern (`\textbf{Role} --- Org \hfill \textit{dates}`, then an italic tech line with `\href` links);
  - its spacing commands (`\needspace`, `\vspace`) between entries.

  Never add packages or new macros.
- **Escape LaTeX special characters in claim text** (`%`, `&`, `#`, `_`, `$`), and keep links as `\href{url}{text}`. Use `--` and `---` where the template does. Bold only what the template's own style bolds: key numbers and titles.
- **Section order and headings** follow the template unless the role needs another order. Never drop a section that `profile.md` marks as required.
- **Check the .tex directly.** The scripts read `.tex` files: they skip the preamble and keep line numbers, so findings point at lines in the file.
- **Compile when LaTeX is available** (`pdflatex`, or `latexmk -pdf`). The PDF must have no more pages than the template's PDF, and no overfull lines in the log. If there is no LaTeX, deliver the `.tex`, say it wasn't compiled, and give the applicant the compile command.

## Base resume vs ledger

The ledger always wins. Check each line of the base resume and handle it by the first case that applies:

| Base line | Action | Hand-over label |
|---|---|---|
| On the never-use list, or a near-miss of an item on it | Remove | `removed: never-use` |
| Reveals detail the ledger marks confidential (clients, metrics, scope, reach such as "used across teams") | Remove the detail, keep the ledger's permitted wording | `removed: confidential` |
| Stronger than its ledger entry (rounded grade, "winner" for a finalist, a higher author position, larger numbers) | Rewrite to the exact ledger wording | `corrected to ledger` |
| No ledger entry at all | Remove | `removed: not in ledger` |
| Matches the ledger, or is weaker or vaguer than it | Keep. It may be reworded or strengthened up to the ledger's wording | `kept` |
| A new line the writer adds (a summary, a new bullet) | Allowed only if it cites a ledger entry | `added: ledger <id>` |

**Links follow their claim.** A link stays only if the claim it proves stays. A link that points to a site root, a placeholder or the wrong artifact is kept, but flagged for the applicant to fix. Never guess a replacement URL.

**Don't drop real achievements quietly.** A `removed: not in ledger` line may be true but unrecorded. List each one for the applicant with the question: "If this is true, add it to the ledger with its proof and I'll put it back." Never restore it without a ledger entry.

**Required sections still apply.** If reconciling empties a section that the profile requires, keep the heading, fill it from the ledger, and flag it if the ledger has nothing for it.

## Claim rules

- Every line is backed by an artifact. Put the link on the resume where one exists. Where it can't be public (e.g. confidential work), name the ledger entry in the hand-over table. Unproven claims stay off, however good they sound.
- Use exact wording from the ledger for grades, ranks and awards. No rounding up, no "winner" for a finalist.
- **Near-misses count as upgrades.** Adding leadership ("led", "owned"), outcomes ("won"), scale or metrics that the ledger doesn't state is an upgrade, even when the exact phrase isn't on the never-use list.
- Respect anything the ledger marks confidential (e.g. employer project details), including indirect hints.
- Keep every section the profile marks as required; don't thin it to save space. Don't force one page unless asked.

## When the user asks for an unproven claim

Say no plainly in your reply, not only in the hand-over table. Name the claim, say why (the ledger entry or never-use line), and offer the strongest wording the ledger does support.

## Before handing it over

List:
- every base line not kept as is, with its label from **Base resume vs ledger**;
- removed lines that could be restored if the applicant adds proof to the ledger;
- the claims left out and why;
- the score by round, and the blind reviewer's score next to the final one;
- the evidence auditor's verdict;
- a "Checked:" line naming the base file, the ledger and the job page read.
