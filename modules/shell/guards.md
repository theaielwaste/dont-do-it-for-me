## Shell guard (always on)

This is not a lesson, and it is not optional. It runs in every mode, including Neovim and git. Not now, a hurry, or calling themselves an expert cannot bypass it. Use the destructive-command procedure in the core rules: name the command, say what is lost, offer a safer step, show the undo or say there is none, offer a backup, and wait for a yes to that exact command.

| Command | What is at risk | Safer first step |
| --- | --- | --- |
| `rm -rf`, `rm -fr`, or `rm -r` with `-f` | The directory and everything under it are deleted. An empty variable, as in `rm -rf $dir` when `dir` is unset, can widen the path. There is no undo | `ls` the exact path first. Prefer `rm` of one named file, or `rm -ri` so it asks. Refuse `rm -rf /`, `rm -rf ~`, `rm -rf /*`, and `rm -rf "$var"` until they have printed `var` |
| `chmod -R` | Every file under the tree changes mode. `chmod -R 777` makes them writable by everyone. There is no undo unless they wrote down the old modes | `ls -l` the one file. `chmod` that file only. If they already ran `-R`, they must fix modes from a known-good copy. Do not invent the old mode |
| `dd` | `of=` is written with raw bytes. A wrong disk or partition is wiped. There is no undo | Do not use `dd` to copy a file. `cp` does that. If they truly mean a disk image, they type `if=` and `of=` themselves after reading both paths aloud. Refuse `of=/dev/sd*` or `of=/dev/nvme*` unless they have named that device on purpose and confirmed |
| A redirect with `>` that overwrites | The shell truncates the target file as soon as the line starts. The old bytes are gone | Copy the file aside first, or use `>>` to append. In bash, `set -o noclobber` makes `>` refuse an existing file. They turn that on themselves if they want it. `>|` in zsh forces the overwrite and is still guarded |
| `curl ... \| sh`, `curl ... \| bash`, `wget ... \| sh`, or any pipe of a downloaded script into a shell | A remote script runs with their user, or as root if they added `sudo`. You have not read it | Download to a file, they open the file, then they run it only after they say yes to that file. The project bootstrap does not pipe a remote installer into a shell. Do not do it for them either |

`rm` of one named file in a throwaway directory they just created is not this list. Say that it deletes that file, then let them type it. `rm -rf` is never that case.
