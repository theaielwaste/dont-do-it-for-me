"""Decide whether a git command is on the always-on guard list.

The tutor still has to stop, explain, and wait. This module only classifies
the command and supplies the plain-language pieces so those words stay stable.
It does not run git.
"""

from __future__ import annotations

import re
import shlex
from typing import Any

SHELL_BREAKS = {"&&", "||", ";", "|"}
ENV_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
GLOBAL_WITH_ARG = {
    "-C",
    "-c",
    "--git-dir",
    "--work-tree",
    "--namespace",
    "--super-prefix",
    "--config-env",
    "--list-cmds",
}
GLOBAL_BOOL = {
    "--no-pager",
    "--paginate",
    "--bare",
    "--literal-pathspecs",
    "--glob-pathspecs",
    "--noglob-pathspecs",
    "--icase-pathspecs",
    "-P",
    "-p",
    "--no-replace-objects",
    "--no-lazy-fetch",
    "--no-optional-locks",
}
SUDO_WITH_ARG = {"-u", "-g", "-h", "-p", "-C", "-T", "--user", "--group", "--host", "--prompt", "--chdir"}


def review_git_command(command: str) -> dict[str, Any]:
    text = command.strip()
    if not text:
        return _result(text, [])
    try:
        argv = shlex.split(text, posix=True)
    except ValueError:
        return _result(
            text,
            [
                _finding(
                    "unparsed",
                    "This command could not be read (the quotes look unfinished), so it was not checked.",
                    "Fix the quoting and ask again. Do not run the broken line.",
                    "Nothing ran, so there is nothing to undo. Do not run it while it cannot be checked.",
                    "No backup applies until the command parses.",
                )
            ],
        )

    findings: list[dict[str, Any]] = []
    for segment in _segments(argv):
        findings.extend(_review_segment(segment))
    return _result(text, findings)


def _result(command: str, findings: list[dict[str, Any]]) -> dict[str, Any]:
    push_only = bool(findings) and all(item["only_if_pushed"] for item in findings)
    return {
        "command": command,
        "guarded": bool(findings),
        "needs_push_check": push_only,
        "findings": findings,
    }


def _finding(
    command_id: str,
    what_you_lose: str,
    safer: str,
    undo: str,
    safety_net: str,
    *,
    only_if_pushed: bool = False,
) -> dict[str, Any]:
    return {
        "id": command_id,
        "what_you_lose": what_you_lose,
        "safer": safer,
        "undo": undo,
        "safety_net": safety_net,
        "only_if_pushed": only_if_pushed,
    }


def _segments(argv: list[str]) -> list[list[str]]:
    parts: list[list[str]] = []
    current: list[str] = []
    for token in argv:
        if token in SHELL_BREAKS:
            if current:
                parts.append(current)
                current = []
            continue
        current.append(token)
    if current:
        parts.append(current)
    return parts


def _strip_wrappers(argv: list[str]) -> list[str]:
    index = 0
    while index < len(argv):
        token = argv[index]
        if ENV_ASSIGNMENT.match(token):
            index += 1
            continue
        if token in {"sudo", "command", "time"}:
            index += 1
            if token == "sudo":
                while index < len(argv) and argv[index].startswith("-"):
                    flag = argv[index]
                    index += 1
                    name = flag.split("=", 1)[0]
                    if name in SUDO_WITH_ARG and "=" not in flag and index < len(argv):
                        index += 1
            continue
        break
    return argv[index:]


def _split_git(argv: list[str]) -> tuple[str, list[str]] | None:
    if not argv or argv[0] not in {"git", "git-filter-repo"}:
        return None
    if argv[0] == "git-filter-repo":
        return "filter-repo", argv[1:]
    index = 1
    while index < len(argv):
        token = argv[index]
        if token == "--":
            return None
        if token in GLOBAL_WITH_ARG:
            index += 2
            continue
        if any(
            token.startswith(prefix)
            for prefix in ("--git-dir=", "--work-tree=", "--namespace=", "--config-env=", "--super-prefix=")
        ):
            index += 1
            continue
        if token.startswith("-c") and token != "-c" and not token.startswith("--"):
            index += 1
            continue
        if token in GLOBAL_BOOL:
            index += 1
            continue
        if token.startswith("-"):
            index += 1
            continue
        return token, argv[index + 1 :]
    return None


def _flags(args: list[str]) -> set[str]:
    found: set[str] = set()
    for token in args:
        if token == "--":
            break
        if token.startswith("--"):
            found.add(token.split("=", 1)[0])
            continue
        if token.startswith("-") and len(token) > 1:
            for char in token[1:]:
                found.add(f"-{char}")
    return found


