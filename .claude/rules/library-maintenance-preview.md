---
paths:
  - src/beatsync_fork/library_cache_report.py
  - src/beatsync_fork/library_cache_records.py
  - src/beatsync_fork/library_inventory.py
  - tests/test_library_maintenance_preview.py
  - tests/test_library_missing_sample.py
  - tests/test_library_source_preview.py
  - tests/test_library_large_library.py
---

> Scoped rule. The always-loaded constitution is the root `CLAUDE.md`; operating policies are in
> `.claude/rules/operating-policies.md`.

# The Media Library maintenance preview (R14-A/B, through S4)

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
examined over entries listed, both from the same reader. The moment the listing size changes, or
more entries are examined than were listed, the percentage disappears and the count is shown
alone. There is no fallback denominator and no estimate.

**A superseded inspection publishes nothing.** Admission is the existing newest-wins token
(`_f3_begin_inspection` / `_f3_is_current`, read under its own lock) — the same mechanism
`render_invocation_state` uses, not a second coordinator. An older inspection is drained to
completion and its answer discarded, because this read-out holds no cancellation token; it is not
a render. There is deliberately **no** "superseded" message, since writing one would be the
overwrite the latch exists to prevent.

### The summary is A5's, including its labels

The compact summary sits **above** the detailed report and is rendered by
`library_cache_report.summary_lines`. The panel supplies labels, status values and scope strings
and computes nothing: `test_g1` forbids the panel authoring a figure and `test_g4` forbids `sum(`
in its bodies. A first draft declared a panel template for every summary line while A5 rendered
its own literals, leaving eleven dead constants and two authorities for one string. They are
deleted rather than wired.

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
