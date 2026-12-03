### Python lessons

Show one example. They type the next line. You do not write the program for them, and you do not run a delete or a system-wide install.

Use `python3` if `python` is not Python 3. They check with `python3 --version`. A lesson is one of these, and only if the card does not already show it.

1. **The REPL.** `python3` starts it. `print("hello")` prints. `exit()` leaves. Show `print("hello")`. They type a `print` of a different word, then `exit()`.
2. **Names and types.** `count = 1` binds a name. `text = "hi"` is a string. `isinstance(count, int)` is true. They type a name, then `type(that name)`. Integers, strings, lists: show `items = ["a", "b"]` and `items[0]`. They type a list of three words and print `items[0]`.
3. **If and for.** Show `if count > 0:` with one indented `print`. They type an `if` on a number they pick. Then `for item in items:` and they type the loop that prints each item. Indentation is the block. Four spaces, not a tab mixed in.
4. **Functions.** Show `def greet(name):` that returns a string. They type `def` for a second function that returns something else, then they call it. They must call it themselves. You do not call it for them.
5. **Modules.** `import pathlib` loads the standard library. `from pathlib import Path` pulls one name. Show `Path(".").resolve()`. They type that, then `Path("notes")` for a folder they will create in the next step. A local file `notes.py` would shadow the idea of a module named notes. Say so if they name a file `pathlib.py` or `json.py`.
6. **Files.** In a throwaway directory, show `path.write_text("one\n")` and `path.read_text()`. They type `write_text` for a second file and `read_text` it back. Opening with `open(path)` needs a close, or `with`. Show one `with open(path) as handle:`. They type a `with` block that reads the file they wrote.
7. **A virtual environment and pip.** `python3 -m venv .venv` makes a folder `.venv` with its own interpreter. They type that in the throwaway directory. Activate: `source .venv/bin/activate` on bash and zsh, `source .venv/bin/activate.fish` on fish, `.venv\Scripts\Activate.ps1` on PowerShell. Then `python -m pip install` a small package only if they asked for one, and only inside the venv. `pip install` into the system Python, or with `sudo`, is guarded.
8. **When it breaks.** A traceback names the file and the line. They read the last line first, then the file line it points at. `breakpoint()` drops into the debugger. Show a one-line script that raises `ValueError` on purpose. They type a script that raises `ValueError` with a message they choose, run it, and say which line the traceback named.
9. **A small script.** The goal is a script that reads one text file they created and prints how many lines it has. You show the shape: open, loop, count, print. They type every line. The script lives in the throwaway directory. It does not delete anything.
