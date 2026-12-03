import pytest

from pathlib import Path

from dont_do_it_for_me.progress import (
    default_progress_path,
    mode_message,
    mode_tag,
    normalize_current_mode,
    normalize_mode,
    parse_progress,
    render_progress,
    resolve_current_mode,
)


def test_mode_aliases_and_unknown_tag():
    assert normalize_mode("nvim") == "neovim"
    assert normalize_mode("Neovim") == "neovim"
    assert normalize_mode("git") == "git"
    with pytest.raises(ValueError):
        normalize_mode("both")
    assert normalize_current_mode("both") == "both"
    assert normalize_current_mode("nvim+git") == "both"
    assert normalize_current_mode("git+nvim") == "both"
    assert normalize_current_mode("ALL") == "both"
    assert mode_tag("neovim") == "[nvim]"
    assert mode_tag("git") == "[git]"
    assert mode_tag("both") == "[nvim+git]"
    assert mode_tag(None) == "[mode?]"
    assert mode_message(None) == "Mode is not set. Neovim, git, or both?"
    assert mode_message("neovim") == "You're in Neovim mode."
    assert mode_message("git") == "You're in git mode."
    assert mode_message("both") == "You're in Neovim and git mode."


def test_resolve_uses_flags_including_combined_mode():
    assert resolve_current_mode(None, True, False) == "neovim"
    assert resolve_current_mode(None, False, True) == "git"
    assert resolve_current_mode(None, True, True) == "both"
    assert resolve_current_mode(None, False, False) is None
    assert resolve_current_mode("git", True, True) == "both"
    assert resolve_current_mode("both", False, False) == "both"
    assert resolve_current_mode("nvim", True, False) == "neovim"


def test_progress_round_trip_and_rejects_personal_fields():
    text = render_progress(
        skill_level="intermediate",
        goal="everyday",
        setup_path="own",
        current_mode="neovim",
        neovim_mode=True,
        git_mode=False,
        lessons=[
            {
                "topic": "relative numbers",
                "mode": "neovim",
                "depth": "quick",
                "estimated_minutes": 5,
                "actual_minutes": 10,
                "started_at": "2026-12-03T15:00:00Z",
                "completed_at": "2026-12-03T15:10:00Z",
            }
        ],
        offers=[
            {
                "task_key": "git:rebase-main",
                "created_at": "2026-12-03T16:00:00Z",
                "outcome": "not_now",
            }
        ],
    )
    assert "name:" not in text
    assert "email:" not in text
    parsed = parse_progress(text)
    assert parsed["skill_level"] == "intermediate"
    assert parsed["current_mode"] == "neovim"
    assert parsed["neovim_mode"] is True
    assert parsed["git_mode"] is False
    assert parsed["lessons"][0]["topic"] == "relative numbers"
    assert parsed["lessons"][0]["actual_minutes"] == 10
    assert parsed["offers"][0]["task_key"] == "git:rebase-main"
    assert "preference: -" in text
    assert parsed["preference"] is None
    chosen = render_progress(
        skill_level="basic",
        goal="basics",
        setup_path="hand",
        current_mode="neovim",
        neovim_mode=True,
        git_mode=False,
        lessons=[],
        offers=[],
        preference="hints",
    )
    assert "preference: hints" in chosen
    assert parse_progress(chosen)["preference"] == "hints"
    with pytest.raises(ValueError):
        parse_progress("ddifm progress\npreference: wizard\n")
    try:
        parse_progress("ddifm progress\nemail: hidden\n")
        raise AssertionError("expected email to be rejected")
    except ValueError as exc:
        assert "email" in str(exc)


def test_combined_mode_round_trips_and_old_both_flags_read_as_both():
    text = render_progress(
        skill_level="basic",
        goal="basics",
        setup_path="hand",
        current_mode="both",
        neovim_mode=True,
        git_mode=True,
        lessons=[],
        offers=[],
    )
    assert "current mode: both" in text
    assert "neovim mode: on" in text
    assert "git mode: on" in text
    parsed = parse_progress(text)
    assert parsed["current_mode"] == "both"
    assert parsed["neovim_mode"] is True
    assert parsed["git_mode"] is True

    legacy = """\
ddifm progress

skill: intermediate
goal: everyday
setup: own
current mode: unset
neovim mode: on
git mode: on

lessons:
(none yet)

offers:
(none yet)
"""
    legacy_parsed = parse_progress(legacy)
    assert legacy_parsed["current_mode"] == "both"
    assert legacy_parsed["neovim_mode"] is True
    assert legacy_parsed["git_mode"] is True

    alias = legacy.replace("current mode: unset", "current mode: nvim+git")
    assert parse_progress(alias)["current_mode"] == "both"

    single = legacy.replace("current mode: unset", "current mode: git").replace(
        "neovim mode: on", "neovim mode: off"
    )
    single_parsed = parse_progress(single)
    assert single_parsed["current_mode"] == "git"
    assert single_parsed["neovim_mode"] is False
    assert single_parsed["git_mode"] is True


def test_documented_progress_cards_parse():
    repo = Path(__file__).resolve().parents[2]
    for relative in ("SKILL.md", "prompts/system-prompt.md"):
        text = (repo / relative).read_text(encoding="utf-8")
        start = text.index("ddifm progress\n")
        card = text[start : text.index("```", start)]
        parsed = parse_progress(card)
        assert parsed["skill_level"] == "intermediate"
        assert parsed["current_mode"] == "git"
        assert parsed["preference"] is None
        assert "preference: -" in card


def test_progress_path_uses_xdg_and_override(monkeypatch, tmp_path):
    monkeypatch.delenv("DDIFM_PROGRESS", raising=False)
    monkeypatch.delenv("DDIFM_DB", raising=False)
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    assert default_progress_path() == tmp_path / "xdg" / "dont-do-it-for-me" / "progress.md"
    monkeypatch.setenv("DDIFM_PROGRESS", str(tmp_path / "custom.md"))
    assert default_progress_path() == tmp_path / "custom.md"
