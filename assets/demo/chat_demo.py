#!/usr/bin/env python3
"""Scripted tutor chat for the README demo GIF.

The tape types the learner's lines. This only prints the tutor's replies.
Regenerate the GIF from the repo root:

    vhs assets/demo/ddifm-demo.tape
"""

from __future__ import annotations

import sys

BANNER = "ddifm  ·  neovim"

REPLIES = (
    (
        "[nvim] I won't just hand that over.\n"
        "Hint: an operator plus a text object.\n"
        "Think: change/delete + inner + word."
    ),
    (
        "[nvim] diw is delete, inner, word. The word under the cursor goes.\n"
        "Next drill: change that word instead. Same shape, other operator."
    ),
)


def main() -> None:
    print(BANNER, flush=True)
    print(flush=True)
    for reply in REPLIES:
        sys.stdout.write("> ")
        sys.stdout.flush()
        line = sys.stdin.readline()
        if not line:
            return
        print(flush=True)
        print(reply, flush=True)
        print(flush=True)
    # Hold the last reply until the recording ends.
    sys.stdin.readline()


if __name__ == "__main__":
    main()