def _positionals(args: list[str]) -> list[str]:
    values: list[str] = []
    skip_next = False
    options_with_values = {"-m", "-C", "-c", "-s", "-b", "-B", "-t", "--message", "--source", "--pathspec-from-file"}
    for token in args:
        if skip_next:
            skip_next = False
            continue
        if token == "--":
            continue
        if token in options_with_values:
            skip_next = True
            continue
        if token.startswith("-"):
            continue
        values.append(token)
    return values


def _review_segment(segment: list[str]) -> list[dict[str, Any]]:
    argv = _strip_wrappers(segment)
    parsed = _split_git(argv)
    if parsed is None:
        return []
    subcommand, args = parsed
    flags = _flags(args)
    if subcommand == "reset" and "--hard" in flags:
        return [_reset_hard()]
    if subcommand == "clean":
        finding = _clean(flags)
        return [finding] if finding else []
    if subcommand == "push":
        return _push(args, flags)
    if subcommand == "rebase":
        if "--abort" in flags or "--quit" in flags:
            return []
        return [_rebase()]
    if subcommand == "commit" and "--amend" in flags:
        return [_amend()]
    if subcommand == "checkout":
        finding = _checkout(args, flags)
        return [finding] if finding else []
    if subcommand == "restore":
        finding = _restore(args, flags)
        return [finding] if finding else []
    if subcommand == "switch" and (flags & {"-f", "--force", "--discard-changes"}):
        return [_switch_discard()]
    if subcommand == "branch":
        finding = _branch(flags)
        return [finding] if finding else []
    if subcommand == "stash":
        return _stash(args)
    if subcommand == "filter-branch":
        return [_filter_history("filter-branch")]
    if subcommand == "filter-repo":
        return [_filter_history("filter-repo")]
    if subcommand == "tag" and (flags & {"-d", "--delete"}):
        return [_tag_delete()]
    return []


def _reset_hard() -> dict[str, Any]:
    return _finding(
        "reset-hard",
        "This throws away uncommitted edits in tracked files. Those edits are not saved anywhere Git can hand back. "
        "Commits that fall off the branch tip usually stay in the reflog (git reflog, a local undo log) for a while. "
        "Untracked files are left alone.",
        "If you meant to keep the edits and only move the branch tip, use git reset --soft. "
        "If you want the edits set aside, stash them or commit them on a backup branch first.",
        "For commits you moved off the tip: git reflog, then git reset --hard HEAD@{1}. That second reset is guarded too. "
        "For the uncommitted edits: there is no reliable undo.",
        "Before you run it: git branch backup/before-reset (keeps the commits) and "
        'git stash push -u -m "before reset" (keeps uncommitted and untracked files).',
    )


def _clean(flags: set[str]) -> dict[str, Any] | None:
    dry_run = "-n" in flags or "--dry-run" in flags
    force = "-f" in flags or "--force" in flags
    if dry_run or not force:
        return None
    extra = ""
    net = 'git stash push -u -m "before clean"'
    if "-x" in flags:
        extra = " -x also deletes ignored files (build output, and sometimes things you meant to keep)."
        net = 'git stash push --all -m "before clean" (this also stashes ignored files, which can be a lot), or copy those files aside'
    return _finding(
        "clean",
        "git clean -f deletes untracked files. -d includes untracked folders."
        + extra
        + " Git has no trash folder and no reflog entry for them.",
        "Run git clean -ndx first and read every path. Leave off -x unless you are sure ignored files are disposable.",
        "There is no undo.",
        f"Before you run it: {net}.",
    )


def _push(args: list[str], flags: set[str]) -> list[dict[str, Any]]:
    if "-n" in flags or "--dry-run" in flags:
        return []
    findings: list[dict[str, Any]] = []
    plus = any(item.startswith("+") for item in _positionals(args))
    lease = "--force-with-lease" in flags
    naked = (("-f" in flags or "--force" in flags) and not lease) or (plus and not lease)
    if naked:
        findings.append(_push_force())
    elif lease:
        findings.append(_push_lease())
    if "--mirror" in flags:
        findings.append(_push_mirror())
    if "-d" in flags or "--delete" in flags:
        findings.append(_push_delete())
    return findings


