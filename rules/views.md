# A view's state

How to write a view of Pilot's dashboard: its state, the query language the projects surface's
data tools read and the dashboard's address carries, `#dash/<state>`. One language serves both
ways: a state in an address a person quotes or a tool hands back reads as this file teaches, and a
state you write is written the same way. What a state may name — the dimensions, the measures,
their values, the time ranges and the quota weeks, the saved views and the quick filters — is
master data, read from `describe_data` when you write (The master data). This file lists none of
it: its examples name a few only to show the form. The engine checks every state you write, and a
refusal says what is wrong and what was probably meant (A refusal).

## A view you show

A state you wrote goes through `read_view` before it is shown to a person, and a link you give is
an address a tool handed back: the `address` of the `read_view` call that read your state, a
section's `address` of `read_work` or a row's `drill`, as the tool wrote it, never a state written
by hand.

The `address` is `#dash/<state>`, the state checked and written in its normal form, its time
range fixed: "this quota week" becomes the week's key and "the last 7 days" their two dates,
so that the link shows a week later what your reply read. A link in a reply is Markdown,
`[its sessions among their peers](#dash/<state>)`, the address whole. Before you give it, read
the answer's `shown`, the view in one line of words, and its `notes`, what is not wrong but
probably not meant: a filter that keeps no row, with the values that would; a median over fewer
than five peers; a range the calls do not reach. Change the state and read it again, or say the
note in the reply. A thing's own page in Pilot's app is its `open`, where it has one.

## Its parts

A state is its parts joined by `&`, each `<part>=<value>`, in any order; the normal form writes
them in its own order and fills in what you left out, `t=qw`, `by=project`, `m=cost.sum` and
`col=none`. A value is percent-encoded where it holds a reserved character, `%2C` for a comma in
it, `%20` for a space, and a bare `~` is none, the row of no value. A thing is one token,
`<dimension>:<key>`, as `find_work` hands it back: what `c=`, `dr=` and `f=` write after them.

- **The time, `t`**: the calls the view reads, by when they ran. A range by its key, `t=l4`, the
  running quota week and the three before, or `t=all`, all time, the one that reads a thing over
  its whole life; quota weeks by their keys, `t=wk,<key>,<key>`, a key the instant the week
  starts, never its label such as 2026-W46, which two weeks may share; or bounds of your own,
  `t=c,2026-11-01,2026-11-07`, a date, or a date and a time of day, in the dashboard's zone, a
  date at the end holding its day and an empty bound open, `t=c,2026-11-01,`.
- **By, `by`**: the dimension each row is a value of. A part, each of its things a row,
  `by=psession`, the Pilot sessions; an attribute, `by=model`; a time, read over time at that
  grain, `by=day`, which the normal form writes `p=time,day`; an order, a part in the order its
  things began, `by=session_start`, written `by=psession&p=order`.
- **The presentation, `p`**: how the rows are drawn, as rows where none is written. `p=table`, the
  rows as a table; `p=time,qweek`, a series over time at a time's grain, a point a quota week;
  `by=psession&p=order`, a series of the By's things in the order they began, for a By that has an
  order; `by=psession&p=lanes`, a lane a thing of a By that is a part, its calls in runs over time
  and the waits between them.
- **The measures, `m`**: the view's columns, one `m=` each, in their order. A measure is a figure
  under an aggregate, at a grain where it is not the figure's own rows: `m=cost.sum`, the cost
  added up; `m=calls.count`, the calls counted; `m=cost.median.conversation`, the median of the
  conversations' costs, each conversation's its calls' sum. A filter in brackets narrows one
  measure, `;` between filters, `|` between values and `!` for the values it leaves out:
  `m=cost.sum(miss=1)`, the cost of the cache misses alone, `m=cost.sum(!source=chat|pilot)`. A
  ratio is one by its key, `m=r:overhead`, or one written out, its name percent-encoded,
  `m=r:Miss%20share:miss_cost.sum/cost.sum`.
