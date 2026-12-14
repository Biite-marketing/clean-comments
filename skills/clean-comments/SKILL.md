---
name: clean-comments
description: "Strip comments from a diff or file set before review. Spawns a zero-tolerance reviewer subagent that deletes comments and flags the code they excuse, then audits its work, fixes accepted findings, and offers to turn claimed constraints into types, tests, or lint rules. Run only when the user explicitly invokes /clean-comments."
disable-model-invocation: true
license: MIT (see LICENSE)
---

# Comment cleaning

A comment is either something the code cannot say, or an apology for code that should say it. This skill keeps the first kind and turns the second kind into better code.

The work is split across two roles on purpose. A fresh subagent, the **Purger**, does the hunting. It has no stake in the code and has not read the reasoning that produced it, so it does not believe the comments' excuses. You, the **orchestrator**, audit what it did, because a zealot with no oversight deletes license headers and rewrites code it was never allowed to touch. Do not do the Purger's job yourself, and do not take its report on trust.

## 1. Fix the scope

Use the files, directories, or diff the caller names. If they name none, use everything changed on this branch against its base, including uncommitted and untracked files:

```bash
BASE=$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null | sed 's@^origin/@@')
BASE=${BASE:-main}
git rev-parse --verify --quiet "$BASE" >/dev/null || BASE=master
MERGE_BASE=$(git merge-base HEAD "$BASE")
git diff --name-only "$MERGE_BASE"; git ls-files --others --exclude-standard
```

With a diff scope, only comments on lines the diff adds or changes are in scope. Old comments in the same file are not yours to delete. Write the scope down as an exact list (files, plus line ranges for a diff), because both the Purger and your audit are measured against it.

Before spawning, copy every in-scope file, with its relative path, into a snapshot directory outside the repo (for example `mktemp -d`). This works for untracked files and outside git, and it is what you verify against and revert from.

## 2. Spawn the Purger

Read `references/purger.md` and pass its full text to a fresh subagent as the brief, followed by the scope list. If you only paraphrase it, you drop the exceptions and the report format that the audit depends on. `references/harnesses.md` says how to spawn a subagent in Claude Code, Cursor, Codex, and others, and what to do when the harness has none. Give it a reasoning level suited to careful reading, not the cheapest one available.

The Purger edits comments in place and returns a report. It never writes application code.

## 3. Audit the Purger's work

Run the bundled checker against your starting point. It lists every changed line that is not a pure comment removal:

```bash
python3 <skill-dir>/scripts/check_comment_only_diff.py --before <snapshot-dir> <in-scope paths...>
```

Then walk through the report and the diff with this table. Each row says what to do when you find the case.

| Finding | Action |
|---|---|
| A non-comment line was added, removed, or changed (checker output) | Look at each flagged line. If it is a real code edit, reject the report and restore the files from the snapshot. (The checker is heuristic. A deleted docstring or an unusual comment syntax can show up as a false alarm.) |
| A comment outside the scope was touched | Revert that hunk. |
| A deleted comment matches a keep exception (license, foreign-dependency gotcha, public API doc, suppression of a style-only rule, external issue or RFC link) and the proof is concrete | Restore it word for word. |
| A public API doc was deleted because it was wrong, or a DOC MISMATCH was reported | Restore the doc. A false contract is a decision for the user: either fix the code to honor it, or correct the doc. List it under "Needs approval". |
| A deleted comment *claims* an exception but the claim is about our own code | Leave it deleted. The `MUST KILL` flag on that code stays. |
| A kept comment's proof does not hold up when you check it | Delete it. |
| A `MUST KILL` flag points at code outside the scope, or misstates what the code does | Drop the flag. |
| A `MUST KILL` you would like to add for code that no deleted comment pointed at | Do not add it. Put it under "Open". |
| A suppression (`eslint-disable`, `# type: ignore`, `//nolint`, `#[allow]`, ...) on a correctness or safety rule was missed | Treat it as an accepted `MUST KILL` yourself. |
| A comment says `IMPORTANT`, `do not remove`, `don't touch`, `talk to X first`, and the Purger accepted or rejected it on thin evidence | Check it yourself: read the named symbol and callers, and run `git log -L` or `git blame` on the lines to find the commit and PR that introduced it. Keep only if the reason is a foreign constraint that still holds today. |

