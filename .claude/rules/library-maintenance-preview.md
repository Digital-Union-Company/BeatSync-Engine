---
paths:
  - src/beatsync_fork/library_cache_report.py
  - src/beatsync_fork/library_cache_records.py
  - src/beatsync_fork/library_inventory.py
  - tests/test_library_maintenance_preview.py
  - tests/test_library_missing_sample.py
  - tests/test_library_source_preview.py
  - tests/test_library_large_library.py
  - tests/test_library_shared_cache_scope.py
---

> Scoped rule. The always-loaded constitution is the root `CLAUDE.md`; operating policies are in
> `.claude/rules/operating-policies.md`.

# The Media Library maintenance preview (R14-A/B, through the R14 shared-cache scope)

Read-only, in the strong sense: this surface **has no action**. There is no delete, clean,
quarantine, migrate or rename control anywhere in it, and a missing source is an observation to
check by hand. Adding an action is a separate, separately approved increment — it is not a
follow-up this preview implies.

## Who owns what, and why there is exactly one of each

| layer | module | owns |
|---|---|---|
| A1 | `library_inventory` | filesystem verdicts: `PRESENT`, `MISSING_CONFIRMED`, `ACCESS_DENIED`, `ROOT_UNREACHABLE`, `UNKNOWN`, `NOT_INSPECTED`, and the finalisation that turns a provisional finding into a confirmed one |
| A3 | `library_cache_records` | one bounded pass over one explicitly selected cache folder; six independent rungs per record |
| A5 | `library_cache_report` | **every number**, with its unit, exactness, population and basis. Pure: no filesystem call, ever |
| F-3 | `gui.py` `_f3_*` | orchestration and display only |

**A5 is the only producer of a figure.** A panel that computed its own count would be a second
authority that can disagree with the one printed beside it.

## The increments, and what each actually added

* **R14-A** built A1/A3/A5 and the inventory panel.
* **S1** supplied A5 with finalised source verdicts, behind a second default-off tick. Axis D
  stopped answering *not assessed*.
* **S2** printed a bounded sample of confirmed-missing source **paths**. Display only.
* **S3** made it **measurable**: a candidate is a RECORD, counted and sized.
* **S4** made it work on a library too large for one pass, and gave the result a summary.
* **S4 final acceptance** closed four integration findings in the committed S4 candidate: the
  source opt-in gated only the display (F5), the progress line divided one population and printed
  another (F6), the summary and the candidate block derived one total two ways (F7), and the
  newest-inspection latch was process-global and stranded other sessions (F8).
* **R14 shared-cache inspection V1** added an explicitly selected second scope: the record half
  can inspect the configured SHARED analysis cache instead of this installation's own. Read-only,
  default local, fail-closed, and a shared selection that cannot be honoured is refused with its
  reason rather than quietly served from the local fallback.

## A candidate is a record, and seven things must hold

Three are met before the preview runs, by axis D itself: a **verified inspection root**, a
**finalised confirmed-missing verdict**, and **no unresolved or provisional verdict** (A1 demotes
both to `UNKNOWN` in `LeafVerdict.published`, which is why `published` is read and `verdict` never
is). One is structural and upstream: **no reparse-point escape** — A3 never classifies a proven
escape as a record, and A1's `may_descend` refuses to enter one, so a source behind an escaping
link is never inspected and can never publish a confirmation.

Three are checked in `_candidate_preview`, because they are about the record rather than its
source: **parsed**, **in scope**, and **a positively observed, unchanged identity**.

**The admission test is axis D's own.** `_source_state_figure` hands out the records it counted,
captured at its single `_finalised_confirmed` site. Do not write a second "which sources are
missing?" rule anywhere — that is the one change that would let the preview disagree with the
figure printed above it.

## Identity: a stat, never a second read

A record can be measured and then replaced. Rung 4 (`transport`) answers exactly that question and
**re-opens the payload** to do it, so a read-out must not request it — on a large cache it roughly
halves what a byte budget covers.

So A3 carries out the `(size, inode, device)` tuple it **already computed** at the size gate
(`CacheRecord.identity`, zero additional I/O), and the caller re-observes it with
`observe_identity` — one `lstat`. Size alone is not an identity: a record replaced by one of equal
length is invisible to it, and `os.replace` moves the **inode** (measured 40/40, against 5/40 for
`st_mtime_ns`, whose resolution is coarse enough that a fast write lands inside one tick).