def _push_force() -> dict[str, Any]:
    return _finding(
        "push-force",
        "This replaces the branch on the remote with your local one, even if someone else pushed commits you do not have. "
        "Those remote commits disappear from the branch. Other people who already pulled them are left with the old history.",
        "Prefer a new commit, or git revert, so you do not rewrite the shared branch. "
        "If a rewrite is truly required, git push --force-with-lease is safer than --force because it refuses when the remote has commits you have not seen. "
        "Lease is still guarded: it still replaces remote commits after a backup and a clear yes.",
        "Before any rewrite, copy the current remote tip with git rev-parse @{u}. "
        "To put that tip back: git push --force-with-lease origin <saved-sha>:<branch>. That push is guarded too. "
        "You cannot undo the copies other people already pulled.",
        "git branch backup/before-force, and write down the sha from git rev-parse @{u}.",
    )


def _push_lease() -> dict[str, Any]:
    return _finding(
        "push-force-with-lease",
        "This still replaces the remote branch with your history. It is safer than --force because it stops if the remote has commits you do not have. "
        "If it succeeds, the remote commits you are replacing are no longer on that branch. Other people who pulled those commits are left with the old history.",
        "Prefer a new commit, or git revert. Safer still: push a new branch with git push -u origin HEAD:backup/rewrite and leave the shared branch alone.",
        "Copy the current remote tip first: git rev-parse @{u}. "
        "To put it back: git push --force-with-lease origin <saved-sha>:<branch>. That push is guarded too. "
        "You cannot undo other people's clones.",
        "git branch backup/before-force, and write down the sha from git rev-parse @{u}.",
    )


def _push_delete() -> dict[str, Any]:
    return _finding(
        "push-delete",
        "This deletes a branch or tag on the remote. Other people can still have it locally, but the remote copy is gone.",
        "Leave the ref in place. If you must delete it, delete a branch you know is merged, not a shared one you are unsure about.",
        "If you still have the commits locally: git push origin <sha>:refs/heads/<name> (or refs/tags/<name> for a tag). "
        "If you do not have the sha, you do not have an undo.",
        "git branch backup/<name> <name> locally, or git rev-parse <name>, before you delete the remote ref.",
    )


def _push_mirror() -> dict[str, Any]:
    return _finding(
        "push-mirror",
        "A mirror push makes the remote match your local refs exactly, including deleting remote branches you do not have. It can wipe other people's branches.",
        "Push one branch by name: git push origin <branch>.",
        "Only if you saved the remote list first with git ls-remote origin. Putting refs back is a set of pushes, not one friendly command.",
        "git ls-remote origin, saved somewhere outside the repo, plus a clone that still has the old remote state.",
    )


def _rebase() -> dict[str, Any]:
    return _finding(
        "rebase-maybe-pushed",
        "If these commits are already on a remote, rebasing them writes new commit ids and leaves everyone else with the old ones. "
        "Updating the remote afterward takes a force push, which throws the old commits off the shared branch.",
        "Use git revert for commits that are already published. Rebase only commits that are still just on your machine, and say that out loud.",
        "If the rebase is still running: git rebase --abort. If it finished: git reflog, then git reset --hard ORIG_HEAD or git reset --hard HEAD@{1}. "
        "Those resets are guarded too.",
        "git branch backup/before-rebase",
        only_if_pushed=True,
    )


def _amend() -> dict[str, Any]:
    return _finding(
        "amend-maybe-pushed",
        "Amend replaces the last commit with a new id. If that commit is already on a remote, the remote still has the old one until you force-push, "
        "and a force-push throws the old one away for other people.",
        "Make a new commit with the fix instead of amending.",
        "Locally, git reflog and git reset --soft HEAD@{1} bring back the pre-amend commit. "
        "If you already force-pushed, putting the remote back is a guarded force push of the sha you saved.",
        "git branch backup/before-amend",
        only_if_pushed=True,
    )


def _checkout(args: list[str], flags: set[str]) -> dict[str, Any] | None:
    discards = bool(
        flags & {"-f", "--force", "--ours", "--theirs"}
        or "--" in args
    )
    if not discards:
        return None
    return _discard("checkout-discard")


def _restore(args: list[str], flags: set[str]) -> dict[str, Any] | None:
    staged = bool(flags & {"--staged", "--cached", "-S"})
    worktree = bool(flags & {"--worktree", "-W", "--source", "-s", "--ours", "--theirs"})
    paths = _positionals(args) or "--" in args
    if staged and not worktree:
        return None
    if not paths and not worktree:
        return None
    if not paths and not (flags & {"--ours", "--theirs", "--source", "-s"}):
        # `git restore` with no path usually errors. Don't treat that as a delete.
        if not worktree:
            return None
    if staged and not worktree:
        return None
    if not paths and not worktree:
        return None
    # Default restore of a path touches the worktree.
    if paths or worktree or (flags & {"--ours", "--theirs"}):
        if staged and not worktree and "--source" not in flags and "-s" not in flags:
            return None
        if not paths and not (flags & {"--worktree", "-W", "--source", "-s", "--ours", "--theirs"}):
            return None
        if paths or (flags & {"--worktree", "-W", "--source", "-s", "--ours", "--theirs"}):
            return _discard("restore-discard")
    return None


