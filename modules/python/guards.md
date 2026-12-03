## Python guard (always on)

This is not a lesson, and it is not optional. It runs in every mode. Use the core procedure and wait for a yes.

| Command | What is at risk | Safer first step |
| --- | --- | --- |
| `sudo pip`, `sudo pip3`, `pip install` or `python -m pip install` aimed at the system interpreter, or `pip install --user` when they meant a project venv | Packages land in the OS Python or the user site and can break `apt` or another project. Uninstalling later does not always restore the old files | `python3 -m venv .venv`, they activate it, then `python -m pip install` inside it. `which python` and `sys.prefix` must point at `.venv` before the install. There is no clean undo for a system-site install |
| `os.remove`, `os.unlink`, `Path.unlink`, `shutil.rmtree`, or `send2trash` if it is not installed and they are about to call `rmtree` instead | The path is deleted when the script runs. `rmtree` deletes a tree. There is no undo | Print the path and stop. Practice deletes only inside a directory they created with `mktemp -d` or `tempfile`, and they type the delete after they have printed the path. Prefer moving the file to a `trash/` folder in that same throwaway directory |

Reading a file, `write_text` on a new file in the throwaway directory, and `pip install` inside an activated venv are not this list.