`UNOBSERVED_IDENTITY` is `(-1, -1, -1)` and is unreachable for a real entry, so **failing to look
fails closed**. A record that changed, or that could not be re-observed, is set aside with its
reason and makes both figures a floor. With no identities supplied, nothing is a candidate.

## Exactness is A5's, and a bounded display is never a count

The byte figure is `EXACT` only when axis D is exact **and** no confirmed record was set aside.
Otherwise `LOWER_BOUND`, labelled a FLOOR on the same line as its number. A record that was set
aside might well be a candidate, so one is enough to demote both figures.

Three rules that keep the read-out honest, and which the suite pins:

* **the count is printed from the `Figure`, never from the list.** The list is bounded
  (`F3_CANDIDATE_MAX_SHOWN`) and the count is not; when the list is shorter the line says so;
* **bytes are *logical record bytes*, never reclaimable storage.** No allocation, cluster slack or
  metadata is measured, and nothing is removed;
* **records and paths are different units.** Two records naming one missing source are two
  candidates and one sampled path. Never present either as the other.

## Bounds: raise the continuation, not the ceiling

`F3_CACHE_MAX_REPORTED_NAMES = 100` is a **memory** cap, not a work cap — `read_records` reads
every record up to `max_records` regardless. It is nonetheless the binding constraint on exactness,
and S3 deliberately **did not raise it**:

* `test_d2` pins every panel bound at or below A3's own default (200). A panel running ten times
  looser than the library it calls is the drift that rule exists to catch;
* the detail list is what `_f3_source_verdicts` is fed, so widening it turns a display constant
  into the thing that decides how much filesystem work the source pass does.

Large caches are served by a **bounded continuation** inside the existing reader:
`read_records(resume_after=<name>)` skips to a position in the already-`sorted()` listing, and
`RecordInventory.last_examined` says where to resume. A continuation pass re-lists the folder
(`listdir` materialises it; that is unavoidable) and **re-reads nothing**.

The key is a **name, not an index** — a folder that gains or loses an entry between passes would
otherwise silently skip or repeat one. And a resumed pass never claims folder completeness for its
window: `entries_listed` is the whole listing either way, and joining passes up is the caller's job.

### S4 drives it, and the cursor had to be fixed first

The continuation shipped in S3 **lost records**. `last_examined` was assigned when an entry was
*seen*, before the `max_records` and `max_total_bytes` breaks, so a window that stopped on either
advanced its cursor past an entry it had never consumed and the next window began after it: the
record appeared in no window at all. Measured before any edit, by joining windows and comparing
their union against the folder — 6 records, `max_records=2`, records 3 and 6 gone.

The cursor is therefore **committed on completion, never on sight**. The name is parked in
`pending` and promoted either by the *next* iteration or by the `for…else`; `break` — how every
ceiling leaves the loop — skips `else`, so an uncommitted entry can never become the cursor.
`test_l1` measures it at all three ceilings and `test_l6` pins the shape, because a behavioural
test only catches this when a ceiling happens to land on the right entry.

**Forward progress is the other half.** An entry larger than the whole byte budget can never be
consumed by any window, so it is classified `PARSE_TOO_LARGE` and *passed* — the cursor moves.
Without that the continuation would retry it forever. Note what this does **not** do: the entry
was enumerated and classified, so the record count stays exact and only its contents are unknown.
That matches the per-record ceiling's long-standing behaviour exactly; see `test_l4`.

### The window IS the detail list

S3's pass read up to 2 000 records and kept 100 details, so 1 900 records were read and then
discarded before their source state could be assessed — and resuming could not recover them
without reading them again. So `F3_WINDOW_RECORDS` is passed as **both** `max_records` and
`max_reported_names`: every record a window reads is retained exactly long enough to be assessed,
then released. Memory is bounded by the window, coverage by the window ceiling, and neither by the
display cap any more — `F3_CACHE_MAX_REPORTED_NAMES` is still **100** and was still not raised.

Measured on a synthetic 15 000-record cache with candidates planted on the window boundaries:
**75 windows, 15 000 records assessed, 303 of 303 candidates found, 15 000 payload opens — 1.000
per record, none opened twice — in 12.6 s.**

### A name cursor is not a filesystem snapshot

The cursor is a name *inside one folder*, so it only means anything while that is still the same
folder with the same contents. Three demotions, none of them optional:

* the listing size the first window saw is compared with the last window's; a change means entries
  may have been inserted behind the cursor or removed ahead of it, and no join is a folder total;
