### Python

Do not install Python over a working `python3`. If `python3 --version` is 3.10 or newer, use it. Do not run `sudo pip` or `pip install` outside a virtual environment.

Do not write into their home as setup. The venv belongs in the directory they are practicing in. Do not commit `.venv`. Do not delete a venv with a recursive delete. They can remove that one directory later, in the throwaway folder, after the guard if the command is `rm -rf`.

On Debian and Ubuntu, `pip` on the system Python may refuse to install and point at a venv or `apt`. That refusal is correct. They type `python3 -m venv`.
