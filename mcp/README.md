# Local memory server

A tutor framework for any chatbot that teaches you instead of doing it for you. Neovim and git are the first modules. This process only remembers. It does not teach.

Optional. The tutor works without it. The default store is a plain progress file, even when this server is not running:

`~/.local/share/dont-do-it-for-me/progress.md`

If `XDG_DATA_HOME` is set, that directory is used instead. `DDIFM_PROGRESS` overrides the path.

With the server, skill, goal, setup path, the current mode, lesson times, the offer cap, and the tackle preference also live in SQLite, on this machine only:

`~/.local/share/dont-do-it-for-me/learner.sqlite`

Override the SQLite path with `DDIFM_DB` or `XDG_DATA_HOME`. The server keeps `progress.md` in step with that file, and will load the progress file if the SQLite file is still empty. Neither file holds a name or an email. Delete both to reset progress. The git guard does not depend on this process. The server speaks MCP on stdin and stdout. Do not put it on a network port.

## Install

From the repo root, with Python 3.10 or newer:

```bash
python -m pip install -e "./mcp[dev]"
```

That installs the `dont-do-it-for-me-mcp` command and the test dependencies.

## Run

A chatbot starts the process. You do not open it in a terminal and type. A Cursor-style config looks like this, after the command is on `PATH`:

```json
{
  "mcpServers": {
    "dont-do-it-for-me": {
      "command": "dont-do-it-for-me-mcp"
    }
  }
}
```

Or, from a virtualenv, `python -m dont_do_it_for_me`. These client steps are written down, not yet tried on each product.

## Tools

- `get_learner` — profile, current mode, mode flags, offer count, recent lessons
- `save_onboarding` — skill, goal, setup path
- `set_setup_path`, `set_modes`
- `get_mode`, `set_mode` — current mode (`nvim`, `git`, or `both`; also `nvim+git`, `git+nvim`, and `all`)
- `set_preference` — usual way to tackle a drill or lesson: `examples`, `hints`, or `own`
- `lesson_estimates` — quick, standard, and deep minutes for one mode
- `should_offer_lesson`, `record_lesson_offer`, `resolve_lesson_offer`
- `start_lesson`, `complete_lesson` — pass actual minutes only if the learner told you
- `review_git_command` — classifies a command. It does not run it

There is also a `learner://profile` resource and an `onboarding` prompt.

## Tests

```bash
python -m pytest mcp/tests -q
```