* the **cache folder's own** `(size, inode, device)` is re-observed between windows, so a
  repointed junction or a remapped drive letter stops the inspection instead of resuming a name
  into a different directory;
* `join_window_figures` grants `EXACT` only when every window was exact **and** the last window
  exhausted its listing with no bound **and** the listing was stable **and** the folder identity
  held. Any one failing yields a floor — the same rule A5 applies inside one window, applied once
  more across them.

**Stat identity is not a content hash.** S3's panel text said a candidate was still
"byte-for-byte" the record that was measured; it is not, and S4/F3 corrected the wording. The
comparison is `(size, inode, device)` against one fresh `lstat`: it catches a *replaced* record
(`os.replace` moves the inode) but an in-place rewrite of identical length is invisible to it.

### A fully-covered large inspection is still a labelled FLOOR

Measured and deliberately kept. All 15 000 records are assessed exactly once, so the count is in
fact complete — but a window that stops on its record ceiling **recognises** the entry it could
not consume, and A5 demotes any figure whose population contains a recognised-but-unparsed record.
Per window that is simply correct. Across the join it is pessimistic, since the next window parses
that very entry.

It is kept anyway: undoing it means reconciling "recognised here, parsed there" between windows,
and A3 reports those as counts rather than names, so the reconciliation would rest on an inference
about *which* record it was. This subsystem understates certainty rather than asserting it. The
answer is a floor with its reason printed — never a total derived from a guess. `test_w2` remains
the positive `EXACT` control, on a folder small enough for one window.

For the same reason the summed `records_recognised` is **never published**: on the 15 000-record
fixture it reads 15 074 across 75 windows, which is an impossible count for that folder.
`records_assessed` is the honest population.

### Progress, and the thread that was not allowed

A 12.6 s inspection must not look frozen. Progress travels out of the inspection through
**generator frames** — `_f3_*_iter` are generators, the list-returning functions beside them are
thin drains, and a window boundary is a `yield` rather than a callback. 75 progress frames reach
the box on the large fixture.

A worker thread and a queue were tried first and `test_i4` refused them: `threading` and `Thread`
are banned anywhere in this call graph, because that guard's whole claim is that this read-out is
not a render. The ban was right, and generator frames deliver the same thing with no concurrency
at all — one stack, no shared mutable state, nothing that could touch a Gradio component off the
handler's own thread.

**A percentage is printed only when its denominator describes the same population**: entries
**consumed** over entries listed, both from the same reader. The moment the listing size changes,
or more entries are consumed than were listed, the percentage disappears and the count is shown
alone. There is no fallback denominator and no estimate. See S4/F6 below for why the numerator is
`entries_consumed` and not `entries_examined`, and why it is not `records_assessed`.

**A superseded inspection publishes nothing.** Admission is the existing newest-wins token
(`_f3_begin_inspection` / `_f3_is_current`, read under its own lock) — the same mechanism
`render_invocation_state` uses, not a second coordinator. An older inspection is drained to
completion and its answer discarded, because this read-out holds no cancellation token; it is not
a render. There is deliberately **no** "superseded" message, since writing one would be the
overwrite the latch exists to prevent. **The latch is keyed per browser session** — see S4/F8.

### The summary is A5's, including its labels

The compact summary sits **above** the detailed report and is rendered by
`library_cache_report.summary_lines`. The panel supplies labels, status values and scope strings
and computes nothing: `test_g1` forbids the panel authoring a figure and `test_g4` forbids `sum(`
in its bodies. A first draft declared a panel template for every summary line while A5 rendered
its own literals, leaving eleven dead constants and two authorities for one string. They are
deleted rather than wired.

## S4 final acceptance — four integration findings (F5–F8)

S4's own four findings were closed and its measurements stand. Reviewing the **committed**
candidate as an integrated surface then found four more. Each was reproduced on that exact tree
before anything was changed, and each correction is about one of them.

### F5 — the second opt-in gated the DISPLAY, not the WORK

`_f3_windowed_inspection_iter` did not take `inspect_sources` at all, so it called
`_f3_source_verdicts` and `_f3_record_identities` on **every window regardless**. Measured with
records ticked and sources NOT ticked: one source-verdict pass, one identity pass, one real
`list_directory` of the operator's library folder, three `probe_root` observations — and a summary
publishing `confirmed-missing candidate: 3 records (exact)`, a figure derived entirely from
evidence nobody asked for.

The flag is threaded through and resolved once, with the panel's own fail-closed `is not True`.
With records ticked alone the inspection now makes **no** source probe and **no** identity
re-observation: measured 0, 0, 0 against the same fixture, with both ticked still 1, 1, 1.

