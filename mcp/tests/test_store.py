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
