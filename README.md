# dont-do-it-for-me

A tutor kit for Neovim and git. Point a chatbot at it and it teaches the step instead of doing the step for you. Doing it for you is a choice, not what happens when you hit enter.

It is for people who already use a chatbot while they work, and who are not git experts. Everyday commits are familiar. `git reset --hard`, rebase, and force-push are not. The author is in that group.

The plan, the guard, and what is not in v1 yet are in [ROADMAP.md](ROADMAP.md).

## Windows

Native Windows is out of scope for v1. There is no PowerShell setup and no Git for Windows path.

If you are on Windows, install WSL and use Ubuntu: [Install WSL](https://learn.microsoft.com/en-us/windows/wsl/install), or run `wsl --install` in Windows Terminal, restart, and open Ubuntu. Then follow the Linux steps inside WSL.

Neovim in WSL does not share the Windows clipboard until you say so. `clip.exe` can send text to the Windows clipboard. `win32yank` can copy and paste. The bootstrap does not write either into your config. Ask the tutor to teach those lines when you want them.

## Three ways to use it

### 1. Paste a system prompt

For ChatGPT, Claude, or any chatbot with a system box. Copy [prompts/system-prompt.md](prompts/system-prompt.md) in as the system message. This path is enough for the git guard. It does not remember you after the chat ends.

These steps are written so you can try them. They have not been verified on each product yet. Cursor, Claude, and ChatGPT are the clients worth testing. Everywhere else is best effort.

### 2. Install the skill

Copy [SKILL.md](SKILL.md) to a skills folder the agent reads, as `dont-do-it-for-me/SKILL.md`. In Cursor that is often `~/.cursor/skills/dont-do-it-for-me/SKILL.md`, or `.cursor/skills/dont-do-it-for-me/SKILL.md` in a project. Same behavior as the prompt, loaded when the chat is about Neovim, git, or a destructive git command.

### 3. Optional memory server

A small local program that remembers skill level, goal, setup path, lesson times, and how often a lesson was offered. Estimates can move toward how long lessons actually take. Details, install, and run steps are in [mcp/README.md](mcp/README.md).

```bash
python -m pip install -e "./mcp[dev]"
```

The server speaks on stdin and stdout. Do not expose it on a network port. The tutor still works if you never start it.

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
- Install the latest stable Neovim from the official release, under `~/.local`, after checking the published sha256. A newer Neovim already on `PATH` is left alone. The system package is not deleted.
- If `~/.config/nvim` has no files, clone [kickstart.nvim](https://github.com/nvim-lua/kickstart.nvim). It is one commented `init.lua`, which is why it is the default. The first `nvim` launch downloads plugins.
- If a Neovim config is already there, copy it to a timestamped backup and leave the original alone. Kickstart is not installed over it. AstroNvim, LazyVim, and a custom config all count.
- Set git defaults only when they are unset: ask for `user.name` and `user.email` on a terminal, `init.defaultBranch` `main`, and `pull.ff` `only` (a pull that is not a fast-forward stops). Nothing is invented. Existing values are not replaced.

Other flags:

- `--plain` — Neovim and git defaults only. No kickstart. This is the start of the "teach me by hand" path.
- `--dry-run` — print the plan. Write nothing.
- `--help` — the short usage text.

Backups go in `~/.local/share/dont-do-it-for-me/backups/`, one copy per distinct contents, with a timestamp in the name. To put one back, move your current config aside and copy the backup into its place. The script will not do that for you, because a restore would overwrite whatever is there now.

The script does not edit your shell startup files. If `~/.local/bin` is not on `PATH`, it prints the one line to add.

## How the modes work

Neovim mode and git mode are switches. The tutor teaches the tool you are stuck in, not both in the same lesson.

On the first chat it asks where you are (basic through expert) and what you want (basics, everyday use, or expert). If you are unsure, it assumes intermediate and everyday use. Calling yourself an expert does not turn the git guard off.

Before a step that is worth learning, it offers three choices, with a time on the first two:

- **Do it for me** — it does the step, then tells you what changed.
- **Teach me** — you pick quick (about 5 minutes), standard (about 15), or a deep dive (30 or more) before skill and pace are applied. You type the commands. On a standard or deep lesson it asks what you ran. It cannot see your editor.
- **Not now** — it does the task and skips the lesson.

Those minute counts are the intermediate starting points. Basic lessons run longer, expert lessons shorter. After two finished lessons in that mode, the optional server moves the numbers toward how long they actually took. Without the server, the chat keeps a small progress card and a new chat forgets it.

It will not offer a lesson on every command. The cap is 2 lesson offers in 12 hours, and the same task is not offered again for 7 days. **Not now** counts. The cap never applies to the git guard.

## The git guard

Always on. Neovim mode, git mode, teach me, do it for me, a hurry, not now, and "I am an expert" all still stop.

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
- The script will not pipe a remote installer into a shell. Neovim comes from the official release and is checked against the published sha256.
- The memory file stays on the machine. See below.
- Re-running the script is safe. An unchanged config does not get a second identical backup. Kickstart is not pulled over your edits.

## Privacy

The optional server stores one SQLite file at `~/.local/share/dont-do-it-for-me/learner.sqlite` (or under `XDG_DATA_HOME`). It contains skill level, goal, setup path, which modes are on, lesson minute counts, and when a lesson was offered. It does not contain your name, your email, or an account. Nothing is sent off the machine. Delete that file to wipe progress. Backups of your Neovim and git config live next to it, under `backups/`, and those copies can contain whatever was already in your config.

## Layout

| Path | What it is |
| --- | --- |
| `SKILL.md` | Tutor rules for an agent that loads skills |
| `prompts/system-prompt.md` | The same rules, to paste into a chatbot |
| `mcp/` | Optional local memory server and its tests |
| `scripts/bootstrap-linux.sh` | Linux and WSL setup |
| `scripts/bootstrap-wsl.sh` | Checks you are in WSL, then runs the Linux setup |
| `scripts/bootstrap-macos.sh` | macOS setup |
| `ROADMAP.md` | Product plan, guard, and what is still open |

## Development

```bash
python -m pip install -e "./mcp[dev]"
python -m pytest mcp/tests -q
shellcheck -x scripts/*.sh scripts/lib/*.sh scripts/tests/*.sh
bash scripts/tests/bootstrap_test.sh
```

CI runs those three. The bootstrap tests use a fake home directory. They do not touch your real config. macOS and a real WSL install are not executed in CI.

## License

MIT. See [LICENSE](LICENSE).
