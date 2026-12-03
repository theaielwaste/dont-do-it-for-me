# Modules

Each directory here is one topic. `_template/` is the skeleton, not a module. The fields are in [SPEC.md](SPEC.md). The shared rules are in `core/rules.md`.

## Built

These have a lesson ladder, a drill, and guards where a command can destroy something.

| Module | What it covers |
| --- | --- |
| [neovim](neovim/) | Motions, editing, and a backup-first setup |
| [git](git/) | Everyday git, and the always-on git guard |
| [shell](shell/) | bash, zsh, fish, and WSL. Guards `rm -rf`, `chmod -R`, `dd`, overwriting redirects, and `curl \| sh` |
| [powershell](powershell/) | Cmdlets, objects, profiles, execution policy, and the registry. Guards `Remove-Item -Recurse -Force`, registry writes, and `Set-ExecutionPolicy` |
| [python](python/) | Syntax through venvs, files, and a small script. Guards system `pip` and deletes in scripts |
| [lua](lua/) | Lua, then `init.lua`, `vim.opt`, and keymaps. Motions stay in neovim |

## Scaffold, contributions welcome

These are outlines. The lessons are TODO lines. Do not teach from them as if the steps were written. How to finish one is in [CONTRIBUTING.md](../CONTRIBUTING.md).

| Module | Note |
| --- | --- |
| [applescript](applescript/) | macOS AppleScript |
| [javascript](javascript/) | JavaScript. TypeScript is a track inside this module |
| [sql](sql/) | SQL queries |
| [java](java/) | Java |
| [csharp](csharp/) | C# |
| [html-css](html-css/) | HTML and CSS |
| [rust](rust/) | Rust |
| [swift](swift/) | Swift. Objective-C is the legacy track inside this module |
| [autohotkey](autohotkey/) | AutoHotkey |
| [dart](dart/) | Dart |
| [kotlin](kotlin/) | Kotlin |
