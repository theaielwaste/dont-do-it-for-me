<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand/ddifm-lockup-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/brand/ddifm-lockup.svg">
    <img alt="dont-do-it-for-me" src="assets/brand/ddifm-lockup.svg" width="720">
  </picture>
</p>

# dont-do-it-for-me

A tutor framework for any chatbot that teaches you instead of doing it for you. Neovim and git are the first modules. Doing it for you is a choice, not what happens when you hit enter.

[Website](https://ddifm.io) · [Author's site](https://theaielwaste.io)

![Terminal chat: the tutor hints at delete-inner-word instead of handing over the command](assets/demo/ddifm-demo.gif)

It is for people who already use a chatbot while they work, and who are not git experts. Everyday commits are familiar. `git reset --hard`, rebase, and force-push are not. The author is in that group.

The plan, the guard, and what is not in v1 yet are in [ROADMAP.md](ROADMAP.md).

## Modules

Built, with lessons: Neovim, git, the shell (bash, zsh, fish, and WSL), PowerShell, Python, and Lua.

Scaffold, contributions welcome: AppleScript, JavaScript (TypeScript is in that module), SQL, Java, C#, HTML and CSS, Rust, Swift (Objective-C is the legacy track in that module), AutoHotkey, Dart, and Kotlin.

The list and the file each one needs are in [modules/README.md](modules/README.md).

## Windows

Native Windows is out of scope for v1. There is no PowerShell setup and no Git for Windows path.

If you are on Windows, install WSL and use Ubuntu: [Install WSL](https://learn.microsoft.com/en-us/windows/wsl/install), or run `wsl --install` in Windows Terminal, restart, and open Ubuntu. Then follow the Linux steps inside WSL.

Neovim in WSL does not share the Windows clipboard until you say so. `clip.exe` can send text to the Windows clipboard. `win32yank` can copy and paste. The bootstrap does not write either into your config. Ask the tutor to teach those lines when you want them.

## Three ways to use it

### 1. Paste a system prompt

For ChatGPT, Claude, or any chatbot with a system box. Copy [prompts/system-prompt.md](prompts/system-prompt.md) in as the system message. This path is enough for the git guard. If the chatbot can write files, it can remember you in the local progress file described below. If it cannot, paste the progress card at the start of a new chat.

These steps are written so you can try them. They have not been verified on each product yet. Cursor, Claude, and ChatGPT are the clients worth testing. Everywhere else is best effort.

### 2. Install the skill

Copy [SKILL.md](SKILL.md) to a skills folder the agent reads, as `dont-do-it-for-me/SKILL.md`. In Cursor that is often `~/.cursor/skills/dont-do-it-for-me/SKILL.md`, or `.cursor/skills/dont-do-it-for-me/SKILL.md` in a project. Same behavior as the prompt, loaded when the chat is about Neovim, git, or a destructive git command.

### 3. Optional memory server

A small local program that remembers skill level, goal, setup path, the current mode, lesson times, and how often a lesson was offered. It keeps the same progress file in step with a SQLite file. Estimates can move toward how long lessons actually take. Details, install, and run steps are in [mcp/README.md](mcp/README.md).

```bash
python -m pip install -e "./mcp[dev]"
```

The server speaks on stdin and stdout. Do not expose it on a network port. The tutor still works if you never start it.

## Set it up once

You do not have to paste the prompt at the start of every chat. Put the instructions where the product keeps them.

- **ChatGPT.** Put [prompts/system-prompt.md](prompts/system-prompt.md) in a custom GPT's instructions, or in a Project's instructions.
- **Claude.** Put that same text in a Project's instructions, or add [SKILL.md](SKILL.md) as a skill.
- **Gemini.** Put the prompt in a Gem's instructions.
- **Claude Desktop, Cursor, and VS Code.** These can also run the optional MCP server on your machine, so the tutor can read and update your progress file. The server setup is in [mcp/README.md](mcp/README.md).

That server is a program on your computer. A web chatbot cannot connect to it yet. ChatGPT, Claude, and Gemini on the web still use the saved instructions. If that chat can read and write files, it uses the progress file. If it cannot, paste the progress card when you start.

## Bootstrap Neovim and git

Linux, including WSL:

```bash
bash scripts/bootstrap-linux.sh
```

Inside WSL you can also run `bash scripts/bootstrap-wsl.sh`. It checks that you are in WSL, then does the same Linux setup. It is not a Windows installer.

macOS:

```bash
bash scripts/bootstrap-macos.sh
```

What the default does:

- If Git is older than 2.43, install a newer one with the system package manager. On Ubuntu, that can mean the git-core PPA. A Git that is already new enough is left alone.
- Install Neovim 0.12 or newer from the official release, under `~/.local`, after checking the published sha256. kickstart.nvim on master uses `vim.pack` and needs that version. An older `nvim` on `PATH`, including Ubuntu's apt 0.11.x package, is not left in front of the new binary. If the apt package is older than 0.12, the script asks before `sudo apt-get purge -y neovim`, because `/usr/bin/nvim` shadows `~/.local/bin/nvim` when it comes first. A non-interactive run prints the warning and does not remove the package unless `DDIFM_PURGE_APT_NEOVIM=yes`.
- On Linux and WSL, install the `tree-sitter` CLI from the official GitHub release (`tree-sitter-linux-x64.gz` or `tree-sitter-linux-arm64.gz`) into `~/.local/bin`, or into `/usr/local/bin` when the script runs as root, after checking the published sha256. On macOS, install it with `brew install tree-sitter`. nvim-treesitter builds parsers by running that command.
- Install a C compiler, `make`, `unzip`, `ripgrep` (`rg`), and `fd` when they are missing. On Debian and Ubuntu the `fd` package is `fd-find` and the binary is `fdfind`; the script links `~/.local/bin/fd`.
- If `~/.config/nvim` has no files, clone [kickstart.nvim](https://github.com/nvim-lua/kickstart.nvim). It is one commented `init.lua`, which is why it is the default. The first `nvim` launch downloads plugins.
- If a Neovim config is already there, copy it to a timestamped backup and leave the original alone. Kickstart is not installed over it. AstroNvim, LazyVim, and a custom config all count.
- Set git defaults only when they are unset: ask for `user.name` and `user.email` on a terminal, `init.defaultBranch` `main`, and `pull.ff` `only` (a pull that is not a fast-forward stops). Nothing is invented. Existing values are not replaced.

Other flags:

- `--plain` — Neovim and git defaults only. No kickstart. This is the start of the "teach me by hand" path.
- `--dry-run` — print the plan. Write nothing.
- `--help` — the short usage text.

Backups go in `~/.local/share/dont-do-it-for-me/backups/`, one copy per distinct contents, with a timestamp in the name. To put one back, move your current config aside and copy the backup into its place. The script will not do that for you, because a restore would overwrite whatever is there now.

The script reads your login shell from `getent passwd`, then `$SHELL`, and appends one PATH line to `~/.zshrc`, `~/.bashrc`, or the fish config. It does not tell zsh to read `~/.bashrc`. Running it again does not add a second copy of that line.

At the end it checks `nvim --version` (0.12 or newer), `tree-sitter --version`, the build tools, and that PATH line, and prints a pass/fail summary. A `FAIL` line includes a short fix. `--plain` still checks Neovim and the PATH line, and skips the kickstart tools.

## Troubleshooting

These three show up on a fresh kickstart.nvim install, including Ubuntu 26.04 on WSL. The bootstrap checks for them and prints a fix when one is still true.

### `Invalid 'event': 'PackChanged'`

kickstart.nvim on master uses `vim.pack`. That needs Neovim 0.12 or newer. Ubuntu's apt package is often 0.11.x. If that older `nvim` is the first one on `PATH`, the editor dies on startup with `Invalid 'event': 'PackChanged'`.

Run the bootstrap again. It installs the official Neovim 0.12+ build under `~/.local` and puts `~/.local/bin` first in the login shell's startup file. If apt's `neovim` package is still older than 0.12, the script asks before `sudo apt-get purge -y neovim`. Purging is what stops `/usr/bin/nvim` from shadowing the new binary in a program that does not read that startup file. Check with `nvim --version`. Without a terminal, the script only prints the warning. `DDIFM_PURGE_APT_NEOVIM=yes` purges without a prompt.

### `Error during "tree-sitter build": ENOENT 'tree-sitter'`

nvim-treesitter on main runs the `tree-sitter` command to build parsers. A C compiler alone does not provide that command. The first plugin sync then fails with `Error during "tree-sitter build": ENOENT 'tree-sitter'`.

On Linux and WSL the bootstrap installs the official release binary, `tree-sitter-linux-x64.gz` or `tree-sitter-linux-arm64.gz`, into `~/.local/bin` (or `/usr/local/bin` as root) after the sha256 check. On macOS it runs `brew install tree-sitter`. It also installs a C compiler, `make`, `unzip`, `ripgrep` (`rg`), and `fd`. Check with `tree-sitter --version`.

### PATH landed in `~/.bashrc` but the shell is zsh

The bootstrap asks `getent` for the login shell, then `$SHELL`, and writes one PATH line to `~/.zshrc`, `~/.bashrc`, or `~/.config/fish/config.fish`. It does not source `~/.bashrc` from zsh. If a previous attempt edited the wrong file, put this in `~/.zshrc` and open a new terminal:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

For fish, the line is `fish_add_path --prepend "$HOME/.local/bin"`.

## Commands

| Command | What it does |
| --- | --- |
| `/mode` | Show the current mode in one line. |
| `/mode nvim` | Switch to Neovim only. Git turns off. |
| `/mode git` | Switch to git only. Neovim turns off. |
| `/mode both` | Turn Neovim and git on together. Same as `/mode nvim+git`, `/mode git+nvim`, and `/mode all`. |
| `/practice` | Ask for one short drill, chosen from your progress. |

Every reply starts with a tag: `[nvim]`, `[git]`, `[nvim+git]` when both are on, or `[mode?]` when neither is on.

`/mode` answers with one of these: `You're in Neovim mode.` `You're in git mode.` `You're in Neovim and git mode.` `Mode is not set. Neovim, git, or both?`

Saying "neovim mode on" or "git mode off" still flips that one flag and leaves the other as it is.

Progress lives at `~/.local/share/dont-do-it-for-me/progress.md`. If `XDG_DATA_HOME` is set, the file is `$XDG_DATA_HOME/dont-do-it-for-me/progress.md`. `DDIFM_PROGRESS` overrides the path.

## How the modes work

Neovim and git can be on at the same time. When both are on, the tutor teaches whichever your question is about, and the git guard still warns before a destructive command and shows the undo. If neither is on, the tag is `[mode?]` and the tutor asks, `Mode is not set. Neovim, git, or both?`, instead of guessing.

`/mode nvim` and `/mode git` switch to that one subject and turn the other off. `/mode both` turns both on. "neovim mode on" and "git mode off" still change one flag.

If you sit down with nothing in particular, or you type `/practice`, the tutor gives you one short drill from your progress file. It names the goal and the commands, then asks once how you want to tackle it: examples first, hints as you go, or on your own. Your usual choice is saved on the progress file as `preference` and suggested next time. You can still pick a different one, or switch by saying so. You type it. The tutor does not do the drill for you. After examples or hints, you can try the same goal again with no hints. If the file does not show `hjkl`, `gg` and `G`, or yank, paste, and the clipboard, a Neovim drill covers those first, including copying text out of Neovim on WSL. For Neovim it writes a tiny practice text. For git it tells you to make a throwaway repo with `mktemp -d` and `git init`, not your real project. If it is unsure which subject, it offers 2 or 3 choices. When you finish, that lesson is saved in the progress file.

On the first chat it asks where you are (basic through expert) and what you want (basics, everyday use, or expert). If you are unsure, it assumes intermediate and everyday use. Calling yourself an expert does not turn the git guard off.

Before a step that is worth learning, it offers three choices, with a time on the first two:

- **Do it for me** — it does the step, then tells you what changed.
- **Teach me** — you pick quick (about 5 minutes), standard (about 15), or a deep dive (30 or more) before skill and pace are applied. It names the goal and the commands, then asks once: examples first, hints as you go, or on your own. You type the commands. After examples or hints you can try once more with no hints. On a standard or deep lesson it asks what you ran. It cannot see your editor.
- **Not now** — it does the task and skips the lesson.

Those minute counts are the intermediate starting points. Basic lessons run longer, expert lessons shorter. After two finished lessons in that mode, the estimates can move toward how long they actually took.

It will not offer a lesson on every command. The cap is 2 lesson offers in 12 hours, and the same task is not offered again for 7 days. **Not now** counts. The cap never applies to the git guard.

## Progress file

Progress lives in a plain file on your machine: `~/.local/share/dont-do-it-for-me/progress.md`. If `XDG_DATA_HOME` is set, the file is `$XDG_DATA_HOME/dont-do-it-for-me/progress.md`. You can point `DDIFM_PROGRESS` at another path. The file holds skill, goal, setup, the current mode, lesson times, when a lesson was offered, and the usual way you tackle a drill (`preference`: examples, hints, or own). It does not hold your name or email.

If the chatbot can read and write files, it should load this file at the start of a chat and update it as you go. If it cannot, paste the card from the last chat, and save the updated card when you are done. The optional server also writes this file, next to its SQLite file. Delete the file (and `learner.sqlite`, if you use the server) to reset progress.

## The git guard

Always on. Neovim mode, git mode, both together, teach me, do it for me, a practice drill, a hurry, not now, and "I am an expert" all still stop.

Before a guarded command it names the command, says what you will lose, offers a safer alternative, shows the exact undo or says there is none, offers a backup branch or stash first, and waits for an explicit yes. A vague "ok" is not a yes. Without that yes it does not run the command and does not hand it to you as "run this".

| Command | What is at risk | Safer first step |
| --- | --- | --- |
| `git reset --hard`, and checkout or restore that throws away uncommitted edits | Those edits have no reliable undo | Stash, or commit them on a backup branch |
| `git clean -f`, `-fd`, or `-fdx` | Untracked files are deleted. `-x` also deletes ignored files | `git clean -ndx`, then read every path |
| `git push --force` | Published history can be overwritten | A new commit or `git revert`. `--force-with-lease` only after a backup, and lease is still guarded |
| `git push --force-with-lease` | Still replaces remote commits other people may have pulled | A new commit, revert, or a new branch |
| `git rebase` or `git commit --amend` of commits already pushed | Other people who pulled are left with the old ids | `git revert`, or rewrite only commits that are not pushed |
| `git branch -D` | Commits that exist only on that branch are easy to lose | `git branch -d`, and keep a backup ref |
| `git stash drop` or `git stash clear` | Stashed work is often unrecoverable | Show the stash, or turn it into a branch first |
| `git push --delete`, deleting a tag, `git push --mirror`, `git filter-branch`, `git filter-repo` | Shared refs or the whole history | A backup ref or a second clone. Prefer revert when that is enough |

`git status`, a normal commit, and a normal push are not on this list.

## Safety

- Existing Neovim and git config is copied aside and not overwritten.
- Git identity is asked for, only if unset, only on a terminal. It is not stored in this repo and not printed in the log.
- The script will not pipe a remote installer into a shell. Neovim and, on Linux and WSL, the tree-sitter CLI come from the official GitHub releases and are checked against the published sha256. macOS installs the tree-sitter CLI with Homebrew.
- The memory file stays on the machine. See below.
- Re-running the script is safe. An unchanged config does not get a second identical backup. Kickstart is not pulled over your edits.

## Privacy

Progress is stored on the machine, under `~/.local/share/dont-do-it-for-me/` (or under `XDG_DATA_HOME`). `progress.md` is the readable file. The optional server also keeps `learner.sqlite` and keeps the two in step. They contain skill level, goal, setup path, the current mode, which modes are on, lesson minute counts, when a lesson was offered, and the tackle preference (examples, hints, or own). They do not contain your name, your email, or an account. Nothing is sent off the machine. Delete those files to wipe progress. Backups of your Neovim and git config live next to them, under `backups/`, and those copies can contain whatever was already in your config.

## Layout

| Path | What it is |
| --- | --- |
| `assets/brand/` | Logo lockup, icon, social image, and the script that draws them |
| `core/rules.md` | Shared tutor rules. No topic's command list lives here |
| `modules/` | Topic modules. Built ones have lessons. Scaffolds are outlines. See [modules/README.md](modules/README.md) |
| `SKILL.md` | Generated tutor rules, for an agent that loads skills |
| `prompts/system-prompt.md` | The same rules, generated, to paste into a chatbot |
| `scripts/build_tutor_docs.py` | Rebuilds those two files from core and the modules |
| `CONTRIBUTING.md` | How to add a topic module |
| `mcp/` | Optional local memory server, progress file helpers, and tests |
| `scripts/bootstrap-linux.sh` | Linux and WSL setup |
| `scripts/bootstrap-wsl.sh` | Checks you are in WSL, then runs the Linux setup |
| `scripts/bootstrap-macos.sh` | macOS setup |
| `ROADMAP.md` | Product plan, guard, and what is still open |

## Development

```bash
python -m pip install -e "./mcp[dev]"
python -m pytest mcp/tests -q
python scripts/build_tutor_docs.py --check
shellcheck -x scripts/*.sh scripts/lib/*.sh scripts/tests/*.sh
bash scripts/tests/bootstrap_test.sh
```

CI runs those. The doc check fails if `SKILL.md` or the system prompt drifted from core and the modules. The bootstrap tests use a fake home directory. They do not touch your real config. macOS and a real WSL install are not executed in CI.

## The build journey

I write up building this as a journey series. The [project page](https://theaielwaste.io/projects/dont-do-it-for-me/) lists every post, so this file does not need a new link when another one comes out. The first post is [You pressed the j key too soon](https://theaielwaste.io/blog/you-pressed-the-j-key-too-soon/).

## License

MIT. See [LICENSE](LICENSE).