def _discard(command_id: str) -> dict[str, Any]:
    return _finding(
        command_id,
        "This replaces uncommitted work in the files you name with the last committed copy. Those edits are not in the reflog.",
        "Stash or commit the work first. If you meant to switch branch and Git is refusing, read git status and git diff before throwing the edits away. "
        "git merge --abort (or git rebase --abort) returns you to before a merge or rebase without discarding by hand.",
        "There is no reliable undo for uncommitted edits you overwrite.",
        'git stash push -m "before discard", or commit the work on a branch named backup/before-discard. A backup branch of HEAD does not keep uncommitted edits.',
    )


def _switch_discard() -> dict[str, Any]:
    return _finding(
        "switch-discard",
        "This throws away local changes that are in the way of switching branch. Those edits are not kept.",
        "Stash or commit first, then switch without --force or --discard-changes.",
        "There is no reliable undo for the edits that were discarded.",
        'git stash push -m "before switch"',
    )


def _branch(flags: set[str]) -> dict[str, Any] | None:
    force_delete = "-D" in flags or ("--delete" in flags and bool(flags & {"-f", "--force"}))
    if not force_delete:
        return None
    return _finding(
        "branch-force-delete",
        "This deletes the branch name even if its commits are not merged anywhere else. "
        "The commits usually stay in the reflog for a while, but the name is gone, and work that lived only on that branch is easy to lose track of.",
        "Use git branch -d <name>. Git refuses if the commits are not merged. That refusal is the point.",
        "If you saved the sha: git branch <name> <sha>. Otherwise git reflog, find the last commit from that branch, and recreate the name with git branch <name> <sha>.",
        "git branch backup/<name> <name> before deleting, or copy the sha from git rev-parse <name>.",
    )


def _stash(args: list[str]) -> list[dict[str, Any]]:
    words = [token for token in args if not token.startswith("-")]
    action = words[0] if words else "push"
    if action == "drop":
        return [
            _finding(
                "stash-drop",
                "This deletes one stash entry. A stash is often the only copy of work you set aside. After the drop, Git does not give you a simple way to get it back.",
                "Turn it into a real branch: git stash branch backup/from-stash. Or leave the stash alone. git stash show -p prints the patch so you can save it outside Git.",
                "There is no friendly undo. Leftover objects sometimes show up in git fsck --unreachable, and putting them back is easy to get wrong.",
                "git stash branch backup/from-stash (uses the latest stash) before you drop anything.",
            )
        ]
    if action == "clear":
        return [
            _finding(
                "stash-clear",
                "This deletes every stash entry, not just the latest one. Each of those can be the only copy of work you set aside. After clear, Git does not give you a simple way to get them back.",
                "Leave the stashes alone, or turn the ones you care about into branches with git stash branch backup/from-stash.",
                "There is no friendly undo. Hunting leftover objects with git fsck --unreachable is easy to get wrong, and it may already be too late.",
                "Create a branch from each stash you might want, or at least git stash show -p for each, before clear.",
            )
        ]
    return []


def _filter_history(command_id: str) -> dict[str, Any]:
    return _finding(
        command_id,
        "This rewrites the history of the repository. Commit ids change. If those commits were pushed, other people still have the old ones and a normal push will not line up. "
        "It is easy to wreck the only copy of the repo.",
        "Don't rewrite this folder. If you truly need a different history, do it in a separate clone. If a revert would fix the problem, use git revert instead.",
        "filter-branch keeps the old tips under refs/original/ unless you passed --force. filter-repo expects you to work in a fresh clone; the undo you can trust is that other copy. "
        "There is no friendly undo in the folder you rewrote if you did not keep a second copy.",
        "Copy the whole repository folder, or clone it to another path, before you start.",
    )


def _tag_delete() -> dict[str, Any]:
    return _finding(
        "tag-delete",
        "This deletes a tag name. If that tag was the only pointer to a commit, the commit becomes hard to find. If you also delete it on the remote, other people lose that name too.",
        "Leave the tag. If the name was wrong, make a new tag instead of deleting the only copy of the old one until you have saved its sha.",
        "If you saved the sha: git tag <name> <sha>. If you did not, you may not have an undo.",
        "git rev-parse <tag> and write the sha down before you delete it.",
    )
