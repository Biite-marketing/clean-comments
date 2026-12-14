# clean-comments

A skill that cleans comments out of your code before review, and fixes the code those comments were apologizing for.

Most comments are narration of what the code already says, commented-out code, stale TODOs, or excuses: `// IMPORTANT: do not remove this sleep`, `# HACK: fine for now`, `//nolint:errcheck // we don't care if this fails`. Deleting them is easy. The hard part is deleting the right ones, keeping the few that matter, and fixing the problems the excuses were hiding. This skill does all three.

## How it works

Every comment in scope gets one category, and the category decides what happens to it:

| Category | What it is | What happens |
|---|---|---|
| Tautology | Repeats what the code already shows, or is commented-out code | Deleted |
| Stale | Refers to code, behavior, or plans that no longer exist | Deleted |
| Excuse | Lets hacky code get away with it (`HACK`, `fine for now`, `do not remove`, a correctness suppression) | Deleted; the code is fixed, or an issue is filed |
| Decision Record | Documents a non-obvious choice we made that still holds | Moved into an ADR |
| Keep | License headers, gotchas forced by a dependency we cannot change, tool directives, public API docs, links to external issues or RFCs | Stays |

The work is split across two roles on purpose.

- **The Purger**, a subagent that starts in a fresh context. It has not seen the reasoning behind the code, so it does not believe the comments. It sorts every comment, deletes all but the Keeps, flags the code each Excuse was defending (`MUST KILL`), and hands over the text of each Decision Record. It never edits code. Large scopes are split across several Purgers in parallel.
- **The orchestrator**, your main agent. It audits the Purger's work: it runs a checker script that proves only comments were removed, restores wrongly deleted keeps, re-checks categories (a "decision" that excuses wrong code is an Excuse; a "decision" forced by a vendor stays inline), and traces `IMPORTANT` / `do not remove` claims through `git log -L`. Then it:
  - fixes the accepted `MUST KILL` flags, and files an issue for each one it cannot fix in scope;
  - writes an ADR for each Decision Record, in the repository's existing ADR directory and format if it has one;
  - offers to turn real constraints ("keep these ids in sync with the frontend") into tests, types, or lint rules;
  - installs or tightens a comment ratchet, and reports how many lines were shed and how many would go if every remaining comment did.

Suppressions get special treatment. `eslint-disable`, `@ts-ignore`, `# type: ignore`, `//nolint`, `#[allow]` and friends are looked up. Style-only rules may stay. Correctness rules (`react-hooks/exhaustive-deps`, `errcheck`, `unwrap_used`, ...) are removed and the bug underneath is fixed.

Anything that changes a public contract (an exported signature, a return value, errors thrown to callers), posts to a shared tracker (filing issues), or adds a CI gate waits for your approval. In an unattended run it is listed under "Needs approval" instead, with issue drafts in the report.

### The comment ratchet

Not every comment goes in one pull request, and new ones arrive with every change. `scripts/comment_ratchet.py` holds the line: a dependency-free Python script that counts ordinary comments per file (license headers, tool directives and public API docs are exempt) against a committed `.comment-baseline.json`. CI fails when a file gains comments; `check --update` lowers the baseline after each cleanup, so it only ever goes down.

```
python3 comment_ratchet.py estimate .                         # how many lines would deleting every comment shed?
python3 comment_ratchet.py baseline --file .comment-baseline.json
python3 comment_ratchet.py check --file .comment-baseline.json [--update]
python3 comment_ratchet.py bump --file .comment-baseline.json <file>   # raise one file on purpose
```

The skill copies it into your repository and wires it into the CI you already have, once you approve.

## Install

### Claude Code (plugin)

```
/plugin marketplace add Biite-marketing/clean-comments
/plugin install clean-comments@biite-clean-comments
```

Then run it with `/clean-comments:clean-comments`.

### Claude Code (standalone skill)

Copy `skills/clean-comments/` to `~/.claude/skills/clean-comments/` (all projects) or `.claude/skills/clean-comments/` (one project). Then run `/clean-comments`.

### Cursor, Codex, and other harnesses

Copy `skills/clean-comments/` into your tool's skills directory (check your tool's docs for the exact location). The skill is written to be harness-agnostic: `references/harnesses.md` tells the agent how to spawn the Purger with Cursor's Task tool, Codex's `spawn_agent` or `codex exec`, or a fresh CLI run, and how to fall back when no subagents are available.

## Usage

The skill only runs when you invoke it by name. It never triggers on its own, because deleting comments is not something an agent should decide to do unasked.

```
/clean-comments
```

With no arguments, it cleans comments on lines your branch adds or changes compared to the base branch. Old comments elsewhere in the same files are left alone.

```
/clean-comments src/billing/ — I'm offline, nothing pre-approved
/clean-comments plans/catalog.py — you may encode any real constraint as a pytest test
/clean-comments . — the whole codebase; you may set up the comment ratchet and file issues
```

It ends with a report listing the counts per category, what was kept and why, what was fixed, which ADRs and issues were written, what needs your approval, which constraints could be encoded, the ratchet status, the lines shed, and which checks passed.

## Requirements

- An agent harness with file editing and a shell (Claude Code, Cursor, Codex, ...).
- `git` for scope detection and history tracing.
- `python3` for the bundled scripts `scripts/check_comment_only_diff.py` and `scripts/comment_ratchet.py` (standard library only).
- Optional: `gh` or `glab` to file issues.

## Tests

`skills/clean-comments/evals/` holds test cases in TypeScript, Python, Go and JavaScript, each with a fixture repository and graded assertions. With Claude Code you can run them yourself:

```
cd skills/clean-comments && claude plugin eval . --allow-tools Write,Edit,Bash,Agent --scaffold
```

## License

MIT, see [LICENSE](LICENSE).
