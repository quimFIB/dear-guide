# The development graph in opencode

Same tool, same skill, same policy — a different host. opencode gets the two
mechanisms Claude Code gets: the brief arrives at the start of a session, and a
commit that would leave the graph contradicting itself is refused.

The adapter targets **OpenCode V2** (`Plugin.define`). The V1 implementation is
in git history; the same file previously returned V1 hooks.

## Install

`dg` itself first:

```sh
pip install -e /path/to/dear-guide
```

(`'/path/to/dear-guide[tui]'` adds a full-screen `dg-agent setup`; optional,
and the command asks the same questions without it.)

Then symlinks, since opencode has no plugin marketplace:

```sh
repo=/path/to/dear-guide
ln -s "$repo/skills/dear-guide"      ~/.config/opencode/skills/dear-guide
ln -s "$repo/opencode/dear-guide.ts" ~/.config/opencode/plugins/dear-guide.ts
for c in "$repo"/commands/*.md; do
  ln -s "$c" ~/.config/opencode/commands/"dg-$(basename "$c")"
done
```

Two things about those paths:

- The directories are **plural** — `plugins/`, `commands/`. The singular form
  loads nothing and says nothing about it.
- **`commands/` is at the repo root, not under `opencode/`.** It used to hold
  one file for one host; it now holds the same ten files Claude Code loads
  from the plugin root. One copy, two hosts — the arrangement the skill has
  always had.
- **The link is named `dg-<file>`, not `<file>`.** Claude Code namespaces a
  plugin's commands under the plugin name, so `commands/brief.md` is `/dg:brief`
  there and needs no prefix in the file. Here the directory is flat and shared
  with every other tool installed into it — `/context` and `/tasks` are names
  something else has already taken — so the prefix goes on the link instead of
  in a second copy of the file.
- opencode also reads `~/.claude/skills/` and `.claude/skills/` directly, so if
  you already keep skills there, the skill symlink can point at one of those
  instead. It is the same file either way: the frontmatter is restricted to
  `name` and `description`, which is what both hosts accept.

Check it took:

```sh
opencode2 plugin list   | grep dear-guide   # the plugin loaded
opencode2 debug config  | grep dear-guide   # the plugin and the command loaded
```

Project-scoped instead of user-scoped works for two of the three:
`.opencode/skills/dear-guide` and `.opencode/plugins/dear-guide.ts`
are picked up from the repo that has the graph, but on opencode 1.18 a command
in `.opencode/commands/` is not registered — the commands need the user-scoped
directory. The two mechanisms do not depend on them.

## What you get

| | |
|---|---|
| the brief | prepended to the first message of a session, and again after a compaction |
| `/dg-brief` | the brief on demand — works whether or not the injection hook does |
| `/dg-frontier` · `/dg-tasks` | what is decidable now; the backlog and what is startable |
| `/dg-find <query>` | decisions and work by what they *say* — the only reading that starts from a word, and so the only answer to *was this already decided?* |
| `/dg-context <id>` | every premise a decision or a task rests on — what to read before dispatching work |
| `/dg-serve` | the graphs in a browser, started detached so the session keeps its prompt |
| `/dg-fanout` | who holds a name, what each of them is holding, and what is staged — before running several agents against one graph |
| `/dg-settle [id]` | settle an open question together: what it asks, a small example, a proposal, and as much back and forth as you want. `/dg-settle info`, `/dg-settle example` and `/dg-settle proposal` show again what is being decided, the running example, and exactly what accepting would record. `dg decide` is refused in that session until you type `/dg-settle accept`, or `/dg-settle stop` to end it with nothing recorded |
| the agent write scope | when `$DG_AGENT` is set, `dg gate --write` judges every `write` and `edit` call. Out of scope throws, carrying the reason and saying whose call it is; in scope and unowned sessions cost nothing. Reads are never judged — `read` carries a `filePath` too and is deliberately absent. The policy is `$DG_WRITE`, shared with Claude Code; see `agentic/README.md`, and the second limit below for `patch` |
| the commit gate | `dg gate` judges every `bash` call carrying one of `dg gate --triggers`' words — `commit` and `rm` today. It answers four ways: `deny` and `ask` both stop the call and arrive as the tool's error, carrying the reason and the fix, with `ask` saying whose call it is; `warn` stops nothing and is the fifth limit below; `allow` says nothing |
| the `dear-guide` skill | loaded by opencode's own `skill` tool when a decision or a piece of work is in play |

`DG_HOOK_OFF=1` in the environment switches off both the brief and the gate. It
has to be in opencode's own environment, not in front of the command being run —
the plugin's environment is the host's.

## Seven limits worth knowing

