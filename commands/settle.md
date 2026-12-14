---
description: Settle an open question together — what it asks, a small example, a proposal, and nothing recorded until you run it again with `accept`
argument-hint: <D0n> | info | example | proposal | accept | stop
allowed-tools: Bash(dg show:*), Bash(dg find:*), Bash(dg context:*), Bash(dg node:*), Bash(dg procedure:*), Read
---

The person is settling an open question **with** you. They typed: $ARGUMENTS

The first word they typed says what this is.

**`accept`.** They accept the answer you last showed them, with whatever they
wrote after the word as their amendment to it. Record that with `dg decide` and
`dg apply`, and nothing they have not seen. If you have shown them no answer,
record nothing and say so.

**`stop`.** They are done without an answer. Record nothing, and say in a line
where the question stands.

**`info`, `example` or `proposal`.** They want to see again where things stand.
Show that one thing, from this conversation, and wait: no new research, and no
argument for the answer. These neither start the settling nor end it. If no
question is being settled, say so, and that `/dg:settle <id>` starts one.

- `info`: what is being decided, in a few lines. The question, what turns on it,
  the options in a line each, and what is still unresolved between you.
- `example`: the running example, whole, with what each option does on it. That
  is the latest one you and they were working from, not an aside that
  illustrated a side point. Words after `example` ask for a new one: build it,
  and say whether it replaces the running example or stands beside it.
- `proposal`: exactly what `accept` would record now, every field in full: the
  answer, the falsifier, the source, and any question it opens. If the talk has
  changed the draft since you last showed it, show the changed one and say in a
  line what changed. If there is no proposal, say so, and that `accept` would
  record nothing. If you no longer have its exact wording, say that too, and
  show what you write in its place as a new draft.

**Anything else names the question.** If it names none, run `dg show`, list the
ones marked *decidable now* with a line on what each asks, and let them pick. If
the one they named waits on an unsettled premise, or is already decided, say so
before going further.

Read first. `dg context <id> --full` gives the question, the rule that would
settle it and the premises under it. `dg procedure` prints how this project
decides, if its owner wrote that down, and where it says how a question is
settled it wins over what follows. Then read whatever the question cites.

Then follow "Settling a question with a person" in the dear-guide skill, loading
the skill if it is not loaded. In short: the question in plain words, the
smallest example with the options side by side, a proposal if you have one, and
then as much back and forth as they want.

`dg decide` is refused from here until the person types this command again with
`accept` or `stop`. A yes in conversation does not lift it, and neither does
running the command yourself. So when you show an answer, end by naming the
command they accept it with: `/dg:settle accept`, or `/dg-settle accept` on
opencode.
