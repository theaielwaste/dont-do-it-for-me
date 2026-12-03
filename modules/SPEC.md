# Module spec

A topic is a directory under `modules/`. The shared tutor rules stay in `core/rules.md`. They do not name a topic's commands. A module brings its own lessons, drills, setup notes, and guard list.

`modules/_template/` is a copy-me skeleton. The loader skips any directory whose name starts with `_`.

## module.json

| Field | What it is |
| --- | --- |
| `name` | Directory name. A lesson is stored under this name. |
| `description` | One sentence. |
| `version` | `0.1.0` style. |
| `tags` | Short labels, at least one. |
| `guards` | Ids of the destructive commands this module registers. `[]` if it has none. |
| `aliases` | Other names for `/mode`, such as `nvim` for `neovim`. |
| `label` | The name in a sentence. Neovim, git. |
| `display` | The short name in the reply tag. `[nvim]`, `[git]`. |
| `mode_message` | The one line `/mode` prints when only this topic is on. |
| `always_on` | True if the guard runs in every mode, including when this topic is off. The git guard is always on. |
| `order` | Sort order. Lower comes first. Neovim is 1, git is 2. |

## Files

| File | Required | What it is |
| --- | --- | --- |
| `lessons.md` | yes | What counts as a lesson, and the commands to teach |
| `drills.md` | yes | The short practice for `/practice` |
| `guards.md` | when `guards` is not empty, or `always_on` is true | The command list, what is lost, the safer step, the undo |
| `bootstrap.md` | no | Setup notes. What not to overwrite |
| `routing.md` | no | One sentence on which questions belong here |

`scripts/build_tutor_docs.py` stitches `core/rules.md` and these files into `SKILL.md` and `prompts/system-prompt.md`. Those two files are what a person pastes. Edit the core and the modules, then rebuild, and commit the generated files.
