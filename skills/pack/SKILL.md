---
name: pack
description: Build, update, review or approve the private evidence pack (claims and application history), or show its status. Typed as /pack.
argument-hint: "[files to import] | review | approve all except N,N | reject N | status"
disable-model-invocation: true
---

The applicant typed: `/pack $ARGUMENTS`

Run `python scripts/build_pack.py` from this skill's folder. The pack is `evidence/`, or the folder holding `ledger.toml`; create `evidence/` if neither exists.

| Arguments | Do |
|---|---|
| none, and no pack yet | run the **evidence-pack-builder** skill from step 1 |
| none, and a pack exists | `build_pack.py status PACK`, then offer the next step: review pending claims, or import a new file |
| one or more files (resume, LinkedIn export, tracker, past answers) | the **evidence-pack-builder** skill, steps 2 to 5, on those files only |
| `review` | `build_pack.py review PACK`, then show REVIEW.md and the reply format |
| `approve ...` or `reject ...` | run it exactly as given, for example `build_pack.py approve PACK all --except 4,9`, then show the line it prints and the next REVIEW.md |
| `status` | `build_pack.py status PACK` |

Never approve claims the applicant didn't name.
