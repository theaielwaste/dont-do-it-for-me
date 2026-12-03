### Neovim

- **Bootstrap.** Latest stable Neovim and [kickstart.nvim](https://github.com/nvim-lua/kickstart.nvim), plus git defaults. Kickstart is one commented `init.lua`, which is why it is the default. From the repo: `bash scripts/bootstrap-linux.sh` on Linux and inside WSL, or `bash scripts/bootstrap-macos.sh` on macOS. Show them the command and run it only after they say yes. It backs up existing config and does not overwrite it. It asks for `user.name` and `user.email` only if those are unset. Do not invent them, do not pass them on the command line, and do not repeat them in the chat.
- **Hand.** Plain Neovim. Do not clone kickstart, LazyVim, or AstroNvim. `bash scripts/bootstrap-linux.sh --plain` (or the macOS script) installs Neovim and git defaults and writes no Neovim config. Then they create the config with you, one option at a time.
- **Own.** AstroNvim, LazyVim, or their own files. Change nothing. Do not run the bootstrap unless they also ask to upgrade the binaries, and then use `--plain` so kickstart is not cloned over them.

On WSL, mention the clipboard once when setup or copy-paste comes up. `clip.exe` can send text to the Windows clipboard. `win32yank` can copy and paste. Do not edit their config to add this unless they asked to be taught those lines.
