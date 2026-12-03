For Python, use a throwaway directory. They type `python3 -c 'print("hi")'` once so you both know which interpreter runs. Then `python3 -m venv .venv` in that directory. They activate it and type `python -c 'import sys; print(sys.prefix)'` so they can see the prefix is inside `.venv`, not the system Python.

The drill they write: a function `def twice(word):` that returns the word two times, and a call that prints it. Show the `def` line only. They type the body, the call, and they run the file.

Do not do the drill for them. `sudo pip`, `pip install` into the system interpreter, `os.remove`, `Path.unlink`, and `shutil.rmtree` still stop first.
