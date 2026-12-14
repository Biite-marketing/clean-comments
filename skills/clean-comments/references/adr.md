# Moving Decision Records into ADRs

A Decision Record comment holds a real choice, but a comment is the wrong home for it: it sits on one line, nobody sees it in review, and it rots silently when the code moves. An Architecture Decision Record (ADR) is a short file in the repository that says what was decided and why. It shows up in review, it can be searched, and it can be superseded explicitly.

## Where ADRs go

Use what the repository already has. Look, in this order, for an existing directory with numbered markdown files: `docs/adr/`, `doc/adr/`, `docs/decisions/`, `docs/architecture/decisions/`, `adr/`, `decisions/`. Also check for `.adr-dir` (adr-tools) and for a log4brains or MADR config. Follow the existing numbering, file naming, and template, even if it differs from the one below.

If there is none, create `docs/adr/` and start at `0001`. Do not add a "record architecture decisions" meta-ADR or an index file unless the repository has that convention; the user did not ask for a process, only for the decisions.

## One ADR per decision

Group comments that record the same decision (the same rule stated in three files is one decision with three locations). Do not merge different decisions into one ADR to save files. Do not write an ADR for a Tautology, a Stale comment, or an Excuse. If the Purger's DECISION RECORDS list contains one of those, the audit should already have moved it.

## Template

Use this unless the repository has its own:

```markdown
# <NNNN>. <The decision, as a short statement>

Date: <today, YYYY-MM-DD>
Status: Accepted

## Context

<What forced a choice here. Facts only: the constraint, the alternatives that existed, who it affects. Use the original comment and what `git log -L` / `git blame` showed about the commit or PR that introduced the code.>

## Decision

<What we do, in one or two sentences, in the present tense.>

## Consequences

<What this makes easier and harder. What would have to change for this decision to be revisited.>

## Where it applies

- `<path>`: `<symbol>`

Recovered from a code comment at `<path>:<line>` (commit `<short sha>`):

> <original comment, verbatim>
```

## Rules

- Keep the original wording in the quote, even when you rewrite it in the sections above. The quote is the evidence; the sections are your reading of it.
- Do not invent context. If the history does not say why, write what the comment claims and add "Reason not verified from history." A guessed rationale is worse than an honest gap.
- "Where it applies" names files and symbols so that a reader who greps for the symbol finds the ADR. Do not add a comment in the code pointing at the ADR; that would bring back the comment you just removed.
- The status is Accepted, because the code already does it. If you found during the audit that the code no longer follows the decision, it is not a Decision Record; it is Stale or an Excuse.
- If the decision also states a constraint that code could enforce (an order a parser depends on, ids kept in sync with another service), the ADR does not replace that. Also offer the encoding in the constraints step, and link the ADR from the test or type's name or message if the language allows it without a comment.
