# Reference

The model, the repo, every command, and every rule `dg check` enforces. For the
story behind any of it, read [how it works](how-it-works.md) first; this page
assumes you want the details in one place.

## The model

**Two graphs**, each a plain store of vertices and edges, and one link between
them. They are separate stores on purpose — `dg init` and `dg task init` are
independent, and **either works without the other**. Track only decisions, only
work, or both.

### The decision graph — `decisions.json`

- A **vertex** is a decision the project must make, with an explicit status:
  `DECIDED` · `OPEN` · `REOPENED` · `PROVISIONAL`. Waiting is derived, never
  stored: an `OPEN` vertex waits on whichever of its premises is unsettled.
- An **edge** is a dependency, which gains a decision payload — answer,
  falsifier, source, date — once that decision is made. An edge with no answer
  means *B depends on A, and A is not settled yet*.

Three things follow from that shape rather than from convention:

- **Dependency is the graph structure**, never a stored field. Storing it twice,
  in two directions, is how documents come to contradict themselves.
- **Superseded is not a status.** It is an edge with `active: false`, kept
  forever. Reversals are the most valuable thing a decision log holds.
- **Reopening propagates.** Every decided descendant of a reopened decision
  rests on a premise under review and becomes `PROVISIONAL`. `dg reopen`
  computes that set; `dg check` refuses a graph where it was not applied.

Two invariants do most of the work. **Status is explicit** — never inferred from
out-degree, because a decision can have consequences and still be reopened. And
**every closed decision records a falsifier**: what evidence would overturn it,
written *before* that evidence arrives. Afterwards it is rationalisation.

### The task graph — `tasks.json`

- A **task** is a unit of work, with an explicit status: `TODO` · `DOING` ·
  `PARKED` · `DONE` · `DROPPED`. Finishing one records an **outcome** — a path,
  a PR, a note — and stopping one records **why**, whichever way it stopped.
- An **edge** says which of two things it means. `precedes` is a prerequisite:
  the task it points from must be resolved first. `prompted` is provenance:
  doing that task turned this one up. Provenance makes nothing wait — a chore
  noticed mid-task is usually startable at once, and often has to land *before*
  the task that revealed it can finish. The two can even run opposite ways
  between the same pair — doing `A` turned up `B` (`prompted`), and `B` may or
  may not block `A` (`precedes`, or no edge at all). That looks odd and is
  deliberate: `prompted` records that the discovery happened, and only
  `precedes` — recorded when it is true — says whether the discovered work is
  held back by the work that found it or independent of it.

It is deliberately **not** a copy of the decision graph, and every difference is
the point:

- **Blocked is derived, never stored.** A task is ready when its prerequisites
  are resolved, so there is no status to keep up to date and none to go stale.
  Decisions keep status explicit because a decision can have consequences and
  still be under review; readiness genuinely *is* a function of dependencies.
- **Supersession in one place, and no falsifier.** One question here can stop
  being *current* and still be worth having — *why is this work not being
  done* — so every stoppage appends to the task and nothing ever clears it;
  work put down three times says so, and which entry is live is derived from
  the status, never stored. **What the work produced is not the other half of
  that**: a task has one outcome because it has one criterion, one set of
  premises, one decision it informs. `DONE` is terminal, `done` and `outcome`
  are plain fields, and work done again is a *child task* — linked
  `discovered-during`, carrying its own definition of done. An outcome is a
  record of what happened, not a claim about the world, so nothing can
  falsify it.
- **Two ways to stop, differing downstream and not in the record.** `PARKED` is
  work nobody is doing; `DROPPED` is work nobody is going to do. Both write the
  same entry. What separates them is whether the work that waited on this is
  now free: dropping says yes and releases it, parking says no and holds it.
- **An unconnected task is ordinary.** An unconnected decision is a smell.

### Pre-commitments — what would settle it, written before it is settled

Every closed decision already carries one: its **falsifier**. Two optional
prose fields extend the idea to the records that are not yet settled, and a
typed slot beside each lets installed code judge it (`D71`, `D75`):

- **`rule`** on an open vertex — what evidence would count as an answer.
  Written at `dg add --rule`, amendable like a note, and read back by
  `dg decide` before the answer is asked for.
- **`done_when`** on a task — what finished looks like. Written at
  `dg task add --done-when`, amendable like a note, and read back by
  `dg task done` before the outcome is asked for.
