---
paths:
  - src/beatsync_fork/library_cache_report.py
  - src/beatsync_fork/library_cache_records.py
  - src/beatsync_fork/library_inventory.py
  - tests/test_library_maintenance_preview.py
  - tests/test_library_missing_sample.py
  - tests/test_library_source_preview.py
---

> Scoped rule. The always-loaded constitution is the root `CLAUDE.md`; operating policies are in
> `.claude/rules/operating-policies.md`.

# The Media Library maintenance preview (R14-A/B, through S3)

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

**Not yet done, and say so:** the panel does not drive the continuation across passes. Past the
detail cap the preview is a labelled floor. Do not describe it as exact.

## Never create a directory by looking

Resolving a cache location must not create it — `analysis_cache.resolve_location` does, which is
why A3 takes the folder as a parameter and discovers nothing. `RefuseDirectoryCreation` exists for
this. A test snapshots the whole tree across a full run and asserts nothing appeared.

## Consequences recorded rather than fixed

* Because the detail list caps at 100, S1's own `F3_SOURCE_MAX_RECORDS = 2 000` has never been
  reachable from this panel.
* Shared-cache observations are never a blanket cleanup recommendation, and shared-cache mutation
  is outside this surface entirely.
* A record from another backend, model or cache contract is **not obsolete** — that is axis F, a
  separate question, and it never admits a candidate.
