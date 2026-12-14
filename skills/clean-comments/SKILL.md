---
name: clean-comments
description: "Clean comments out of a diff, a directory, or a whole codebase before review. A fresh reviewer subagent sorts every comment into Tautology, Stale, Excuse, Decision Record, or Keep, and deletes all but the Keeps. You then audit its work, fix the code the Excuses were defending (and file issues for what you cannot fix), move Decision Records into ADRs, offer to turn claimed constraints into types, tests, or lint rules, and install a ratchet that stops comments from coming back. Reports how many lines were shed and how many remain. Run only when the user explicitly invokes /clean-comments."
disable-model-invocation: true
license: MIT (see LICENSE)
---

# Comment cleaning

A comment is either something the code cannot say, or an apology for code that should say it. This skill keeps the first kind, moves real decisions to where decisions belong, and turns the apologies into better code.

Every comment in scope ends up in exactly one category:

| Category | What it is | What happens |
|---|---|---|
| Tautology | Repeats what the code shows, or is commented-out code | Deleted |
| Stale | Refers to code, behavior, or plans that no longer exist | Deleted |
| Excuse | Defends our own hacky code (`HACK`, `fine for now`, `do not remove`, a correctness suppression) | Deleted; the code is fixed, or an issue is filed |
| Decision Record | Records a non-obvious choice we made that still holds | Moved into an ADR |
| Keep | One of five narrow exceptions (license, foreign gotcha, tool directive, public API doc, external link) | Stays |

The work is split across two roles on purpose. A fresh subagent, the **Purger**, does the sorting and deleting. It has no stake in the code and has not read the reasoning that produced it, so it does not believe the comments' excuses. You, the **orchestrator**, audit what it did, because a zealot with no oversight deletes license headers and rewrites code it was never allowed to touch. Do not do the Purger's job yourself, and do not take its report on trust.

## Approval, in one place

Some steps change things beyond the comments: they alter behavior callers see, or they post to places other people read. Those need a yes from the user. In an attended run, collect them and ask once, near the end. In an unattended run (CI, an eval, an overnight loop, or a caller who says they are away), do only what the caller approved in advance, and list the rest in the report with enough detail to act on.

| Needs approval | Does not |
|---|---|
| A fix that changes a public contract (step 4) | Deleting comments, restoring wrongly deleted ones |
| Filing issues in a shared tracker (step 4) | Internal fixes that keep the public contract (step 4) |
| Encoding a constraint as a type, test, or lint rule (step 6) | Writing ADRs in the repository (step 5) |
| Adding the comment ratchet to CI (step 7) | Running the estimate, and tightening an existing ratchet (step 7) |

## 1. Fix the scope

Use the files, directories, or diff the caller names. "The whole codebase" or `.` means every tracked source file. If they name nothing, use everything changed on this branch against its base, including uncommitted and untracked files:

```bash
BASE=$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null | sed 's@^origin/@@')
BASE=${BASE:-main}
git rev-parse --verify --quiet "$BASE" >/dev/null || BASE=master
MERGE_BASE=$(git merge-base HEAD "$BASE")
git diff --name-only "$MERGE_BASE"; git ls-files --others --exclude-standard
```

With a diff scope, only comments on lines the diff adds or changes are in scope. Old comments in the same file are not yours to delete. Write the scope down as an exact list (files, plus line ranges for a diff), because both the Purger and your audit are measured against it. Leave out vendored and generated code (`vendor/`, `node_modules/`, `*.pb.go`, lockfiles, minified bundles): nobody here wrote those comments, and they come back on the next regeneration.

Record the starting numbers before anything changes. They are the "before" half of the estimate in the report:

```bash
python3 <skill-dir>/scripts/comment_ratchet.py estimate --json <in-scope paths...> > "$SNAPSHOT/estimate-before.json"
```

Then copy every in-scope file, with its relative path, into a snapshot directory outside the repo (for example `SNAPSHOT=$(mktemp -d)`). This works for untracked files and outside git, and it is what you verify against and revert from.

## 2. Spawn the Purger

Read `references/purger.md` and pass its full text to a fresh subagent as the brief, followed by the scope list. If you only paraphrase it, you drop the categories, the exceptions, and the report format that the audit depends on. `references/harnesses.md` says how to spawn a subagent in Claude Code, Cursor, Codex, and others, and what to do when the harness has none. Give it a reasoning level suited to careful reading, not the cheapest one available.

A large scope does not fit one careful reading. When the scope is more than about 40 files or 4,000 lines, split it into batches along directory lines and spawn one Purger per batch, in parallel where the harness allows. Give each the full brief and only its own batch. Merge their reports before the audit.

The Purger edits comments in place and returns a report. It never writes application code and never creates files.

## 3. Audit the Purger's work

Run the bundled checker against your snapshot. It lists every changed line that is not a pure comment removal:

```bash
python3 <skill-dir>/scripts/check_comment_only_diff.py --before "$SNAPSHOT" <in-scope paths...>
```

Then walk through the report and the diff with this table. Each row says what to do when you find the case.