- **`probe`** — the mechanical twin of any of the three: `{"kind":
  "<domain>.<name>", "args": {...}}`. On a decision it travels in the
  answer's payload (`dg decide --probe`) and is archived by `reopen` with
  everything else the answer said. On an open vertex or a task it is
  **appended**, dated, by `dg reprobe` / `dg task reprobe`, and nothing
  edits an entry in place: a criterion rewritten to match the evidence is
  not a criterion, and the date beside it is what lets a reader see that
  happen. `args` is bounded at the synopsis limit — a fingerprint of an
  artefact, never the artefact.
- **`binds`** — what a record is *about*, in a domain's terms: `kind:ref`
  pairs written by `dg bind` / `dg unbind` (and the task twins), which take
  the union and the difference the way `dep` and `undep` do. An address,
  not a claim: two clones binding one record compose rather than contest,
  and `dg amend` never reaches it.

The `kind` prefix names a **domain**: a Python distribution registered
under the `dgraph.domains` entry-point group, discovered lazily when a probe
with that prefix is evaluated. The core checks the shape and reads no
further — the store never carries a command the core runs, and a prefix
nothing installed claims is a warning, never an import error. **The
built-in domain is `prose`, and it never evaluates**: its answer is the
presentation, and the verdict is the command you run next. No other domain
ships; the cookbook carries a demo one, `grep` under
`quick-start-demo/grep-domain/`, as the one to copy and so its page can show
a verdict.

One prefix names no distribution: **`core`, which the core evaluates
itself**, and it holds exactly one kind. `core.all_of` takes its members in
`args.probes` — a list of `{"kind": ..., "args": {...}}` — and is how one
criterion is judged by more than one domain: the members go out in the same
batch as any other probe, each to whichever domain claims it, and are
combined afterwards. It **fires if any member fired, holds only if every
member holds**, and is `unjudged` otherwise; its sentence is its members'
sentences, joined. A composite is still **one criterion** (`D85`), so
`--domain` and the *not judged here* footer both reach it under every
member's prefix — `--domain bench` selects a record whose `core.all_of`
names a `bench.` probe among others, and counts it once. `args.probes`
missing, empty or not a list is `unjudged` rather than an error; a member of
the wrong shape is `unjudged` on its own, the others still judged; and any
other `core.` kind is `unjudged` too, since `all_of` is the only one the
core evaluates and a kind it does not know is not one it guesses at.

`dg probe` is the one door onto evaluation. It presents every
pre-commitment beside what it is judged against — a falsifier beside the
world; a PROVISIONAL decision beside the ancestors whose edges are dated
after its own, labelled as the heuristic it is; a definition of done beside
the work; a rule beside the outcomes of its evidence — and says what any
installed domain made of each: `fired`, `holds`, or `unjudged`. Its exit
code is `dg check`'s, non-zero when anything fired; it reads both trays
first, so a record a staged op already names says so; and it never writes.
Each domain runs in turn, in a child process of its own, under its own
declared deadline (60 s where it declares none) and is ended at it —
nothing of it is left running, and the next domain starts only after;
`--timeout` overrides every domain's, and `--domain PREFIX` scopes the run
to the records one domain judges — how to run the cheap ones, or reach a
slow one by name. A prefix this machine cannot judge is said once, in a
footer, not once per record. A scope that names nothing the store holds —
a blank on any flag, an unknown id, area or prefix — is refused naming
what it does hold; a range or predicate that matches nothing reports so
and names the scope. `dg check` never evaluates a
probe — its output is a function of the store — and judges only the two
shapes. The pytest plugin evaluates probes only under
`--decision-graph-probe`, scoped the same way by `--decision-graph-domain`;
a firing fails one test, and what a domain other than `prose` said or could
not say — a `holds`, a timeout, a prefix nothing installed claims — reaches
pytest's warning summary.

### Areas — the vocabulary, in both stores

An area is a **label on a record**, not a schema, and the two stores share the
vocabulary rather than each holding their own: the same corner of a project,
seen as what is undecided and as what is outstanding. So `areas` is an
**accumulating registry in first-use order**. The op that first files a record
under a name registers it, in the store that op writes, and every reader takes
the union — nothing has to be declared first, and neither `init` takes an
`--areas` flag any more.