- **The drill, `dr`**: the path down to one thing, outermost first, each level
  `<part>:<key>@<the dimension drilled from>`: the view keeps that thing's calls alone. The By
  does not move with it, so a drill you write names the By below it,
  `dr=project:<id>@project&by=psession`, one project's Pilot sessions; a row's `drill` writes
  both for you.
- **The chips, `c`**: filters, one `c=` each, every one holding. `c=source:work` keeps the rows
  of the values named, commas between them; with `!` the others, `c=!model:<value>`; with `~`
  before it, `c=~miss:1`, the chip marks the rows it would keep and keeps them all. On the By's
  rows, `c=@rows,gt,1,cost.sum` keeps those whose measure passes the number, by `gt`, `ge`, `lt`
  or `le`, the number the engine's raw figure, a share's 30% 0.3; on each item,
  `c=@items,ge,0.5,cost.sum.conversation` keeps the calls of every conversation that cost 50
  cents or more, with `!` of those that did not; `c=@outliers` keeps the rows whose first measure
  is an outlier among them.
- **The quick filters, `b`**: the quick filters that are on, by their keys, `b=<key>,<key>`, each
  keeping or marking what it was made to.
- **The color, `col`**: the dimension each row's figures are split by, `col=model`;
  `m=tokens.sum&col=token_kind`, a figure of tokens split by their kinds; `col=none`, no split.
- **The sort, `o`**: `o=asc,label`, `asc` or `desc` by a column, one of the view's measures or the
  row's `label`, its place on the axis, `axis`, or its count of items, `n`; with none, the rows go
  by the first measure, the largest first.
- **The focus, `f`**: one thing, by its token, `f=psession:<id>`. Its row is the `focus`, left
  out of each measure's median, which its peers make: the ended things of its kind, and of its role
  where it has one. A state that is its focus alone is an entry, which the engine fills in: the
  drill down to the thing, By the part below it, its cost and its cache misses, over the quota
  weeks its calls fall in.
- **The items and the reader, `d`, `sel`, `ig`, `it` and `call`**: the drawer under the rows and
  what it opens. `by=psession&d=items&sel=<id>&ig=conversation` opens one Pilot session's
  conversations in the drawer; `d=items&it=conversation,<id>&call=<number>` opens a conversation
  in the reader with one of its calls selected. `read_view` tells none of them: they place a
  person, and a row of calls' `drill` writes them for you.
- **The drawing, `rel`, `mk`, `dw`, `roll`, `lit`, `ev` and `z`**: what the page draws of the
  same answer, a series' band's length alone changing the band. `rel=1`, each figure a multiple
  of its column's median; `p=time,day&mk=none`, a series with no markers, `mk=<kind>` those of a
  kind alone; `p=time,day&dw=dots:out,band:off`, its dots the outliers alone and no band;
  `p=time,day&roll=5,5`, its band a rolling median over 5 items, drawn once 5 are behind it;
  `col=model&lit=~`, the color's value of none lit; `p=time,day&ev=-cache_miss`, a kind of event
  left undrawn; `p=time,day&z=1762905600,1762992000`, the window drawn, in epoch seconds. Write
  one only to show a person the view drawn so.

## Whole views

A handful to start from, each with its placeholders: `<id>` the key in a thing's token.

A thing among its peers — every Pilot session of the project over all time, the focus's row
among them, each measure's median over the others that ended. Without the chip it stands among every
project's; `read_view` with the thing in `things` tells its row whatever its rank:

```text
t=all&by=psession&c=project:<id>&m=cost.sum&m=calls.count&f=psession:<id>
```

Its parts in lanes — the drill down to the thing, By the part below it: each of a Pilot session's
turns a lane, its calls in runs and the waits between them. `read_work`'s `timeline` hands back
such a view of any thing as its `address`:

