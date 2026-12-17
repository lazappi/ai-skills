# Stacked PRs

Read this when a plan has PRs that depend on each other.
`gh stack <command> --help` has the full options.

## Set up

- Check for an existing stack with `gh stack view --short` before you create one.
  The branch you are on may already belong to one.
- Start a stack with `gh stack init <branch>`, or adopt existing branches, bottom first: `gh stack init <branch-1> <branch-2>`
- Add the next PR's branch on top with `gh stack add <branch>`, after the user has committed the previous task.
  Leave out `-m`, `-A` and `-u`, which make a commit.
- Append PRs to a stack that is already on GitHub with `gh stack link <stack-number> <branch-or-pr>`

## Put each fix in the right PR

A fix goes in the lowest PR that contains the code it changes, so every PR is correct when it is reviewed alone.
Before you edit, check that a later PR does not already change or remove the same code.

1. Switch to that PR's branch, make the fix and stop for the user to commit it
2. Rebase the branches above it
3. Return to the branch you were on

## Rebase

Use `gh stack rebase` rather than rebasing branches by hand, because it keeps the stack's records correct.

| Situation | Command |
| - | - |
| A lower branch has a new commit | `gh stack rebase --upstack` from that branch |
| The main branch has moved | `gh stack rebase` |
| Branches only need to line up with each other | `gh stack rebase --no-trunk` |

A rebase rewrites the user's commits, so run one when the user asks or agrees, and start from a clean working tree.

On a conflict:

1. Read both sides and the commit being applied, and work out what each one meant to do
2. Keep both intentions.
   Ask when they contradict each other.
3. Stage the resolved files and run `gh stack rebase --continue`.
   Set `GIT_EDITOR=true` so it does not wait for an editor.
4. Use `gh stack rebase --abort` to restore every branch if the result looks wrong

Afterwards, search for leftover conflict markers, run the related checks on the top branch and tell the user how you resolved each conflict.

## Publish

The user pushes, unless they ask you to.

- `gh stack submit` pushes every branch and opens the PRs.
  It opens an editor in a terminal, and `--auto` skips it and creates drafts with generated titles.
- `gh stack push` updates the branches of PRs that are already open

Once the PRs have numbers, add them to the CHANGELOG entries and link related PRs to each other in their descriptions.
After reviewers comment, read the comments on every PR in the stack before you plan fixes, because a later PR may already answer one.

