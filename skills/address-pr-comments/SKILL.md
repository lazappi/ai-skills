---
name: address-pr-comments
description: Address PR comments by collecting the open review comments on a GitHub pull request or a stack of them, from people and bots such as Copilot, plus failing checks, then fixing them one at a time with the user choosing the order and drafting a reply for each. Use when the user asks to check, list, work through or fix the comments or review on a PR, says a PR stack has been reviewed, pastes or links a single reviewer comment and asks how to address it, or asks to respond to a Copilot review.
compatibility: Requires the GitHub CLI (gh), signed in.
---

# Address PR comments

Work through the open review comments on a pull request, or on every pull request in a stack, as a queue the user controls.
Fix the code, draft replies, and leave posting and commits to the user.

When the user pastes or links one comment, follow [One comment](#one-comment) instead of the steps.

## 1. Find the PRs

Use the PR the user names, or the PR for the current branch:

```bash
gh pr view --json number,url,headRefName,baseRefName
```

Check that the PR's head branch is checked out, and ask before you switch branches.
For a stack, list every PR from the bottom up with its branch, using `gh stack view --json` or each PR's base branch.
Done when you know every PR number and the code you are on matches the head of the PR you will start with.

## 2. Collect the feedback

Run the bundled script from the project's folder for the unresolved review threads:

```bash
bash <skill-folder>/scripts/open_threads.sh <pr-number>...
```

Give it all the PR numbers of a stack at once, and add `owner/repo` when you run it from anywhere else.
It prints one block per open thread with its author, file, line, outdated flag and comments.
Also collect, for each PR:

- Review summaries and conversation comments: `gh pr view <pr-number> --comments`
- Failing checks: `gh pr checks <pr-number>`, then the failed job's log with `gh run view <run-id> --log-failed`

Read everything for a whole stack before you propose anything, because comments on different PRs often interact.
Done when every open thread, review summary and failing check is on your list.

## 3. List and ask

Group comments that ask for the same change.
Show a table, most important first:

| # | From | Where | Ask | Proposal |
| - | - | - | - | - |
| 1 | reviewer | `R/read.R:42` | Handle empty input | Fix: return early with a warning |
| 2 | Copilot | `README.md:10` | Typo | Fix |
| 3 | Copilot | `R/write.R:7` | Use `vapply` | Decline: input is always length 1 |

The proposal is fix, reply only or decline, with a reason for a decline.
Check bot comments against the code before you propose a fix, because they are often wrong.
Mark outdated threads and say whether the current code already answers them.

For a stack, add a PR column and check each comment against the later PRs too:

- Already handled in a later PR: propose a reply that links to that PR
- Needs a fix: name the branch it belongs on, which is the lowest one that contains the code, and any later PR the fix will conflict with

Then ask which items to do and in what order.
Done when the user has chosen.

## 4. Work the queue

For each chosen item, one at a time:

1. Make the change and add or update a test that covers it
2. Run the related tests and checks with the project's own commands
3. Draft a short reply that says what changed, or why you declined

Stop after each item when the user asked to go one at a time.
In a stack, work from the bottom PR up, and let the user commit each fix before the branches above it are rebased.
Done when every chosen item is fixed or declined with a drafted reply.

## 5. Report

List each item with its outcome, the files changed and the drafted reply, ready to paste.
For a stack, group the replies by PR, and remind the user to post them after the branches are pushed so that they match the code.
Leave the changes uncommitted, the replies unposted and the threads unresolved unless the user asks.

## One comment

1. Get the full comment.
   For a link, the end of the URL says which API to call with `gh api repos/<owner>/<repo>/...`:

   | URL ends in | Path |
   | - | - |
   | `#issuecomment-<id>` | `issues/comments/<id>` |
   | `#discussion_r<id>` | `pulls/comments/<id>` |
   | `#pullrequestreview-<id>` | `pulls/<pr>/reviews/<id>` |

   For pasted text, find the code it refers to and ask when more than one place fits.
2. Check the claim against the code, and check any suggested change before you recommend it, because reviewers rarely run their suggestions
3. Say whether you agree and why, then propose a fix or a reply.
   When the comment offers alternatives, recommend one.
4. Make the change when the user asked for a fix, or after they agree when they asked for a suggestion
5. Run the related checks and draft the reply

Leave the rest of the PR's comments alone, and keep the changes uncommitted and the reply unposted.
