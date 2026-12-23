#!/usr/bin/env sh
# Run after editing anything in shared/ or skills/*/references/osint.md.
# Each skill folder must stay self-contained (needed for Claude app uploads), so this:
# 1. copies shared/scripts/*.py into every skill's scripts/ folder;
# 2. copies shared/reviewers/*.md into the references/ folder of each skill that uses them;
# 3. regenerates agents/*.md (Claude Code plugin subagents) from the single sources of truth:
#    skills/*/references/osint.md for the researchers, shared/reviewers/*.md for the reviewers.
set -e
cd "$(dirname "$0")/.."
for s in skills/*/; do mkdir -p "$s/scripts"; cp shared/scripts/*.py "$s/scripts/"; done
for s in funder-rubric-scorer verified-resume-builder application-pipeline; do
  mkdir -p "skills/$s/references"; cp shared/reviewers/evidence-auditor.md shared/reviewers/blind-reviewer.md "skills/$s/references/"
done
mkdir -p skills/cohort-benchmark/references; cp shared/reviewers/evidence-auditor.md skills/cohort-benchmark/references/
for s in funder-rubric-scorer verified-resume-builder application-pipeline cohort-benchmark evidence-pack-builder; do
  mkdir -p "skills/$s/references"; cp shared/ledger-proposals.md "skills/$s/references/"
done
for s in funder-rubric-scorer verified-resume-builder application-pipeline apply; do
  mkdir -p "skills/$s/references"; cp shared/quick-mode.md "skills/$s/references/"
done

gen() { # $1 agent name, $2 source file, $3 tools, $4 description
  {
    printf -- '---\nname: %s\ndescription: %s\ntools: %s\n---\n\n' "$1" "$4" "$3"
    printf '<!-- Generated from %s by scripts/sync.sh. Do not edit here. -->\n\n' "$2"
    cat "$2"
  } > "agents/$1.md"
}
mkdir -p agents
R="WebSearch, WebFetch, Read, Grep, Glob"
gen funder-osint skills/funder-rubric-scorer/references/osint.md "$R" "Open-source researcher for funder-rubric-scorer. Finds a funder's live call, reviewer guidance, real criteria and weights, past awards and red flags, and checks the applicant's public claims. Returns a sourced, tiered evidence ledger. Read-only web research."
gen cohort-osint skills/cohort-benchmark/references/osint.md "$R" "Open-source researcher for cohort-benchmark. Lists a programme's past cohort from several sources, resolves identities, collects public professional records only, and returns patterns with coverage. Read-only web research with privacy limits."
gen role-osint skills/verified-resume-builder/references/osint.md "$R" "Open-source researcher for verified-resume-builder. Finds a job posting at its source, confirms it is open, extracts what it screens on and the team's signals, and checks every resume claim and link against public artifacts. Read-only web research."
gen evidence-auditor shared/reviewers/evidence-auditor.md "Read, Grep, Glob, Bash, WebFetch" "Independent auditor for a finished application, feedback file, resume or cohort report. Never sees the drafting rounds. Checks every applicant claim against ledger.toml, runs the check scripts, re-fetches a sample of cited sources, checks privacy, and returns PASS, PASS WITH FIXES or FAIL with required fixes. Never rewrites."
gen blind-reviewer shared/reviewers/blind-reviewer.md "Read, Grep, Glob, WebFetch" "Independent reviewer that scores a finished application or resume cold against the quoted criteria and weights, without seeing the drafting rounds or anyone else's scores. Used to catch score inflation."
echo "synced scripts, reviewers and agents"
