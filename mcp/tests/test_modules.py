"""Module discovery, manifest checks, and the generated tutor files."""

from pathlib import Path

import pytest

from dont_do_it_for_me.modules import ManifestError, load_modules, validate_manifest

REPO = Path(__file__).resolve().parents[2]


def test_discovers_neovim_and_git_and_skips_the_template():
    modules = load_modules()
    assert [item.name for item in modules] == ["neovim", "git"]
    assert all(not item.path.name.startswith("_") for item in modules)
    git = modules[1]
    assert git.always_on is True
    assert "reset-hard" in git.guards
    assert "force-with-lease" in git.guards
    neovim = modules[0]
    assert neovim.always_on is False
    assert neovim.guards == ()


def test_manifest_requires_the_spec_fields():
    with pytest.raises(ManifestError, match="guards"):
        validate_manifest(
            {
                "name": "shell",
                "description": "The shell",
                "version": "0.1.0",
                "tags": ["shell"],
            },
            directory="shell",
        )


def test_manifest_name_must_match_the_directory():
    with pytest.raises(ManifestError, match="directory"):
        validate_manifest(
            {
                "name": "shell",
                "description": "The shell",
                "version": "0.1.0",
                "tags": ["shell"],
                "guards": [],
                "aliases": ["sh"],
                "label": "shell",
                "display": "sh",
                "mode_message": "You're in shell mode.",
            },
            directory="bash",
        )


def test_manifest_rejects_a_bad_version():
    with pytest.raises(ManifestError, match="version"):
        validate_manifest(
            {
                "name": "shell",
                "description": "The shell",
                "version": "later",
                "tags": ["shell"],
                "guards": ["rm-rf"],
                "aliases": ["sh"],
                "label": "shell",
                "display": "sh",
                "mode_message": "You're in shell mode.",
            },
            directory="shell",
        )


def test_generated_skill_keeps_the_git_guard():
    import sys

    sys.path.insert(0, str(REPO / "scripts"))
    import build_tutor_docs

    skill = build_tutor_docs.render_skill()
    for phrase in (
        "Git guard (always on)",
        "always on",
        "git reset --hard",
        "--force-with-lease",
        "git clean -f",
        "-fdx",
        "git push --force",
        "git rebase",
        "git commit --amend",
        "git branch -D",
        "git stash drop",
        "git stash clear",
        "filter-branch",
        "git filter-repo",
        "needs_push_check",
    ):
        assert phrase in skill, phrase
    on_disk = (REPO / "SKILL.md").read_text(encoding="utf-8")
    assert on_disk == skill
    prompt = (REPO / "prompts" / "system-prompt.md").read_text(encoding="utf-8")
    assert prompt == build_tutor_docs.render_prompt()
    core = (REPO / "core" / "rules.md").read_text(encoding="utf-8")
    assert "git reset --hard" not in core
    guards = (REPO / "modules" / "git" / "guards.md").read_text(encoding="utf-8")
    assert "git reset --hard" in guards
    assert "always on" in guards.casefold()
