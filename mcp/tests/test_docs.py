from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

REQUIRED = [
    "always on",
    "git reset --hard",
    "--force-with-lease",
    "git clean",
    "git stash drop",
    "git stash clear",
    "filter-branch",
    "git branch -D",
    "kickstart",
    "--plain",
    "pull.ff",
    "win32yank",
    "clip.exe",
    "https://learn.microsoft.com/en-us/windows/wsl/install",
    "12 hours",
    "not now",
    "Do it for me",
    "Teach me",
]


def _text(relative):
    return (REPO / relative).read_text(encoding="utf-8")


def test_tutor_docs_share_the_guard_setup_and_windows_rules():
    files = {
        "README.md": _text("README.md"),
        "SKILL.md": _text("SKILL.md"),
        "prompts/system-prompt.md": _text("prompts/system-prompt.md"),
        "ROADMAP.md": _text("ROADMAP.md"),
    }
    missing = []
    for name, text in files.items():
        folded = text.casefold()
        for phrase in REQUIRED:
            if phrase.casefold() not in folded:
                missing.append(f"{name} missing {phrase!r}")
    assert missing == []


def test_readme_troubleshooting_covers_fresh_kickstart_failures():
    readme = _text("README.md")
    for phrase in (
        "Invalid 'event': 'PackChanged'",
        'ENOENT \'tree-sitter\'',
        "tree-sitter-linux-x64.gz",
        "tree-sitter-linux-arm64.gz",
        "brew install tree-sitter",
        "~/.zshrc",
        "~/.bashrc",
        "fish",
        "0.12",
        "sudo apt-get purge -y neovim",
    ):
        assert phrase in readme, phrase


def test_readme_links_the_roadmap_and_marks_native_windows_out_of_scope():
    readme = _text("README.md")
    roadmap = _text("ROADMAP.md")
    assert "ROADMAP.md" in readme
    assert "native Windows" in roadmap
    assert "out of scope" in roadmap


def test_skill_and_prompt_share_mode_command_and_progress_file():
    skill = _text("SKILL.md")
    prompt = _text("prompts/system-prompt.md")
    readme = _text("README.md")
    for phrase in (
        "/mode",
        "/mode nvim",
        "/mode git",
        "/mode both",
        "/mode nvim+git",
        "/mode git+nvim",
        "/mode all",
        "[nvim]",
        "[git]",
        "[nvim+git]",
        "[mode?]",
        "You're in Neovim and git mode.",
        "Mode is not set. Neovim, git, or both?",
        "/practice",
        "mktemp -d",
        "git init",
        "progress.md",
        "XDG_DATA_HOME",
    ):
        assert phrase in skill, phrase
        assert phrase in prompt, phrase
        assert phrase in readme, phrase
    assert "## Commands" in readme
    assert "## Set it up once" in readme
    for phrase in (
        "custom GPT",
        "Project",
        "Gemini",
        "Gem",
        "Claude Desktop",
        "VS Code",
        "web chatbot",
    ):
        assert phrase in readme, phrase
    mcp = _text("mcp/README.md")
    assert "get_mode" in mcp
    assert "set_mode" in mcp
    assert "both" in mcp
    assert "progress.md" in mcp
