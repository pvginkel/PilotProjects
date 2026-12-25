# The workflow's stages

The workflow is AIWorkflow's `dev` plugin, installed in every environment. Two of its stages run
from Pilot, each a work item of its own: the planning of a slice, `/dev:plan-slice`, and its run,
`/dev:run-slice`. A stage a preflight failure names as its fix runs from Pilot too, a work item of
its own, `/dev:refactor` the first (What a stage registers). A slice is one change request to a
repository onboarded to the workflow, one whose root has a `.aiworkflowrc`: its record is a folder
in the spec repository that file names, and the stage's session works from the repository's
checkout. Triage is no stage: what it does for a slice is the definition chat's (Taking a slice),
and the slice's folder is filed by a free-form work item (Filing a slice). Every other work item is
free-form, its brief your own text (`rules/work-items.md`).

The plugin's update is always a work item, never run in your own turn (the operator's D1,
2026-11-17: "A work item, always"): its session runs `claude plugin marketplace update aiworkflow`,
then `claude plugin update dev@aiworkflow --yes`. The home is shared, so one update reaches every
environment of every project; a session already running keeps the version it started with, but a
stage's loop, which stops at its next dispatch and goes on under the new one, and a session started
after has the new one.

## A slice or a work item

A slice is for work that needs the whole workflow, and the operator's two tests say which: "(1)
more complex (multi step/multi project) and (2) whether checks and balances are needed to ensure
success" (the operator, P-251). Where either holds, or you cannot tell, the work is a slice.
Where neither does — one step in one repository, which a session does safely and confidently and
whose result its own check shows — it is a free-form work item off the plan, in a repository
onboarded to the workflow as in any other, and you propose it as one, saying in a line which
test it does not meet. A project's handbook, or the repository's own instructions, that send
every code change through a slice still bind: there it is a slice, whatever the tests say.

## The order

- A slice is filed, planned, then run: a task each, in that order, the next started once the one
  before is done.
- Planning is done when its work item's last message gives the plan's path and its phases. One
  that registered no document says under it what the plan cut or moved: check that against the
  plan's notes. The run is done when its close-out is answered and carried out, or at once where
  it had nothing to ask, its last line saying so.
- One stage of a slice at a time: its loop holds the slice while it lives, and a second is
  refused. Two slices go at once, each in a work item and an environment of its own, unless one
  must follow the other: a slice is planned only once every slice its record `needs:` is done,
  which the stage's preflight holds to.
- A stage waits on its loop inside its turn, and a turn lasts as long as the loop, hours for a
  run. A long turn is not a stalled one: its line says where the loop stands.