- **Subagents are judged on OpenCode 2.2.5, and earlier versions are
  unchecked.** `execute.before` runs there for the tools a subagent calls: a
  commit, a `dg rm`, and a `write` or `edit` outside the scope were each refused
  from inside one. [opencode#5894](https://github.com/sst/opencode/issues/5894)
  reported that it did not, which is what this file used to say. Which version
  changed it is not known, so on an older one, try a commit from a subagent
  before relying on it.

  **The write scope still needs `$DG_AGENT`, and a subagent has only
  opencode's own environment.** Under `--mode session` nothing sets it there, so
  the scope is not consulted while the commit gate is. That comes from spawning
  in-process and is the same on Claude Code; `dg-agent setup --mode session`
  lists it with the mode's other losses, and `agentic/QUICKSTART.md` Recipe 4
  says when the mode is worth it at all.
- **The write scope does not cover the `patch` tool.** In V2 `write` and `edit`
  name their target in `path`; the adapter also accepts V1's `filePath`. `patch`
  takes `patchText` — one diff that may touch several files — so there is no
  single path to hand the gate, and covering it would mean parsing a diff for
  its targets inside an adapter whose whole rule is that it holds no policy. A
  half-parser that failed open would be worse than a stated gap, so this is
  stated. Claude Code has the same shape of hole for a shell redirection, which
  `hooks/prewrite.py` records for the same reason.

  The tool names and their arguments were **read out of OpenCode 1.18.25** and
  checked against V2: V2 uses `path` and the `shell` tool, and the adapter
  accepts both `path`/`filePath` and `bash`/`shell`. `tests/test_opencode.py`
  pins the V1 pair; a rename in a future OpenCode would otherwise stop the
  scope applying while looking exactly like it still did.

  The rest of the scope was **run end to end against OpenCode 1.18.25**, not
  only typechecked. An out-of-scope `write` is refused with the gate's reason
  reaching the model, which asked the person rather than retrying — which is
  what `ask` degrading to a throw is supposed to buy. An in-scope `write`
  passes with nothing said. Both were run again on 2.2.5, from a session and
  from a subagent.

- **opencode has its own opinion about reads, and it is not this one.** The
  scope never judges a read, but opencode's own permission layer refuses a
  `read` outside the project — `permission requested: external_directory
  (/etc/*); auto-rejecting` — before the plugin is consulted. So "reading is
  never restricted" is a statement about *this tool*, and an agent under
  opencode may still be stopped from reading somewhere by the host. Claude Code
  has its own equivalent. Worth knowing when a scout is told to read something
  outside its project and reports that it cannot.

- **Injecting the brief is the one part not guaranteed by the API.** V2 has no
  session-start hook either; the adapter uses `ctx.session.hook("prompt")` and
  `ctx.session.hook("compaction")`. If a future version stops honouring those,
  `/dg-brief` still works.
- **The `warn` verdict may not reach you, and this has not been checked.** A
  generated view that has fallen behind its store is worth *mentioning* at the
  moment a commit records it and is not worth refusing over — so the adapter
  writes it with `console.error` rather than throwing, since throwing would
  block the commit, which is the one thing `warn` exists not to do. Whether a
  plugin's console output reaches the session or only
  `~/.local/share/opencode/log/` is not something anybody has established. The
  same notice covers a `dg gate` that exited non-zero, meaning the command ran
  unchecked.

  Nothing is lost either way: `dg check` reports a lagging view on demand and
  `dg render` rebuilds it. Both
  refusing verdicts are thrown and so arrive by construction; it is only the
  two advisories that ride this channel. If the answer turns out to be the log,
  `client.tui.showToast` is the supported one — `PluginInput` hands the plugin
  an `OpencodeClient` for exactly this.
- **The `/dg-settle` hold ends only with `/dg-settle accept` or `/dg-settle
  stop`**, so a question asked in reply leaves it in place, and so does a plain
  yes. What it refuses is `dg gate --settling`, the rule Claude Code relays too.
  It is kept in opencode's storage for this plugin, so it outlives a restart,
  and it covers the subagents a held session spawns, on a version that judges
  them (the first limit above). A fork of the conversation is a new session and
  is not held. Run end to end against 2.2.5, restarts and subagents included,
  with a scripted model that tries to record on every message.
- **No `host` floor: opencode's permissions are not a sandbox.** Claude Code runs
  its shell commands inside an operating-system sandbox a launcher configures,
  and that is what the `host` confinement floor is. opencode's `permission`
  settings allow, ask or deny a tool call by tool, path and command pattern,
  which is the layer this plugin already relays `dg gate` through; a command
  they allow can still write anywhere. opencode has no sandbox of its own to
  configure ([opencode#21733](https://github.com/anomalyco/opencode/issues/21733)
  was closed as not planned), so `dg-agent setup --host opencode` refuses the
  `host` floor and asks for `--floor bwrap`, which wraps the whole `opencode run`
  process in bubblewrap, on Linux only. Elsewhere an opencode fan-out has no
  floor, and the gate is all that judges. `agentic/README.md` § *What confines
  it, host by host* has the table.
