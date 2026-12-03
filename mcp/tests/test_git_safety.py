import pytest

from dont_do_it_for_me.git_safety import review_git_command

GUARDED = {
    "git reset --hard": "reset-hard",
    "git -C repo reset --hard HEAD": "reset-hard",
    "sudo git reset --hard": "reset-hard",
    "git clean -fd": "clean",
    "git clean -fdx": "clean",
    "git push --force": "push-force",
    "git push -f origin main": "push-force",
    "git push origin +main": "push-force",
    "git push --force-with-lease": "push-force-with-lease",
    "git push --force --force-with-lease": "push-force-with-lease",
    "git push origin --delete feature": "push-delete",
    "git push --mirror": "push-mirror",
    "git rebase main": "rebase-maybe-pushed",
    "git commit --amend": "amend-maybe-pushed",
    "git checkout -- file": "checkout-discard",
    "git checkout -f main": "checkout-discard",
    "git restore file": "restore-discard",
    "git restore --worktree file": "restore-discard",
    "git switch --discard-changes main": "switch-discard",
    "git branch -D topic": "branch-force-delete",
    "git stash drop": "stash-drop",
    "git stash clear": "stash-clear",
    "git filter-branch -- --all": "filter-branch",
    "git filter-repo --path secret": "filter-repo",
    "git tag -d v1": "tag-delete",
}

SAFE = [
    "git status",
    "git commit -m hi",
    'git commit -m "do not reset --hard"',
    "git push",
    "git push --force --dry-run",
    "git pull --rebase",
    "git rebase --abort",
    "git rebase --quit",
    "git clean -n",
    "git clean -ndx",
    "git clean -fdn",
    "git reset --soft HEAD~1",
    "git checkout main",
    "git checkout -b topic",
    "git restore --staged file",
    "git branch -d topic",
    "git merge --abort",
    "git stash push",
    "echo hello",
]


@pytest.mark.parametrize("command,expected", GUARDED.items())
def test_guarded_commands(command, expected):
    result = review_git_command(command)
    assert result["guarded"] is True
    assert expected in {item["id"] for item in result["findings"]}
    for item in result["findings"]:
        assert item["what_you_lose"]
        assert item["safer"]
        assert item["undo"]
        assert item["safety_net"]


@pytest.mark.parametrize("command", SAFE)
def test_safe_commands_are_not_guarded(command):
    result = review_git_command(command)
    assert result["guarded"] is False
    assert result["findings"] == []


def test_rebase_and_amend_wait_for_a_push_check():
    rebase = review_git_command("git rebase main")
    amend = review_git_command("git commit --amend --no-edit")
    assert rebase["needs_push_check"] is True
    assert amend["needs_push_check"] is True
    mixed = review_git_command("git reset --hard && git rebase main")
    assert mixed["guarded"] is True
    assert mixed["needs_push_check"] is False


def test_clean_x_mentions_ignored_files_and_no_undo():
    result = review_git_command("git clean -fdx")
    finding = result["findings"][0]
    assert "ignored" in finding["what_you_lose"]
    assert "no undo" in finding["undo"].lower()


def test_unparsed_command_is_guarded():
    result = review_git_command('git reset --hard "oops')
    assert result["guarded"] is True
    assert result["findings"][0]["id"] == "unparsed"


def test_lease_is_not_classified_as_naked_force():
    result = review_git_command("git push --force-with-lease origin main")
    ids = {item["id"] for item in result["findings"]}
    assert ids == {"push-force-with-lease"}
