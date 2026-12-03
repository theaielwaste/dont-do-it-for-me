# Contributing

I am writing this as I learn it. A topic module is the way to add a subject. Neovim and git are the first two. The shared rules, the offer, and the guard procedure stay in `core/rules.md`.

To add a module, copy `modules/_template/` to `modules/<name>/`, fill in `module.json`, and write the lessons, drills, and any guard. Then run:

```bash
python scripts/build_tutor_docs.py
```

Commit the module and the regenerated `SKILL.md` and `prompts/system-prompt.md`. The field list is in [modules/SPEC.md](modules/SPEC.md).

Do not weaken a guard to make a lesson shorter. The git guard stays always on. A new guard should name the command, say what is lost, offer a safer step, show the undo or say there is none, and wait for a yes.

## How to finish a scaffold module

A scaffold is a folder whose `lessons.md` says `scaffold, contributions welcome` and lists TODO lines. The index is [modules/README.md](modules/README.md).

1. Read [modules/SPEC.md](modules/SPEC.md) and `core/rules.md`. Show one example. The learner types the next one. You do not do the step for them.
2. Replace the TODO outline in `lessons.md` with a real beginner-to-intermediate ladder. Write `drills.md` and `bootstrap.md`. Add `guards.md` and guard ids in `module.json` when a command can destroy files, history, or machine state.
3. Take `scaffold, contributions welcome` off the lessons once they are real. Run `python scripts/build_tutor_docs.py` and commit the module plus the generated `SKILL.md` and `prompts/system-prompt.md`.

Tests:

```bash
python -m pip install -e "./mcp[dev]"
python -m pytest mcp/tests -q
python scripts/build_tutor_docs.py --check
```
