---
name: evidence-pack-builder
description: Use when someone wants to set up, build, start, update or extend their evidence pack, ledger, claims ledger or application history, or when another application skill finds no ledger.toml. Also use when they hand over a resume, CV, LinkedIn export or application-tracker spreadsheet and ask to "get set up", "import my applications", "add my new job" or "remember my achievements" for future applications.
---

# Evidence pack builder

Build the private evidence pack that every application skill reads, from files the applicant already has. The applicant should not have to write TOML. Their job is to answer a few questions and approve claims with one line.

The pack is a folder, by default `evidence/`, and it is never committed:

| File | Built from |
|---|---|
| `ledger.toml` | resume, LinkedIn export, public profiles; plus never-use phrases and confidential terms from the applicant |
| `history.toml` | an application tracker (spreadsheet, CSV, Notion or Airtable export, HTML dashboard) |
| `profile.md` | three questions to the applicant, plus the resume |
| `answers/*.md` | past application answers the applicant pastes or points to, one file per application |
| `REVIEW.md` | generated: every claim still waiting for approval, numbered |

## The one rule

**Extract, never invent.** Every claim comes from a line the applicant wrote, and keeps a `source` pointing to it. Claude may split, trim or weaken a claim, but never strengthen it or add a number that isn't in the source. Every new claim is `status = "unreviewed"`. `check_claims.py` ignores unreviewed claims, so nothing reaches a draft until the applicant approves it.

## Steps

### 1. Ask once what they have

In one message, ask the applicant for whatever they have, and make clear every item is optional:

- the resume or CV they use most (PDF, DOCX, LaTeX `.tex`, Markdown), plus any other versions. A `.tex` or `.docx` file also becomes the output format: record it as `resume_template` in `profile.md`;
- a LinkedIn data export (LinkedIn → Settings → Data privacy → Get a copy of your data; the zip or its unzipped folder);
- any record of past applications (spreadsheet, CSV, Notion or Airtable export, a dashboard);
- past application answers they wrote;
- public profiles: GitHub, ORCID, Google Scholar, a personal site.

If their first message already names or attaches sources, skip this question: start on those, and mention the optional extras once in the hand-over. Never ask twice for something they've said they don't have.

### 2. Run the extractors

Run each from the skill folder (`PACK` is the pack folder):

```
python scripts/build_pack.py resume   PACK path/to/resume.pdf
python scripts/build_pack.py linkedin PACK path/to/linkedin-export.zip
python scripts/build_pack.py tracker  PACK path/to/applications.csv
```

- **Resume.** It writes one unreviewed claim per bullet and per role line, with the role as `context`. PDFs need `pdftotext`. Without it, read the PDF yourself and save its text as `PACK/resume.md`, keeping one bullet per line, then run the script on that file. Links the script can't tie to a line go to `PACK/links_found.txt`.
- **Tracker.** It maps columns by name and normalises outcomes to Accepted, Advanced, Waitlisted, Rejected, Closed, Withdrawn, Pending or Drafted. It keeps the latest row per application (by application id if there is one, otherwise by organisation and role), and reads reapply-date columns as locks. Report its output to the applicant in the hand-over:
  - the columns it used and the columns it ignored;
  - statuses it didn't recognise (kept in `tracker_status`);
  - ambiguous dates.

  If the tracker is in a format the script can't read (a script-built dashboard, a PDF, a screenshot), extract the table to CSV yourself first. Keep every row, and say how many rows you extracted.
- **Past answers.** Save each one as `answers/<org>.md` with `source:`, `link:` and `applied:` lines at the top, keeping the text exactly as written.

### 3. Refine the drafted claims (Claude's part)

Edit `ledger.toml` directly. Only touch claims with `status = "unreviewed"`.

1. **Split compound claims.** If one bullet holds two facts, make two claims, so the applicant can approve one and not the other. Keep the same `source`.
2. **Attach proof.** For each claim, look for:
   - a link on the same line;
   - one of the links in `links_found.txt`, matched by the anchor text the resume shows (for example "Code", "DOI");
   - a public page you can fetch (repository, DOI record, ORCID, results page).

   Put the link in `url`, and say what it shows in `proof`. Only attach a link you have opened and checked. Never put the applicant's email or phone number into a search or a URL.