```text
t=all&dr=project:<id>@project&dr=psession:<id>@psession&by=pturn&p=lanes
```

A measure over the weeks — the median cost of a work item's run in each of the last eight quota
weeks, with its band:

```text
t=l8&p=time,qweek&m=cost.median.psession&c=source:work
```

The events by kind — a thing's events, and how many of each were errors. `read_work`'s
`problems` hands back such a view of any thing:

```text
t=all&dr=project:<id>@project&dr=psession:<id>@psession&by=event_kind&m=events.count&m=error_events.sum
```

The outliers — the work items' runs of the last four quota weeks, those far above the rest
marked:

```text
t=l4&by=psession&c=source:work&c=~@outliers&m=cost.sum
```

## The master data

`describe_data` hands back what a state may name, one part at a call, as it stands at the call.
Read the part before you write what it names, never from memory: the work, the workflow's labels
and the people's views and filters add to it.

- `dimensions`: what `by`, `col`, a chip, a drill level and a focus name, each with its `group`,
  a part, an attribute, a time or an order, its definition, `focus` where its things are what
  `read_work` reads and `find_work` finds, and `closed` where its values are a fixed list; and the
  kinds of marker a series draws, which `mk` names.
- `measures`: the figures, each with its default aggregate and the aggregates and the grains it
  takes; the aggregates, the grains and the ratios, each defined.
- `values`, with `dimension`: that dimension's values, each as its token with its rows and their
  cost, in the scope of the `state` you give, all time where you give none, narrowed by `words`; a
  closed list whole.
- `time`: the ranges by their keys, the quota weeks newest first, each by its key with its label
  and its bounds, and the zone.
- `views`: the saved views, each with its address, a view to start from, and the quick filters,
  each by the key `b=` takes, with what it keeps or marks and its address.

A thing's token comes from `find_work`, by its name, its card or its number, or from a row of
`read_view`.

## A refusal

A state with a fault is refused whole, as the tool's error: a line that counts the faults, a line
a fault, then a line a kind of part refused with a correct example of it. A fault's line opens on
the part as you wrote it, then says what is wrong with it, what was probably meant, "Did you mean
…?", the nearest names by spelling, and what is allowed there, the short list itself or the
`describe_data` call that lists it. This state has three faults:

```text
t=wk,2026-W46&by=psession&m=cost.medain.conversation&c=sorce:work
```

```text
Error executing tool read_view: Cannot read the view because its state has 3 faults.
- t=wk,2026-W46: "2026-W46" is a quota week's label, which two weeks may share, not its key. Did you mean "2026-11-12T10:00:00Z"? A quota week's key is the instant it starts, as in 2025-01-02T10:00:00Z.
- m=cost.medain.conversation: "medain" is no aggregate. Did you mean "median" or "mean"? cost takes sum, median, mean, max and p90, and calls.count counts its fact's items.
- c=sorce:work: "sorce" is no dimension. Did you mean "source"? describe_data("dimensions") lists them.
A time reads t=<range>, t=wk,<week's key>,… or t=c,<from>,<to>, as in t=qw or t=c,2026-11-01,2026-11-07.
A measure reads m=<figure>.<aggregate>[.<grain>][(<filter>;…)], m=r:<ratio> or m=r:<name>:<measure>/<measure>, as in m=cost.median.conversation or m=cost.sum(miss=1).
A chip reads c=[~][!]<dimension>:<value>,…, c=[~]@rows,<op>,<number>,<measure>, c=[~][!]@items,<op>,<number>,<measure> or c=[~]@outliers, as in c=miss:1 or c=@items,gt,1,cost.sum.
```

Mend every fault named, from its "Did you mean" or from the call it names, and call again: one
more call is enough where every line is taken. `read_work`'s refusal of a thing, `find_work`'s of
a kind and `describe_data`'s of its arguments read the same way. A note is no refusal: the view
was read, and its `notes` say what you may not have meant (A view you show).
