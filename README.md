# clean-comments

A skill that cleans comments out of your code before review, and fixes the code those comments were apologizing for.

Most comments are narration of what the code already says, commented-out code, stale TODOs, or excuses: `// IMPORTANT: do not remove this sleep`, `# HACK: fine for now`, `//nolint:errcheck // we don't care if this fails`. Deleting them is easy. The hard part is deleting the right ones, keeping the few that matter, and fixing the problems the excuses were hiding. This skill does all three.

## How it works

The work is split across two roles on purpose.

- **The Purger**, a subagent that starts in a fresh context. It has not seen the reasoning behind the code, so it does not believe the comments. It deletes everything except five narrow exceptions (license headers, gotchas forced by a dependency we cannot change, tool directives, public API docs, links to external issues or RFCs). It also flags the code that a deleted comment was excusing (`MUST KILL`). It never edits code.
- **The orchestrator**, your main agent. It audits the Purger's work: it runs a checker script that proves only comments were removed, restores wrongly deleted keeps, and traces `IMPORTANT` / `do not remove` claims through `git log -L`. Then it fixes the accepted flags and offers to turn real constraints ("keep these ids in sync with the frontend") into tests, types, or lint rules.

Suppressions get special treatment. `eslint-disable`, `@ts-ignore`, `# type: ignore`, `//nolint`, `#[allow]` and friends are looked up. Style-only rules may stay. Correctness rules (`react-hooks/exhaustive-deps`, `errcheck`, `unwrap_used`, ...) are removed and the bug underneath is fixed.

Anything that would change a public contract (an exported signature, a return value, errors thrown to callers) waits for your approval. In an unattended run it is listed under "Needs approval" instead of applied.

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
```

It ends with a report listing what was deleted, what was kept and why, what was fixed, what needs your approval, which constraints could be encoded, and which checks passed.

## Requirements

- An agent harness with file editing and a shell (Claude Code, Cursor, Codex, ...).
- `git` for scope detection and history tracing.
- `python3` for the bundled checker `scripts/check_comment_only_diff.py`.

## License

MIT, see [LICENSE](LICENSE).
