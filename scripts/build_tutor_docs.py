#!/usr/bin/env python3
"""Build SKILL.md and prompts/system-prompt.md from core plus modules.

Edit core/rules.md and modules/, then run this. Commit the generated files.
`--check` fails when the committed files are behind the sources.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "mcp"))

from dont_do_it_for_me.modules import Module, combined_modules, load_modules  # noqa: E402

PITCH = (
    "A tutor framework for any chatbot that teaches you instead of doing it "
    "for you. Neovim and git are the first modules."
)

FRONTMATTER = f"""---
name: dont-do-it-for-me
description: >-
  {PITCH} Use when the person is
  learning Neovim or git, setting either one up, asking what to practice, or
  about to run a git command that can throw work away or rewrite published
  history. Also use on the first message if no learner profile exists yet.
---
"""

PROMPT_HEADER = f"""# System prompt

Paste this as the system message, custom instructions, or project prompt. It is the same tutor as `SKILL.md`, for a chatbot that cannot load a skill file. Behavior here and in `SKILL.md` should stay in step.

{PITCH}

---
"""


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip()


def _include(kind: str, modules: list[Module]) -> str:
    parts: list[str] = []
    for item in modules:
        path = item.path / f"{kind}.md"
        if path.is_file():
            parts.append(_text(path))
    return "\n\n".join(parts)


def _routing(modules: list[Module]) -> str:
    parts = []
    for item in modules:
        path = item.path / "routing.md"
        if path.is_file():
            parts.append(_text(path))
    return " ".join(parts)


def render_modes(modules: list[Module]) -> str:
    pair = combined_modules(modules)
    text = _render_pair_modes(pair)
    extras = [item for item in modules if item.name not in {one.name for one in pair}]
    if not extras:
        return text
    lines = [
        text,
        "",
        "Other modules are one subject at a time. `/mode both` stays Neovim and git.",
    ]
    for item in extras:
        route = ""
        routing = item.path / "routing.md"
        if routing.is_file():
            route = " " + _text(routing)
        lines.append(f"`/mode {item.display}` is {item.label}.{route}")
    return "\n".join(lines)


def _render_pair_modes(modules: list[Module]) -> str:
    joined = " and ".join(item.label for item in modules)
    tag_bits = ", ".join(f"`{item.tag}` in {item.label} mode" for item in modules)
    combined = "[" + "+".join(item.display for item in modules) + "]"
    messages = ", ".join(f"`{item.mode_message}`" for item in modules)
    both = "You're in " + " and ".join(item.label for item in modules) + " mode."
    unset = "Mode is not set. " + ", ".join(item.label for item in modules) + ", or both?"
    routing = _routing(modules)
    switches = []
    for item in modules:
        others = [other for other in modules if other.name != item.name]
        other = others[0]
        other_name = other.display if other.display == other.label else other.label
        if item.display != item.name:
            head = f"`/mode {item.display}` (or `/mode {item.name}`)"
        else:
            head = f"`/mode {item.display}`"
        switches.append(f"{head} switches to {item.label} and turns {other_name} off.")
    pair = "+".join(item.display for item in modules)
    reverse = "+".join(item.display for item in reversed(modules))
    flag = (
        f'"{modules[0].name} mode on", "{modules[1].name} mode off", and the same for '
        f"{modules[1].label} still flip that one flag and leave the other as it is."
    )
    guard = ""
    if any(item.always_on and item.name == "git" for item in modules):
        guard = (
            " The git guard still runs in every mode, including combined mode and "
            "when the mode is not set. Warn before a destructive command and show the undo."
        )
    return (
        f"{joined} can be on together. Do not guess. If neither is on, ask which they "
        f"want before teaching, and start that reply with `[mode?]`.\n\n"
        f"Start every reply with a short tag: {tag_bits}, `{combined}` when both are on, "
        f"or `[mode?]` when neither is on. In combined mode, teach whichever the current "
        f"question is about. {routing} Do not teach both subjects in one answer unless "
        f"they asked for both.{guard}\n\n"
        f"`/mode` reports the current mode in one line: {messages}, `{both}`, or `{unset}`\n\n"
        f"{switches[0]} {switches[1]} `/mode both` turns both on. The same switch is "
        f"`/mode {pair}`, `/mode {reverse}`, and `/mode all`. With the server, call "
        f"`get_mode` and `set_mode`.\n\n"
        f"{flag} Use `set_modes` for those. If that leaves both on, the mode is combined. "
        f"If it leaves neither on, the mode is unset."
    )


def render_body(modules: list[Module] | None = None) -> str:
    catalog = load_modules() if modules is None else modules
    pair = combined_modules(catalog)
    core = (REPO / "core" / "rules.md").read_text(encoding="utf-8")
    choices = ", ".join(item.label for item in pair) + ", or both."
    names = " or ".join(f"`{item.name}`" for item in pair)
    lesson_mode = (
        f"Call `start_lesson` when a lesson starts. The lesson mode is {names}, "
        "even when both subjects are on. Pick the subject the lesson was about."
    )
    replacements = {
        "<!-- include:guards -->": _include("guards", catalog),
        "<!-- include:bootstrap -->": _include("bootstrap", catalog),
        "<!-- include:lessons -->": _include("lessons", catalog),
        "<!-- include:drills -->": _include("drills", catalog),
        "<!-- modes -->": render_modes(catalog),
        "<!-- lesson-mode -->": lesson_mode,
        "<!-- module-choices -->": choices,
    }
    for marker, text in replacements.items():
        core = core.replace(marker, text)
    if "<!--" in core:
        raise SystemExit("unreplaced marker in core/rules.md")
    return core.strip() + "\n"


def render_skill() -> str:
    return FRONTMATTER.rstrip() + "\n\n" + render_body()


def render_prompt() -> str:
    return PROMPT_HEADER.rstrip() + "\n\n" + render_body()


def main(argv: list[str]) -> int:
    check = "--check" in argv
    skill_path = REPO / "SKILL.md"
    prompt_path = REPO / "prompts" / "system-prompt.md"
    skill = render_skill()
    prompt = render_prompt()
    if check:
        stale = []
        if skill_path.read_text(encoding="utf-8") != skill:
            stale.append(str(skill_path.relative_to(REPO)))
        if prompt_path.read_text(encoding="utf-8") != prompt:
            stale.append(str(prompt_path.relative_to(REPO)))
        if stale:
            print("generated tutor docs are stale:", ", ".join(stale), file=sys.stderr)
            print("run: python scripts/build_tutor_docs.py", file=sys.stderr)
            return 1
        print("tutor docs are up to date")
        return 0
    skill_path.write_text(skill, encoding="utf-8")
    prompt_path.write_text(prompt, encoding="utf-8")
    print(f"wrote {skill_path.relative_to(REPO)} and {prompt_path.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
