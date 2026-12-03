"""SQLite memory for one local learner.

The file holds skill, goal, setup path, mode flags, lesson timings, and offer
timestamps. It does not hold a name, an email, or an account.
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

GOALS = ("basics", "everyday", "expert")
SETUP_PATHS = ("bootstrap", "hand", "own")
MODES = ("neovim", "git")
OFFER_OUTCOMES = ("teach", "do_it", "not_now")
OFFER_CAP = 2
OFFER_WINDOW = timedelta(hours=12)
SAME_TASK_COOLDOWN = timedelta(days=7)
TASK_KEY = re.compile(r"^[a-z0-9][a-z0-9._:-]{0,80}$")


def default_db_path() -> Path:
    override = os.environ.get("DDIFM_DB")
    if override:
        return Path(override).expanduser()
    xdg = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg).expanduser() if xdg else Path.home() / ".local" / "share"
    return base / "dont-do-it-for-me" / "learner.sqlite"


def _utc(now: datetime | None) -> datetime:
    if now is None:
        return datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("now must include a timezone")
    return now.astimezone(timezone.utc)


def _stamp(moment: datetime) -> str:
    return _utc(moment).strftime("%Y-%m-%dT%H:%M:%SZ")


class Store:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or default_db_path()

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

    def get_profile(self, *, now: datetime | None = None) -> dict:
        moment = _utc(now)
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
            offers = self._offers_since(conn, moment - OFFER_WINDOW)
            recent = self._recent_lessons(conn, limit=10)
            counts = {
                mode: conn.execute(
                    "SELECT COUNT(*) AS n FROM lessons WHERE mode = ? AND actual_minutes IS NOT NULL",
                    (mode,),
                ).fetchone()["n"]
                for mode in MODES
            }
            samples = {mode: self._samples(conn, mode) for mode in MODES}
        skill = row["skill_level"] if row else None
        menus = {
            mode: estimate_menu(skill, samples[mode], assumed_level=skill is None) for mode in MODES
        }
        return {
            "onboarded": bool(row and row["skill_level"] and row["goal"]),
            "skill_level": skill,
            "goal": row["goal"] if row else None,
            "setup_path": row["setup_path"] if row else None,
            "neovim_mode": bool(row["neovim_mode"]) if row else False,
            "git_mode": bool(row["git_mode"]) if row else False,
            "offers_last_12h": len(offers),
            "offer_cap": OFFER_CAP,
            "offer_window_hours": int(OFFER_WINDOW.total_seconds() // 3600),
            "same_task_cooldown_days": SAME_TASK_COOLDOWN.days,
            "completed_lessons": counts,
            "pace_factor": {mode: menus[mode]["pace_factor"] for mode in MODES},
            "recent_lessons": recent,
        }

    def save_onboarding(self, skill_level: str, goal: str, setup_path: str, *, now: datetime | None = None) -> dict:
        self._check(skill_level, SKILL_LEVELS, "skill_level")
        self._check(goal, GOALS, "goal")
        self._check(setup_path, SETUP_PATHS, "setup_path")
        moment = _stamp(_utc(now))
        with self._connect() as conn:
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
        with self._connect() as conn:
            conn.execute(
                "UPDATE profile SET neovim_mode = ?, git_mode = ?, updated_at = ? WHERE id = 1",
                (int(neovim), int(git), moment),
            )
        return self.get_profile(now=now)

    def lesson_estimates(self, mode: str) -> dict:
        self._check(mode, MODES, "mode")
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
        return {"offer_id": offer_id, "task_key": row["task_key"], "outcome": outcome}

    def start_lesson(self, topic: str, mode: str, depth: str, *, now: datetime | None = None) -> dict:
        cleaned = self._topic(topic)
        self._check(mode, MODES, "mode")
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
            row = conn.execute("SELECT skill_level, goal FROM profile WHERE id = 1").fetchone()
        if row is None or not row["skill_level"] or not row["goal"]:
            raise ValueError("onboarding is not saved yet")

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