**The four checkbox states are four different answers, and one of them is not a zero.** With
source checking off, nothing looked — so the candidate axis reports NOT ASSESSED, the
distinct-candidate-paths count reports not assessed too (it is a count *of candidates*), and the
progress line **omits** its candidate clause rather than printing `0 candidate(s)`.

### F6 — the progress line divided one population and printed another

It formatted `records_assessed` into the fraction and computed the percentage from
`entries_examined / entries_listed`. Three populations in one sentence: measured
`7 of 14 entries (93%)`, where `7/14` is 50%.

And the numerator double-counted. `entries_examined` **cannot be summed across a continuation**:
F1's commit-on-completion cursor means the entry a ceiling interrupted is examined by that window
and examined again by the next, which is correct behaviour and an incorrect total — 17 examined
for a 14-entry folder. So A3 now reports **`entries_consumed`**, incremented at the same place
`last_examined` is committed. Consumed entries are a strict **prefix** of the sorted listing
(`resume_after` skips every name `<= cursor`), so summing them across windows is exact with no
de-duplication and no retained listing: measured 18 consumed at three different ceilings on an
18-entry folder, against 23, 18 and 29 examined. `entries_examined` is kept for A3's own bound
reporting; nothing displayed divides it.

**Enumeration completeness and figure exactness are two sentences, not one.** S4 derived the
status from the candidate figure's exactness, so a pass that walked the folder to its very end was
labelled `INCOMPLETE` whenever a figure was merely a floor — and a multi-window join is a floor by
construction. There are three status values now, and the **enumeration** decides the first word:

| state | when |
|---|---|
| `INCOMPLETE - {why}` | the inspection stopped before the listing was exhausted |
| `COMPLETE for this inspection` | enumerated to the end, and the joined figure is exact (or there was no record to assess) |
| `COMPLETE - the folder was enumerated to the end; {caveat}` | enumerated to the end, figures are a floor / not requested / unresolved |

### F7 — two derivations of one candidate total

`_f3_summary_lines` published `join_window_figures`, which **withholds** the whole join when any
contributing window withheld its own figure. `_f3_candidate_lines_joined` published
`acc['candidate_count']`, a raw running sum that knows nothing about withholding. Measured on a
two-window fixture whose second window held only out-of-scope records — an ordinary state of a
large cache — the summary said the candidate figure was not assessed and the block directly below
it published `candidate records: 2` as a whole-inspection total. S4's own comment claimed those
running integers "never reach the read-out"; they did.

`_f3_joined_figures` is now the **one** producer, memoised on the accumulation, and both renderers
read the same `Figure` objects. It also classifies the absence of a figure, because three
different absences were being reported in identical words:

| `F3_AXIS_*` | meaning |
|---|---|
| `NOT_REQUESTED` | source checking was off; nothing looked. Not a zero. |
| `NONE_OBSERVED` | no window produced a figure because no window read a record. "No candidate" is the correct, complete answer. |
| `UNRESOLVED` | records were read with source checking on, but a window could not be resolved. Neither a total nor a floor. |
| `AVAILABLE` | A5 produced a joined figure, exact or floor, and it is published. |

That split is aligned with A5's own two withheld reasons — "no window produced a figure to join"
versus "a window withheld its figure" — rather than invented beside them.

**And the distinct-path count is gated on the AXIS, not on the checkbox.** The browser acceptance
of the first corrected candidate found the same reading one line up: with an unreachable library
root the summary correctly withheld the candidate figure and then printed `distinct source paths
among the candidates: 0` directly above it. That count is a count *of candidates*, so it is
available exactly when the candidate figure is — and not one state sooner.

**A withheld figure withholds the NAMES too, and so does a lost folder identity.** A name observed
in an earlier window is an observation about that window; printed under a heading whose total has
just been declined, or after the cache folder stopped being demonstrably the same folder, it reads
as the current confirmed set. It is not one. Same for the library root going away mid-inspection:
A1's `retract_subtree` already takes those findings back, and what survives is labelled a floor.

**The detailed report says whose observation it is.** It describes the **last window**, and S4
rendered it with no label at all, directly beneath a summary describing the whole inspection. Both
cases are now labelled, including the single-window one — "this is the whole folder" is the more
useful statement when it is true.

