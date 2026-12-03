"""SQLite memory for one local learner.

The SQLite file holds skill, goal, setup path, the current teaching mode,
mode flags, lesson timings, offer timestamps, and the tackle preference.
A matching progress.md
file is kept next to it so a tutor without the server can still read and
update progress. Neither file holds a name, an email, or an account.
"""

from __future__ import annotations

import os
import re
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dont_do_it_for_me.estimates import (
    DEPTHS,
    PACE_WINDOW,
    SKILL_LEVELS,
    estimate_menu,
)
from dont_do_it_for_me.progress import (
    PREFERENCES,
    current_mode_from_flags,
    default_progress_path,
    display_mode,
    mode_message,
    mode_tag,
    normalize_current_mode,
    parse_progress,
    render_progress,
    resolve_current_mode,
)

GOALS = ("basics", "everyday", "expert")
SETUP_PATHS = ("bootstrap", "hand", "own")
OFFER_OUTCOMES = ("teach", "do_it", "not_now")
OFFER_CAP = 2
OFFER_WINDOW = timedelta(hours=12)
SAME_TASK_COOLDOWN = timedelta(days=7)
TASK_KEY = re.compile(r"^[a-z0-9][a-z0-9._:-]{0,80}$")


def _lesson_modes() -> tuple[str, ...]:
    """Lesson subjects are the installed modules, not a hardcoded pair."""
    from dont_do_it_for_me.modules import module_ids

    return module_ids()


def default_db_path() -> Path:
    override = os.environ.get("DDIFM_DB")
    if override:
        return Path(override).expanduser()
    xdg = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg).expanduser() if xdg else Path.home() / ".local" / "share"
    return base / "dont-do-it-for-me" / "learner.sqlite"


def _clean_preference(value: str | None) -> str | None:
    if value is None or str(value).strip() in {"", "-"}:
        return None
    return str(value)


def _utc(now: datetime | None) -> datetime:
    if now is None:
        return datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("now must include a timezone")
    return now.astimezone(timezone.utc)


def _stamp(moment: datetime) -> str:
    return _utc(moment).strftime("%Y-%m-%dT%H:%M:%SZ")