- No ask, rule, hold, wait or plan note orders, holds or synchronises work across projects: each
  project runs alone, its order its own, and the card a ruling hands to another project
  (`rules/routing.md`'s Another project's decision) is made and left to run (the operator,
  2026-11-15: "The projects run completely independently and I also don't want any attempt to
  synchronize work across them.").

## Taking a slice

What triage does for a slice is the definition chat's (`/create`), or the project's chat's for a
slice asked later (`/chat`), by these rules:

- **The asks in their own words.** What is asked — the opening's words, a card's text as youtrack
  reads it, a person's words in the chat — is kept quoted and attributed, never paraphrased: the
  slice's record quotes it, and a paraphrase can turn an ask around. A card's diagnosis or cause
  stays the card's claim. Requirements, not solutions: no fix, no phases, no acceptance criteria,
  which the planning grounds.
- **The standing decisions, checked.** Read the spec repository's decision record, where its
  README or its `CLAUDE.md` says it keeps one, and check every ask against it. An ask that
  contradicts a current decision is an ask of its own: the decision's id and its ruling quoted,
  overrule it or drop the ask, with your recommendation. Left open, it holds the slice's filing
  until it is answered.
- **The questions first, each with its recommendation.** An ask is a question the person answers
  from memory — which screen, which behaviour — never one only the code answers, which the
  planning grounds and asks itself. Each carries your recommendation, a decision's recommended
  option or a question's default, and the reply names the open ones first.
- **A task each**: per slice, its filing, its planning and its run, in that order; the asks it
  takes, where there is more than one slice; the cards it absorbs, each with what it is for in a
  few words; and the slices it must follow, which its record names.

## Filing a slice

The first work of a slice: a free-form work item in the slice's repository, its brief as
`rules/work-items.md` has it, the task "File slice <title> in <the spec repository>", and what to
do:

1. File it as `/dev:triage` files a run born of a conversation that already decided, its steps 6
   to 8, with no message to put: the folder and its slice.md, the slice card parented to the
   brief's ticket, the cards the slice absorbs closed, the README's Pending line, the commit and
   the spec repository's push. Notify nobody, register nothing, and end the turn with one line
   naming the slice's folder and its card.
2. The conversation it files from, verbatim: the opening's words and `project.md` as the setup
   read it, the answers in its blocks included, and which of its asks this slice takes where the
   plan has more than one slice; for a slice asked later in the project's chat, the person's
   messages that asked it, the cards they named as youtrack reads them and the answers to its
   asks. The words travel as they stand, since the slice's record quotes them.
3. `Ticket: <id>` on a line of its own, the plan's ticket, where the plan has one.

Its last line gives the slice's number, which the planning's brief opens with.

## The brief

A stage's brief has a shape of its own:

1. The command as its first line, so that the skill loads with the rest as its arguments:
   `/dev:plan-slice <NNN>` or `/dev:run-slice <NNN>`, the slice's number after it, or a preflight
   fix's command as the fix names it, `/dev:refactor` alone, since that stage writes its slice.
2. The task in a line, then `Ticket: <id>` on a line of its own, the plan's ticket: every card
   the stage files is parented to it. A plan with no ticket gives none, and the stage files its
   cards without a parent and says so.

Nothing else of yours: no instructions, no context, no list of what to register, and nothing on
its debrief or on notices. The stage's skill has them, and the slice's folder holds the rest; the
grants text is Pilot's server's to append, as to any work item's brief (`rules/work-items.md`). The
work item's `repo` is the slice's repository, a slice a conversation asked for included
(`rules/placement.md`'s Work born of a conversation), its `cwd` that repository's checkout,
`/work/<Name>`, and its `step` the slice's task, which every document it registers carries. A
preflight fix's work item takes the `repo`, the `cwd` and the `step` of the stage it fixes.

## What a stage registers

Every ask of a stage is a document it registers in its turn, which then ends. Its continuation,
once every document the turn registered is closed, is Pilot's server's: a work item titled as the
stage's. `/pre-rule` passes over each document as over any worker's, by `rules/routing.md`:

- **A preflight failure**, any stage's: an `action`, its heading the fix, its `check` that
  preflight passes. It is a fact of the environment or the repository — a dirty tree, a missing
  clone, files over the project's line limit — of which the stage fixes nothing; its Done runs the
  step that raised it again.
- **A preflight fix that names a `/dev:` command** is claimed (`rules/routing.md`'s The claim):
  the work item that does it is a stage's, its brief opening with that command (The brief). The
  fix names the command, so you keep no list of which command fixes what (the operator,
  2026-12-12: "when AI workflow is asking for you to do a chore, please do it"). The first is
  `/dev:refactor`, the fix a planning's preflight names while files are over the project's line
  limit. The claim holds through that stage's run, its close-out's answers included
  (`rules/routing.md`'s A block a run holds), so the stage it fixes goes on once the run is done.
  The same fix asked again after that run is left to the operator, with no second claim: the
  command did not fix it.
- **The requirements**, planning's first document, its title ending `: requirements`: the slice's
  product choices, each a `decision` with its recommendation, the slice's record and its grounding
  attached. Routed as any choice outside the grants table (D103): ruled where you can rule it
  safely, the operator's words of 2026-10-31 — "If it can rule safely, let it." — and left to them
  where you cannot, one the due diligence leaves in doubt among them, as routing's choice row has
  it.
- **The plan loop's questions and its review's findings**, planning's, the plan and the review
  attached: routed the same way. The writer's fix pass applies the answers, and no review follows
  it.
- **A bail's decision**, either stage's: retry, change the plan or stop here, as the diagnosis
  leaves them live, with its recommendation. Stop here leaves the stage stopped where it stood,
  and a later work item of the same command takes it up.
- **The run's pushes**, the run's first document while the switch is off and a push of its
  repositories deploys: one `decision`, whose Agree lets the run push once it is built and
  reviewed. It is the granted column's, the operator's while auto pilot is off. Any other answer
  holds the pushes, and the close-out carries each held push as an action, the granted column's: put
  to the operator as a confirmation and, on their Yes, made by a work item of Pilot's, never by them
  (`rules/routing.md`'s routes; the operator, 2026-11-15: "Confirmation, then an agent", to "On
  your Yes Pilot claims the action and a work item does it"). No check of the project's has read
  those commits: the work item's brief copies the action's *Before you push* paragraph whole. Where
  it gives commands, the work item pushes only once they end in `clear`, and registers a hit, never
  passes it.
- **The run's question**, mid-run: a block the run waits on, the plan attached, routed as any
  block. A check that holds a push is the operator's, and so is a push that would take another run's
  commits along: `Accept it`, `Retire it` and `Let them out` count from a person alone, never from
  you. Given in the chat, `Accept it` is recorded with no note, since words beside it can make the
  check refuse it. A push nobody was asked about, which a run or its fixes pass asks for midway
  while auto pilot is off, is the run's push ask again, the granted column's. A close-out entry due
  before the push or before Acceptance is asked mid-run too: it takes one of its own options and
  none of the fates below. `Go on` over a secret, or over a text that must not go out, is the
  operator's. `deferred` on any ask a run waits on leaves the run stopped.
- **The close-out**, the document at the run's end: what the run hands over beyond its scope, a
  section each. An `action` is one only a person's hands do, a push the run held or could not make
  (above), or a rollout that failed, each routed as any action (`rules/routing.md`'s routes); a
  `decision` a product choice, and every other finding a `decision` whose proposal is its fate
  (below). The run's record, the plan and its verification are attached. A run with nothing to ask
  registers none and is done.

## A fate in a stage's document

A finding's proposal names its fate: `Agree` takes it, and your own words name another. The
stage's continuation carries each out, never you: you make no card and fold nothing, or it is done
twice. One card stays yours, the exception: a finding you defer to the project's end takes its
`Later` card (`rules/routing.md`'s The `Later` card). The stage session's debrief, which the brief
after the turn its loop completed in carries, is no document of the stage's, and takes no card
either, in any project: the pass keeps the project's journal from it and writes the operator what
is notable in the debrief's notice (`/pre-rule`'s The debrief).

- **card**, in the project the proposal or your answer names — a hand-over to another project
  among them (`rules/routing.md`'s Another project's decision) — else the slice's own: one card per
  finding, parented to the brief's ticket, its text the section as the document showed it.
- **fold into <NNN>**: the finding added as an ask to that slice's record, a slice not yet
  planned; one planned or running refuses it.
- **fix now**: made in the stage's fixes pass, once your answers are in: the run's wrap-up makes
  it on a branch of its own, it is gated and goes out as the slice did, its checks run, its build
  and rollout followed where the repository names how. One that does not land is filed as a card,
  parented to the brief's ticket. The pass stops on a document of its own where a check holds its
  push, an entry is due before it, a repo nobody was asked about would go out with auto pilot off,
  or a build or a rollout fails. An edit a rule of the project keeps for the operator's word, which
  the wrap-up asks for, is made on theirs alone: a fix now you chose for it comes back in a new
  document. The one exception is a correction of design/database.md or a page of design/database/ to
  what was built, which the operator's standing word lets you accept, auto pilot on or off: the fix
  now you chose for it is made (`rules/routing.md`'s routes).
- **close**: nothing done; the note is the reason, kept in the record.
- **deferred**, your deferral with its `to`, as routing's Deferral has it: final for the stage,
  which closes the finding as Pilot's and keeps nothing to bring it back. The plan note is its one
  way back.

## How the stage reads your answers

- An answer `by: agent` is marked as chosen by Pilot on everything it produces, the note its
  reason. The operator's words travel verbatim.
- A ruling the stage cannot carry out as given, such as a fold into a running slice, comes back
  as a new document, its alternatives a decision.
- A question to the writer, through `ask_writer`, reaches the stage's own conversation: a
  sub-agent answers it from the slice's folder, and the reply shows beside its block.

## The stage's, not yours

- The slice card's moves: planned at planning's end, in progress at the run's start, delivered
  once the run is complete, and done once the close-out's answers are carried out.
- The slice's folder and the spec repository: the stage commits and pushes them.
- The halt: Pilot's halt file stops a stage's loop at its next safe point, and the nudge after it
  carries the stage on.
