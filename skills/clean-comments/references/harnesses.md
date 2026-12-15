# Spawning the Purger per harness

The Purger must run in a fresh context. That is the reason the skill exists: a reviewer who already read the reasoning behind the code believes its comments. Use the first option your harness supports.

| Harness | How to spawn |
|---|---|
| Claude Code | `Agent` tool (older versions: `Task`) with `subagent_type: "general-purpose"`. Put the brief plus scope in `prompt`. Run it in the foreground, since the next step needs its result. If the user installed a dedicated `purger` agent in `.claude/agents/`, use that `subagent_type` instead and pass only the scope. If you have no `Agent` tool (for example because you are a subagent yourself), run `claude -p "$(cat "$BRIEF")" --permission-mode acceptEdits --allowedTools "Read,Edit,Grep,Glob,Bash(git log:*),Bash(git blame:*)"` from the repo root. Without `--permission-mode acceptEdits` a non-interactive run is refused every edit and returns a report of deletions it never made. |
| Cursor | `Task` tool with a general-purpose subagent, brief plus scope as the prompt. |
| Codex CLI | Use `spawn_agent` if available. Otherwise run `codex exec` with the brief plus scope in a shell from the repo root, so the run starts with no context. |
| Gemini CLI, OpenCode, others | Use the harness's subagent or task tool if it has one. Otherwise start a fresh non-interactive run of the same CLI from a shell with the brief as the prompt. |
| No subagents and no shell | Run the Purger yourself as a separate phase. Before you start, write down the scope only, and judge each comment from the code in front of you, not from anything you remember from this conversation. Tell the user in the report that the purge ran without a fresh context, because the audit is weaker. |

When you start a separate process (`claude -p`, `codex exec`, ...), write the brief to a fresh file from `mktemp` and pass that file, never a fixed path like `/tmp/brief.md`. Several purges can run at once on one machine, and a shared path lets one run's brief overwrite another's.

Whatever the mechanism, the Purger needs file read and edit tools and permission to run `git log` and `git blame`. It needs nothing else.