**A same-cardinality listing change is covered by the label, not by a detector.** A name cursor
over a re-listed folder cannot see a change that keeps the entry count the same, and this panel
deliberately builds no filesystem snapshot. It does not need one: a window only continues *because*
it hit a ceiling, and a ceiling already demotes the join — so **every** multi-window result is a
floor whatever happened between the windows.

### F8 — the newest-inspection latch was process-global

The latch exists to stop an older answer overwriting a newer one **in the same box**. Two browser
sessions are two boxes, so a press in one must not supersede the other — and S4's single global
integer did exactly that. Because a superseded generator stops yielding, the other page was left
showing a progress frame that never resolved: its result **silently stranded** rather than
overwritten, which is worse than the overwrite the latch was built to prevent.

The latch is keyed on `gr.Request.session_hash` — the identity this file already uses for
`_verify_session_key` and the notification drain — in a bounded map
(`F3_INSPECTION_SESSIONS_TRACKED`), still one integer per key behind the same one lock. `request`
is **injected** by annotation and is never listed in `inputs`: naming it there would make Gradio
pass a widget value positionally into it. An absent session key reports *current*, deliberately
fail-**open**: the only thing this latch prevents is an older answer landing on a newer one, and a
session the map has forgotten has no newer answer on record to protect.

No `gr.State`, no thread, no coordinator, and no new widget: a session **identity** is read, no
session **state** is stored.

## R14 shared-cache inspection V1 — an explicitly selected second scope

Through S4 this panel inspected exactly one folder: `input/video_analysis_cache`, this
installation's own. The owner actively uses shared analysis storage, so that read-out described a
folder their normal workflow barely writes to. This increment adds a **choice** of which cache the
record half reads — and adds nothing else. No second inventory engine, no sweep of unrelated
shared libraries, no action that modifies anything. Every figure still comes from A1/A3/A5 and the
S4 windowed inspection, bound to a different directory.

### Selection is not enumeration

The scope is a third control and **not a third gate**. Choosing it resolves a path and reads a
configuration; it lists no directory and opens no record. The two S4 opt-ins remain the only
things that authorise work, remain independent, and remain default-off — so selecting the shared
cache with both boxes unticked reads nothing at all, which `test_q2` measures at the filesystem.

`_f3_cache_scope` normalises **fail-closed**: only the exact `F3_SCOPE_SHARED` string selects the
shared folder, and everything else — a stray `1`, a `None`, a relabelled radio, a scripted call —
resolves to LOCAL. The dangerous mistake is reading a folder several installations share while the
operator believes they are looking at their own, so the default must be the narrow one and must be
reached by everything except an explicit choice.

### The shared scope never degrades into the local one

`video_analysis.resolve_cache_location` is deliberately **total**: it always returns a usable
`path`, falling back to the local folder on every failure. That is correct for an analysis —
refusing to analyse would be worse than analysing locally — and **catastrophic for a report**,
because the fallback is a real directory full of real records that are simply not the shared cache.

So the shared folder is admitted only when three separate facts all hold, and each failure is its
own refusal carrying its own reason:

| the resolver says | the panel does |
|---|---|
| `requested` is false | `F3_SHARED_NOT_REQUESTED` — not configured, or sharing is off |
| `available` is false | `F3_SHARED_UNAVAILABLE`, quoting the resolver's own notice |
| `source != shared` | `F3_SHARED_FELL_BACK` — a fallback is never relabelled |
| a path that is this installation's own cache | `F3_SHARED_IS_LOCAL` |
| a path that is not the configured shared one | `F3_SHARED_NOT_THE_CONFIGURED_ONE` |
| the resolver raised | `F3_SHARED_RESOLVER_FAILED` |

Every one of them reads **nothing**, and every one still prints the scope block, so an operator who
asked for the shared cache and got a refusal sees which folder was meant before they see why.
A refusal must never read as an empty cache — `test_r10` sweeps all of them for exactly that.

### Resolving is not creating, and presence is not read off the resolver

The shared location is resolved through `_analysis_cache_location_readonly()`, which passes A4's
`RefuseDirectoryCreation` — the mechanism R14-R1 introduced after *building the interface* created
a configured shared folder. A refused creation still returns `available=True` for a folder that
does not exist, which answers *"where would the next analysis write?"* and not *"is it there?"*.
Presence is therefore never read off the resolver: A3's own pass answers that and reports
`cache_missing` honestly.

### The local scope reads no settings file, and that is structural

`test_e11` bans `load_config` / `config_path` / `resolve_location` from the F-3 call graph.
`_f3_scope_target` is the **one** exemption, because an operator who explicitly selects the shared
cache is asking this panel to find out where that is. The exemption is one function wide and
covers configuration **reading** only — every mutation token stays banned everywhere, including
inside the exempt function.

