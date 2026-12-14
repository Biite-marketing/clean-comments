# Filing issues for Excuses you did not fix

An Excuse comment is often the only written record of a known problem. Deleting it without fixing the code, and without writing the problem down anywhere else, loses that record. So every accepted `MUST KILL` that is not fixed in this run becomes an issue.

That covers: root causes outside the scope, fixes that change a public contract and wait for approval, redesigns too large for a comment cleanup, and anything whose fix broke the build and was reverted.

## Before you write one

Search for an existing issue first, so you do not file a duplicate of something the team already tracks. With GitHub: `gh issue list --state open --search "<symbol name> in:title,body" --limit 20`. If one exists, add the new evidence as a comment on it instead (only with the same approval as filing).

Group by root cause, not by comment. Three Excuses that all apologize for the same missing retry policy are one issue with three locations.

## Issue content

```markdown
Title: <What is wrong with the code, stated as a problem, not as "remove hack">

<file>:<symbol> <one sentence: what the code does that it should not, or fails to do>.

This was documented only in a code comment, removed in <branch or PR>:

> <deleted comment, verbatim>

Proposed fix: <the MUST KILL action and the shape of the fix, in two or three sentences>.
Not fixed in the comment cleanup because: <out of scope | changes a public contract | needs redesign | fix broke <check>>.

Locations:
- `<path>:<line>` (<symbol>)
```

Keep the label set small: use an existing `tech-debt`, `refactor`, or `cleanup` label if the repository has one. Do not create labels.

## Filing

Filing posts to a shared tracker that other people read, so it needs a yes.

- **Attended run.** Show all drafts together at the end and ask once whether to file them. File the ones the user approves.
- **Pre-approved** (the caller said to file issues, or this is the repo's standing instruction). File them.
- **Unattended without approval.** Do not file. Put the full drafts in the report under "Issues (drafts)", so the user can file them with one command each.

File with the tracker the repository uses: `gh issue create --title ... --body-file <file>` for GitHub, `glab issue create` for GitLab, or the harness's issue tool if it has one. Write each body to a fresh `mktemp` file rather than passing it inline, so quotes and backticks in the deleted comment survive. If no tracker CLI is available or it is not authenticated, fall back to drafts in the report and say why.

Report each issue as `<file:symbol> -> <issue URL | draft>`.
