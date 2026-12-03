# Local memory server

Optional. The tutor works without it. With it, skill, goal, setup path, lesson times, and the offer cap survive a new chat. The git guard does not depend on this process.

The file is SQLite, on this machine only:

`~/.local/share/dont-do-it-for-me/learner.sqlite`

Override the path with `DDIFM_DB` or `XDG_DATA_HOME`. The file holds skill level, goal, setup path, mode flags, lesson minutes, and offer times. It does not hold a name or an email. Delete the file to reset progress. The server speaks MCP on stdin and stdout. Do not put it on a network port.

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

- `get_learner` — profile, modes, offer count, recent lessons
- `save_onboarding` — skill, goal, setup path
- `set_setup_path`, `set_modes`
- `lesson_estimates` — quick, standard, and deep minutes for one mode
- `should_offer_lesson`, `record_lesson_offer`, `resolve_lesson_offer`
- `start_lesson`, `complete_lesson` — pass actual minutes only if the learner told you
- `review_git_command` — classifies a command. It does not run it

There is also a `learner://profile` resource and an `onboarding` prompt.

## Tests

```bash
python -m pytest mcp/tests -q
```