| Finding | Action |
|---|---|
| A non-comment line was added, removed, or changed (checker output) | Look at each flagged line. If it is a real code edit, reject the report and restore the files from the snapshot. (The checker is heuristic. A deleted docstring or an unusual comment syntax can show up as a false alarm.) |
| A comment outside the scope was touched | Revert that hunk. |
| A deleted comment matches a keep exception (license, foreign-dependency gotcha, public API doc, suppression of a style-only rule, external issue or RFC link) and the proof is concrete | Restore it word for word. |
| A Decision Record is really a foreign gotcha (the reason is an external library, vendor, protocol, or platform) | Restore it inline as Keep. Warnings about something we cannot change belong on the line where it bites, not in an ADR. |
| A Decision Record is really an Excuse (the "decision" is to tolerate code that is wrong) | Treat it as an Excuse: it stays deleted and the code gets a `MUST KILL`. No ADR. |
| An Excuse or Stale comment actually records a choice that still holds | Move it to Decision Records so it gets an ADR. |
| A comment was called Stale, but the symbol or behavior it names still exists | Re-categorize it. Check with a grep before you accept any Stale. |
| A public API doc was deleted because it was wrong, or a DOC MISMATCH was reported | Restore the doc. A false contract is a decision for the user: either fix the code to honor it, or correct the doc. List it under "Needs approval". |
| A deleted comment *claims* an exception but the claim is about our own code | Leave it deleted. The `MUST KILL` flag on that code stays. |
| A kept comment's proof does not hold up when you check it | Delete it. |
| A `MUST KILL` flag points at code outside the scope, or misstates what the code does | Drop the flag. |
| A `MUST KILL` you would like to add for code that no deleted comment pointed at | Do not add it. Put it under "Open". |
| A suppression (`eslint-disable`, `# type: ignore`, `//nolint`, `#[allow]`, ...) on a correctness or safety rule was missed | Treat it as an accepted `MUST KILL` yourself. |
| A comment says `IMPORTANT`, `do not remove`, `don't touch`, `talk to X first`, and the Purger accepted or rejected it on thin evidence | Check it yourself: read the named symbol and callers, and run `git log -L` or `git blame` on the lines to find the commit and PR that introduced it. Keep only if the reason is a foreign constraint that still holds today; record it as a Decision Record only if it is our own choice that still holds. |

Doubt resolves toward deletion, with one exception: public API docs default to kept. Otherwise an ambiguous deletion is not restored, and an ambiguous keep is deleted. Comments are cheap to bring back from history. Comments that mislead readers are expensive.

If you reject a report, revert, then rerun the Purger once with the specific failure named in the brief ("you edited `retry.ts:41`, which is code; touch only comments"). If the second run also fails, revert again, stop, and report the skill as failed with both failures listed. A third attempt rarely goes better, and it burns the user's time.

## 4. Deal with every accepted `MUST KILL`: fix it or file it

A `MUST KILL` flag means the comment was apologizing for code that should explain itself. Deleting the apology and leaving the code as it was loses the only record of the problem. So each accepted flag ends in one of two places: fixed in this run, or written down as an issue.

**Fix it** when the fix is inside the scope and keeps the public contract:

- **Trivial fixes** you can make directly: rename a symbol so it says what the comment said, delete a dead branch, drop an unused parameter, replace a hand-rolled workaround with the real API, or remove a suppression by fixing what it suppressed.
- **Fixes that need a new shape** (extract a type, split a function, change a data model): sketch the shape once for all accepted flags together before writing code. Use the caller's design or architecture skill if they have one. Otherwise write a short plan of signatures and call sites. Then implement that sketch with the smallest change that removes the root cause.
- Remove every workaround the deleted comments named. Do not add a guard that hides a symptom (`if (x == null) return` around a bug you did not understand). That is the same apology in code form.
- Fixing what a deleted correctness suppression was hiding is the point of this skill, so do it without asking: add the missing hook dependency, handle the ignored error, correct the wrong type. The same goes for internal fixes that keep the public contract, and for fixes that make a function do what its doc already promises.
- Fix only what the Purger flagged and your audit accepted. If you notice other problems (dead code, a bug nearby), list them under "Open" instead of fixing them. A purge that quietly deletes unrelated code is harder to review than one that leaves it.

**File it** (see `references/issues.md` for the format and the filing rules) when you cannot fix it here:

- The root cause sits outside the scope. Make the smallest in-scope fix if one exists, and file the rest. A comment cleanup is not permission to refactor the codebase.
- The fix changes a public contract: an exported signature or return type, the values returned for inputs that work today, errors thrown to callers, or on-disk or wire formats. Without approval, leave that code as it is, list the fix under "Needs approval", and draft the issue. If the comment you deleted was a correctness suppression whose fix you are now holding back, put the suppression back too, so the build stays green until the user decides.
- The fix is a redesign too large for this change, or it broke a check and you reverted it.

Run the project's type check, linter, and tests on the touched files after the fixes. A fix that breaks the build is not accepted: revert it and file it instead.