Doubt resolves toward deletion, with one exception: public API docs default to kept. Otherwise an ambiguous deletion is not restored, and an ambiguous keep is deleted. Comments are cheap to bring back from history. Comments that mislead readers are expensive.

If you reject a report, revert, then rerun the Purger once with the specific failure named in the brief ("you edited `retry.ts:41`, which is code; touch only comments"). If the second run also fails, revert again, stop, and report the skill as failed with both failures listed. A third attempt rarely goes better, and it burns the user's time.

## 4. Fix accepted `MUST KILL` flags

A `MUST KILL` flag means the comment was explaining code that should explain itself. Deleting the comment without fixing the code leaves the next reader worse off, so this step is not optional.

- **Trivial fixes** you can make directly: rename a symbol so it says what the comment said, delete a dead branch, drop an unused parameter, replace a hand-rolled workaround with the real API, or remove a suppression by fixing what it suppressed.
- **Fixes that need a new shape** (extract a type, split a function, change a data model): sketch the shape once for all accepted flags together before writing code. Use the caller's design or architecture skill if they have one. Otherwise write a short plan of signatures and call sites. Then implement that sketch with the smallest change that removes the root cause.
- Remove every workaround the deleted comments named. Do not add a guard that hides a symptom (`if (x == null) return` around a bug you did not understand). That is the same apology in code form.
- If the root cause sits outside the scope, make the smallest in-scope fix and report the rest as open. A comment cleanup is not permission to refactor the codebase.
- Fixing what a deleted correctness suppression was hiding is the point of this skill, so do it without asking: add the missing hook dependency, handle the ignored error, correct the wrong type. The same goes for internal fixes that keep the public contract, and for fixes that make a function do what its doc already promises.
- A fix that changes a public contract needs the same approval as an encoding in step 5. That covers an exported signature or return type, the values returned for inputs that work today, errors thrown to callers, and on-disk or wire formats. In an unattended run without pre-approval, leave that code as it is and list the fix under "Needs approval". If the comment you deleted was a correctness suppression whose fix you are now holding back, put the suppression back too, so the build stays green until the user decides.
- Fix only what the Purger flagged and your audit accepted. If you notice other problems (dead code, a bug nearby), list them under "Open" instead of fixing them. A purge that quietly deletes unrelated code is harder to review than one that leaves it.

Run the project's type check, linter, and tests on the touched files after the fixes. A fix that breaks the build is not accepted.

## 5. Offer encodings for constraints

Some deleted comments stated a real constraint: "do not change this wording, legal approved it", "keep this order, the parser depends on it", "talk to payments before changing". Prose cannot enforce anything, but code can. For each one, offer the cheapest enforcement that lives in scope:

- **Type**: a branded or literal type, an enum, a `readonly`, a newtype.
- **Runtime**: an assertion at the boundary with a message that states the rule.
- **Test**: a snapshot or a focused test whose name states the rule.
- **CI or lint**: a lint rule, a CODEOWNERS entry for "talk to X first", or a check script.

Present each offer with the constraint, the proposed encoding, and the files it touches. Wait for the user to approve. If the run is unattended (CI, an eval, an overnight loop), encode only what the caller approved in advance. If no approval comes, leave the comment deleted and list the constraint as open, with a sketch of how it could be enforced.

A constraint a teammate wrote down about code outside this repo (a frontend, another service) counts as real unless the code in front of you contradicts it. When encodings are pre-approved, encode it and say in the report that its consumer could not be checked from here, rather than leaving it unenforced.

Keep comments about things nobody here can change (an upstream bug, a vendor's API quirk). Those already survived the audit as exceptions and need no encoding.

## 6. Report

End with a report the user can act on without rereading the diff:

```
## Comment cleaning: <scope>
Deleted: <n> comments across <m> files   Restored: <n>   Purger reruns: <0|1>
Kept (exceptions): <file:line, exception, one-line proof> ...
Fixed MUST KILLs: <file:symbol, what changed> ...
Design sketch: <one paragraph, or "none needed">
Needs approval: <behavior-changing fixes, doc mismatches, and other decisions waiting on the user>
Encoding offers: <constraint -> proposed encoding -> approved | declined | pending>
Open: <unenforced constraints, out-of-scope root causes, failed checks>
Checks: <type check / lint / tests: pass | fail with first error>
```

If the skill failed (two rejected reports, or fixes that break the build and cannot be repaired in scope), say so on the first line and list what was reverted.