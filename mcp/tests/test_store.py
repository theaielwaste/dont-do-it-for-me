from datetime import datetime, timedelta, timezone

import pytest

from dont_do_it_for_me.store import Store

T0 = datetime(2026, 12, 3, 15, 0, tzinfo=timezone.utc)


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "learner.sqlite")


def test_profile_starts_empty(store):
    profile = store.get_profile(now=T0)
    assert profile["onboarded"] is False
    assert profile["skill_level"] is None
    assert profile["offers_last_12h"] == 0
    assert profile["offer_cap"] == 2


def test_onboarding_and_modes_round_trip(store):
    store.save_onboarding("basic", "everyday", "hand", now=T0)
    saved = store.set_modes(neovim=True, git=False, now=T0)
    assert saved["onboarded"] is True
    assert saved["skill_level"] == "basic"
    assert saved["goal"] == "everyday"
    assert saved["setup_path"] == "hand"
    assert saved["neovim_mode"] is True
    assert saved["git_mode"] is False
    assert saved["current_mode"] == "nvim"
    assert saved["mode_tag"] == "[nvim]"


def test_rejects_unknown_skill_and_personal_fields_are_absent(store):
    with pytest.raises(ValueError):
        store.save_onboarding("wizard", "everyday", "own", now=T0)
    store.save_onboarding("expert", "expert", "own", now=T0)
    profile = store.get_profile(now=T0)
    assert "email" not in profile
    assert "name" not in profile


def test_offer_cap_is_two_per_twelve_hours_and_same_task_is_suppressed(store):
    first = store.should_offer("git:rebase-main", now=T0)
    assert first["allowed"] is True
    store.record_offer("git:rebase-main", now=T0)
    again = store.should_offer("git:rebase-main", now=T0 + timedelta(minutes=5))
    assert again["allowed"] is False
    assert "same task" in again["reason"]
    other = store.should_offer("nvim:counts", now=T0 + timedelta(minutes=5))
    assert other["allowed"] is True
    store.record_offer("nvim:counts", now=T0 + timedelta(minutes=5))
    blocked = store.should_offer("git:status-lesson", now=T0 + timedelta(minutes=10))
    assert blocked["allowed"] is False
    assert "cap" in blocked["reason"]
    later = store.should_offer("git:status-lesson", now=T0 + timedelta(hours=13))
    assert later["allowed"] is True


def test_resolve_offer_once(store):
    offer = store.record_offer("git:rebase-main", now=T0)
    resolved = store.resolve_offer(offer["offer_id"], "not_now")
    assert resolved["outcome"] == "not_now"
    with pytest.raises(ValueError):
        store.resolve_offer(offer["offer_id"], "teach")


def test_pace_moves_after_two_completed_lessons(store):
    store.save_onboarding("intermediate", "everyday", "own", now=T0)
    first = store.start_lesson("relative numbers", "neovim", "quick", now=T0)
    assert first["estimated_minutes"] == 5
    store.complete_lesson(first["lesson_id"], 10, now=T0 + timedelta(minutes=10))
    second = store.start_lesson("counts", "neovim", "quick", now=T0 + timedelta(hours=1))
    assert second["estimated_minutes"] == 5
    store.complete_lesson(second["lesson_id"], 10, now=T0 + timedelta(hours=1, minutes=10))
    third = store.start_lesson("text objects", "neovim", "quick", now=T0 + timedelta(hours=2))
    assert third["estimated_minutes"] == 10


def test_cannot_invent_a_zero_minute_lesson(store):
    store.save_onboarding("basic", "basics", "bootstrap", now=T0)
    started = store.start_lesson("status", "git", "quick", now=T0)
    with pytest.raises(ValueError):
        store.complete_lesson(started["lesson_id"], 0, now=T0)


def test_get_mode_is_unknown_until_set(store):
    status = store.get_mode(now=T0)
    assert status["current_mode"] is None
    assert status["known"] is False
    assert status["mode_tag"] == "[mode?]"
    assert status["message"] == "Mode is not set. Neovim or git?"
    assert not (store.progress_path.exists() and store.progress_path.read_text(encoding="utf-8").strip())


def test_set_mode_accepts_nvim_and_writes_progress(store):
    store.save_onboarding("intermediate", "everyday", "own", now=T0)
    status = store.set_mode("nvim", now=T0)
    assert status["current_mode"] == "nvim"
    assert status["mode_tag"] == "[nvim]"
    assert status["known"] is True
    assert status["neovim_mode"] is True
    assert status["message"] == "You're in Neovim mode."
    text = store.progress_path.read_text(encoding="utf-8")
    assert "current mode: nvim" in text
    assert "neovim mode: on" in text
    assert "name:" not in text
    assert "email:" not in text
    switched = store.set_mode("git", now=T0)
    assert switched["current_mode"] == "git"
    assert switched["mode_tag"] == "[git]"
    assert switched["git_mode"] is True
    assert switched["neovim_mode"] is True


def test_both_mode_flags_leave_teaching_mode_unset(store):
    store.save_onboarding("basic", "basics", "hand", now=T0)
    saved = store.set_modes(neovim=True, git=True, now=T0)
    assert saved["neovim_mode"] is True
    assert saved["git_mode"] is True
    assert saved["current_mode"] is None
    assert saved["mode_tag"] == "[mode?]"


def test_imports_progress_file_when_sqlite_is_empty(tmp_path):
    source = Store(tmp_path / "learner.sqlite")
    source.save_onboarding("advanced", "expert", "bootstrap", now=T0)
    source.set_mode("git", now=T0)
    source.start_lesson("status", "git", "quick", now=T0)
    progress = (tmp_path / "progress.md").read_text(encoding="utf-8")
    empty = tmp_path / "empty"
    empty.mkdir()
    (empty / "progress.md").write_text(progress, encoding="utf-8")
    imported = Store(empty / "learner.sqlite")
    profile = imported.get_profile(now=T0)
    assert profile["skill_level"] == "advanced"
    assert profile["current_mode"] == "git"
    assert profile["git_mode"] is True
    assert profile["recent_lessons"][0]["topic"] == "status"