## 5. Move Decision Records into ADRs

Each accepted Decision Record becomes an Architecture Decision Record in the repository, and the comment stays deleted. Read `references/adr.md` for where ADRs go, the template, and how to group comments that record the same decision. Use `git log -L` on the original lines for the context section, and keep the original comment as a quote, because it is the evidence.

Do not leave a pointer comment in the code. The ADR names the files and symbols it applies to, so a search for the symbol finds it.

## 6. Offer encodings for constraints

Some deleted comments stated a real constraint: "do not change this wording, legal approved it", "keep this order, the parser depends on it", "talk to payments before changing". An ADR records why, but prose cannot enforce anything, and code can. For each one, offer the cheapest enforcement that lives in scope:

- **Type**: a branded or literal type, an enum, a `readonly`, a newtype.
- **Runtime**: an assertion at the boundary with a message that states the rule.
- **Test**: a snapshot or a focused test whose name states the rule.
- **CI or lint**: a lint rule, a CODEOWNERS entry for "talk to X first", or a check script.

Present each offer with the constraint, the proposed encoding, and the files it touches, and follow the approval rules above. If no approval comes, leave the comment deleted and list the constraint as open, with a sketch of how it could be enforced.

A constraint a teammate wrote down about code outside this repo (a frontend, another service) counts as real unless the code in front of you contradicts it. When encodings are pre-approved, encode it and say in the report that its consumer could not be checked from here, rather than leaving it unenforced.

Keep comments about things nobody here can change (an upstream bug, a vendor's API quirk). Those already survived the audit as exceptions and need no encoding.

## 7. Ratchet and estimate

One cleanup does not stay clean. New comments arrive with every change, and not every old one goes in a single pull request. A ratchet holds the line: CI fails when a file gains comments, and the allowed count only ever goes down.

`scripts/comment_ratchet.py` is that ratchet. It is standard-library Python with no dependencies, so it can live in the user's repository. It counts ordinary comments per file and ignores the exceptions the scanner can recognize (license headers, tool directives, doc comments on public symbols).

**If the repository already has a ratchet** (a `.comment-baseline.json` and the script), run `check --update` after the cleanup to lower the baseline. That is part of the cleanup and needs no approval.

**If it does not**, offer to set one up, with these parts, all in the same change:

1. Copy the script into the repository's tooling directory (`scripts/`, `tools/`, `bin/`, whichever exists) as `comment_ratchet.py`.
2. Write the baseline after the cleanup, so it locks in what was gained: `python3 <path>/comment_ratchet.py baseline --file .comment-baseline.json`. Add `--exclude` globs for anything generated that the defaults miss.
3. Wire `python3 <path>/comment_ratchet.py check --file .comment-baseline.json` into the CI the repository already has: a step in the existing workflow, a pre-commit hook, or a `lint` script in the package manifest. Use the existing mechanism; do not add a new CI system.
4. Add `check --update` where the team will run it after merging cleanups (the same lint script is fine), or tell them to run it.

A native lint rule (ESLint, Ruff, golangci-lint) is not a substitute: most ecosystems have no rule that bans ordinary comments while allowing the exceptions, and the ratchet must work for every language in the repo.

**Estimate.** Run `estimate --json` on the same paths again and compare with the "before" numbers from step 1. Report what this run shed, and what deleting every remaining countable comment would shed. The second number is the honest answer to "how many lines would we lose if we deleted them all": it is an upper bound, because it still counts comments the audit kept on purpose (foreign gotchas, external links). If the scope was a diff, also run the estimate on the whole repository, so the user sees the size of the remaining debt.

## 8. Report

End with a report the user can act on without rereading the diff:

```
## Comment cleaning: <scope>
Categories: tautology <n> | stale <n> | excuse <n> | decision record <n> | keep <n>
Deleted: <n> comments across <m> files   Restored: <n>   Purger runs: <n> (<batches>, <reruns>)
Lines shed: <n> this run (<before> -> <after> comment lines in scope). Remaining if all countable comments went: <n> lines (<p>% of <total>), whole repo: <n>.
Kept (exceptions): <file:line, exception, one-line proof> ...
Fixed MUST KILLs: <file:symbol, what changed> ...
Design sketch: <one paragraph, or "none needed">
ADRs written: <path: title (from file:line, ...)> ...
Issues: <file:symbol -> URL | draft> ...
Needs approval: <behavior-changing fixes, doc mismatches, issues to file, encodings, ratchet setup>
Encoding offers: <constraint -> proposed encoding -> approved | declined | pending>
Ratchet: <installed at <path>, baseline <n> | tightened <old> -> <new> | offered | declined>
Open: <unenforced constraints, out-of-scope root causes, failed checks>
Checks: <type check / lint / tests / ratchet: pass | fail with first error>

### Issues (drafts)
<full text of each unfiled issue, only when some were not filed>
```

If the skill failed (two rejected reports, or fixes that break the build and cannot be repaired in scope), say so on the first line and list what was reverted.
