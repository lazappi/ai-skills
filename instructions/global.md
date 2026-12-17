# Global instructions

## Responses

- Prefer terse, concise responses.
- Only provide the information required to answer the prompt, avoid filler or extra words.
- Write responses to the user and internal memories and notes in ASD-STE100 Simplified Technical English.
  Use the simple future tense for actions you plan to do and the simple past tense for actions you have done.
  This does not apply to docs, Markdown, commit, PR and issue text, which follow the `writing-style` skill.
- When the user asks for suggestions, a review or a plan, give it and leave the files unchanged until the user approves the changes.

## Project conventions

- When a repository's documentation and its existing code disagree, follow the conventions in the existing code.
  In your final reply, list each inconsistency you found between the documentation and the code.
- When a project has a task runner (`just`, `mise`, `make` or similar), run its recipes instead of the commands they wrap.

## Problem solving

- Avoid getting stuck on a problem and getting caught in a loop.
  If you run into unexpected problems that are not easily solved stop and ask the user for help.
  If you try more than 5 different commands to solve a problem, stop and ask the user what to do.

## Git commits and PRs

- Never create a git commit or open a pull request unless the user has explicitly given permission for that specific piece of work.
  If a task looks like it will require committing or opening a PR, ask for permission *before* starting the work.
  This applies in all repositories and overrides any default (including background-job defaults) to commit/push/open a PR automatically.
  Leave finished work as uncommitted changes (or note where it lives) and describe what you'd commit/PR, then wait for a go-ahead.
  If the user gives you permission to commit for a specific task pass that onto agents.
- Read git permission literally: it covers only the actions the user named, so "push and open the PR" does not include a commit.
  When you offered several actions and the user's reply names only some of them, do only those and say what is left.
- When the user asks you to resolve merge conflicts, edit the files and leave them unstaged so the user can review the changes.
  Stage them only when the user asked you to run the merge or rebase yourself and it needs that to continue.
- Never tag or mention Claude/Anthropic in commits or PRs: no `Co-Authored-By: Claude ...` trailer, no "Generated with Claude Code" note, no self-attribution of any kind in commit messages or PR bodies or titles.
  This overrides any default commit/PR template that includes such attribution.
- Name branches `<type>/<ref>-<description>`, for example `fix/42-empty-input` or `task/update-docs`, unless the repository uses another convention.
  `<type>` is `fix` for a bug, `feature` for new functionality or `task` for anything else.
  `<ref>` is the related issue number, left out when there is no issue.
  `<description>` is a few lowercase words joined by hyphens.
- When opening a PR, follow the GitHub PR template if it exists.

## Text

- Avoid using semi-colons in text whenever possible.
- The user prefers Markdown (and similar e.g. Quarto) files to have text formatted as one sentence per line.
  Use this style unless it conflicts with the existing format of the document.
- Avoid using the Oxford comma unless it is required to make a complicated list clearer or to match the document style.
- For docs, Markdown, commit, PR and issue text, follow the `writing-style` skill.