It used to be a whitelist, and the whitelist could not be added to: no op wrote
the list, so `dg init --areas corpus` followed by `dg task init` left the two
stores disagreeing and the third command refusing an area the first had
declared. Declaring a vocabulary at `init` is declaring it when the project
knows least; in a graph elaborated backwards from a sink, the areas are a
finding.

What the whitelist was really catching was typos, and that is bought back at
the door instead: a **genuinely new** area is compared against the ones in use,
and a near match is refused naming what it resembles, with `--new-area` as the
override. An area that already exists is silent — an `amend` *toward* an
existing area is the fix for a typo, and refusing it would be backwards.
`dg areas rename` refiles a whole area across both stores when one gets in
anyway, and `dg areas prune` drops registered names holding nothing.

### Tags — free labels beside the area

A record may also carry **tags**: an optional set of words, in either store,
answering *what does this touch* where the area answers *where is this
filed*. A tag is not a claim any more than an area is — `dg amend --tag`
rewrites the set and supersedes nothing — and it is not a bind: a bind is an
address a domain's evaluator resolves, a tag is a word for a person. The area
stays the one required partition every section and sort reads; tags are
beside it, not instead of it.

They accumulate the way areas do, and the same guard stands at the staging
door: a new tag that resembles one already in use — in either store, or
already staged — is refused naming what it resembles, with `--new-tag` as the
override. There is no `$DG_TAG` policy. `tags:perf` matches exactly in
`dg find`, so `dg find 'area:Search tags:perf' --subgraph --hops 0` is the
subgraph one area and one tag induce.

```
dg add --id D40 ... --tag perf,recall    # filed under two tags
dg amend D40 --tag latency --untag recall
dg amend D40 --clear-tags
dg task add --id T20 ... --tag perf
dg find 'tags:perf'                      # a word, matched exactly
dg tags                                  # counts, both stores
dg tags rename perf performance          # refile across both stores, staged
```

