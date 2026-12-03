# Contributing

I am writing this as I learn it. A topic module is the way to add a subject. Neovim and git are the first two. The shared rules, the offer, and the guard procedure stay in `core/rules.md`.

To add a module, copy `modules/_template/` to `modules/<name>/`, fill in `module.json`, and write the lessons, drills, and any guard. Then run:

```bash
python scripts/build_tutor_docs.py
```

Commit the module and the regenerated `SKILL.md` and `prompts/system-prompt.md`. The field list is in [modules/SPEC.md](modules/SPEC.md).

Do not weaken a guard to make a lesson shorter. The git guard stays always on. A new guard should name the command, say what is lost, offer a safer step, show the undo or say there is none, and wait for a yes.

Tests:

```bash
python -m pip install -e "./mcp[dev]"
python -m pytest mcp/tests -q
python scripts/build_tutor_docs.py --check
```
