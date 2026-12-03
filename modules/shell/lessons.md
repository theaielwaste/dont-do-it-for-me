### Shell lessons

Show one example. They type the next command. You do not type it for them, and you do not run a destructive command on their real files.

Ask which shell they are in before the first command: `echo "$0"` and, if it is there, `echo "$SHELL"`. bash, zsh, and fish are all this module. The notes below say when a line is only true for one of them.

A lesson is one of these, and only if the progress card does not already show it.

1. **Where you are.** `pwd` prints the working directory. `ls` lists names. `cd` changes directory. `cd -` in bash and zsh returns to the previous directory. fish uses `cd -` too, in current fish. They type `pwd`, then `ls`, then `cd` into a directory they can see and `pwd` again.
2. **Make and move, not delete.** `mkdir` makes a directory. `touch` makes an empty file. `cp` copies. `mv` renames or moves. Show `mkdir scratch` in a directory they choose. They type the next `mkdir`, then `touch`, then `mv`. Deleting is the guard below, not this lesson.
3. **Read a file.** `cat` prints a whole small file. `head` prints the start. `less` pages. They type `head` on a file they already have. Do not `cat` a huge file or a binary.
4. **Pipes.** A pipe `|` sends the output of one command into the next. Show `ls | head`. They type `ls | wc -l` if `wc` is installed, or `ls | head -n 3`. Nothing is written to a file yet.
5. **Find text.** `grep` searches. Show `grep -n "PATH" ~/.bashrc` only if that file exists, or pick a file they name. They type a `grep` for a word they choose. `find` walks directories: show `find . -name "*.md"`. They type a `find` with a different name. Quote the pattern so the shell does not expand it first.
6. **Permissions, one file.** `ls -l` shows the mode. `chmod` changes one file when they mean one file. Show `chmod u+x` on a scratch script they just made. They type a `chmod` on that same scratch file, not on a directory tree. `chmod -R` is guarded.
7. **Variables and PATH.** In bash and zsh, `name=value` sets a shell variable and `export name=value` puts it in the environment. `echo "$name"` prints it. In fish, `set -x name value` exports, and `set name value` does not. Show one export in their shell. They type an export of a throwaway name, then `echo` it, then start a new sentence without that name. PATH is a list of directories the shell searches. In bash and zsh it is colon-separated. In fish it is a list: `echo $PATH` and `fish_add_path`. They do not rewrite PATH until they can print the current value and say which directory they are adding.
8. **The config file for this shell.** bash interactive shells read `~/.bashrc`. A login bash may read `~/.bash_profile` or `~/.profile` instead, and those often source `~/.bashrc`. zsh interactive shells read `~/.zshrc`. fish reads `~/.config/fish/config.fish`. Show the path. They open it in their editor. Do not append a line for them. If they want a line, they type it, and they keep a copy of the file first.

### Per shell

- **bash.** POSIX-ish. `export`, `alias name='command'`, `source ~/.bashrc` to reload. Arrays are `arr=(a b)`.
- **zsh.** Same `export` and `alias` idea. `~/.zshrc` is the file you edit for interactive use. Arrays are `arr=(a b)` and `$arr[1]` is the first element, not the second.
- **fish.** Not bash. There is no `export`. Use `set -x`. Functions are saved with `funcsave` or as files under `~/.config/fish/functions/`. `source` works. Do not paste a bash `export` line into `config.fish` and expect it to work.

### WSL

This is still the shell module. Windows itself is not a shell lesson.

- **Paths.** A Linux path looks like `/home/you`. A Windows `C:` drive is `/mnt/c` inside WSL. `D:` is `/mnt/d`. Show `ls /mnt/c/Users` if that directory exists. They type `ls` on a folder they know is on `C:`.
- **`wslpath`.** `wslpath -w ~/somefile` prints the Windows form. `wslpath -u 'C:\Users\you'` prints the Linux form. Show one. They type the other direction on a path they choose.
- **Interop.** From WSL you can run `cmd.exe` and `powershell.exe`. From Windows, `wsl.exe` runs a Linux command. Show `cmd.exe /c echo hello` once. They type it. Do not let a Windows `nvim.exe` on `/mnt/c` hide the Linux `nvim` they meant. `which nvim` shows which one the shell found.
- **Line endings.** A file saved by Windows often has CR LF (`\r\n`). A shell script with CR in it fails with `$'\r': command not found`. Show `file somescript.sh` if `file` exists. They type it. Fixing is `sed` or their editor set to LF, and they do that on a copy, not by guessing.
- **Where config lives.** Inside Ubuntu on WSL the shell config is the Linux home: `~/.bashrc`, `~/.zshrc`, or `~/.config/fish/config.fish`. That is not the Windows user profile. A Windows Terminal settings file is separate and is not this lesson unless they ask.
