"""Human-readable learner progress file.

The file is the default store a tutor can read and update even when the MCP
server is not running. It lives next to the SQLite file, under
~/.local/share/dont-do-it-for-me/progress.md unless XDG_DATA_HOME or
DDIFM_PROGRESS says otherwise. It does not hold a name, an email, or an
account.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

# Lesson lines stay one subject. Combined mode is a teaching mode, not a lesson.
# The names come from modules/. These two strings stay for the shipped pair.
UNKNOWN_TAG = "[mode?]"
UNKNOWN_MODE = "unset"
# How the learner usually tackles a drill or Teach me lesson.
PREFERENCES = ("examples", "hints", "own")

_LESSON_LINE = re.compile(
    r"^(?P<started>\S+)\s+\|\s+(?P<mode>\S+)\s+\|\s+(?P<depth>\S+)\s+\|\s+"
    r"(?P<estimated>\d+)\s+\|\s+(?P<actual>\S+)\s+\|\s+(?P<completed>\S+)\s+\|\s+(?P<topic>.+)$"
)
_OFFER_LINE = re.compile(
    r"^(?P<created>\S+)\s+\|\s+(?P<task>\S+)\s+\|\s+(?P<outcome>\S+)$"
)
_KEY = re.compile(r"^(?P<key>[a-z][a-z0-9 ]*):(?:\s+(?P<value>.*))?$", re.IGNORECASE)


def default_progress_path() -> Path:
    override = os.environ.get("DDIFM_PROGRESS")
    if override:
        return Path(override).expanduser()
    db_override = os.environ.get("DDIFM_DB")
    if db_override:
        return Path(db_override).expanduser().parent / "progress.md"
    xdg = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg).expanduser() if xdg else Path.home() / ".local" / "share"
    return base / "dont-do-it-for-me" / "progress.md"


def _catalog():
    from dont_do_it_for_me.modules import (
        both_message,
        both_tag,
        load_modules,
        subject_aliases,
        unset_message,
    )

    modules = load_modules()
    return modules, subject_aliases(modules), both_message(modules), unset_message(modules), both_tag(modules)


def _current_aliases(modules, subjects: dict[str, str]) -> dict[str, str]:
    from dont_do_it_for_me.modules import combined_modules

    aliases = dict(subjects)
    aliases["both"] = "both"
    aliases["all"] = "both"
    displays = [item.display for item in combined_modules(modules)]
    if len(displays) >= 2:
        aliases["+".join(displays)] = "both"
        aliases["+".join(reversed(displays))] = "both"
    return aliases


def normalize_mode(value: str) -> str:
    """Lesson subject. One module, never the combined mode."""
    modules, subjects, _, _, _ = _catalog()
    key = value.strip().casefold()
    if key not in subjects:
        if {item.name for item in modules} == {"neovim", "git"}:
            raise ValueError("mode must be nvim or git")
        names = ", ".join(sorted(subjects))
        raise ValueError(f"mode must be one of: {names}")
    return subjects[key]


def normalize_current_mode(value: str) -> str:
    """Teaching mode for /mode, including both subjects at once."""
    modules, subjects, _, _, _ = _catalog()
    aliases = _current_aliases(modules, subjects)
    key = value.strip().casefold()
    if key in {UNKNOWN_MODE, "unknown", "none", ""} or key not in aliases:
        if {item.name for item in modules} == {"neovim", "git"}:
            raise ValueError("mode must be nvim, git, or both")
        names = ", ".join(sorted(aliases))
        raise ValueError(f"mode must be one of: {names}")
    return aliases[key]


def try_normalize_mode(value: str | None) -> str | None:
    if value is None:
        return None
    text = value.strip().casefold()
    if text in {UNKNOWN_MODE, "unknown", "none", ""}:
        return None
    return normalize_current_mode(value)


def display_mode(mode: str | None) -> str | None:
    if mode is None:
        return None
    if mode == "both":
        return "both"
    modules, _, _, _, _ = _catalog()
    for item in modules:
        if item.name == mode:
            return item.display
    raise KeyError(mode)


def mode_tag(mode: str | None) -> str:
    if mode is None:
        return UNKNOWN_TAG
    if mode == "both":
        modules, _, _, _, combined = _catalog()
        return combined
    modules, _, _, _, _ = _catalog()
    for item in modules:
        if item.name == mode:
            return item.tag
    raise KeyError(mode)


def mode_message(mode: str | None) -> str:
    modules, _, combined, unset, _ = _catalog()
    if mode is None:
        return unset
    if mode == "both":
        return combined
    for item in modules:
        if item.name == mode:
            return item.mode_message
    raise KeyError(mode)


def resolve_current_mode(
    current_mode: str | None, neovim_mode: bool, git_mode: bool
) -> str | None:
    """Flags decide the mode. Both on is combined mode, not an unanswered question.

    A stored ``both`` still counts when the flags were never written. A stored
    single mode does not override two flags that are already on, and it does
    not keep a mode alive after both flags are off.
    """
    stored = try_normalize_mode(current_mode) if current_mode else None
    if neovim_mode and git_mode:
        return "both"
    if neovim_mode and not git_mode:
        return "neovim"
    if git_mode and not neovim_mode:
        return "git"
    if stored == "both":
        return "both"
    # Neovim and git are flag columns. Another module has no flag, so the
    # stored name is the mode when both of those flags are off.
    if stored and stored not in {"neovim", "git"}:
        return stored
    return None


def current_mode_from_flags(neovim: bool, git: bool) -> str | None:
    if neovim and git:
        return "both"
    if neovim and not git:
        return "neovim"
    if git and not neovim:
        return "git"
    return None


def flags_for_mode(mode: str | None) -> tuple[bool, bool]:
    if mode == "both":
        return True, True
    if mode == "neovim":
        return True, False
    if mode == "git":
        return False, True
    return False, False


def normalize_preference(value: str | None) -> str | None:
    """Saved tackle choice. examples, hints, or own. Blank means unset."""
    if value is None:
        return None
    text = value.strip().casefold()
    if text in {"", "-"}:
        return None
    if text not in PREFERENCES:
        raise ValueError("preference must be examples, hints, or own")
    return text


def on_off(value: bool) -> str:
    return "on" if value else "off"


def parse_on_off(value: str) -> bool:
    text = value.strip().casefold()
    if text in {"on", "true", "yes", "1"}:
        return True
    if text in {"off", "false", "no", "0"}:
        return False
    raise ValueError(f"expected on or off, got {value!r}")


def render_progress(
    *,
    skill_level: str | None,
    goal: str | None,
    setup_path: str | None,
    current_mode: str | None,
    neovim_mode: bool,
    git_mode: bool,
    lessons: list[dict[str, Any]],
    offers: list[dict[str, Any]],
    preference: str | None = None,
) -> str:
    resolved = resolve_current_mode(current_mode, neovim_mode, git_mode)
    neovim_mode, git_mode = flags_for_mode(resolved)
    lesson_lines = _render_lessons(lessons)
    offer_lines = _render_offers(offers)
    return (
        "ddifm progress\n"
        "\n"
        f"skill: {_dash(skill_level)}\n"
        f"goal: {_dash(goal)}\n"
        f"setup: {_dash(setup_path)}\n"
        f"current mode: {display_mode(resolved) or UNKNOWN_MODE}\n"
        f"neovim mode: {on_off(neovim_mode)}\n"
        f"git mode: {on_off(git_mode)}\n"
        f"preference: {_dash(normalize_preference(preference))}\n"
        "\n"
        "lessons:\n"
        f"{lesson_lines}\n"
        "\n"
        "offers:\n"
        f"{offer_lines}\n"
    )


def parse_progress(text: str) -> dict[str, Any]:
    lines = text.splitlines()
    fields: dict[str, str] = {}
    section: str | None = None
    lessons: list[dict[str, Any]] = []
    offers: list[dict[str, Any]] = []
    for raw in lines:
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.casefold() in {"ddifm progress", "ddifm profile"}:
            continue
        if stripped.casefold() in {"lessons:", "lessons"}:
            section = "lessons"
            continue
        if stripped.casefold() in {"offers:", "offers"}:
            section = "offers"
            continue
        if section == "lessons":
            if stripped.casefold() in {"(none yet)", "none", "none yet"}:
                continue
            lessons.append(_parse_lesson(stripped))
            continue
        if section == "offers":
            if stripped.casefold() in {"(none yet)", "none", "none yet"}:
                continue
            offers.append(_parse_offer(stripped))
            continue
        matched = _KEY.match(stripped)
        if not matched:
            raise ValueError(f"could not read progress line: {stripped}")
        key = matched.group("key").strip().casefold()
        value = (matched.group("value") or "").strip()
        if key in {"name", "email", "phone"}:
            raise ValueError("progress file must not contain a name, email, or phone")
        if key in {"pace", "offers last 12h", "offers left in this window", "offer cap", "offers left in this chat"}:
            continue
        fields[key] = value
    neovim = parse_on_off(fields["neovim mode"]) if "neovim mode" in fields else False
    git = parse_on_off(fields["git mode"]) if "git mode" in fields else False
    if "modes" in fields and "neovim mode" not in fields and "git mode" not in fields:
        neovim, git = _parse_modes_summary(fields["modes"])
    current = try_normalize_mode(fields["current mode"]) if "current mode" in fields else None
    resolved = resolve_current_mode(current, neovim, git)
    neovim, git = flags_for_mode(resolved)
    return {
        "skill_level": _blank(fields.get("skill")),
        "goal": _blank(fields.get("goal")),
        "setup_path": _blank(fields.get("setup")),
        "current_mode": resolved,
        "neovim_mode": neovim,
        "git_mode": git,
        "preference": normalize_preference(fields["preference"]) if "preference" in fields else None,
        "lessons": lessons,
        "offers": offers,
    }


def _dash(value: str | None) -> str:
    return value if value else "-"


def _blank(value: str | None) -> str | None:
    if value is None or value.strip() in {"", "-"}:
        return None
    return value.strip()


def _parse_modes_summary(value: str) -> tuple[bool, bool]:
    neovim = False
    git = False
    text = value.casefold()
    if "neovim on" in text or "nvim on" in text:
        neovim = True
    if "git on" in text:
        git = True
    return neovim, git


def _render_lessons(lessons: list[dict[str, Any]]) -> str:
    if not lessons:
        return "(none yet)"
    lines = []
    for lesson in lessons:
        actual = lesson.get("actual_minutes")
        completed = lesson.get("completed_at")
        lines.append(
            " | ".join(
                [
                    lesson["started_at"],
                    lesson["mode"],
                    lesson["depth"],
                    str(lesson["estimated_minutes"]),
                    "-" if actual is None else str(actual),
                    completed or "-",
                    lesson["topic"],
                ]
            )
        )
    return "\n".join(lines)


def _render_offers(offers: list[dict[str, Any]]) -> str:
    if not offers:
        return "(none yet)"
    lines = []
    for offer in offers:
        lines.append(
            " | ".join(
                [
                    offer["created_at"],
                    offer["task_key"],
                    offer.get("outcome") or "-",
                ]
            )
        )
    return "\n".join(lines)


def _parse_lesson(line: str) -> dict[str, Any]:
    matched = _LESSON_LINE.match(line)
    if not matched:
        raise ValueError(f"could not read lesson line: {line}")
    actual_raw = matched.group("actual")
    completed_raw = matched.group("completed")
    return {
        "topic": matched.group("topic").strip(),
        "mode": normalize_mode(matched.group("mode")),
        "depth": matched.group("depth"),
        "estimated_minutes": int(matched.group("estimated")),
        "actual_minutes": None if actual_raw == "-" else int(actual_raw),
        "started_at": matched.group("started"),
        "completed_at": None if completed_raw == "-" else completed_raw,
    }


def _parse_offer(line: str) -> dict[str, Any]:
    matched = _OFFER_LINE.match(line)
    if not matched:
        raise ValueError(f"could not read offer line: {line}")
    outcome = matched.group("outcome")
    return {
        "task_key": matched.group("task"),
        "created_at": matched.group("created"),
        "outcome": None if outcome == "-" else outcome,
    }
