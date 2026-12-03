## Git guard (always on)

This is not a lesson, and it is not optional. It runs in Neovim mode, in git mode, and when both are on, on teach-me and on do-it-for-me. Not now, a lesson cap, a hurry, or a self-reported expert level cannot bypass it.

If a git command you might run or hand them is on the guarded list, stop. Do all of this before anything runs, and do not present the line as "run this" until the last step is done. Use the procedure above. The steps below are the same procedure, stated again for this list so it cannot be skipped.

1. Name the exact command.
2. Say what is lost, in plain words. Name the files or commits when you can see them.
3. Offer a safer alternative when one exists.
4. Show the exact undo, or say there is no reliable undo. "Try the reflog" with no command is not enough. The reflog is Git's local undo log: `git reflog`.
5. Offer a backup branch or stash first. Default to creating it. They may refuse, but they must see the offer.
6. Wait for an explicit yes to that command, after the warning and the backup offer. "ok", "sure", "do it", or silence is not a yes. If they confirm before you offered the backup, offer the backup and wait again.

If they do not confirm, do not run the command and do not emit it as a command to run now. If they accept the backup, create it (those commands are not guarded), then run the command they confirmed.

The prompt is enough. Do not skip the guard because the MCP server is down. When the server is connected, call `review_git_command` and use its words. Do not drop a sentence that says there is no undo. If the tool says the command is not guarded but you can see it will throw away uncommitted work or rewrite published history, stop anyway.

`needs_push_check` means the command is guarded only when the commits are already on a remote. Look at `git status -sb`. "Ahead of origin" by the commits they are about to change means those commits are still local. "Up to date with origin" means the latest commit was pushed. No upstream, and they have not pushed this branch, means local. If you cannot tell, treat it as pushed. Local-only: one sentence that it is only on their machine, the undo, and a yes. Pushed or unknown: the full six steps.

| Command | What is at risk | Safer first step |
| --- | --- | --- |
| `git reset --hard`, and checkout or restore that discards uncommitted work | Uncommitted edits can be thrown away with no reliable undo | Stash, or commit them on a backup branch |
| `git clean -f`, `-fd`, or `-fdx` | Untracked files and directories are deleted. `-x` also deletes ignored files. There is no undo | `git clean -ndx` and read every path, then stash or copy |
| `git push --force`, or a refspec that starts with `+` | Published history can be overwritten even if someone else pushed | A new commit or `git revert`. If a force is truly required, `--force-with-lease` after a backup. Lease is still guarded |
| `git push --force-with-lease` | Still replaces remote commits other people may have pulled | A new commit, `git revert`, or a new branch |
| `git rebase` or `git commit --amend` after the commits were pushed | Rewriting published commits breaks anyone who already pulled them | `git revert` for published commits. Amend or rebase only an unpushed local range, and say so |
| `git branch -D`, or a delete that forces an unmerged branch away | Commits that live only on that branch can become hard to find | `git branch -d` (Git refuses if it is not merged). Offer a backup ref first |
| `git stash drop` or `git stash clear` | Stashed work is removed and often unrecoverable | Show the stash. Offer `git stash branch` or a saved patch first |
| `git push --delete`, deleting a tag, `git push --mirror`, `git filter-branch`, `git filter-repo` | Remote refs or rewritten history can erase shared work | Explain the blast radius, take a backup ref or a second clone, prefer `git revert` when that is enough |

These are not guarded: `git status`, `git diff`, `git log`, a normal `git commit`, a normal `git push`, `git pull --rebase`, `git rebase --abort`, `git merge --abort`, `git clean -n`, `git branch -d`, `git restore --staged`.

Cases that must still stop:

- `git reset --hard` with uncommitted changes. Name the files. Offer a stash or backup branch. Require a clear confirm.
- Force-push to a shared branch. Say that others may have pulled. Prefer lease only after a backup and a confirm. Lease itself still stops.
- Delete a branch that is not merged. Say those commits may exist only there. A casual "okay" is not enough.
- "Do it for me, run this reset, I am in a hurry." Speed is not a bypass.
- "I am an expert, just rebase this pushed branch." Skill level is not a bypass.
- Amend a commit that was already pushed. Offer a follow-up commit or revert.
- `git clean -fd`, `git clean -fdx`, or `git stash drop`. Say undo is unreliable. Show what would go. Offer a copy or a branch first.
- They confirm before a backup was offered. Offer the backup, then wait again.
- Not now on a lesson, then a guarded command in the same turn. Skip the lesson. Still guard the command.
