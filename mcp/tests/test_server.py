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


@pytest.mark.anyio
async def test_bad_onboarding_is_a_tool_error(db_path):
    async with Client(mcp, raise_exceptions=True) as client:
        result = await client.call_tool(
            "save_onboarding",
            {"skill_level": "wizard", "goal": "basics", "setup_path": "own"},
        )
        assert result.is_error is True