The listings print a record's tags after its area, `dg node` and `dg task
node` give them a line, the browser's inspector and add forms carry them, and
the markdown views write a `- **Tags:**` line that `dg import-md` reads back.
There is no `dg tags prune`: a tag is held by the records that carry it and
registered nowhere, so a tag nobody uses is already gone.

### The one seam

A task may name **the decisions** it exists **`because`** of — a task can rest
on several at once — and **the one** decision its outcome will be
**`evidence_for`**. A single `evidence_for` per task; work informing a second
decision is kept as a sibling task linked to it. Opposite polarity: `because`
makes the work wait on the answers, `evidence_for` makes the answer wait on the
work. Nothing else crosses —
`decisions.json` never mentions a task, so a change to it always means a
decision changed.

That one link is what lets `dg` answer the question neither store can answer
alone: *is this work still resting on something we believe?* Reopen a decision
and it reports the unfinished work now standing on a premise under review; finish
a spike and forget to record what it showed, and `dg check` says so.


## What is in the repo

| File | Role |
|---|---|
| `decisions.json` | the store — source of truth |
| `decision-graph.md` | generated view; **never hand-edit** |
| `tasks.json` · `tasks.md` | the task graph and its view — its own store, and usable on its own |
| `PROCEDURE.md` | optional, written by the owner: how this project decides — what gets recorded, who closes a question, how one is settled. `dg brief` names it in a session with a person in it, and not under `$DG_AGENT`, where the launcher's policy governs |
| `.dgraph-pending.json` · `.dgraph-task-pending.json` | the staging trays |
| `.dgraph-edit.org` · `.dgraph-edit.md` | editor buffer, like `COMMIT_EDITMSG` — org for emacs, markdown for any other editor |
| `.dgraph-capture/` | a fan-out's recording, if one is running — scratch, and gitignored with the rest |
| `quick-start-demo/` | **start here** — [the cookbook](../quick-start-demo/index.html): twenty worked examples of *how do I do that with dear-guide?*, every line a real transcript, with the graph drawn beside each step |
| `demo/` | a runnable graph holding one of every record this keeps, served in the web app, and a walkthrough over it |
| `demo-agentic/` | three agents and a day's work on one graph, as seven scenes — what several writers cost, and what the tool does about it |
| `docs/` | [how it works](how-it-works.md), then quick starts: the [CLI](quickstart-cli.md), the [web app](quickstart-web.md), the [agent plugin](quickstart-agents.md) and [a whole session with it](session-walkthrough.md); plus this page, [composing in an editor](emacs.md), [the design behind `dg find`](query-framework.md) and [what is still open](open-questions.md) |
| `.dgraph-serve.json` · `.dgraph-serve.log` | a detached `dg serve` |
| `agentic/` | [running a fan-out against the graph](../agentic/README.md) — [`QUICKSTART.md`](../agentic/QUICKSTART.md) is three copy-paste recipes (including one where a Claude Code or opencode session answers the broker), [`RUNNING.md`](../agentic/RUNNING.md) the procedure end to end, `prompts/` the templates it launches — several agents proposing into one tray and a person deciding. Optionally `agentic/bin/dg` and `agentic/bin/dg-agent`, a capture for when the run itself has to survive |
| `skills/dear-guide/` | the recording discipline, as a skill both agent hosts load |
| `commands/` | the slash commands, one set of files for both hosts — `/dg:brief` under Claude Code, `/dg-brief` under opencode |
| `fanout/` | what `dg-agent setup` writes: `scout.md`, `launch.sh`, and `env.json` — the remit both were generated from, and what `dg-agent env --check --plan` asserts they still agree with. Not scratch: a filled prompt is the thing you read back and reuse |
| `hooks/`, `.claude-plugin/` | the Claude Code plugin |
| `opencode/` | the same mechanisms for opencode |

Everything the tool writes beyond the two stores and their views is scratch —
the trays, the compose buffer, the `.lock` files beside them, and the `.dg-tmp`
sibling an interrupted write leaves. `dg init` adds all of it to `.gitignore`,
which several of the tool's own messages depend on being true.

**Reading the source.** Comments cite findings by number — `audit F29`, `F18` —
from an internal audit log kept while the tool was built. The numbers are
bookmarks, not required reading: each comment states the defect and the argument
in full, so nothing is missing without the log.


## The commands

Every command, with the flag that expands its output where it has one.
`dg <command> --help` is complete; this is the index.

```sh
dg init                                  # start a graph — areas accumulate, none is declared
dg import prepared.json                  # or adopt one prepared elsewhere
dg procedure                             # how this project decides: its PROCEDURE.md, if it has one
dg procedure --template                  # ...the skeleton one starts from; needs no project
dg                                       # the frontier: what is still open
dg show --full                           # ...as a table, with nothing clipped
dg brief                                 # ...plus provisional work, staging, validity
dg node D06                              # one decision in full, reversals and all; staged, it says so
dg why D06                               # ...and the chain of premises underneath it
dg why D06 --full                        # ...with every answer, source and falsifier
dg context D06                           # the same command, its other name
dg context T14                           # the same for a piece of work
dg path D01 D09                          # the chain of evidence between two, staged hops marked
dg tree                                  # the DAG, store plus tray, staged vertices marked
dg areas                                 # counts by area, in both stores
dg areas rename Corpus corpus            # refile everything in one area under another
dg areas prune                           # drop registered areas holding nothing
dg tags                                  # counts by tag, both stores in one table
dg tags rename perf performance          # refile every record carrying one tag under another
dg find embedding                        # every decision and task that says so
dg find 'under:D04 is:unsettled'         # ...still open in what D04 opened
dg find 'is:decidable' --ids             # ...ids alone, for a pipe
dg find 'brute force' --active           # ...skipping answers since overturned
dg find --subgraph 'id:D04'              # the subgraph D04 induces, both stores
dg find --subgraph --hops 1 'id:D04'     # ...D04 and its neighbours only
dg find --subgraph --derived 'id:D04'    # ...plus what the whole graph says of each
dg decide D37                            # compose a decision -> staged; evidence already in hand is read by it
dg decide D37 --edit                     # ...in emacs, with context to hand
dg amend  D06 --title "..."              # correct a wording; nothing else is touched
dg amend  D06 --tag perf --untag draft   # the tag set: add, drop, or --clear-tags
dg add --id D40 --rule "…" --probe '{…}' # ...an open question born with its rule for settling, prose and/or typed
dg reprobe D40 --probe '{"kind":"prose.rule","args":{}}'   # a new typed rule; the old one stays, dated
dg bind D40 rocq.constant:Closure.closed   # what it is about, in a domain's terms; accumulates
dg unbind D40 rocq.constant:Closure.closed # ...and the difference
dg task add --id T20 --done-when "…"     # work born with its definition of done
dg task reprobe T20 --probe '{…}'        # ...or a typed one, appended like the vertex's
dg task bind T20 rocq.file:theories/X.v  # the same pair of ops, in the other store
dg probe D40                             # a pre-commitment beside what it is judged against
dg probe --provisional                   # ...every PROVISIONAL decision beside the premises dated after it
dg probe --all                           # ...everything; bare, past a screenful, it asks for a scope
dg probe --domain rocq                   # ...only what one domain judges; --timeout overrides its deadline
dg reopen D06                            # stage a reopen + its propagation
dg confirm D12 --note "…"                # a provisional decision, re-examined and standing — and why, kept on the answer
dg confirm D12 --against T14 --note "…"  # ...or a late result read against it, and it holds
dg repair                                # a store a merge broke: stage the missing propagation
dg-agent presets                         # the three curated remits, and what each one sets
dg-agent setup                           # a fan-out's prompt, launcher and remit — asks, or takes flags, or --json
dg-agent setup --preset scout            # ...with the whole policy block filled from one word
dg-agent setup --host opencode --floor bwrap  # ...opencode has no sandbox a launcher can configure, so bubblewrap wraps it; Linux only
dg-agent run -- claude -p "…"            # claim a name, compose the environment, run one agent under it
dg-agent run -- ./your-script            # ...any command; `setup` only launches claude or opencode, and a script keeps to its remit itself
dg-agent env                             # what every $DG_* actually says — and which one was mistyped
dg-agent env --check                     # ...exit non-zero if anything set was not understood
dg-agent broker                          # answer the consent requests agents block on, at a terminal
dg-agent broker --relay --plan fanout/env.json   # ...or publish them, for a session to answer
dg-agent broker --relay --exec-rung auto # ...with commands answered as `auto`, never as a person
dg-agent consent --allow --why "…"       # ...what is waiting on a relay, and the verdict for it
dg-agent claim                           # a free name for one writer, printed bare
dg-agent claim --budget 30m              # ...and how long it may run before its work is handed back
dg-agent list                            # who holds a name, what they hold, what is staged, time left
dg-agent expire                          # stage a park for whatever an out-of-time agent still holds
dg-agent prune                           # release idle names — keeps back any still holding DOING work
dg gate --write PATH                     # may this agent write here? — what the host adapters ask
dg gate --command CMD --settling         # ...and may it run this, while a person is settling a question
dg pending                               # review; `--full` for the table
dg pending --agent b                     # ...one writer's proposal alone
dg apply                                 # validate, then write the store
dg apply --mine                          # ...only what this writer staged
dg apply --agent b                       # ...only what ONE named writer staged
dg clear --agent b                       # turn one writer's proposal down
dg check                                 # every invariant
dg check --staged                        # ...as `dg apply` would leave them: what the tray fixes and introduces
dg serve                                 # web app on 127.0.0.1:8765
dg edit <id>                             # revise a staged op
dg drop <id>                             # unstage one op
dg export                                # the graph as JSON; `dg import` reads it back -- the record alone, never the tray
```

**A blank value is refused, on every flag.** Every option that takes text —
`--agent`, `--group`, `--after`, `--against`, `--domain`, `--keep`, all of
them — refuses `""` by default, and the web app's apply and clear routes do
the same. The exceptions are written down with their reason, and there are
five: `dg amend --note ""` and `--rule ""`, `dg task amend --note ""` and
`--done-when ""`, which clear the field, and `dg decide --opens ""`, which
says the answer opens nothing where an absent flag would ask (`D106`).
`""` is not the absent flag: it is what a script's extraction produces when
it matched nothing, and `dg apply --group "$REF"` with an unset `$REF` used
to apply every writer's half-composed batch and exit 0 saying the narrowing
had been honoured. A name nobody staged under is refused the same way, with
the roster of names that did — an empty selection and a typo look identical
afterwards and mean opposite things (`D82`).

And a narrowing never leaves behind what it rests on: an act may name a
record an earlier act adds, and any cut of the tray that takes the one without
the other — `--group`, `--agent`, `--mine`, the web app's per-writer Apply — is
refused by the earlier act's name, with the `--group` form that takes it, never
widened to take it unasked (`D89`).


## Adopting a store you already have

`decisions.json` and `tasks.json` **are** the input format — there is no
conversion step. Write the store (by hand, from a script, or by having an agent
read the notes you already keep), then adopt it:

```sh
dg import prepared.json                  # checks it, then makes it the store
dg task import backlog.json              # the same for the work
```

Adopting is not a formality. It refuses a store that would break an invariant,
rather than writing one and letting `dg check` find out later — a bootstrap that
plants a contradiction on day one is the thing this tool exists to prevent. And
it names what is wrong in the file:

```
✗ not imported
decisions.json: decision D01 has "owner", which a decision does not have.
The fields are: id, title, area, status (required), note, format, tags.
```

The schema is the Model section above; `dg export` prints a real one. `--force`
adopts a graph that breaks invariants so you can repair it with `dg`; it does
**not** overwrite a store that is already there, which is refused outright.

**`dg export` round-trips.** Its payload is the store plus blocks the browser
would otherwise recompute, and the import recognises those by name, drops them
and rebuilds them from the edges — so a copied graph comes back byte-identical:

```sh
dg -C old export      > graph.json
dg -C new import        graph.json    # recomputed from the edges: derived, frontier
dg -C old task export > work.json
dg -C new task import   work.json
```

That is the *only* thing accepted outside the schema, and it is narrow on
purpose: a named derived block has a known meaning and can be reproduced, which
is exactly what an unrecognised field cannot. The import says which blocks it
recomputed rather than passing over them in silence. Scoping an export
(`dg export D04`) gives a fragment whose edges reach vertices it left behind —
importable, but reported as the broken graph it is.

`dg import-md` is a different and much narrower thing: it rebuilds a store from
a `decision-graph.md` **this tool generated**, reconciling the two directions
such a document records dependencies in. It is a migration, not a markdown
parser — a decisions document of your own will not parse, and the fix is to
write the JSON or to drive `dg add` and `dg decide` from your document.


## How much each command says

`dg find` is the only reading that starts from a **word**. Every other one
starts from the frontier or from an id you already have, which is fine until
the frontier stops fitting on a screen and "was this already decided?" has no
command behind it. A bare word searches prose; `field:value` matches one stored
field; `is:name` asks a derived question and delegates to the method that
already answers it, so `is:ready` cannot disagree with `dg task`. The aside on
each row says *why* it matched. Nothing is ranked and nothing is fuzzy-matched:
an empty result means nothing in the store contains that string, which is a
fact worth trusting, and `/regex/` is there when approximation is wanted where
the reader can see it. A malformed query exits 2 and no matches exits 1, so a
script can tell "you asked wrong" from "already settled, nothing found".

The reading commands are **short by default and long on request**. `dg show`,
`dg task` and `dg context` give one line per thing — id, status, title, and what
it waits on or releases, with the prose clipped — because that output is read in
a terminal and paid for in tokens every time an agent runs it. `dg pending` and
`dg task pending` read the same way: one line per staged op, its position and
its short id, the op, what it is about, and the detail clipped. `--full`
restores the rest: the tables with nothing clipped, and for `dg context` every
premise's answer, its evidence and the falsifier that would overturn it. Nothing
is hidden, and every short view ends with the flag that expands it.

Ids are the exception to the clipping. A title may be cut and an answer reduced
to its first sentence, but an id never is — an id is what you follow up with,
and a listing you cannot follow up is not a shorter listing, it is a worse one.

A staged op is addressed by the short id `dg pending` shows beside it, or by its
position. Prefer the id whenever anything else might be writing: applying a
batch takes its ops out of the tray wherever they sit, so every position after
them shifts, and an id does not.

Work has its own graph — separate store, separate ids, so a task can never be
mistaken for a decision. Start it with or without a decision graph beside it;
`dg task init` needs nothing else, and a project that tracks only work is an
ordinary one:

```sh
dg task init
dg task add --id T02 --title "Build the HNSW index" --after T01 --because D01
dg task                                  # outstanding work, and what is startable
dg task --full                           # ...as a table, with nothing clipped
dg task node T02                         # one task in full, with its premise
dg task tree                             # the order of the work, from what can start
dg task independent                      # the ready tasks that can be worked at once, and why the rest wait
dg task start T02                        # ...pick it up
dg task park T02 --why "stuck on the upstream bug"   # put down, not given up on
                                         # ...both keep the reason; only drop releases
