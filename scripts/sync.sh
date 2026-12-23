#!/usr/bin/env sh
# Run after editing anything in shared/ or skills/*/references/osint.md.
# 1. Copies shared/scripts/*.py into the scripts/ folder of each skill that uses them, so each skill
#    folder stays self-contained (needed for Claude app uploads).
# 2. Regenerates agents/*.md (Claude Code plugin subagents) from each skill's
#    references/osint.md, which is the single source of truth.
set -e
cd "$(dirname "$0")/.."
for s in skills/funder-rubric-scorer skills/verified-resume-builder; do mkdir -p "$s/scripts"; cp shared/scripts/*.py "$s/scripts/"; done
gen() { # $1 agent name, $2 skill folder, $3 description
  {
    printf -- '---\nname: %s\ndescription: %s\ntools: WebSearch, WebFetch, Read, Grep, Glob\n---\n\n' "$1" "$3"
    printf '<!-- Generated from skills/%s/references/osint.md by scripts/sync.sh. Do not edit here. -->\n\n' "$2"
    cat "skills/$2/references/osint.md"
  } > "agents/$1.md"
}
mkdir -p agents
gen funder-osint funder-rubric-scorer "Open-source researcher for funder-rubric-scorer. Finds a funder's live call, reviewer guidance, real criteria and weights, past awards and red flags, and checks the applicant's public claims. Returns a sourced, tiered evidence ledger. Read-only web research."
gen cohort-osint cohort-benchmark "Open-source researcher for cohort-benchmark. Lists a programme's past cohort from several sources, resolves identities, collects public professional records only, and returns patterns with coverage. Read-only web research with privacy limits."
gen role-osint verified-resume-builder "Open-source researcher for verified-resume-builder. Finds a job posting at its source, confirms it is open, extracts what it screens on and the team's signals, and checks every resume claim and link against public artifacts. Read-only web research."
echo "synced scripts and agents"
