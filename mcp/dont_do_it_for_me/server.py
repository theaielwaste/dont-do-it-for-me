"""stdio MCP server for the local learner file.

Teaching behavior lives in SKILL.md and prompts/system-prompt.md. This process
only stores profile and timings, and classifies git commands. It listens on
stdin and stdout. Do not expose it on a network port.
"""

from __future__ import annotations

import json
from typing import Literal

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from dont_do_it_for_me import __version__
from dont_do_it_for_me.git_safety import review_git_command as classify_git_command
from dont_do_it_for_me.store import Store

INSTRUCTIONS = """\
Local tutor memory for dont-do-it-for-me. The teaching rules and the git guard
live in the skill or system prompt. The guard is always on, at every skill
level, in Neovim mode, in git mode, and when both are on, including when the
person asked you to do it for them.
Before a command review_git_command marks guarded, stop. Say what will be lost,
the safer alternative, the undo, and offer a backup branch or stash. Wait for
an explicit yes to that exact command.
Windows is out of scope. Tell a Windows user to install WSL (Ubuntu) and work
inside it. Do not invent a name or an email. Do not invent how long a lesson
took. This file stays on the machine and stores skill, goal, setup path, modes,
lesson minutes, offer times, the current mode, and a tackle preference
(examples, hints, or own). A progress.md file is
kept next to the SQLite file. Do not guess the mode: call get_mode, and if
it is not set, ask Neovim, git, or both. Both on means teach whichever the
question is about. The git guard still runs, and it still shows the undo.
"""

mcp = MCPServer(
    "dont-do-it-for-me",
    instructions=INSTRUCTIONS,
    version=__version__,
)

SkillLevel = Literal["basic", "intermediate", "advanced", "expert"]
Goal = Literal["basics", "everyday", "expert"]
SetupPath = Literal["bootstrap", "hand", "own"]
ModeName = Literal["neovim", "git"]
TeachingMode = Literal["nvim", "neovim", "git", "both", "nvim+git", "git+nvim", "all"]
Depth = Literal["quick", "standard", "deep"]
OfferOutcome = Literal["teach", "do_it", "not_now"]
Preference = Literal["examples", "hints", "own"]


def _store() -> Store:
    return Store()


def _guard(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except ValueError as exc:
        raise ToolError(str(exc)) from exc


@mcp.tool()
def get_learner() -> dict:
    """Return the local learner profile, modes, tackle preference, offer count, and recent lessons."""
    return _guard(_store().get_profile)


@mcp.tool()
def save_onboarding(skill_level: SkillLevel, goal: Goal, setup_path: SetupPath) -> dict:
    """Save the onboarding quiz: current skill, goal, and setup path."""
    return _guard(_store().save_onboarding, skill_level, goal, setup_path)


@mcp.tool()
def set_setup_path(setup_path: SetupPath) -> dict:
    """Change the setup path after onboarding. Does not touch Neovim or git files."""
    return _guard(_store().set_setup_path, setup_path)


@mcp.tool()
def set_modes(neovim: bool, git: bool) -> dict:
    """Turn Neovim mode and git mode on or off. The git guard ignores these flags."""
    return _guard(lambda: _store().set_modes(neovim=neovim, git=git))


@mcp.tool()
def get_mode() -> dict:
    """Return the current teaching mode, the reply tag, and a one-line status."""
    return _guard(_store().get_mode)


@mcp.tool()
def set_mode(mode: TeachingMode) -> dict:
    """Switch to nvim, git, or both. nvim and git turn the other off. both, nvim+git, git+nvim, and all turn both on."""
    return _guard(_store().set_mode, mode)


@mcp.tool()
def set_preference(preference: Preference) -> dict:
    """Save how they usually tackle a drill or lesson: examples, hints, or own."""
    return _guard(_store().set_preference, preference)


@mcp.tool()
def lesson_estimates(mode: ModeName) -> dict:
    """Scaled time estimates for quick, standard, and deep lessons in one mode."""
    return _guard(_store().lesson_estimates, mode)


@mcp.tool()
def should_offer_lesson(task_key: str) -> dict:
    """Whether a lesson offer is still allowed for this task. Does not record one."""
    return _guard(_store().should_offer, task_key)


@mcp.tool()
def record_lesson_offer(task_key: str) -> dict:
    """Count a lesson offer when you show it. Fails if the cap or the task cooldown says no."""
    return _guard(_store().record_offer, task_key)


@mcp.tool()
def resolve_lesson_offer(offer_id: int, outcome: OfferOutcome) -> dict:
    """Record teach, do_it, or not_now for an offer you already counted."""
    return _guard(_store().resolve_offer, offer_id, outcome)


@mcp.tool()
def start_lesson(topic: str, mode: ModeName, depth: Depth) -> dict:
    """Open a lesson and store the estimate from the current profile and pace."""
    return _guard(_store().start_lesson, topic, mode, depth)


@mcp.tool()
def complete_lesson(lesson_id: int, actual_minutes: int) -> dict:
    """Store how long the learner said the lesson took. Do not invent this number."""
    return _guard(_store().complete_lesson, lesson_id, actual_minutes)


@mcp.tool()
def review_git_command(command: str) -> dict:
    """Classify a git command against the always-on guard. Does not run the command."""
    return classify_git_command(command)


@mcp.resource("learner://profile", mime_type="application/json")
def learner_profile() -> str:
    """Current learner profile as JSON. No name and no email."""
    return json.dumps(_store().get_profile(), indent=2)


@mcp.prompt()
def onboarding() -> str:
    """Quiz text for a first session. Windows users are sent to WSL, not native Windows."""
    return """\
Run the dont-do-it-for-me onboarding quiz before teaching.
If the person is on native Windows, stop and point them at WSL Ubuntu:
https://learn.microsoft.com/en-us/windows/wsl/install
Then use the Linux path inside WSL. Do not set up Git for Windows or a native Neovim.

Ask, in order:
1. Where are you right now? basic, intermediate, advanced, or expert.
   If they are unsure, record intermediate. That is the beginner-to-intermediate default.
2. What do you want? basics (stop getting stuck), everyday use, or expert.
   If they are unsure, record everyday.
3. Setup path:
   bootstrap (latest stable Neovim and kickstart.nvim, plus git defaults),
   hand (plain Neovim, no kickstart),
   or own (AstroNvim, LazyVim, or their own files — change nothing).
4. Which mode for today? Neovim, git, or both. Do not guess. If they have not
   chosen, leave the mode unset and ask.

A self-reported expert still gets the git guard. In combined mode, teach
whichever the question is about. The guard still names the command and shows
the undo.
Save the answers with save_onboarding, set_modes, and set_mode.
set_mode accepts nvim, git, or both (also nvim+git, git+nvim, and all).
nvim and git turn the other subject off. both turns both on.
Use get_mode or /mode to report the current mode. Start every reply with
[nvim], [git], [nvim+git], or [mode?] when neither subject is on.
Do not invent a name or an email.
"""


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
