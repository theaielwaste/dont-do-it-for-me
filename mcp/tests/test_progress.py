from dont_do_it_for_me.progress import (
    default_progress_path,
    mode_message,
    mode_tag,
    normalize_mode,
    parse_progress,
    render_progress,
    resolve_current_mode,
)


def test_mode_aliases_and_unknown_tag():
    assert normalize_mode("nvim") == "neovim"
    assert normalize_mode("Neovim") == "neovim"
    assert normalize_mode("git") == "git"
    assert mode_tag("neovim") == "[nvim]"
    assert mode_tag("git") == "[git]"
    assert mode_tag(None) == "[mode?]"
    assert mode_message(None) == "Mode is not set. Neovim or git?"
    assert mode_message("neovim") == "You're in Neovim mode."
    assert mode_message("git") == "You're in git mode."


def test_resolve_uses_a_single_flag_when_current_mode_is_unset():
    assert resolve_current_mode(None, True, False) == "neovim"
    assert resolve_current_mode(None, False, True) == "git"
    assert resolve_current_mode(None, True, True) is None
    assert resolve_current_mode(None, False, False) is None
    assert resolve_current_mode("git", True, True) == "git"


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
    try:
        parse_progress("ddifm progress\nemail: hidden\n")
        raise AssertionError("expected email to be rejected")
    except ValueError as exc:
        assert "email" in str(exc)


def test_progress_path_uses_xdg_and_override(monkeypatch, tmp_path):
    monkeypatch.delenv("DDIFM_PROGRESS", raising=False)
    monkeypatch.delenv("DDIFM_DB", raising=False)
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    assert default_progress_path() == tmp_path / "xdg" / "dont-do-it-for-me" / "progress.md"
    monkeypatch.setenv("DDIFM_PROGRESS", str(tmp_path / "custom.md"))
    assert default_progress_path() == tmp_path / "custom.md"
