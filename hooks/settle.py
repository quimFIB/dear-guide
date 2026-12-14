#!/usr/bin/env python3
"""Remember that a person is settling a question, until they say otherwise.

`/dg:settle` starts a hold on recording an answer, and only `/dg:settle accept`
or `/dg:settle stop` ends it; `info`, `example` and `proposal` only show
something again and do neither. What the hold refuses is `dgraph/gate.py`,
reached through `hooks/precommit.py`; this file only keeps the fact, one empty file per
session in the plugin's own data directory.

Two events reach it, and which one is the point:

- `UserPromptExpansion` fires for a command **a person typed**. It starts a hold
  and it ends one.
- `PreToolUse` on `Skill` is the model running the command itself, which it does
  when asked in prose. It starts a hold and can never end one, or a model could
  accept its own proposal. With one of those words it is refused outright, since
  the command's text would go on to tell the model that the person accepted.

**Stdlib only, and never `import dgraph`** — see `hooks/brief.py` for why.
"""

import json
import os
import re
import sys
from pathlib import Path

#: The plugin's command, as the host names it to a hook.
COMMAND = "dg:settle"

#: The first word after the command that ends a hold.
ENDS = ("accept", "stop")

#: The ones that ask to see something again. They leave the hold as it is:
#: starting one here would refuse `dg decide` after the question was settled.
SHOWS = ("info", "example", "proposal")


def off() -> bool:
    return os.environ.get("DG_HOOK_OFF", "").strip() not in ("", "0", "false", "no")


def marker(payload: dict) -> Path | None:
    """Where this session's hold is kept. `hooks/precommit.py` has the same
    function, since a hook may not import another; a test runs one against the
    other."""
    data = os.environ.get("CLAUDE_PLUGIN_DATA") or ""
    session = os.path.basename(payload.get("session_id") or "")
    return Path(data) / "settling" / session if data and session else None


def main() -> int:
    if off():
        return 0
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0
    typed = payload.get("hook_event_name") == "UserPromptExpansion"
    if typed:
        name, args = payload.get("command_name"), payload.get("command_args")
    else:
        call = payload.get("tool_input") or {}
        name, args = call.get("skill"), call.get("args")
    if name != COMMAND:
        return 0

    first = re.match(r"\s*([a-z]*)", str(args or ""), re.I).group(1).lower()
    if first in SHOWS:
        return 0
    if first in ENDS and not typed:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason":
                f"`{first}` is the person's to say, by typing /{COMMAND} "
                f"{first} themselves. Ask them to, and wait.",
        }}))
        return 0
    path = marker(payload)
    try:
        if path is None:
            raise OSError("the host gave no session or no data directory")
        if first in ENDS:
            path.unlink(missing_ok=True)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
    except OSError as exc:
        # Said either way. A hold that did not start looks exactly like one
        # that did until an answer is recorded that nobody accepted.
        print(json.dumps({"systemMessage":
            f"dear-guide could not change the hold on recording an answer "
            f"({exc}), so it is as it was before this command."}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