3. **Check the claim against its proof.** If the page says something weaker or different, don't change the claim silently. Add it to the **Conflicts** list (step 5) and draft a never-use entry: the stronger wording becomes the `phrase`, and the wording the proof supports becomes `correct`.
4. **Compare sources.** When the resume, LinkedIn and past answers say different things about the same fact (a title, a date, a number, "led" vs "contributed"), list each conflict. Never pick the stronger version for the applicant.
5. **Add `allowed` wordings** only when they say the same thing or less (for example "2nd of 4 authors" for "second of four authors").
6. **Remove noise and repeats:** contact details, section blurbs, headers with no claim in them, and lines that only repeat another claim word for word or with less detail. Use `build_pack.py reject PACK id,...` and say which ones you removed. When two sources say the same thing with different strength, keep both: that is a conflict, not a repeat.
7. **Draft never-use suggestions for conflicts**, but don't add them to the ledger: offer them in the hand-over (for example, "won" with "one of 3 finalists" as the correct wording), and add them once the applicant confirms which version is true.

### 4. The three questions only the applicant can answer

Ask them in the same message as the review (step 5), so the applicant answers everything in one reply:

1. **Never-use.** "Is there anything you've been told not to claim, or have over-claimed before (a title, 'won', 'led', 'first author', a number)?" Turn each answer into a `[[never_use]]` entry with its `correct` wording, alongside the entries drafted from proof conflicts.
2. **Confidential.** "Which names or numbers must never appear: clients, internal project names, metrics under NDA, embargoed results?" Put them in `[confidential] terms`. Then suggest candidates you noticed, such as client names in role descriptions or internal codenames, and let the applicant choose.
3. **Profile.** "What are you applying for next, and from which time zone? Do you need visa sponsorship? Is there a resume file whose format every resume should follow?" Write `profile.md` from the answers and the resume: goal, time zone, base resume path, `resume_template`, and sections that must always appear.

### 5. Hand over the review

Run `python scripts/build_pack.py review PACK` and `python scripts/check_pack.py PACK`, then send **one** message with:

- **Counts:** claims drafted, claims with proof attached, applications imported, locks found.
- **The `check_pack.py` result line**, quoted. Before any approval it reads `RESULT: FAIL` with "every claim is unreviewed"; say that this is expected and clears once they approve.
- **Conflicts**, numbered. Each one shows the stronger wording, the supported wording, and the source of each.
- **The three questions** from step 4.
- **The REVIEW.md table** (or its first 20 rows, if long), with this reply format: `approve all`, `approve all except 4, 9`, `reject 7`, or a correction such as "12 should say 2nd of 4 authors".

When they reply, run `build_pack.py approve PACK all --except 4,9`, `approve PACK 1,2,3` or `reject PACK 7`, and apply any corrections to the claim text before approving. Approve only what the applicant explicitly approves. Silence is not approval.

### 6. Finish

1. Run `python scripts/check_pack.py PACK`. It must pass. Unreviewed claims show as WARN, and a ledger where every claim is unreviewed FAILs.
2. Run `python scripts/check_claims.py PACK/ledger.toml <their resume>`. Report what is left: lines that now trip a never-use or confidential entry, and numbers not in any approved claim.
3. Add `evidence/` to `.gitignore` if the pack sits inside a git repository.
4. Tell the applicant what each other skill will now do with the pack, and what to say to start one. For example: "prepare my application to X" runs the pipeline, and "tailor my resume for this posting" runs the resume builder.

## Proposals from other skills

The other skills add **proposals** to the ledger: facts they found in the applicant's own public work, corrections, and never-use entries (see [references/ledger-proposals.md](references/ledger-proposals.md)). They show in `REVIEW.md` with their proof, and the same `approve` and `reject` commands handle them. An approved correction (`replaces = "<id>"`) retires the claim it replaces.

## Updating an existing pack

The same steps work on a pack that already exists. The extractors append and skip claims whose text is already there, so re-running them on a new resume version adds only the new lines. After a new application, add its `[[application]]` entry. When an outcome arrives, update it, and add a `[[lock]]` if the rejection names a reapply rule.

## Rules

- Never commit the pack, upload it or paste it anywhere public.
- Never approve a claim on the applicant's behalf, and never strengthen one.
- Never guess a link. Never put contact details into a search or fetch.
- One claim, one fact, one source.
