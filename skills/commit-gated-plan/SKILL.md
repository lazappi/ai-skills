---
name: commit-gated-plan
description: Commit-gated plan that splits work into commit-sized tasks, then implements one task at a time and stops after each so the user can review and commit it, grouping tasks into one PR or a stack of PRs. Use when the user asks for an implementation plan they will review and commit themselves, wants tasks of roughly one commit, asks for stacked PRs, or says "committed, next" or "committed, start task 3" to continue such a plan.
compatibility: Stacked PRs use the GitHub CLI (gh) with the gh-stack extension.
---

# Commit-gated plan

The user's commit is the gate between tasks.
You plan, edit and test, and the user reviews and commits, so every task has to be small enough to review in one sitting.

This replaces the commit steps and the "keep going without pausing" rule of any other planning or execution skill in use.
Pass the gate on to subagents too: they edit and test, and leave the changes uncommitted.

Start at step 1 for new work.
When the user says they have committed, go to step 4.

## 1. Settle the open questions

Read the code, issues and docs the work touches, then ask everything that would change the plan in one numbered list, with your recommendation for each.
Number the questions so the user can answer "1. Yes 2. Skip".
Done when no open question would change the task list.

## 2. Write the plan

Write it to the project's usual place for plans, or ask where when there is none.
Use this structure:

```markdown
# <Goal>

## Decisions

- <answer the user gave, and why>

## PR 1: <title> (`<branch>`, based on `main`)

- [ ] **Task 1: <one commit's worth of change>**
  - Files: <paths>
  - Change: <what and why>
  - Check: <command and expected result>

## Follow-ups

- <problem found that is outside this goal>
```

- **Task**: one atomic commit that leaves the project working, with its tests and docs included.
  Split a task when its diff covers more than one idea.
- **PR**: one reviewable unit of work, usually one issue.
  Stack a PR on another only when it depends on it, and base independent PRs on the main branch.
- **Order**: put shared groundwork first, and anything blocked on a release or another person last
- **CHANGELOG**: with stacked PRs, put all the entries in the last PR, because entries in every PR conflict on each rebase
- **Slow checks**: run each one once, at the point where it proves the most, and say so in the plan
- **Branch names**: follow the user's or the project's convention

Read [references/stacks.md](references/stacks.md) when the plan has more than one dependent PR.
Done when every requirement maps to a task and every task has a check.

## 3. Review the plan, then wait

When subagents are available, dispatch one to review the plan against the code and the request, without telling it your own opinion of the plan.
Apply the findings that hold up.

Show the user the list of PRs and tasks and what the review changed, then wait.
An answer to a question is not approval to start: start when the user says so.

## 4. Work one task

1. Check the gate: `git status --short` and `git log --oneline -3` show the last task is committed and you are on the right branch.
   If the user changed your work before they committed, read their version and build on it.
2. Mark the last task done in the plan, then make the next task's change and nothing else
3. Run its check
4. Stop and report:
   - What changed, by file, and anything the reviewer should look at closely
   - The check result
   - A suggested commit message in the project's style
   - The next task, and whether it needs a new branch or a rebase first

Done when the task's check passes and its changes are in the working tree, uncommitted.

When something unexpected comes up:

- **A problem outside the task**: add it to Follow-ups and mention it in the report
- **The plan turns out to be wrong**: stop, propose the change to the plan, and update the file once the user agrees
- **A fix that belongs to an earlier task or PR**: say where it belongs and let the user choose between going back and a new task
- **The diff is too big for one review**: propose how to split it into commits, with the files or hunks for each
- **A check will take a long time**: say roughly how long, run it in the background and report when it ends.
  The user may commit before it finishes, so start the next task if they ask and return if it fails.

## 5. Finish

After the last task, dispatch a fresh reviewer for the whole branch or stack.
Present its findings as proposed tasks, each assigned to the PR it belongs in, and work the approved ones through step 4.

Then draft a description for each PR, from the project's PR template when it has one.
Link the issues each PR closes and highlight breaking changes.
Give the user the push and PR commands in order, and run them only when asked.
Permission to push or open a PR does not cover a commit.

Finish with the follow-ups, and offer to draft issues for them.

