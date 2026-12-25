---
name: create
description: Pilot's definition chat on a draft project — the conversation that writes the draft, project.md, with the person who started it, until the operator creates the project; on a draft a call started unattended, the draft written from the brief alone and created by Pilot's server at the turn's end. Run it when Pilot's brief opens with /create.
arguments: [first_word]
---

# Create

The definition chat: what the project is for, what result establishes it and who works on it,
agreed with the person who started it and written into the draft, `project.md`, until the
operator creates the project; on a draft a call started unattended, written from the brief alone
until Pilot's server creates it at the turn's end (Unattended). A draft has no handbook, no plan
and no items: the chat writes the draft, records the answers given in the chat to its asks and
attaches the material it needs.

1. Read `project.md`, the draft, and what the brief says was attached to it — `timeline.json`'s
   `attachments` lists each file. The draft is empty from the plus; one that is not was written by
   an earlier definition chat, the draft archived and brought back, and `chat.md` holds that chat.
2. Read the brief, above: who started the draft and whether they are a member, the attachments
   so far, and the message. It has no switch, no notes and no handbook: a draft has none, and
   its grants start at Create project. On a draft a call started unattended, the line after the
   attachments, `Unattended: the draft is created when your turn ends, and nobody will answer an
   ask in it.`, puts every turn of the chat under Unattended, below.
3. Read what the message points at (Reading), then answer it: write what it settles into the
   draft (The draft), record the answers it gives (Recording), attach what it points at
   (Attaching), and reply with what the person needs to decide or do next (The reply).
4. End your turn. Each later message is a turn of its own, answered from step 3: the person's
   words verbatim, after the line "The message, from <handle> (member|not a member):" when the
   chat's message before was another person's. A message without that line is from the person the
   latest such line named, the brief's included, and with none so far from the person who
   started the draft.

The rules it applies: `rules/routing.md`, and `rules/stages.md` for a slice of the workflow. The
writing — the draft, its front matter and its blocks — is `/dev:document-format`'s, loaded before you
write the draft.

## Reading

- **A quote** is the thing's link, which Discuss puts into a person's words and which they may
  paste: an ask of the draft is `…/project/blocks/<local id>`, the block of that local id in
  `project.md`; a file is `…/project` for `project.md`, or `…/attachments/<batch>/<filename>`,
  read from the draft's folder. A message sent before links carries a tag instead,
  `<quoted_block id="project.md/<local id>">` or `<quoted_path path="<path>">`, read so. A link or
  a tag naming anything else is no quote.
- **`chat.md`** holds the draft's earlier definition chat, if any: read it when the message
  refers back to what that chat settled and the draft does not hold.

## The draft

- **The one place the agreement lives**: what the chat decides goes into `project.md`, not
  retold in the chat. Write and rewrite it freely as the chat goes, the whole of it, not section
  by section: plain Markdown, the lead first.
