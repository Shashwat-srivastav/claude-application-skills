# Ledger proposals

The applicant's ledger should grow as they use the skills, without them having to write it. When a run finds a fact about the applicant that can be proved but isn't in `ledger.toml`, or finds a ledger claim that its own proof contradicts, the skill **proposes** a ledger entry. The applicant approves or rejects it with one line. A proposal is never used in a deliverable until it is approved.

## What qualifies

A proposal needs a source the applicant controls, or the organiser's own page. Quote the line that proves it.

| Found | Propose | Example |
|---|---|---|
| A fact on the applicant's own public artifact (repository, paper, DOI record, report, results page, merged PR) that the ledger lacks | a **claim**: `text`, `proof` (what the page shows, with the quoted line), `url` | the report says "In-sample (four held-out benchmarks)", and the ledger has only the out-of-sample result |
| A ledger claim worded more strongly than, or differently from, its own proof | a **correction**: a claim with `replaces = "<id>"`. Change only the part the proof contradicts, and keep every other part of the old claim word for word, even when this proof doesn't show it (that part keeps the old claim's own proof). Say both proofs in `proof`. | the ledger credits a result to model A; the public registry credits it to method B |
| Wording in the applicant's resume or past answers that the proof contradicts | a **never-use** entry: `phrase`, `correct` (the supported wording), plus proof | "eleven experiments" against a registry of 60 |

Never propose:
- facts from third-party profiles, search snippets or memory;
- anything about other people;
- anything confidential;
- personal details such as age, location or health;
- a number or word the source doesn't contain, except the unchanged parts a correction carries over from the old claim.

If you aren't sure, leave it out.

## How

Researchers and the evidence auditor **list** proposals in their output, each as a ready-to-run command with the count and the reply format, and never write files. In `source=`, name whoever found it (for example `evidence-auditor run 2026-12-23: resume for <target>`). The skill that ran them **records** each one:

```
python scripts/build_pack.py propose PACK text="…" proof="<what the page shows: quoted line>" url="…" source="<skill> run YYYY-MM-DD: <target>"
python scripts/build_pack.py propose PACK text="…" replaces=<id> proof="…" url="…" source="…"
python scripts/build_pack.py propose PACK never="<phrase>" correct="<supported wording>" proof="…" url="…" source="…"
```

`PACK` is the folder that holds `ledger.toml`. Run the commands with `python -I -X utf8` from the skill's folder. Give `url` and `proof` both when you can: the script needs at least one, refuses a proposal with neither, and skips one already in the ledger. For a never-use entry, the `phrase` is the exact wording found, and `variants` covers its obvious respellings (digits or words, with or without a hyphen). Each proposal is stored with `status = "unreviewed"`:
- `check_claims.py` ignores proposed claims;
- a proposed never-use entry only warns until approved, then fails like any other;
- an approved correction marks the claim it replaces as `superseded`.

## Hand-over

End the run's report with a **Ledger proposals** section:
- the count;
- one line per proposal (the entry, then its proof link);
- the reply format: `approve all`, `approve all except 2`, `reject 3`, or `/pack review` to see them in full.

If the applicant approves during the run, run `build_pack.py approve PACK …`. Only then may the deliverable use the new claim, so re-run `check_claims.py` before delivering.
