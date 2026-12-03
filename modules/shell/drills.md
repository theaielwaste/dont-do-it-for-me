For the shell, use a throwaway directory. Tell them to run `mktemp -d`, `cd` there, and `pwd`. Never run the drill in their home directory or a real project.

Show `mkdir notes` and stop. They type `mkdir` for a second directory, `touch` one file inside it, `ls` it, and `mv` the file. Then one pipe: they type `ls | head`.

If they are on WSL, the same drill stays on the Linux filesystem (`~/` or `/tmp`), not under `/mnt/c`, so a slow Windows drive and CR LF do not get in the way.

Do not do the drill for them. The shell guard still applies. `rm -rf`, `chmod -R`, `dd`, a `>` that truncates, and `curl | sh` stop first.