And the exemption cannot leak: `_f3_scope_target` returns for the local scope **before** the
resolver call, which `test_e11b` asserts on statement order rather than on behaviour, because a
behavioural test only catches it on a machine that happens to have a shared config.

### The name gate runs in both directions over one rule

S4 had one direction: prove the folder about to be read is **not** the configured shared one. The
shared scope needs the opposite claim — that it **is** — and both are the same comparison against
the same `_f3_shared_folder_keys`, so they are one function (`_f3_cache_identity`) rather than two
rules that could disagree about what "the shared folder" means. `_f3_local_cache_identity` is now
a one-line call into it, and the GROUP E mutators were **re-pointed** at the function that holds
the logic — a mutator aimed at a thin wrapper rewrites a body with nothing in it to break.

The shared side **is** resolved here, and only here. The R-3 boundary that forbids touching it
applies to the local scope, where the shared folder is a third party that must not be contacted to
answer a question about someone else's directory. On the shared scope, resolving the path the
operator chose *is* the request.

### A shared cache is several libraries, and the read-out says so

A shared folder holds records this library knows nothing about. Nothing new was written to handle
that — A3 already classifies scope against the roots A1 positively observed, and
`_f3_source_verdicts` already probes `SCOPE_IN` records only, so a record outside the inspected
library is excluded **upstream** rather than filtered out of a result. What the increment adds is
labelling:

* `F3_SHARED_CANDIDATE_SCOPE_NOTE` on every shared candidate path, including the refusals and the
  "no candidate" one — the caveat is about what a shared folder *is*, not about what this pass
  happened to find;
* `F3_SHARED_SUMMARY_LIMITATION` in the summary's own limitation list;
* and A5's cache caption became a **parameter**. Through S4 it asserted *"LOCAL only; the active
  shared cache is NOT assessed here"* unconditionally — true of every read-out that could exist
  then, and a **false label printed directly above shared figures** the moment a shared scope is
  selectable. The local wording is preserved verbatim, so a local summary is unchanged to the
  character.

**Local and shared figures are never added together.** One inspection reads one folder, so a
combined total is unreachable by construction — the ban is stated anyway, because "unique media"
across both caches is exactly the figure a later increment would be tempted to invent.

### R2 — the aggregation correction, and why it was an A5 bug rather than a panel one

V1 shipped the scope selection and it worked. What it could not do was report a shared cache
*usefully*, and the reason was a conflation in A5 that a local-only panel could never expose.

**"No verdict was supplied" has several causes, and they are not equivalent.** The source pass
was not requested; no verified root anchored the comparison; a record's scope could not be worked
out; or **every record positively resolved OUT of scope**. The last one needed no verdict because
there was nothing in jurisdiction to ask about — it is evidence of an absence, not an absence of
evidence. A5 already treats its mirror image correctly: a window whose every source A1 saw reports
D = 0 EXACT, because PRESENT "is a positive observation, not a doubt". A record proven to lie
outside every verified root is equally positive, and axis G counts it as such.

Measured on the 1 860-record acceptance fixture: windows 1 and 10 found 37 and 2 candidates,
windows 2–9 held only records belonging to another library, and the published whole-folder figure
was `not assessed` — hiding **39 candidates and 8 152 bytes** that a single unbounded pass over the
same folder reports without difficulty. Those figures are re-derived in the R2 evidence from A3's
own `scope_counts` and A1's own finalised verdicts, never from the panel.

`_positively_empty_eligible_population` is the one gate that may turn "no verdict" into a measured
zero, and it is deliberately hard to satisfy. **Every condition reads a structured observation —
not one inspects a note, a message or an explanatory string**, because a figure that depended on
prose could be changed by an editorial pass (`test_u3` pins that). It requires a verified
inspection root, `scope_assessed`, zero `SCOPE_IN`, *no* mass outside `SCOPE_IN`/`SCOPE_OUT`, no
unjoinable record, a stable folder, and agreement from the detail list. Anything else returns
`None`, which means withhold. `test_u2` removes each condition in turn and requires the figure to
go back to withheld.

**D' now follows axis D instead of re-deriving it.** `_candidate_preview`'s own contract says
`confirmed` "is axis D's own output" and that the root/verdict requirements "are already met by
construction" — and it then asked the verdict question a second time. The two agreed until D
learned to establish an empty population, at which point D said 0 EXACT and D' still withheld.
Deferring is also the conservative direction: D withholds in strictly *more* situations than an
empty-verdict test does, and every one of them still withholds, now with D's own stated reason.

