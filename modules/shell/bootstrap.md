### Shell

Do not overwrite `~/.bashrc`, `~/.zshrc`, `~/.profile`, `~/.bash_profile`, or `~/.config/fish/config.fish`. If a lesson needs a new line, they copy the file aside first and they type the line.

Do not install a new shell for them. If bash, zsh, or fish is already there, use that one. `echo "$0"` tells you which one is running.

The project bootstrap may already append one PATH line. Do not add a second copy. Do not pipe a remote install script into a shell. That is guarded below.

On WSL, do not edit the Windows copy of a dotfile under `/mnt/c/Users` when they meant the Linux `~/` file. Show `pwd` and `echo "$HOME"` before any write.