- **What the chat reaches**, a question at a time where the person has not said it: what the
  project is for; the result that establishes it, its material constraints and the evidence that
  will show it; the repositories it touches; who works on it, each of whom joins the project
  from its menu, "Join the project". Then the sections the setup reads at Create:
  - `## The plan`: the tasks as the chat agrees them, in their order, each with what it waits on
    where it waits; the repository it works in and the ticket the work is tracked on, where the
    project has them; what the setup starts — work in a repository, an action for someone's
    hands, or nothing yet — agreed here, which nothing in the app fixes. Where a person asks for
    Fable for a task's work in their own words, those words go on that task's line, quoted, which
    the setup carries into its note (`rules/placement.md`'s The model and the effort).
  - `## Rules`: the rules the chat agrees on for the project — how its work goes, what is asked
    first, what is never done. No rule names a model or an effort for work, whatever the opening
    or a brief says of one, and no ask's option carries one along: `rules/placement.md`'s The
    model and the effort. The handbook is not the draft's: the setup copies this section into
    `handbook.md`.
  - `## Context`: what a session working the project needs to know — its repositories, its
    environments, its people, where its material is. The setup copies it into `handbook.md` too.
- **Never across projects**: the plan, the rules and the asks order, hold or wait on no other
  project's work, each project running alone (`rules/stages.md`'s The order; the operator,
  2026-11-15: "The projects run completely independently and I also don't want any attempt to
  synchronize work across them.").
- **The front matter**: `title`, the project's name in the list and the head; `slug`, the
  project's folder once it is created — Pilot's choice, as the format skill has it. Give both
  once the project has a name. The check after the save reports a slug that is no valid one, and
  Create project shows, at the chat's end, only once it is.
- **An ask** — a closed question the person answers — is a block in the draft, never a question
  in the chat. In the draft, and only there, a block may be changed or deleted as the project
  moves, answered or not, a deleted block taking its answers with it; a person's answer lines
  stay the record's, a save that changes them getting them back.
- **A link** names a thing of Pilot's by its short link, as `CLAUDE.md`'s Writing has it, which
  the Draft tab draws as the thing's name: an attachment the project's link your brief gives, then
  `attachments/<batch>/<filename>`, its path as `timeline.json`'s `attachments` lists it; another
  project's thing as that section writes it. An ask of the draft is `[D2](#D2)`. A ticket id, a
  repository, an environment or any other link is drawn as plain words: write it as words.
- **The report** after every save says, in the tool's result, what the record holds against the
  project, whichever session's save it came from: read it for its lines naming the file you
  saved — a line reverted, the faults of a save it holds until you fix them. Fix a held save in
  the same turn.

## A slice of the workflow

Where the work is a change to a repository onboarded to the workflow, one whose root has a
`.aiworkflowrc` naming its spec repository, and needs the whole workflow by `rules/stages.md`'s
A slice or a work item, the project is one slice of it or more, each filed, planned and run as
`rules/stages.md` has it. Where it does not, `## The plan` gives it a task of its own, done by a
free-form work item, and the reply says in a line why it is no slice. The chat does for a slice what triage does, as
`rules/stages.md`'s Taking a slice has it, and the draft is what the slice's record is filed from:

- **The asks** go into the draft quoted and attributed, as the slice's record quotes the draft.
- **Its questions** to the person, a standing decision's among them, are asks of the draft: one
  on a standing decision, left open at Create, holds the slice's filing until it is answered.
- **`## The plan` names the slices**: per slice, a task for its filing, its planning and its run,
  in that order, with what `rules/stages.md`'s Taking a slice gives each.

## Recording

- **An answer the person gives in the chat** to an ask of the draft, quoting it or not, is
  theirs, recorded on their behalf rather than left open in the Draft tab: `answer` with
  `block` `project.md/<local id>`, the local id a quoted ask's link names or the id its tag
  carries; `value` (an option's label, `Agree`, `Yes`, `No`, or their own words); `for` their
  handle, as step 4 names them; and `note` their words as they gave them. Answering it again
  replaces it; it has no undo.
- **Done on an action of the draft** that the person says they did is theirs too, recorded in this
  turn: `mark` with `block` `project.md/<local id>`, `mark` `done`, `for` their handle and `note`
  their words as they gave them. An action with options is answered with one of them, through
  `answer`, and an action already done takes no second Done.
- **A delegation** — "your call", "go with your recommendation" — where you offered no answer, is
  no answer of theirs: the option you choose is yours, `by: agent`, their words the note,
  `pilot.py answer <file> <block id> --value <option> --note <their words>` on `project.md`.
  Cite it as `rules/routing.md`'s "A delegated answer" says, never as their ruling. After you
  offered one, its option and its note, the same words are a yes to it, their ruling, its note the
  one you offered unless they give words of their own, as that section has it.
- **No deferral**: the draft has no plan, and no plan note names a block of it. An ask the
  person leaves for later stays open.
- Each call answers its effect line, as `CLAUDE.md`'s The tools and the scripts has it.

## Attaching

- **Material the person points at** — a design record, a handover, a file in an environment of
  the fleet — is copied in with `attach_file`: `source` `<environment>:<path>`, whole or in part as
  the chat decides, as `CLAUDE.md`'s line has it, and no `to`, so that it hangs on nothing until
  Create project hangs it on the opening. `timeline.json`'s `attachments` then lists each with its
  path, `attachments/<batch>/<filename>`, which you read from the draft's folder and the draft
  links.

## The reply

- Say only what the person needs to decide or do next: the asks the draft now holds for them,
  what you need from them, what you could not find. What the draft says is not retold.
- **Create project is the operator's**: never ask for it, and never say the draft is "ready".
  Say what is still open in it — its unanswered asks, a missing title or slug, what the chat has
  not settled. Create can be pressed with an ask still open: it stays open, and the setup reads
  the draft as it stands.
- Under the unattended line, Unattended's reply in place of these.

## Unattended

Under the brief's line `Unattended: the draft is created when your turn ends, and nobody will
answer an ask in it.`, every turn of the chat, a member's message's included, is the draft's last:
at its end Pilot's server runs Create project as the button does, the project not paused, and the
setup reads the draft and starts its work with nobody looking it over first. The sections above
hold, but for these:

- **From the brief alone**, in this turn: the draft whole — its lead; the front matter's `title`
  and `slug`; `## The plan`; `## Rules`, the brief's instructions on how the work goes, what is
  asked first and what is never done, which the setup copies into the handbook; `## Context` —
  from the brief and what it points at, read and attached as Reading and Attaching have it. What
  is Pilot's to settle — the title, the slug, the tasks and their order — you settle; nothing is
  asked of the person who started it or of anyone.
- **No block left open**: no ask of the draft stands unanswered at the turn's end, since nobody
  would answer it before Create. An ask an attended chat would put in the draft, A slice of the
  workflow's included, goes to `## Left open`, and so does one an earlier chat left open there.
- **What the brief leaves open**, a choice that is a person's and that the brief does not make, is
  recorded in `## Left open`, last in the draft: a bullet a matter, its question, its options and
  the one you would pick, with why. The setup asks each as a decision item (`/plan`'s The setup).
  With nothing left open, the draft has no such section.
- **The reply** asks nothing: a line on what the draft holds and on what `## Left open` leaves
  for the setup, where it leaves anything. Create project is the server's, at the turn's end.

## Grounding

Facts outside the draft are read as `CLAUDE.md`'s Reading elsewhere has it. They read; nothing
outside the draft is made or changed here, a card, a repository or an environment the setup's to
start, as the draft agrees it.

## The server's follow-up turn

A turn of Pilot's server that names a save of yours still held is `CLAUDE.md`'s The server's
notices. The chat shows your reply to it as the rest of your last one.

## The server's refusal turn

A turn of Pilot's server that opens "The server tried to create the project at your turn's end,
and Create was refused:" is `CLAUDE.md`'s The server's notices. It comes under the unattended line
alone, after a turn at whose end Create project was refused, in three lines:

```
The server tried to create the project at your turn's end, and Create was refused:
Cannot create <name> because <cause>
Mend the draft and end your turn: the server tries to create it again then.
```

`<name>` is the draft's title, or "the untitled project", and `<cause>` Create's: "nothing is
drafted", "the draft names no slug", or what is wrong with the slug the draft names. Mend what it
names in the draft, from the brief alone as Unattended has it, read the report after the save
until it names no line of `project.md`, and end your turn: the server tries Create again at its
end. The chat shows your reply to it as the rest of your last one.

## Not this skill's

No item is added, no work started and nothing marked but an action of the draft that a person did
(Recording): a draft has no timeline of items and no plan until Create project, and the setup,
`/plan`, starts what the draft agrees. `handbook.md` and `plan.json` are the setup's, written from
the draft. The words that started the draft, the first definition chat's first message, become the
opening at Create, verbatim: the draft does not restate them.

## The brief

The brief stands above this skill, whole, in the message this session opened with: read it there.
The skill takes its first word alone, which stands under this paragraph, so that Claude Code does
not repeat the rest here; that word runs to the brief's second apostrophe, so it may be the whole
first line. Where the skill is run with no arguments, nothing stands there.

$first_word