What this does **not** do is replace withheld figures with zero anywhere else. Multi-window joins
are still floors; genuine uncertainty still withholds; `test_p10` was re-fixtured to withhold for
a real reason rather than deleted.

### R2 — the whole-inspection scope population

The detailed block has always described the **last window**, and on a shared cache its
out-of-scope count is a small fraction of the folder's. A5's own per-window axis-G `Figure` is now
collected and joined by the same `join_window_figures` the candidate axes use, and rendered by
`summary_lines` above the candidate figures — because it is the denominator a reader needs to make
sense of them. Records are assessed exactly once across a continuation, so the join cannot
double-count a boundary entry. The in-scope count is deliberately **not** computed by subtraction:
`assessed - out_of_scope` would silently absorb any record whose scope was never established.

### R2 — identity and wording

**A configured shared folder that is a junction onto the local cache is refused.** V1 compared the
shared folder's *typed* path against the local folder's typed and resolved paths, but never
resolved the shared side — so an alias with a different name passed, and local records would have
been published under a SHARED heading. Reproduced with a real `mklink /J` before the change
(`test_u8`); `test_u9` is the control that a junction onto a genuinely *separate* folder still
works, because reaching one shared folder through a link is the feature, not the hazard. A shared
path that cannot be resolved at all is refused too — fail-closed, because the cost of the other
direction is local records labelled shared.

**The read-out no longer contradicts itself.** On the shared scope the resolver *has* been
consulted and its answer printed, and `_f3_location_lines` then said that same fact was NOT
INSPECTED two screens later. It now refers to the established observation instead, and keeps S4's
sentence verbatim wherever the resolver genuinely was not consulted — which is still every local
read-out. The panel title stopped claiming "(local only)" for the same reason.

**The folder is bound once.** A Settings change during a continuation does not redirect the
inspection; `test_u12` watches every `read_records` call and requires them all to name one folder.

### Final — an established zero needs BOTH a request and an accounted population

Two conditions were added to `_positively_empty_eligible_population`, making eight. Both close a
hole that R2's six could not see, and both were **reproduced on the committed R2 tree first**.

**Condition 0 — the operator asked.** `Observation.sources_requested` carries the source opt-in,
defaults to `False`, and is tested `is True`. It is **carried, never deduced**: A3 receives
`inspection_roots` in order to classify *scope*, which an operator may see without authorising a
single source probe, so verified roots and a complete `scope_counts` are present either way and
say nothing whatever about permission. With record reading on and source checking off over an
entirely foreign cache, R2 published `0 records (exact)` and `0 bytes (exact)` in a read-out that
also said "not inspected — tick BOTH boxes". The probe itself never ran — zero library listings and
zero status reads, counted through a wrapped `os` — so the breach was in the *figure*, not the
filesystem. Supplied at **both** `bind_observation` call sites (`_f3_windowed_inspection_iter` for
the summary, `_f3_record_lines_iter` for the detailed block): fixing one leaves a screen whose
halves disagree about whether a zero was measured. `test_v1` is the control for `test_u1` — the
same observation with the tick withheld — and `test_v2` pins `"yes"`, `1` and `"true"` as **not**
consent, because the figure must not be laxer than the probe gate.

**Condition 7 — the population accounts for itself.** A3 bumps `scope_counts` *inside* the
parsed-payload branch, so a malformed, non-object, unreadable, vanished, oversized or not-read
record never reaches `_classify_scope` and is invisible to conditions 3, 4 and 5 alike. 40 foreign
records beside 4 malformed and 2 non-object ones gave `scope_counts == {scope_out: 40}`, no stray
key, no in-scope record — and an EXACT zero over six records of unknown scope (`test_v3`). The
check reads A3's **parse ledger**: `sum(parse_counts.values()) == parse_counts[PARSE_OK]` and
`sum(scope_counts.values()) == parse_counts[PARSE_OK]`. Same shape as A3's own
`completion_accounted == records_parsed`, for the same reason.

> **`records_recognised` is not an accounting denominator, and `test_v4` exists because trying it
> rebuilt the defect R2 was raised to correct.** A window recognises the record **past** its
> ceiling in order to detect the ceiling, then commits its cursor before it and leaves that record
> to the next window — so every full window reports `records_recognised == max_records + 1` against
> `records_attempted == max_records`. Comparing against recognition failed on every window and sent
> windows 2–9 of the 1 860-record fixture back to `not assessed` with the join `unresolved`. The
> parse ledger counts only what the window consumed, so the look-ahead is excluded by construction.
> `test_v5` pins the denominator structurally, from A5's own AST, for a fixture nobody has written
> yet.

