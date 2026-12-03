import sqlite3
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
    assert status["message"] == "Mode is not set. Neovim, git, or both?"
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
    assert switched["neovim_mode"] is False


def test_set_mode_both_and_its_aliases(store):
    store.save_onboarding("basic", "basics", "hand", now=T0)
    status = store.set_mode("both", now=T0)
    assert status["current_mode"] == "both"
    assert status["mode_tag"] == "[nvim+git]"
    assert status["message"] == "You're in Neovim and git mode."
    assert status["neovim_mode"] is True
    assert status["git_mode"] is True
    text = store.progress_path.read_text(encoding="utf-8")
    assert "current mode: both" in text
    for alias in ("nvim+git", "git+nvim", "all"):
        assert store.set_mode(alias, now=T0)["current_mode"] == "both"
    only_git = store.set_mode("git", now=T0)
    assert only_git["current_mode"] == "git"
    assert only_git["neovim_mode"] is False
    only_nvim = store.set_mode("neovim", now=T0)
    assert only_nvim["current_mode"] == "nvim"
    assert only_nvim["git_mode"] is False


def test_subject_phrases_toggle_one_flag(store):
    store.save_onboarding("basic", "basics", "hand", now=T0)
    store.set_mode("git", now=T0)
    both = store.set_modes(neovim=True, git=True, now=T0)
    assert both["current_mode"] == "both"
    assert both["mode_tag"] == "[nvim+git]"
    assert both["neovim_mode"] is True
    assert both["git_mode"] is True
    nvim_only = store.set_modes(neovim=True, git=False, now=T0)
    assert nvim_only["current_mode"] == "nvim"
    assert nvim_only["git_mode"] is False
    cleared = store.set_modes(neovim=False, git=False, now=T0)
    assert cleared["current_mode"] is None
    assert cleared["mode_tag"] == "[mode?]"


def test_preference_is_saved_and_written_to_the_card(store):
    with pytest.raises(ValueError):
        store.set_preference("hints", now=T0)
    store.save_onboarding("basic", "basics", "hand", now=T0)
    saved = store.set_preference("hints", now=T0)
    assert saved["preference"] == "hints"
    text = store.progress_path.read_text(encoding="utf-8")
    assert "preference: hints" in text
    switched = store.set_preference("own", now=T0)
    assert switched["preference"] == "own"
    assert "preference: own" in store.progress_path.read_text(encoding="utf-8")
    with pytest.raises(ValueError):
        store.set_preference("wizard", now=T0)


def test_practice_lesson_is_recorded_for_one_subject(store):
    store.save_onboarding("intermediate", "everyday", "own", now=T0)
    store.set_mode("both", now=T0)
    with pytest.raises(ValueError):
        store.start_lesson("mix both subjects", "both", "quick", now=T0)
    started = store.start_lesson("change a word with ciw", "neovim", "quick", now=T0)
    store.complete_lesson(started["lesson_id"], 6, now=T0 + timedelta(minutes=6))
    text = store.progress_path.read_text(encoding="utf-8")
    assert "change a word with ciw" in text
    assert "current mode: both" in text
    profile = store.get_profile(now=T0 + timedelta(minutes=6))
    assert profile["recent_lessons"][0]["topic"] == "change a word with ciw"
    assert profile["recent_lessons"][0]["mode"] == "neovim"
    assert profile["recent_lessons"][0]["completed"] is True


def _legacy_db(path, *, neovim, git, current_mode, with_column):
    conn = sqlite3.connect(path)
    conn.execute(
        """
        CREATE TABLE profile (
          id INTEGER PRIMARY KEY CHECK (id = 1),
          skill_level TEXT,
          goal TEXT,
          setup_path TEXT,
          neovim_mode INTEGER NOT NULL DEFAULT 0,
          git_mode INTEGER NOT NULL DEFAULT 0,
          created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        INSERT INTO profile (
          id, skill_level, goal, setup_path, neovim_mode, git_mode, created_at, updated_at
        ) VALUES (1, 'intermediate', 'everyday', 'own', ?, ?, '2026-12-01T00:00:00Z', '2026-12-01T00:00:00Z')
        """,
        (int(neovim), int(git)),
    )
    if with_column:
        conn.execute("ALTER TABLE profile ADD COLUMN current_mode TEXT")
        conn.execute("UPDATE profile SET current_mode = ?", (current_mode,))
    conn.commit()
    conn.close()


def test_migrates_old_database_without_current_mode(tmp_path):
    db = tmp_path / "learner.sqlite"
    _legacy_db(db, neovim=True, git=True, current_mode=None, with_column=False)
    profile = Store(db).get_profile(now=T0)
    assert profile["current_mode"] == "both"
    assert profile["mode_tag"] == "[nvim+git]"
    assert profile["neovim_mode"] is True
    assert profile["git_mode"] is True

    single = tmp_path / "single.sqlite"
    _legacy_db(single, neovim=False, git=True, current_mode=None, with_column=False)
    migrated = Store(single).get_profile(now=T0)
    assert migrated["current_mode"] == "git"
    assert migrated["neovim_mode"] is False
    assert migrated["git_mode"] is True


def test_migrates_pick_one_row_with_both_flags(tmp_path):
    db = tmp_path / "learner.sqlite"
    _legacy_db(db, neovim=True, git=True, current_mode="git", with_column=True)
    profile = Store(db).get_profile(now=T0)
    assert profile["current_mode"] == "both"
    assert profile["mode_tag"] == "[nvim+git]"
    text = (tmp_path / "progress.md").read_text(encoding="utf-8")
    assert "current mode: both" in text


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
    assert profile["preference"] is None


def test_imports_preference_from_progress_file(tmp_path):
    progress = """\
ddifm progress

skill: intermediate
goal: everyday
setup: own
current mode: nvim
neovim mode: on
git mode: off
preference: examples

lessons:
(none yet)

offers:
(none yet)
"""
    empty = tmp_path / "empty"
    empty.mkdir()
    (empty / "progress.md").write_text(progress, encoding="utf-8")
    profile = Store(empty / "learner.sqlite").get_profile(now=T0)
    assert profile["preference"] == "examples"
    assert profile["current_mode"] == "nvim"
    text = (empty / "progress.md").read_text(encoding="utf-8")
    assert "preference: examples" in text