class Store:
    def __init__(self, path: Path | None = None, progress_path: Path | None = None) -> None:
        self.path = path or default_db_path()
        if progress_path is not None:
            self.progress_path = progress_path
        elif path is not None:
            self.progress_path = path.parent / "progress.md"
        else:
            self.progress_path = default_progress_path()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            self._migrate(conn)
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _migrate(self, conn: sqlite3.Connection) -> None:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS profile (
              id INTEGER PRIMARY KEY CHECK (id = 1),
              skill_level TEXT,
              goal TEXT,
              setup_path TEXT,
              neovim_mode INTEGER NOT NULL DEFAULT 0,
              git_mode INTEGER NOT NULL DEFAULT 0,
              created_at TEXT NOT NULL,
              updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS lessons (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              topic TEXT NOT NULL,
              mode TEXT NOT NULL,
              depth TEXT NOT NULL,
              estimated_minutes INTEGER NOT NULL,
              actual_minutes INTEGER,
              started_at TEXT NOT NULL,
              completed_at TEXT
            );
            CREATE TABLE IF NOT EXISTS offers (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              task_key TEXT NOT NULL,
              outcome TEXT,
              created_at TEXT NOT NULL
            );
            """
        )
        columns = [row[1] for row in conn.execute("PRAGMA table_info(profile)")]
        if "current_mode" not in columns:
            conn.execute("ALTER TABLE profile ADD COLUMN current_mode TEXT")
        if "preference" not in columns:
            conn.execute("ALTER TABLE profile ADD COLUMN preference TEXT")
        # Flags are the source of truth. Both on becomes combined mode, including
        # an older row that had picked one teaching mode while both flags were on.
        # A single flag stays that one mode. Neither flag clears a stale mode.
        conn.execute(
            """
            UPDATE profile
            SET current_mode = 'both'
            WHERE neovim_mode = 1 AND git_mode = 1
              AND (current_mode IS NULL OR current_mode != 'both')
            """
        )
        conn.execute(
            """
            UPDATE profile
            SET current_mode = 'neovim'
            WHERE neovim_mode = 1 AND git_mode = 0
              AND (current_mode IS NULL OR current_mode != 'neovim')
            """
        )
        conn.execute(
            """
            UPDATE profile
            SET current_mode = 'git'
            WHERE neovim_mode = 0 AND git_mode = 1
              AND (current_mode IS NULL OR current_mode != 'git')
            """
        )
        conn.execute(
            """
            UPDATE profile
            SET current_mode = NULL
            WHERE neovim_mode = 0 AND git_mode = 0
              AND current_mode IS NOT NULL
            """
        )

    def get_profile(self, *, now: datetime | None = None) -> dict:
        moment = _utc(now)
        with self._connect() as conn:
            self._import_progress_if_empty(conn)
            row = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
            offers = self._offers_since(conn, moment - OFFER_WINDOW)
            recent = self._recent_lessons(conn, limit=10)
            counts = {
                mode: conn.execute(
                    "SELECT COUNT(*) AS n FROM lessons WHERE mode = ? AND actual_minutes IS NOT NULL",
                    (mode,),
                ).fetchone()["n"]
                for mode in _lesson_modes()
            }
            samples = {mode: self._samples(conn, mode) for mode in _lesson_modes()}
        skill = row["skill_level"] if row else None
        neovim_mode = bool(row["neovim_mode"]) if row else False
        git_mode = bool(row["git_mode"]) if row else False
        stored_mode = row["current_mode"] if row else None
        current = resolve_current_mode(stored_mode, neovim_mode, git_mode)
        menus = {
            mode: estimate_menu(skill, samples[mode], assumed_level=skill is None) for mode in _lesson_modes()
        }
        profile = {
            "onboarded": bool(row and row["skill_level"] and row["goal"]),
            "skill_level": skill,
            "goal": row["goal"] if row else None,
            "setup_path": row["setup_path"] if row else None,
            "current_mode": display_mode(current),
            "mode_tag": mode_tag(current),
            "neovim_mode": neovim_mode,
            "git_mode": git_mode,
            "preference": _clean_preference(row["preference"] if row else None),
            "offers_last_12h": len(offers),
            "offer_cap": OFFER_CAP,
            "offer_window_hours": int(OFFER_WINDOW.total_seconds() // 3600),
            "same_task_cooldown_days": SAME_TASK_COOLDOWN.days,
            "completed_lessons": counts,
            "pace_factor": {mode: menus[mode]["pace_factor"] for mode in _lesson_modes()},
            "recent_lessons": recent,
        }
        self._write_progress()
        return profile

    def save_onboarding(self, skill_level: str, goal: str, setup_path: str, *, now: datetime | None = None) -> dict:
        self._check(skill_level, SKILL_LEVELS, "skill_level")
        self._check(goal, GOALS, "goal")
        self._check(setup_path, SETUP_PATHS, "setup_path")
        moment = _stamp(_utc(now))
        with self._connect() as conn:
            self._import_progress_if_empty(conn)
            row = conn.execute("SELECT id FROM profile WHERE id = 1").fetchone()
            if row is None:
                conn.execute(
                    """
                    INSERT INTO profile (
                      id, skill_level, goal, setup_path, neovim_mode, git_mode, created_at, updated_at
                    ) VALUES (1, ?, ?, ?, 0, 0, ?, ?)
                    """,
                    (skill_level, goal, setup_path, moment, moment),
                )
            else:
                conn.execute(
                    """
                    UPDATE profile
                    SET skill_level = ?, goal = ?, setup_path = ?, updated_at = ?
                    WHERE id = 1
                    """,
                    (skill_level, goal, setup_path, moment),
                )
        return self.get_profile(now=now)

    def set_setup_path(self, setup_path: str, *, now: datetime | None = None) -> dict:
        self._check(setup_path, SETUP_PATHS, "setup_path")
        self._require_profile()
        moment = _stamp(_utc(now))
        with self._connect() as conn:
            conn.execute("UPDATE profile SET setup_path = ?, updated_at = ? WHERE id = 1", (setup_path, moment))
        return self.get_profile(now=now)

    def set_modes(self, *, neovim: bool, git: bool, now: datetime | None = None) -> dict:
        self._require_profile()
        moment = _stamp(_utc(now))
        current = current_mode_from_flags(neovim, git)
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE profile
                SET neovim_mode = ?, git_mode = ?, current_mode = ?, updated_at = ?
                WHERE id = 1
                """,
                (int(neovim), int(git), current, moment),
            )
        return self.get_profile(now=now)

    def get_mode(self, *, now: datetime | None = None) -> dict:
        profile = self.get_profile(now=now)
        current = resolve_current_mode(
            profile["current_mode"], profile["neovim_mode"], profile["git_mode"]
        )
        return {
            "current_mode": display_mode(current),
            "mode_tag": mode_tag(current),
            "known": current is not None,
            "neovim_mode": profile["neovim_mode"],
            "git_mode": profile["git_mode"],
            "message": mode_message(current),
        }

    def set_mode(self, mode: str, *, now: datetime | None = None) -> dict:
        current = normalize_current_mode(mode)
        moment = _stamp(_utc(now))
        if current == "neovim":
            neovim, git = 1, 0
        elif current == "git":
            neovim, git = 0, 1
        else:
            neovim, git = 1, 1
        with self._connect() as conn:
            self._import_progress_if_empty(conn)
            self._ensure_profile_row(conn, moment)
            conn.execute(
                """
                UPDATE profile
                SET current_mode = ?, neovim_mode = ?, git_mode = ?, updated_at = ?
                WHERE id = 1
                """,
                (current, neovim, git, moment),
            )
        return self.get_mode(now=now)

    def set_preference(self, preference: str, *, now: datetime | None = None) -> dict:
        """Save the usual way they tackle a drill: examples, hints, or own."""
        self._check(preference, PREFERENCES, "preference")
        self._require_profile()
        moment = _stamp(_utc(now))
        with self._connect() as conn:
            conn.execute(
                "UPDATE profile SET preference = ?, updated_at = ? WHERE id = 1",
                (preference, moment),
            )
        return self.get_profile(now=now)

    def lesson_estimates(self, mode: str) -> dict:
        self._check(mode, _lesson_modes(), "mode")
        with self._connect() as conn:
            row = conn.execute("SELECT skill_level FROM profile WHERE id = 1").fetchone()
            samples = self._samples(conn, mode)
        skill = row["skill_level"] if row else None
        menu = estimate_menu(skill, samples, assumed_level=skill is None)
        menu["mode"] = mode
        return menu

    def should_offer(self, task_key: str, *, now: datetime | None = None) -> dict:
        key = self._task_key(task_key)
        moment = _utc(now)
        with self._connect() as conn:
            return self._should_offer(conn, key, moment)

    def record_offer(self, task_key: str, *, now: datetime | None = None) -> dict:
        key = self._task_key(task_key)
        moment = _utc(now)
        with self._connect() as conn:
            decision = self._should_offer(conn, key, moment)
            if not decision["allowed"]:
                raise ValueError(decision["reason"])
            cursor = conn.execute(
                "INSERT INTO offers (task_key, outcome, created_at) VALUES (?, NULL, ?)",
                (key, _stamp(moment)),
            )
            offer_id = int(cursor.lastrowid)
        self._write_progress()
        return {"offer_id": offer_id, "task_key": key, "outcome": None}

    def resolve_offer(self, offer_id: int, outcome: str) -> dict:
        self._check(outcome, OFFER_OUTCOMES, "outcome")
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM offers WHERE id = ?", (offer_id,)).fetchone()
            if row is None:
                raise ValueError(f"no offer with id {offer_id}")
            if row["outcome"] is not None:
                raise ValueError(f"offer {offer_id} is already marked {row['outcome']}")
            conn.execute("UPDATE offers SET outcome = ? WHERE id = ?", (outcome, offer_id))
        self._write_progress()
        return {"offer_id": offer_id, "task_key": row["task_key"], "outcome": outcome}

    def start_lesson(self, topic: str, mode: str, depth: str, *, now: datetime | None = None) -> dict:
        cleaned = self._topic(topic)
        self._check(mode, _lesson_modes(), "mode")
        self._check(depth, DEPTHS, "depth")
        moment = _utc(now)
        with self._connect() as conn:
            row = conn.execute("SELECT skill_level FROM profile WHERE id = 1").fetchone()
            samples = self._samples(conn, mode)
            skill = row["skill_level"] if row else None
            menu = estimate_menu(skill, samples, assumed_level=skill is None)
            estimated = menu["lessons"][depth]
            cursor = conn.execute(
                """
                INSERT INTO lessons (topic, mode, depth, estimated_minutes, started_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (cleaned, mode, depth, estimated, _stamp(moment)),
            )
            lesson_id = int(cursor.lastrowid)
        self._write_progress()
        return {
            "lesson_id": lesson_id,
            "topic": cleaned,
            "mode": mode,
            "depth": depth,
            "estimated_minutes": estimated,
            "basis": menu["basis"],
        }

    def complete_lesson(self, lesson_id: int, actual_minutes: int, *, now: datetime | None = None) -> dict:
        if isinstance(actual_minutes, bool) or not isinstance(actual_minutes, int):
            raise ValueError("actual_minutes must be a whole number of minutes")
        if actual_minutes < 1 or actual_minutes > 480:
            raise ValueError("actual_minutes must be between 1 and 480")
        moment = _stamp(_utc(now))
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM lessons WHERE id = ?", (lesson_id,)).fetchone()
            if row is None:
                raise ValueError(f"no lesson with id {lesson_id}")
            if row["actual_minutes"] is not None:
                raise ValueError(f"lesson {lesson_id} is already complete")
            conn.execute(
                "UPDATE lessons SET actual_minutes = ?, completed_at = ? WHERE id = ?",
                (actual_minutes, moment, lesson_id),
            )
            profile = conn.execute("SELECT skill_level FROM profile WHERE id = 1").fetchone()
            samples = self._samples(conn, row["mode"])
        skill = profile["skill_level"] if profile else None
        menu = estimate_menu(skill, samples, assumed_level=skill is None)
        self._write_progress()
        return {
            "lesson_id": lesson_id,
            "mode": row["mode"],
            "estimated_minutes": row["estimated_minutes"],
            "actual_minutes": actual_minutes,
            "pace_factor": menu["pace_factor"],
            "pace_samples": menu["pace_samples"],
        }

    def _require_profile(self) -> None:
        with self._connect() as conn:
            self._import_progress_if_empty(conn)
            row = conn.execute("SELECT skill_level, goal FROM profile WHERE id = 1").fetchone()
        if row is None or not row["skill_level"] or not row["goal"]:
            raise ValueError("onboarding is not saved yet")

    def _ensure_profile_row(self, conn: sqlite3.Connection, moment: str) -> None:
        row = conn.execute("SELECT id FROM profile WHERE id = 1").fetchone()
        if row is None:
            conn.execute(
                """
                INSERT INTO profile (
                  id, skill_level, goal, setup_path, neovim_mode, git_mode, current_mode,
                  created_at, updated_at
                ) VALUES (1, NULL, NULL, NULL, 0, 0, NULL, ?, ?)
                """,
                (moment, moment),
            )

    def _db_is_empty(self, conn: sqlite3.Connection) -> bool:
        profile = conn.execute("SELECT id FROM profile WHERE id = 1").fetchone()
        lessons = conn.execute("SELECT COUNT(*) AS n FROM lessons").fetchone()["n"]
        offers = conn.execute("SELECT COUNT(*) AS n FROM offers").fetchone()["n"]
        return profile is None and lessons == 0 and offers == 0

    def _import_progress_if_empty(self, conn: sqlite3.Connection) -> None:
        if not self.progress_path.is_file() or not self._db_is_empty(conn):
            return
        text = self.progress_path.read_text(encoding="utf-8")
        if not text.strip():
            return
        data = parse_progress(text)
        if not any(
            [
                data["skill_level"],
                data["goal"],
                data["setup_path"],
                data["current_mode"],
                data["neovim_mode"],
                data["git_mode"],
                data["preference"],
                data["lessons"],
                data["offers"],
            ]
        ):
            return
        if data["skill_level"]:
            self._check(data["skill_level"], SKILL_LEVELS, "skill_level")
        if data["goal"]:
            self._check(data["goal"], GOALS, "goal")
        if data["setup_path"]:
            self._check(data["setup_path"], SETUP_PATHS, "setup_path")
        if data["preference"]:
            self._check(data["preference"], PREFERENCES, "preference")
        stamp = data["lessons"][0]["started_at"] if data["lessons"] else "1970-01-01T00:00:00Z"
        if data["offers"] and (not data["lessons"] or data["offers"][0]["created_at"] < stamp):
            stamp = data["offers"][0]["created_at"]
        conn.execute(
            """
            INSERT INTO profile (
              id, skill_level, goal, setup_path, neovim_mode, git_mode, current_mode,
              preference, created_at, updated_at
            ) VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["skill_level"],
                data["goal"],
                data["setup_path"],
                int(data["neovim_mode"]),
                int(data["git_mode"]),
                data["current_mode"],
                data["preference"],
                stamp,
                stamp,
            ),
        )
        for lesson in data["lessons"]:
            self._check(lesson["mode"], _lesson_modes(), "mode")
            self._check(lesson["depth"], DEPTHS, "depth")
            conn.execute(
                """
                INSERT INTO lessons (
                  topic, mode, depth, estimated_minutes, actual_minutes, started_at, completed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    self._topic(lesson["topic"]),
                    lesson["mode"],
                    lesson["depth"],
                    lesson["estimated_minutes"],
                    lesson["actual_minutes"],
                    lesson["started_at"],
                    lesson["completed_at"],
                ),
            )
        for offer in data["offers"]:
            if offer["outcome"] is not None:
                self._check(offer["outcome"], OFFER_OUTCOMES, "outcome")
            conn.execute(
                "INSERT INTO offers (task_key, outcome, created_at) VALUES (?, ?, ?)",
                (self._task_key(offer["task_key"]), offer["outcome"], offer["created_at"]),
            )

    def _write_progress(self) -> None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
            lessons = self._all_lessons(conn)
            offers = self._all_offers(conn)
        if row is None and not lessons and not offers:
            return
        neovim_mode = bool(row["neovim_mode"]) if row else False
        git_mode = bool(row["git_mode"]) if row else False
        stored_mode = row["current_mode"] if row else None
        text = render_progress(
            skill_level=row["skill_level"] if row else None,
            goal=row["goal"] if row else None,
            setup_path=row["setup_path"] if row else None,
            current_mode=stored_mode,
            neovim_mode=neovim_mode,
            git_mode=git_mode,
            lessons=lessons,
            offers=offers,
            preference=_clean_preference(row["preference"] if row else None),
        )
        self.progress_path.parent.mkdir(parents=True, exist_ok=True)
        self.progress_path.write_text(text, encoding="utf-8")

    def _all_lessons(self, conn: sqlite3.Connection) -> list[dict]:
        rows = conn.execute(
            """
            SELECT topic, mode, depth, estimated_minutes, actual_minutes, started_at, completed_at
            FROM lessons
            ORDER BY id
            """
        ).fetchall()
        return [
            {
                "topic": row["topic"],
                "mode": row["mode"],
                "depth": row["depth"],
                "estimated_minutes": row["estimated_minutes"],
                "actual_minutes": row["actual_minutes"],
                "started_at": row["started_at"],
                "completed_at": row["completed_at"],
            }
            for row in rows
        ]

    def _all_offers(self, conn: sqlite3.Connection) -> list[dict]:
        rows = conn.execute(
            "SELECT task_key, outcome, created_at FROM offers ORDER BY id"
        ).fetchall()
        return [
            {
                "task_key": row["task_key"],
                "outcome": row["outcome"],
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def _should_offer(self, conn: sqlite3.Connection, task_key: str, moment: datetime) -> dict:
        latest = conn.execute(
            "SELECT created_at FROM offers WHERE task_key = ? ORDER BY created_at DESC LIMIT 1",
            (task_key,),
        ).fetchone()
        used = self._offers_since(conn, moment - OFFER_WINDOW)
        same_task = False
        if latest is not None:
            cutoff = _stamp(moment - SAME_TASK_COOLDOWN)
            same_task = latest["created_at"] >= cutoff
        if same_task:
            allowed = False
            reason = "same task was already offered in the last 7 days"
        elif len(used) >= OFFER_CAP:
            allowed = False
            reason = f"offer cap is {OFFER_CAP} in {int(OFFER_WINDOW.total_seconds() // 3600)} hours"
        else:
            allowed = True
            reason = "ok"
        return {
            "allowed": allowed,
            "reason": reason,
            "task_key": task_key,
            "offers_used": len(used),
            "offer_cap": OFFER_CAP,
        }

    def _offers_since(self, conn: sqlite3.Connection, start: datetime) -> list[sqlite3.Row]:
        return list(conn.execute("SELECT id FROM offers WHERE created_at >= ?", (_stamp(start),)))

    def _samples(self, conn: sqlite3.Connection, mode: str) -> list[tuple[int, int]]:
        rows = conn.execute(
            """
            SELECT estimated_minutes, actual_minutes
            FROM lessons
            WHERE mode = ? AND actual_minutes IS NOT NULL
            ORDER BY completed_at DESC
            LIMIT ?
            """,
            (mode, PACE_WINDOW),
        ).fetchall()
        return [(int(row["estimated_minutes"]), int(row["actual_minutes"])) for row in rows]

    def _recent_lessons(self, conn: sqlite3.Connection, limit: int) -> list[dict]:
        rows = conn.execute(
            """
            SELECT id, topic, mode, depth, estimated_minutes, actual_minutes, started_at, completed_at
            FROM lessons
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [
            {
                "id": row["id"],
                "topic": row["topic"],
                "mode": row["mode"],
                "depth": row["depth"],
                "estimated_minutes": row["estimated_minutes"],
                "actual_minutes": row["actual_minutes"],
                "completed": row["actual_minutes"] is not None,
            }
            for row in rows
        ]

    @staticmethod
    def _check(value: str, allowed: tuple[str, ...], label: str) -> None:
        if value not in allowed:
            raise ValueError(f"{label} must be one of: {', '.join(allowed)}")

    @staticmethod
    def _task_key(task_key: str) -> str:
        if not TASK_KEY.match(task_key):
            raise ValueError("task_key must be a short slug such as git:rebase-main or nvim:counts")
        return task_key

    @staticmethod
    def _topic(topic: str) -> str:
        cleaned = " ".join(topic.split())
        if not cleaned or len(cleaned) > 160:
            raise ValueError("topic must be 1 to 160 characters")
        return cleaned
