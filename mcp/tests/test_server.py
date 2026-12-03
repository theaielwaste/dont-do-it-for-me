import json

import pytest
from mcp import Client

from dont_do_it_for_me.server import mcp


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "learner.sqlite"
    monkeypatch.setenv("DDIFM_DB", str(path))
    return path


def _payload(result):
    data = result.structured_content
    if isinstance(data, dict) and "result" in data and isinstance(data["result"], dict):
        inner = data["result"]
        if any(key in inner for key in ("guarded", "onboarded", "allowed", "lesson_id", "mode_tag", "known")):
            return inner
    if isinstance(data, dict) and any(
        key in data for key in ("guarded", "onboarded", "allowed", "lesson_id", "offer_id", "mode_tag", "known")
    ):
        return data
    text = result.content[0].text
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return {"text": text, "structured": data}
    return parsed


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_tools_include_profile_and_guard(db_path):
    async with Client(mcp, raise_exceptions=True) as client:
        listed = await client.list_tools()
        names = {tool.name for tool in listed.tools}
        assert "get_learner" in names
        assert "review_git_command" in names
        assert "save_onboarding" in names
        assert "get_mode" in names
        assert "set_mode" in names
        assert "set_preference" in names


@pytest.mark.anyio
async def test_onboarding_and_guard_round_trip(db_path):
    async with Client(mcp, raise_exceptions=True) as client:
        saved = await client.call_tool(
            "save_onboarding",
            {"skill_level": "basic", "goal": "basics", "setup_path": "bootstrap"},
        )
        profile = _payload(saved)
        assert profile["onboarded"] is True
        assert profile["skill_level"] == "basic"
        reviewed = await client.call_tool("review_git_command", {"command": "git reset --hard"})
        guard = _payload(reviewed)
        assert guard["guarded"] is True
        safe = await client.call_tool("review_git_command", {"command": "git status"})
        assert _payload(safe)["guarded"] is False


@pytest.mark.anyio
async def test_mode_tools_switch_and_report(db_path):
    async with Client(mcp, raise_exceptions=True) as client:
        unset = _payload(await client.call_tool("get_mode", {}))
        assert unset["known"] is False
        assert unset["mode_tag"] == "[mode?]"
        await client.call_tool(
            "save_onboarding",
            {"skill_level": "intermediate", "goal": "everyday", "setup_path": "own"},
        )
        switched = _payload(await client.call_tool("set_mode", {"mode": "nvim"}))
        assert switched["current_mode"] == "nvim"
        assert switched["mode_tag"] == "[nvim]"
        reported = _payload(await client.call_tool("get_mode", {}))
        assert reported["message"] == "You're in Neovim mode."
        both = _payload(await client.call_tool("set_mode", {"mode": "both"}))
        assert both["current_mode"] == "both"
        assert both["mode_tag"] == "[nvim+git]"
        assert both["message"] == "You're in Neovim and git mode."
        assert both["neovim_mode"] is True
        assert both["git_mode"] is True
        alias = _payload(await client.call_tool("set_mode", {"mode": "git+nvim"}))
        assert alias["current_mode"] == "both"
        only = _payload(await client.call_tool("set_mode", {"mode": "git"}))
        assert only["current_mode"] == "git"
        assert only["neovim_mode"] is False
        assert only["git_mode"] is True


@pytest.mark.anyio
async def test_set_preference_is_saved_on_the_card(db_path):
    async with Client(mcp, raise_exceptions=True) as client:
        await client.call_tool(
            "save_onboarding",
            {"skill_level": "basic", "goal": "basics", "setup_path": "hand"},
        )
        saved = _payload(await client.call_tool("set_preference", {"preference": "examples"}))
        assert saved["preference"] == "examples"
        progress = (db_path.parent / "progress.md").read_text(encoding="utf-8")
        assert "preference: examples" in progress
        again = _payload(await client.call_tool("get_learner", {}))
        assert again["preference"] == "examples"


@pytest.mark.anyio
async def test_practice_lesson_is_stored(db_path):
    async with Client(mcp, raise_exceptions=True) as client:
        await client.call_tool(
            "save_onboarding",
            {"skill_level": "intermediate", "goal": "everyday", "setup_path": "hand"},
        )
        await client.call_tool("set_mode", {"mode": "nvim"})
        started = _payload(
            await client.call_tool(
                "start_lesson",
                {"topic": "delete a paragraph with dap", "mode": "neovim", "depth": "quick"},
            )
        )
        finished = _payload(
            await client.call_tool(
                "complete_lesson",
                {"lesson_id": started["lesson_id"], "actual_minutes": 5},
            )
        )
        assert finished["actual_minutes"] == 5
        learner = _payload(await client.call_tool("get_learner", {}))
        assert learner["recent_lessons"][0]["topic"] == "delete a paragraph with dap"
        assert learner["recent_lessons"][0]["completed"] is True
        progress = (db_path.parent / "progress.md").read_text(encoding="utf-8")
        assert "delete a paragraph with dap" in progress
        rejected = await client.call_tool(
            "start_lesson",
            {"topic": "both at once", "mode": "both", "depth": "quick"},
        )
        assert rejected.is_error is True


@pytest.mark.anyio
async def test_bad_onboarding_is_a_tool_error(db_path):
    async with Client(mcp, raise_exceptions=True) as client:
        result = await client.call_tool(
            "save_onboarding",
            {"skill_level": "wizard", "goal": "basics", "setup_path": "own"},
        )
        assert result.is_error is True