dg task done T02 --outcome "PR #241"
dg task drop T02 --why "the index ships with the library"
dg task amend T02 --title "Build the HNSW index over the 48M corpus"
dg task amend T02 --tag perf
dg task pending                          # the task tray; `dg task clear` empties it
dg task export                           # the backlog as JSON
dg task import backlog.json              # adopt a backlog prepared elsewhere
```

`--because D01` is what makes the two worth keeping together: reopening a
decision reports the unfinished work resting on it, which neither a decision log
nor a task tracker can do alone. `--evidence-for D05` points the other way — a
benchmark whose result settles a question — and `dg check` says so when it
finished and the conclusion was never recorded. See
[how it works](how-it-works.md#tracking-the-work-as-well).

Decisions are **staged** first and only reach the store on `apply`, which
validates a copy and aborts without writing if the result would be invalid.


## Checking it in CI

`dg check` exits nonzero on any error. For pytest, one file is enough — the
tool supplies the tests, so a project never restates the invariants and there
is no list to keep in sync:

```python
# tests/test_development_graph.py
from dgraph.testing import *  # noqa: F401,F403
```

That yields one test per rule, plus one that surfaces advisory findings — an
isolated vertex, a stale `PROVISIONAL` — through pytest's warning summary
without failing the build; the normal look of work in progress stays green. A
check added to the tool shows up in every project automatically.

## What `dg check` enforces

It checks whichever stores the project has, and the seam between them when it
has both. Every rule prints its own name, so a refusal is greppable.

**The decisions.** Well-formed unique IDs · legal statuses · no dangling edge
references · at most one active edge per vertex · every `DECIDED` vertex has a
date, source, falsifier and decision edge · `OPEN` vertices carry no answer · no
`DECIDED` vertex resting on an unsettled premise · acyclic · every probe is
`{kind, args}` with a dotted kind and bounded args, every bind a `{kind,
ref}` pair, and no record is bound to one pair twice · every re-affirmation an
answer carries is a dated `{date, note}` whose note is one line
(`reaffirmed_wellformed`). Two warnings: an
orphan, and a vertex left `PROVISIONAL` once its premises are settled again.
(There is no rule about a *waiting* vertex: what it waits on is read off its
edges, so nothing stored can disagree with it.)

**Both stores**, three more warnings and never errors: a one-line field — a
title, an area, a tag, a source — holding a second line, which every door now
refuses and a store written before that may still hold (`one_line_field`); a
prose field that outgrew the synopsis limit (`verbose_field`); and a field this version of
`dg` does not read (`unknown_field`) — carried exactly as written and saved
back, never dropped, so a store written by a newer install is safe in an
older one; the warning names the field and the remedy is to run the install
that reads it. A probe entry or a bind carrying a key nobody reads is the
exception, refused as a shape fault: a criterion's shape is closed.

**The work.** The same well-formedness — ids, statuses, no dangling reference,
acyclic — plus: an edge says which kind it is · a `DONE` task has a
completion with a date and an outcome, and did not finish before its own
prerequisite · a `PARKED`
or `DROPPED` task records why · a reading records its date, note and the
decision it was read against, and is reported if the link it named has since
moved · its probes and binds are well-formed, as a decision's are. Three warnings, each about what stopping work left behind: something
released only because a prerequisite was abandoned, something orphaned by that
abandonment, and parked work holding up something unfinished.

**The seam**, and this is what neither store can check alone. Two errors: a
`because`/`evidence_for` naming a decision that does not exist, and a cycle
across the two graphs. The rest are warnings, because *anything a reopen can
cause must never block a commit* — work resting on a premise under review, and
five ways evidence and an answer can come apart: the work finished and its
conclusion was never recorded; every task meant to inform a question was
abandoned, before or after it was settled; the work stopped without being
abandoned, before or after; and the work reported on or after the answer's
day and never read against it — `dg decide` records a reading for results
already in hand, and `dg confirm --against` is the honest exit for the rest.

**The view.** `decision-graph.md` and `tasks.md` are generated, so a view that
has fallen behind its store is a warning and `dg render` rebuilds it.


## Where to go next

- [How it works, and why](how-it-works.md) — the same model told as one
  project's story, from first question to first reversal.
- [The CLI quick start](quickstart-cli.md) — the commands in the order you meet
  them.
- [The design behind `dg find`](query-framework.md) — why the query language is
  shaped the way it is.
- [Composing in an editor](emacs.md) — the org buffer, its keys, and what
  happens to org markup on the way into a view.
- [Still open](open-questions.md) — the questions this design has not settled.