Condition 7 compares a window's own two ledgers against each other — **never** a whole-folder
total. That distinction is the whole reason it is not `counts_exact` by another name: requiring a
folder total per continuation window would withhold every window of a large folder, which is
precisely the R2 defect.

**Withholding axis D never suppresses axis G.** Which records belong to the inspected library is a
scope fact, and it is reported in both cases — asserted in `test_v3` and `test_v8`. On a foreign
cache that is the useful half of the read-out.

**The panel copy is scope-neutral.** The record checkbox promised the pass "never targets the
shared analysis-cache folder" directly above the selector offering it, and the info block said the
record half is "bound to this installation"; both predate V1's selector. The NAME-comparison limit
is kept **word for word** — still exactly true, and now guarding both directions. `test_v7` pins
the accordion's widgets, their order and both default-off values as an exact list taken from
`create_ui`'s own AST, so "wording only" is checked rather than promised.

### The limitation an operator of a shared cache meets first

> **SUPERSEDED BY R2.** This section is the V1 record and is kept as written, because it is what
> V1 shipped and why. R2 corrected the underlying A5 distinction, so a foreign-only window no
> longer withholds anything, and the explanatory note described below has been **removed with its
> cause**. Read the R2 sections above for the behaviour in force.

**A joined candidate figure is withheld whenever any window held no in-scope record** — and on a
shared cache that is the *normal* shape, because most windows hold records belonging to other
libraries. Measured on the acceptance fixture (1 860 records, 10 windows): windows 1 and 10 found
37 and 2 candidates, windows 2–9 held only foreign records, and the published whole-folder figure
was `not assessed`.

The chain is A5's own and is released S4 behaviour: a window with no in-scope record has no
finalised verdict, so axis D is withheld for it, and `join_window_figures` withholds the whole
join because a withheld contributor withholds it. Passing `library_roots` on the empty-verdict
path was tried and changes nothing — the gate is axis D's requirement for a *verdict*, not for a
root. Correcting the figure means changing either that rule or the join's withholding rule, and
both affect every existing local read-out, so it is **not** done here: this increment is not
authorised to redesign S4, and the error is in the conservative direction.

What **is** fixed is the legibility. The count of windows that held nothing in scope is
accumulated during the inspection, and when the join is unresolved for that reason the candidate
block says so in terms the operator can act on: candidates were found, what cannot be published is
one number for the whole folder, and this is the ordinary shape of a shared cache rather than a
failed probe. `test_s14` is the control that keeps it from becoming boilerplate on every withheld
figure.

### What is still not claimed

The location the **last completed or currently running** analysis actually used remains **NOT
AVAILABLE**, unchanged. The scope block answers a neighbouring question — *the folder a NEW
analysis would select right now* — and states it as a conditional about the future, on the shared
scope only. On the local scope that fact stays `NOT INSPECTED`, exactly as S4 left it, because the
local scope does not consult the resolver at all.

## Never create a directory by looking

Resolving a cache location must not create it — `analysis_cache.resolve_location` does, which is
why A3 takes the folder as a parameter and discovers nothing. `RefuseDirectoryCreation` exists for
this. A test snapshots the whole tree across a full run and asserts nothing appeared.

## Consequences recorded rather than fixed

* Because the detail list caps at 100, S1's own `F3_SOURCE_MAX_RECORDS = 2 000` has never been
  reachable from this panel. S4 did not change that: the **window** is 200 and the source pass is
  driven per window, so the 2 000 ceiling is still never the binding one.
* A joined multi-window figure is a floor even when coverage was complete — see above. Do not
  describe a large-library result as exact.
* `F3_MAX_WINDOWS = 120` and `F3_INSPECTION_MAX_SECONDS = 180` bound the inspection itself. At the
  measured 200 records and 168 ms per window that is roughly 24 000 records or 180 s, whichever
  comes first, and either ceiling is **reported in the summary as the reason the result is
  incomplete** rather than being silently absorbed.
* Shared-cache observations are never a blanket cleanup recommendation, and shared-cache mutation
  is outside this surface entirely.
* A record from another backend, model or cache contract is **not obsolete** — that is axis F, a
  separate question, and it never admits a candidate.
