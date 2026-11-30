# Fork modification log

This file records the modifications this fork makes to the upstream project, as required by
**AGPL-3.0 §5(a)** ("cause the modified work to carry prominent notices stating that you modified it,
and giving a relevant date").

| | |
|---|---|
| **Fork** | [Digital-Union-Company/BeatSync-Engine](https://github.com/Digital-Union-Company/BeatSync-Engine) |
| **Upstream** | [Merserk/BeatSync-Engine](https://github.com/Merserk/BeatSync-Engine) |
| **Upstream baseline** | `06679c1f28c6d0b56c901495e52497cccebc744a` |
| **Fork modifications began** | 2026-09-26 |
| **Licence** | GNU Affero General Public License v3.0 (unchanged from upstream) |

Fork-specific code lives in `src/beatsync_fork/`. Upstream modules are touched only at small call sites
marked `# [FORK]`, so upstream synchronisation stays straightforward. Upstream Auto Mode creative
behaviour is preserved as the default.

---

## Unreleased

*(nothing pending)*

### Released — 2026-12-01 (R14 shared-cache inspection V1 + R2 + final bounded corrections merged as `c34b361f` and installed)

PR #121 (head `31ae7b81`) merged into `main` as the ordinary two-parent merge commit
**`c34b361feecb9357788fa21c9caae0faf307622f`**, and installed as the current production release.
The merged tree is **`e0d9a9f37002cb325fb379368c6527fee65ccdd6`** — **byte-for-byte the tree the
acceptance gate tested**, because a merge commit's tree is the merge result and `main`
(`50ac1994`) was a direct ancestor of the candidate, so no unreviewed source entered `main`. The
merge commit's parents are exactly `50ac1994` and `31ae7b81`, and a local `git diff` between the
merged ref and the approved candidate is **empty**. The merge was pinned with
`--match-head-commit 31ae7b81…`, so a head that had moved would have refused rather than merged
something else. The production checkout `I:\GITHUB\BeatSync-Engine` on `runtime/digitalunion-main`
was advanced by a **fast-forward only** merge to `c34b361f`.

**Owner approval is EVIDENCE-BASED.** The owner authorised the bounded final checks, any necessary
minimal corrections, the merge and the install after accepting the delegated V1 / R2 acceptance
evidence, and explicitly stated that no additional manual owner playtest was required. **No
attended owner playtest of this surface was performed**, and nothing in this repository should be
read as claiming one.

**What shipped is read-only measurement and nothing that acts on it.** No delete, clean,
quarantine, rename or migration control exists anywhere in it, so R14-B's cleanup bullets remain
unbuilt and R14-B is **not** complete — only its measurement half is. No Stage-5 cache identity or
contract version was touched by any of the three increments.

**Both final edge cases were REPRODUCED before they were corrected**, against the committed R2
tree, with each reading pinned by the SHA-256 of the exact source files measured.
`library_cache_records.py` is byte-identical on both trees, so A3 was never modified: the new
accounting reads counters A3 already published.

**Two process facts are recorded rather than smoothed over, because both changed how this was
verified.** First, the initial attempt at the accounting check **rebuilt the very aggregation
defect R2 exists to correct** — comparing against `records_recognised` sent windows 2–9 of the
1 860-record fixture back to `not assessed` — and it was caught by the preserved control, not by
review; `test_v4` and `test_v5` are the permanent guards, and the reasoning lives in the
predicate's own docstring. Second, one whole-repository run was **invalidated and discarded**
because a source file was edited while it was in flight, which `test_t16` detected by reading that
file; the authoritative gate was re-run on a frozen tree whose hash is recorded **before and
after** the run, proving no mid-run drift.

Gate on the released tree: **12 546 passed, 28 skipped, 0 failed** (exit 0). Delegated browser
acceptance ran on the committed clean build against synthetic fixture storage only, verdict
`ISOLATED` with zero violations across six read-outs; the owner's real local cache (14 235
records), shared cache (11 798) and `output/` (11 files) are named in none of them and were never
enumerated.

Limitations carried into this release by explicit owner authorisation, recorded rather than
resolved: multi-window observations remain lower bounds; stat identity is not a content hash;
shared storage is not exclusively locked; same-cardinality listing changes are not comprehensively
detected; detailed figures describe the last window where labelled; the last completed analysis's
cache location remains unavailable; the pre-existing parallel free-space test flake is unchanged.
One further pre-existing inaccuracy is recorded and deliberately **not** fixed:
`_record_axis_figure` renders a bounded window's ceiling look-ahead as "1 recognised records could
not be parsed", which misdescribes a record that was *deferred* rather than unparseable — it
affects a limitation string on a different axis and never a figure.

### R14 shared-cache inspection — final bounded corrections: consent is carried, and a subset is not a population — 2026-12-01 (as written; see the release note above for what actually shipped)

Two narrow edge cases in R2's aggregation correction, both **reproduced against the committed R2
tree before anything was edited**, plus the panel copy that correction made obsolete.

**A measured zero now requires that someone asked.** `_positively_empty_eligible_population` read
A3's `inspection_roots` and `scope_counts` — and neither is a statement that the operator ticked
the source box. A3 is handed `inspection_roots` to classify *scope*, which the operator may
legitimately see without authorising a single source probe, so every one of R2's six conditions is
satisfiable by a pass that was forbidden to look. Measured: record reading on, source checking
off, over a 40-record entirely foreign cache published `0 records (exact)` and `0 bytes (exact)` in
the same read-out that said "not inspected — tick BOTH boxes to measure candidates". The
filesystem half of the opt-in was never breached — **zero** library listings and **zero** status
reads, counted through a wrapped `os` — but a figure nobody was allowed to measure read as
measured, and in a report that is the half that matters. `Observation.sources_requested` now
carries the opt-in itself, defaulting to `False`, tested `is True` so that `"yes"`, `1` and
`"true"` are not consent, and supplied at **both** of the panel's `bind_observation` call sites —
the windowed inspection behind the summary and the detailed block that re-binds the last window —
because fixing one would leave a screen whose two halves disagree about whether a zero was
measured.

**A classified subset is not proof about the whole consumed population.** A3 bumps `scope_counts`
*inside* the parsed-payload branch, so a malformed, non-object, unreadable, vanished, oversized or
not-read record never reaches `_classify_scope` and is invisible to the scope conditions — they can
only see records that got a scope. Measured: 40 foreign records beside 4 malformed and 2
non-object ones gave `scope_counts == {scope_out: 40}` with no stray key and no in-scope record,
and `0 records (exact)` was published over six records whose scope nobody had worked out, any one
of which could have named a missing source inside the library. The population must now account for
itself, from A3's own parse ledger: every attempted record parsed, and every parsed record scoped.

**The first attempt at that check rebuilt the very defect R2 exists to correct, and the regression
guard is the test that matters most here.** Comparing against `records_recognised` looked obviously
right and was measurably wrong: a window **recognises the record past its ceiling in order to
detect the ceiling**, then commits its cursor before it and leaves that record to the next window.
Every full window therefore reports `records_recognised == 201` against `records_attempted == 200`,
the comparison failed on every window, and windows 2–9 of the 1 860-record fixture went straight
back to `not assessed` with the join `unresolved`. The parse ledger carries only records the window
actually consumed, so the look-ahead is excluded by construction rather than by a special case —
and condition 7 compares a window's own two ledgers against each other, never a whole-folder total,
which is what keeps it from being `counts_exact` by another name.

Both R2 results are preserved and re-verified: the 1 860-record fixture still publishes **39
candidates and 8 152 bytes** with windows 2–9 still `exact 0`, and the entirely foreign 120-record
control still publishes a truthful **exact zero**. Withholding axis D never suppresses axis G — the
scope finding stands beside it, which is the useful half of a foreign-cache read-out.

**Panel copy caught up with the selector.** The record checkbox still promised that the pass "never
targets the shared analysis-cache folder", printed directly above the selector that offers it, and
the info block still said the record half is "bound to this installation". Both are now
scope-neutral. The NAME-comparison limit is kept word for word — it is still exactly true, and it
now guards both directions. Wording only: the widget set, order and both default-off values are
pinned as an exact list read out of `create_ui`'s own AST, so adding, removing, reordering or
re-defaulting a control fails even if every label still reads correctly.

**14 new tests** (group V). `test_u1` and `test_u2` now supply the opt-in explicitly — a newly
required input, not a loosened assertion; without it `test_u2`'s five cases would all withhold via
the new condition and prove nothing about the ones they name. Gate: **the whole repository**,
justified by the integration delta rather than merely repeated — `Observation` gained a field,
`bind_observation` a parameter, and the change broke an existing test on first run.

### R14 shared-cache inspection R2 — a foreign-only window is an established zero, not an unknown — 2026-11-30 (as written; see the release note above for what actually shipped)

V1's scope selection worked. What it could not do was report a shared cache *usefully*, and the
cause was a conflation inside A5 that a local-only panel could never expose.

**"No verdict was supplied" has several causes and they are not equivalent.** The source pass was
not requested; no verified root anchored the comparison; a record's scope could not be worked out;
or **every record positively resolved OUT of scope**. The last needed no verdict because nothing
was in jurisdiction to ask about — evidence of an absence, not an absence of evidence. A5 already
handled the mirror image correctly: a window whose every source A1 saw reports D = 0 EXACT,
because PRESENT "is a positive observation, not a doubt". A record proven to lie outside every
verified root is equally positive, and axis G counts it as one.

Measured on the 1 860-record acceptance fixture: windows 1 and 10 found 37 and 2 candidates,
windows 2–9 held only records belonging to another library, and the published whole-folder figure
was `not assessed` — hiding **39 candidates and 8 152 logical bytes**. Those figures were
re-derived from A3's own `scope_counts` and A1's own finalised `published` verdicts before
anything was edited, and the corrected windowed join now agrees with a single unbounded pass over
the same folder to the byte.

`_positively_empty_eligible_population` is the only gate that may turn "no verdict" into a
measured zero, and it is deliberately hard to satisfy: a verified inspection root, `scope_assessed`,
zero `SCOPE_IN`, **no** mass outside `SCOPE_IN`/`SCOPE_OUT`, no unjoinable record, a stable folder,
and agreement from the detail list. **Every condition reads a structured observation** — not one
inspects a note or an explanatory string, because a figure that depended on prose could be changed
by an editorial pass. Anything else withholds, and a parametrised control removes each condition in
turn and requires the figure to go back to withheld.

**D' now follows axis D instead of re-deriving it.** `_candidate_preview`'s own contract says
`confirmed` "is axis D's own output" and that the root and verdict requirements "are already met
by construction" — and it then asked the verdict question a second time. The two agreed until D
learned to establish an empty population: D then said 0 EXACT while D' still withheld, so the
panel's join withheld too. Deferring is also the conservative direction, because D withholds in
strictly more situations than an empty-verdict test does.

Nothing else became zero. Multi-window joins are still floors, genuine uncertainty still withholds,
and the F7 guard that a withheld join withholds the block below it was **re-fixtured** to withhold
for a real reason rather than deleted.

**The summary reports the whole inspection's scope population, not the last window's.** A5's own
per-window axis-G figure is collected and joined by the same `join_window_figures` the candidate
axes use, and rendered by `summary_lines` above the candidate figures, because it is the
denominator those figures are read against. Records are assessed exactly once across a
continuation, so the join cannot double-count a boundary entry. The in-scope count is deliberately
not computed by subtraction: `assessed - out_of_scope` would silently absorb any record whose scope
was never established.

**A configured shared folder that is a junction onto the local cache is now refused.** V1 compared
the shared folder's typed path against the local folder's typed *and* resolved paths but never
resolved the shared side, so an alias with a different name passed and local records would have
been published under a SHARED heading. Reproduced with a real `mklink /J` before the change; the
control verifies that a junction onto a genuinely separate folder still works, because reaching one
shared folder through a link is the feature rather than the hazard. An unresolvable shared path is
refused too.

**Two wording defects.** The read-out stated the folder a new analysis would select and then said,
two screens later, that the same fact was NOT INSPECTED; it now refers to the established
observation and keeps S4's sentence verbatim wherever the resolver genuinely was not consulted.
And the panel stopped titling itself "(local only)" while reporting the shared cache.

V1's scope-split explanation is **removed with its cause**: it existed to excuse a withheld join
that no longer happens, and keeping it would have misattributed any *other* withholding to a scope
split. Its two tests are deleted rather than loosened.

**16 new tests** (group U). Gate: **12 532 passed, 28 skipped, 0 failed** — the whole repository,
justified here by the integration delta rather than merely repeated, because A5 is shared by many
suites and its axis-D semantics changed.

### R14 shared-cache inspection V1 — the record half can be pointed at the SHARED cache — 2026-11-30 (as written; see the release note above for what actually shipped)

Through S4 the maintenance preview inspected exactly one folder: `input/video_analysis_cache`,
this installation's own. The owner actively uses shared analysis storage, so that read-out
described a folder their normal workflow barely writes to. This increment adds a **choice** of
which cache the record half reads, and adds nothing else — no second inventory engine, no sweep
of unrelated shared libraries, no control that modifies anything. Every figure still comes from
A1/A3/A5 and the S4 windowed inspection, bound to a different directory.

**Selecting a scope is not enumerating it.** The scope is a third control and deliberately **not
a third gate**: choosing it resolves a path and reads a configuration, and lists no directory and
opens no record. The two S4 opt-ins remain the only things that authorise work, remain
independent and remain default-off — measured at the filesystem, not at the text, with the shared
cache selected and both boxes unticked: **zero** directory listings, **zero** record opens, and
the read-out still names the folder that was selected. `_f3_cache_scope` normalises **fail-closed**:
only the exact shared sentinel selects the shared folder, so a stray `1`, a `None`, a relabelled
radio or a scripted call all resolve to LOCAL. The dangerous mistake is reading a folder several
installations share while the operator believes they are looking at their own.

**The shared scope never degrades into the local one, and that is the hard part.**
`video_analysis.resolve_cache_location` is deliberately TOTAL — it always returns a usable path,
falling back to the local folder on every failure. Correct for an analysis, where refusing to
analyse would be worse than analysing locally; **catastrophic for a report**, because the fallback
is a real directory full of real records that are simply not the shared cache. So the folder is
admitted only when the operator *requested* sharing, the resolver reports it *available*, and the
resolved `source` is `shared` — and six distinct failures each refuse with their own reason:
sharing off or unconfigured, unavailable (quoting the resolver's own notice), a fallback, a
configured folder that is this installation's own cache, a resolved folder that is not the
configured one, and a resolver that raised. Every one reads **nothing**, every one still prints
the scope block so the operator sees which folder was meant before they see why, and none of them
may read as an empty cache — a sweep over all of them checks for exactly that.

**Resolving is still not creating.** The location goes through
`_analysis_cache_location_readonly()`, which passes A4's `RefuseDirectoryCreation` — the mechanism
R14-R1 introduced after *building the interface* created a configured shared folder. A configured
folder whose parent is gone is refused and is verified **still absent** afterwards. Presence is
never read off the resolver either: a refused creation still returns `available=True`, which
answers "where would the next analysis write?" and not "is it there?", so A3's own pass answers
the second and reports `cache_missing` honestly.

**The local scope reads no settings file, and that is structural rather than incidental.**
`test_e11` bans `load_config` / `config_path` / `resolve_location` from this call graph; a first
version of the resolution consulted the resolver for *both* scopes to report "the folder a new
analysis would select", and the guard caught it. The exemption is now one function wide, covers
configuration **reading** only — every mutation token stays banned everywhere, including inside
the exempt function — and cannot leak, because the local scope returns **before** the resolver
call and a test asserts that on statement order rather than on behaviour.

**The name gate runs in both directions over one rule.** S4 proved a folder was *not* the
configured shared one; the shared scope needs the opposite claim, and both are the same comparison
against the same key set, so they are one function. `_f3_local_cache_identity` became a one-line
call into it and the GROUP E mutators were **re-pointed** at the function that now holds the
logic — a mutator aimed at a thin wrapper rewrites a body with nothing in it to break, which was
measured: threading the handler's own folder through instead of recomputing it is what keeps
`test_e4` real.

**A shared cache is several libraries, and the read-out says so.** Nothing new handles that — A3
already classifies scope against the roots A1 positively observed and the source pass already
probes in-scope records only, so a record from another library is excluded **upstream** rather
than filtered out of a result, and a source outside the inspected roots is never listed or
stat'ed. What the increment adds is labelling: a scope caveat on every shared candidate path
including the refusals, a limitation line in the summary, and **A5's cache caption became a
parameter**. Through S4 it asserted *"LOCAL only; the active shared cache is NOT assessed here"*
unconditionally — true of every read-out that could then exist, and a false label printed directly
above shared figures the moment a shared scope is selectable. The local wording is preserved
verbatim.

**Local and shared figures are never added together.** One inspection reads one folder, so a
combined total is unreachable by construction; the ban is stated anyway, because "unique media"
across both caches is exactly the figure a later increment would be tempted to invent.

**One limitation, measured and recorded rather than fixed.** A joined candidate figure is withheld
whenever ANY window held no in-scope record — and on a shared cache that is the normal shape.
Measured on the acceptance fixture (1 860 records, 10 windows): windows 1 and 10 found 37 and 2
candidates, windows 2–9 held only records from another library, and the published whole-folder
figure was `not assessed` despite 39 candidates having been positively established. The chain is
A5's own and is released S4 behaviour — a window with no in-scope record has no finalised verdict,
so axis D is withheld for it, and a withheld contributor withholds the join. Passing
`library_roots` on that path was tried and changes nothing, because the gate is axis D's
requirement for a *verdict*. Correcting the figure means changing that rule or the join's
withholding rule, both of which affect every existing local read-out, so it is deliberately not
done here. The error is conservative. What is fixed is the legibility: the count of windows with
nothing in scope is accumulated during the inspection and the candidate block explains the shape,
printed only when that is actually the reason.

**What is still not claimed:** where the last completed or currently running analysis actually
wrote. The scope block answers the neighbouring question — the folder a NEW analysis would select
right now — as a conditional about the future, on the shared scope only; on the local scope that
fact stays NOT INSPECTED exactly as S4 left it.

**43 new tests** in `tests/test_library_shared_cache_scope.py` (groups Q/R/S/T: selection-is-not-
enumeration, every refusal, scope and ownership and concurrency, and the shape). Four existing
contract tests were updated rather than loosened — the widget census now pins **one** radio
instead of banning the type, and `test_j1`'s `gr.Radio` poison entry was replaced by a direct
assertion that the F-3 markup lies outside the spans another suite slices.

### Released — 2026-11-30 (R14-B S3 + S4 + S4 final acceptance merged as `e506763f` and installed)

PR #120 (head `671504ec`) merged into `main` as the ordinary two-parent merge commit
**`e506763f0a913fe2e9910dfdc8cd1a7b941b5a23`**, and installed as the current production release.
The merged tree is **`c8b40f2ef721db6e6753725bb222dc21db1602ff`** — **byte-for-byte the tree the
acceptance gate tested**, because a merge commit's tree is the merge result and `main`
(`6210ef15`) was a direct ancestor of the candidate, so no unreviewed source entered `main`.
Verified three ways: `git ls-remote`, the GitHub API, and a local `git diff` between the merged
ref and the approved candidate which is **empty**. The merge was pinned with
`--match-head-commit 671504ec…`, so a head that had moved would have refused rather than merged
something else. The production checkout `I:\GITHUB\BeatSync-Engine` on `runtime/digitalunion-main`
was advanced by a **fast-forward only** merge to `e506763f`, and its working tree is `c8b40f2e`
with zero modified paths.

**Owner approval is EVIDENCE-BASED, and that distinction is the point of this paragraph.** The
owner authorised the merge and the install after accepting the delegated S3 / S4 GUI and technical
evidence. **The owner did not personally perform an attended playtest, and none was requested.**
Nothing in this repository should be read as claiming manual owner testing of the Media Library
maintenance preview.

What the approval rests on, all of it machine-measured rather than observed by a person:

- the whole repository suite: **12 473 passed, 28 skipped, 0 failed** (exit 0), and a focused gate
  over the touched area: **1 080 passed, 3 skipped** (exit 0);
- the S4 large-library measurement: **15 000 records across 75 windows, 303 of 303 planted
  candidates found, exactly 1.000 payload opens per record and none opened twice**;
- a browser inspection of the **final committed build**, served from a launcher that refuses to
  start unless `gui.py` resolves to the candidate tree and that tree is clean: **4 011 records
  across 21 windows**, candidate observation **at least 86 records / 84 distinct source paths /
  24 559 logical record bytes**;
- **78** live progress frames recorded by a 10 ms DOM poller armed before the click, with **every
  printed fraction equal to its own rounded percentage**;
- an isolation proof taken from the read-outs rather than from the configuration: every path named
  is inside the fixture or is the deliberately unreachable root, the owner's real 14 235-record
  cache is **never named and never enumerated**, and the fixture's shared-cache folder is still
  empty — verdict `ISOLATED`;
- the four S4-final corrections (source-checking opt-in, progress population, joined-figure
  consistency, session isolation), each **reproduced on the committed candidate before being
  made**;
- the evidence bundle and all **37** manifest entries, independently integrity-checked.

**Residual limitations carried into this release by explicit owner authorisation**, recorded here
rather than resolved:

1. **multi-window candidate figures remain lower bounds**, not snapshot-level totals — see the S4
   note below for why that is the honest answer rather than a shortfall;
2. **same-cardinality listing changes are not comprehensively detected**: a name cursor over a
   re-listed folder cannot see a change that keeps the entry count the same, and no filesystem
   snapshot engine was introduced to detect one. Every multi-window join is already a floor, which
   is what covers it;
3. **stat identity is not a content hash** — a record replaced in place by one of identical length
   is invisible to the `(size, inode, device)` check;
4. the bounded session latch **can fail open after eviction**: above 64 tracked sessions the oldest
   entries are dropped, and a dropped session's result publishes rather than being suppressed.
   Deliberate — stranding a waiting operator is the worse failure;
5. **active shared-cache record inspection remains outside this release**;
6. the **last-completed-analysis cache-location fact remains undelivered**, by prior owner
   decision;
7. **the browser progress-frame count is 78, not 79.** The S4 final acceptance report says 79; the
   recorded `browser-frames.json` contains 78 (20 + 20 + 19 + 19). **78 is correct** — 79 came from
   an earlier capture run superseded when the captures were retaken with corrected isolation. The
   claim that carries weight, that all printed fractions agree with their percentages, is
   unaffected and holds for all 78;
8. the partial browser screenshot depicts an **in-progress** inspection; **terminal**
   incomplete-result behaviour is covered by regression tests rather than by a separate browser
   capture;
9. **no attended owner playtest** was performed.

**What shipped is still display-only.** There is no delete, clean, quarantine, rename or migration
control anywhere in this surface, and none was added. Both analysis caches, all user media, the
output folder, the review journals, the portable runtime and the saved preferences were preserved
unchanged through the install.

The entries below are preserved **as written**, each describing its own round at the time it was
authored. They are the record of what was built; this note is the record of what shipped.

### R14-B S4 final acceptance — the opt-in gated the display, and three figures described four populations — 2026-11-30 (as written; see the release note above for what actually shipped)

S4's own four findings were closed and its measurements stand: 15 000 records across 75 windows,
303 of 303 planted candidates found, 1.000 payload opens per record, no record lost between
windows. Reviewing the **committed** candidate (`b0c13e89`) as an integrated surface rather than
as four separate fixes then found four more. Each was reproduced on that exact tree before
anything was edited.

**The second opt-in gated the DISPLAY, not the WORK.** `_f3_windowed_inspection_iter` never took
`inspect_sources` at all, so it called `_f3_source_verdicts` and `_f3_record_identities` on every
window regardless of what the operator ticked. Measured with records ticked and source checking
NOT ticked: one source-verdict pass, one record-identity re-observation, one real
`list_directory` of the operator's library folder, three `probe_root` observations — and a summary
publishing `confirmed-missing candidate: 3 records (exact)`, a figure derived entirely from
evidence nobody asked for. The flag is threaded through and resolved once with the panel's own
fail-closed `is not True`: measured 0, 0, 0 on the same fixture, with both ticked still 1, 1, 1.
**With source checking off, the candidate axis reports NOT ASSESSED** — so does the
distinct-candidate-paths count, because that is a count *of candidates* — and the progress line
**omits** its candidate clause rather than printing `0 candidate(s)`. A zero is an answer, and no
question was put.

**The progress line divided one population and printed another.** It formatted
`records_assessed` into the fraction while computing the percentage from
`entries_examined / entries_listed`: three populations in one sentence, measured as
`7 of 14 entries (93%)` where 7/14 is 50%. And the numerator double-counted, because
`entries_examined` cannot be summed across a continuation — S4/F1's commit-on-completion cursor
correctly re-examines the entry a ceiling interrupted, so a 14-entry folder read in five windows
reported 17. A3 now reports **`entries_consumed`**, incremented at the same statement that commits
`last_examined`; consumed entries are a strict **prefix** of the sorted listing, so summing them is
exact with no de-duplication and no retained listing. Measured at three different ceilings on an
18-entry folder: 18 consumed every time, against 23, 18 and 29 examined. The fraction, its
denominator and its percentage are now all folder entries; the record count is a separate clause
with its own unit. `entries_examined` is kept for A3's bound reporting and nothing displayed
divides it.

**A completed bounded inspection was labelled as though its enumeration had stopped early.** The
status was derived from the candidate figure's exactness, and a multi-window join is a floor by
construction — so a pass that walked the folder to its very end read `INCOMPLETE`. Enumeration
completeness and figure exactness are two different facts and are now two sentences: the
enumeration decides the first word, and a third status states the caveat separately.

**The summary and the candidate block derived one total two ways.** `_f3_summary_lines` published
`join_window_figures`, which withholds the whole join when any contributing window withheld its
own figure; `_f3_candidate_lines_joined` published `acc['candidate_count']`, a raw running sum
that knows nothing about withholding. Measured on a two-window fixture whose second window held
only out-of-scope records — an ordinary state of a large cache, not a contrived one — the summary
said *not assessed* and the block directly beneath it published `candidate records: 2` as a
whole-inspection total. S4's own comment claimed those running integers "never reach the
read-out"; they did, and that comment is corrected rather than left standing. `_f3_joined_figures`
is now the one producer, memoised, and both renderers read the same `Figure` objects. It also
classifies the *absence* of a figure four ways, because three different absences were being
reported in identical words: not requested, no record observed, unresolved, available — a split
aligned with A5's own two withheld reasons rather than invented beside them.

**And the browser acceptance found the same reading one line up.** With source checking enabled
and an unreachable library root, the summary correctly withheld the candidate figure and then
printed `distinct source paths among the candidates: 0` directly above it — a definite zero for a
population whose total had just been declined. That count is a count *of candidates*, so it is now
gated on the candidate axis rather than on the checkbox, which covers all three absences at once
and gives each its own reason.

**A withheld figure now withholds the names, and so does a lost authority.** A name observed in an
earlier window is an observation about that window; printed under a heading whose total has just
been declined, or after the cache folder stopped being demonstrably the same folder, it reads as
the current confirmed set. The detailed report is also **labelled as the last window's** — S4
rendered it with no label at all, directly beneath a summary describing the whole inspection.
A same-cardinality listing change is covered by the label rather than by a detector: a window only
continues *because* it hit a ceiling, and a ceiling already demotes the join, so every
multi-window result is a floor whatever happened between the windows. No filesystem snapshot
engine was introduced and no payload is re-read.

**The newest-inspection latch was process-global, and stranded other sessions.** The latch exists
to stop an older answer overwriting a newer one *in the same box*. Two browser sessions are two
boxes, so a press in one must not supersede the other — and one global integer did exactly that.
Because a superseded generator stops yielding, the other page was left showing a progress frame
that never resolved: its result **silently stranded** rather than overwritten, which is worse than
the overwrite the latch was built to prevent. It is keyed on `gr.Request.session_hash` now — the
identity this file already uses for `_verify_session_key` and the notification drain — in a bounded
map, still one integer per key behind the same one lock. `request` is **injected** by annotation
and is never listed in `inputs`; naming it there would make Gradio pass a widget value
positionally into it. An absent key reports *current*, deliberately fail-open: a session the map
has forgotten has no newer answer to protect, and failing closed there would reintroduce the
defect in exchange for nothing.

**No widget, no state object, no thread and no coordinator was added** for any of the four. A
session *identity* is read; no session *state* is stored.

**Still display-only.** No delete, clean, quarantine, rename or migration control exists, and none
was added. No cache was deleted, moved or expanded, no user media was touched, and the owner's
real cache was never enumerated: every measurement above is from a synthetic fixture in a
temporary directory with the shared cache explicitly disabled.

**21 new tests** (group P in `tests/test_library_large_library.py`), including a negative control
that plants the F5 defect back and requires the counters to fire, and an arithmetic check that
every progress frame's printed fraction equals its own percentage. Three existing tests were
corrected rather than loosened: two suite helpers now pass `inspect_sources` explicitly, because
the configuration their assertions describe is the one with source checking on; and `test_o11`'s
fixture had set `records_assessed` and `entries_examined` to the same value, which is exactly why
the suite could not see that the line printed one and divided the other.

### R14-B S4 — a library too large for one pass, inspected and summarised — 2026-11-30 (as written; see the release note above for what actually shipped)

S3 shipped a continuation primitive and said plainly that the panel did not drive it: past the
100-record detail cap the preview was an explicitly labelled floor. S4 drives it. Driving it also
required fixing it, because the primitive **lost records**.

**The continuation cursor committed on sight.** `RecordInventory.last_examined` was assigned when
an entry was seen, *before* the `max_records` and `max_total_bytes` breaks, so a window that
stopped on either advanced its cursor past an entry it had never consumed — and the next window
began after it, so that record appeared in **no window at all**. Measured on the pristine S3 tree
before any edit, by joining windows and comparing their union against the folder: six records at
`max_records=2` lost records 3 and 6; a byte budget admitting two records lost the third. The
entry-count ceiling and cancellation were already correct, and are measured here so the fix can be
shown not to have changed them.

The cursor now **commits on completion**. The name is parked in `pending` and promoted either by
the next iteration or by the `for…else`; `break` — how every ceiling leaves the loop — skips
`else`, so an uncommitted entry can never become the cursor. `test_l6` pins that shape as well as
the behaviour, because a behavioural test only catches this defect when a ceiling happens to land
on the right entry.

**Forward progress is the other half of the same fix.** An entry larger than the entire byte
budget can be consumed by no window, so it is classified `PARSE_TOO_LARGE` and *passed* rather
than retried forever. It stays **counted**: the entry was enumerated and classified, only its
contents are unknown, so the record count remains exact — identical to how the per-record ceiling
has always behaved.

**The window IS the detail list.** S3's pass read up to 2 000 records and kept 100 details, so
1 900 records were read and then discarded before their source state could be assessed, and
resuming could not recover them without reading them again. `F3_WINDOW_RECORDS` is now passed as
**both** `max_records` and `max_reported_names`, so every record a window reads is retained
exactly long enough to be assessed and then released. Memory is bounded by the window, coverage by
the window ceiling, and neither by the display cap — **which was again not raised**;
`F3_CACHE_MAX_REPORTED_NAMES` is still 100.

Measured on a synthetic **15 000-record** cache, with candidates planted on the last record of a
window and the first record of the next:

| | |
|---|---|
| windows | **75** |
| records assessed | **15 000** — every record, exactly once |
| candidates found | **303 of 303 planted**, including every boundary one |
| payload opens | **15 000 — 1.000 per record, none opened twice** |
| duration | **12.6 s**, inside the 180 s ceiling |
| displayed candidates | 25, against a population of 303 |

**Progress reaches the operator window by window** — 75 frames with elapsed time — because 12.6 s
of motionless panel is the experience this increment exists to fix. It travels out through
**generator frames**: `_f3_*_iter` are generators, the list-returning functions beside them are
thin drains, and a window boundary is a `yield`. A worker thread and a queue were tried first and
`test_i4` refused them, since `threading` is banned anywhere in this call graph precisely because
that guard's claim is that this read-out is not a render. The ban was right; generator frames give
the same result with no concurrency at all.

**A percentage is printed only while its denominator describes the population being counted** —
entries examined over entries listed, both from the same reader — and disappears the moment the
listing changes size or more entries are examined than were listed. No fallback denominator, no
estimate.

**A name cursor is not a filesystem snapshot.** The listing size the first window saw is compared
with the last window's; the cache folder's **own** `(size, inode, device)` is re-observed between
windows, so a repointed junction or remapped drive letter stops the inspection instead of resuming
a name into a different directory; and `join_window_figures` grants `EXACT` only when every window
was exact **and** the last window exhausted its listing **and** the listing was stable **and** the
folder identity held. Any one failing yields a floor with its reason named.

**Correcting S3's own wording.** S3 said a candidate must still be *"byte-for-byte the record that
was measured"*. It never was. The comparison is `(size, inode, device)` against one fresh `lstat` —
**stat identity, not a content hash**: it detects a replaced record, because `os.replace` moves the
inode, but an in-place rewrite of identical length is invisible to it. The panel text claiming
otherwise is corrected; the S3 entry below is left exactly as written, because it records what S3
claimed.

**One conservatism measured and deliberately kept.** All 15 000 records are assessed exactly once,
so the candidate count is in fact complete — and the published figure is still a labelled
**floor**, because a window stopping on its record ceiling *recognises* the entry it could not
consume, and A5 demotes any figure whose population contains a recognised-but-unparsed record. Per
window that is correct. Across the join it is pessimistic, since the next window parses that very
entry. Undoing it would mean inferring *which* record was reconciled between two windows from
counts alone, so it stays: a floor with its reason printed, never a total derived from a guess.
For the same reason the summed `records_recognised` is **never published** — on that fixture it
reads 15 074, an impossible count for a 15 000-record folder — and `records_assessed` is the
population the summary states.

**The compact summary sits above the detailed report**, and A5 renders it, because A5 owns every
number in this subsystem. The panel supplies labels, status values and scope strings and computes
nothing (`test_g1` forbids it authoring a figure, `test_g4` forbids `sum(` in its bodies). A first
draft declared a panel template for every summary line while A5 rendered its own literals; the
eleven resulting dead constants are deleted rather than wired, because two templates for one line
are two authorities waiting to disagree.

**An overlapping inspection publishes nothing.** Admission is the existing newest-wins token read
under its own lock — the same mechanism `render_invocation_state` uses, not a second coordinator.
A superseded inspection is drained to completion and its answer discarded, since this read-out
holds no cancellation token; it is not a render. There is deliberately no "superseded" message,
because writing one would be the overwrite the latch exists to prevent.

**Still display-only.** No delete, clean, quarantine, rename or migration control exists, and none
was added. No cache was deleted, moved or expanded, no user media was touched, and the owner's
real cache was never enumerated: every measurement above is from a synthetic fixture in a
temporary directory with the shared cache explicitly disabled.

**35 new tests** in `tests/test_library_large_library.py` (groups L/M/N/O: cursor, window-vs-sample
and the large fixture, drift and identity, summary and progress). Five existing suites were
corrected rather than loosened — the `read_records` call the handler drives moved into the windowed
reader, so three mutation controls aimed at the old call site would have stopped proving anything,
and two structural guards were re-pointed at the generator bodies that now hold the logic.

### R14-B S3 — the maintenance preview measures, and says what it measured — 2026-11-30 (as written; see the release note above for what actually shipped)

S1 handed A5 finalised source verdicts. S2 printed a bounded sample of confirmed-missing source
**paths**. Both notes ended on the same gap — *no byte total* — and S3 closes it without weakening
the exactness model that withheld one.

**A candidate is a RECORD, not a path**, and the preview reports how many and how many bytes, each
as an A5 `Figure` carrying its own exactness, population, basis and limitations. Two records naming
one missing source are two candidates and one sampled path; both counts are printed and each says
which it counts.

**The admission test is axis D's own.** `_source_state_figure` now hands out the very records it
counted, captured at its single `_finalised_confirmed` site, so the preview cannot admit a record D
did not — a second "which sources are missing?" rule is exactly what would drift from the figure
printed above it. Requirements 1, 3 and 6 of the scope (a verified inspection root, a finalised
confirmed-missing verdict, no unresolved or provisional verdict) are therefore met *before* the
preview runs, and requirement 7 (no reparse-point escape) is structural upstream: A3 never
classifies a proven escape as a record, and A1's `may_descend` refuses to enter one.

**The new requirement is identity, and it cost one stat.** A record can be measured and then
replaced, so a candidate must still be byte-for-byte the record that was measured. Rung 4 answers
precisely that — and re-opens every file to do it, which is why this read-out does not request it.
So A3 now carries out the `(size, inode, device)` tuple it **already computed** at the size gate
(`CacheRecord.identity`, zero additional I/O), and the panel re-observes it with
`observe_identity` — one `lstat` per record, never a second payload read. A record that changed, or
that could not be re-observed, is **set aside with its reason** and makes both figures a floor;
failing to look is never evidence that nothing changed. With no identities supplied at all, nothing
is a candidate.

**No scan ceiling was raised, and that was a decision.** `F3_CACHE_MAX_REPORTED_NAMES = 100` was
measured to be the binding constraint on exactness — it is a memory cap, not a work cap, so raising
it to 2 000 would have made axis D exact at no I/O cost. It was left alone for two reasons: the
panel's bounds are pinned at or below A3's own default of 200, and widening the detail list would
also widen what the source pass probes, turning a display constant into the thing that decides how
much filesystem work happens. Large caches are served instead by a bounded **continuation** inside
the existing reader: `read_records(resume_after=...)` skips to a position in the already-`sorted`
listing and `RecordInventory.last_examined` says where to resume. A continuation pass re-lists the
folder and **re-reads nothing** — asserted by counting opens across two passes — and the key is a
name rather than an index, so an entry inserted before the resume point cannot cause a skip or a
repeat.

**Honestly incomplete:** the continuation primitive and its tests ship here; the panel does not yet
drive it across passes. On a library past the detail cap the preview is therefore an explicitly
labelled FLOOR, never a total. Related finding, recorded rather than fixed: because the detail list
is capped at 100, S1's own `F3_SOURCE_MAX_RECORDS = 2 000` has never once been reachable from this
panel.

**Still read-only, and structurally so.** No delete, clean, quarantine or rename control exists and
none was added; no directory is created, including by resolving a cache location; and a test
snapshots every record and media byte across a full run. The preview appears only when both
default-off ticks are on, like S1's evidence and S2's sample before it.

S2's own behaviour is preserved. Its tests moved from scanning the whole panel to scanning the
sample block, because S3 legitimately prints recorded paths under its own heading — the helper's
contract was always "bounded at the next heading", and S3 added one.

29 new tests; the R14 suites total 892 passing.

### Released — 2026-11-29 (Auto Repeat to Fit V1 + R2 + R3 + R4 merged as `0a8f832f` and installed)

PR #119 (head `7e39dda5`) merged into `main` as the ordinary two-parent merge commit **`0a8f832f`**,
and installed as the current production release. The merged tree is `dd325e13` — **byte-for-byte the
tree the acceptance gate tested**, because a merge commit's tree is the merge result and `main`
(`c369934a`) was a direct ancestor of the candidate, so no unreviewed source entered `main`. Verified
from the GitHub API rather than from a local ref. Four commits landed: V1 (`f75b6ffa`), R2
(`d3ab35a5`), R3 (`7dd714d8`) and R4 (`7e39dda5`). The production checkout
`I:\GITHUB\BeatSync-Engine` on `runtime/digitalunion-main` was advanced by a **fast-forward only**
merge to `0a8f832f`, and its working tree is `dd325e13` with zero modified paths.

**Owner approval is EVIDENCE-BASED, and that distinction is the point of this paragraph.** The owner
authorised the capacity correction, the merge and the install after accepting the delegated V1 / R2 /
R3 GUI and technical evidence. **The owner did not personally perform an attended playtest.** Nothing
in this repository should be read as claiming manual owner testing of Auto Repeat to Fit.

What the approval rests on, all of it machine-measured rather than observed by a person:

- the resolver choosing **3× / 2× / 1× / 3× (playlist)**, each independently re-derived as minimal,
  with 900 / 600 / 300 / 1350 frames exact, and a 361 s clip refused with nothing rendered;
- 12/12 mutation controls caught;
- the four write boundaries each gated, the first PCM write **bounded** as well as predicted, and a
  `-fs`-stopped decode refused by size rather than accepted as a complete cycle;
- R4's cumulative-allowance correction, reproduced on the R3 tree first (**2.34×** the allowance,
  peaking at **4.68×**) and verified corrected by 12/12 real-FFmpeg probes;
- an ordinary playlist master **byte-identical** to one built with no `-fs` anywhere (same SHA-256);
- the full repository suite: **12 390 passed, 25 skipped, 0 failed**.

**Residual limitations carried into this release by explicit owner authorisation**, recorded here
rather than resolved:

1. one observed **1349-frame** result against an expected 1350 (53.960 s video, 54.000 s audio).
   Twelve subsequent automatic/manual comparison renders produced exact counts with matching decoded
   checksums. **The precise cause remains unestablished**; a pre-existing rendering-core mechanism is
   plausible, but the comparison does not prove that mechanism caused the occurrence. The rendering
   core was **not** modified, no frame-count assertion was weakened and no frame padding was added;
2. **sample width** on the FFprobe fallback geometry path is asserted from the requested encoding,
   not independently measured;
3. native picker dialogs, listening quality and OS-visible desktop notifications remain
   **unverified**;
4. R3 verified the terminal Variant Lab outcome but **not** the notification envelope;
5. **no attended owner playtest** was performed.

The four entries below are preserved **as written**, each describing its own round at the time it was
authored. They are the record of what was built; this note is the record of what shipped.

### Auto Repeat to Fit R4 — one bound per artifact is not a bound on the job — 2026-11-29 (as written; see the release note above for what actually shipped)

The final capacity correction of roadmap item 7a. R3's resolver, rendering behaviour, voice
placement, frame-lock contract, Stage-5 cache identity and accepted GUI presentation are preserved
exactly; **no timeline, extraction or assembly module is touched** — `video_processor.py`,
`ffmpeg_processing.py`, `frame_lock.py`, `stage6_av_planner.py` and `music_repeat.py` remain
byte-identical to the installed baseline `c369934a`.

**R3 bounded each write and derived that bound once.** `decode_write_bound` was computed before the
playlist's decode loop and reused for every track — and every decoded track stays on disk until the
join has read it, so the same allowance was handed out again each time. Reproduced on the R3 tree
before anything was edited:

- three fixtures whose containers declared **0.2 s** each, on an allowance of **2 216 102** bytes,
  decoded to **5 184 102** bytes: **2.34× the allowance**, overrunning the reserve by 2 968 000
  bytes, with every individual track passing `reached_by` honestly because the largest was
  2 016 102;
- the up-front estimate understated the same playlist by **5 011 506** bytes, and nothing after the
  loop re-checked the joined master against measured geometry.

So the bound handed to each decode is now the **remaining** allowance — `written_bytes` on the one
shared calculator. Three properties make that correct rather than merely smaller: the volume is
measured **once**, so the budget is consumed monotonically instead of growing back when some other
process frees space; what was already written is **subtracted** rather than re-measured, because
free space already excludes what is on disk and doing both would count every finished track twice;
and the figures subtracted are **measured** from the artifacts, because the container duration is
precisely the number that cannot be trusted here. Measured after: the per-track bound falls
41 611 392 → 24 331 290 → 4 171 188 across a three-track playlist and refuses the third by name,
where R3's single bound admitted all three for 1.21× its allowance.

**`-fs` IS A STOP-WHEN-EXCEEDED, NOT A BYTE RESERVATION — and R3 said otherwise.** R3 recorded the
overshoot as "at most the packet FFmpeg was writing"; measured across three sources and ten limits
spanning 50 kB to 30 MB (31 bounded decodes), it reaches **259 366 bytes**, three orders of magnitude
past one 24 576-byte PCM packet. It is also **bounded in absolute terms rather than proportional**:
over a 50 kB–5 MB span it looks like a stable ~5% of the limit, which would make any fixed margin
useless at the 3.9 GB ceiling — but it peaks near 5 MB and then falls, to 0.5% at 30 MB. Had the
sweep stopped at 1.5 MB the wrong shape would have been inferred. `FS_OVERSHOOT_MARGIN_BYTES` is
therefore a constant ~32× the worst case observed and still far below the reserve it protects,
generous rather than tight because an observed envelope on one build is not a documented guarantee.
Every claim R3 made about the overshoot is corrected in place rather than left standing.

**The join is measured before it runs.** By the time the decodes are done every run's geometry is
exact and the join is a `-c copy` of them, so `_refuse_for_measured_join` asks both remaining
questions without a qualifier: the joined master's own WAV ceiling, and whether it still fits beside
the decoded tracks that must stay on disk while the join reads them. It reuses the **same**
calculator with the loop's running total — no second definition of "room left" — and asks for no
`-fs` margin, because the join carries no `-fs`. `impossible` is tested **before** `reached_by`,
since a zero limit means "no room at all" and `reached_by` answers `False` to every size against it.
The two refusals keep the existing batch classification: the ceiling is frozen for a whole Variant
Lab batch (`PlaylistInputError` → `SHARED_FATAL`), a volume is one instant (`PlaylistBuildError` →
`UNKNOWN_FATAL`).

**One consequence is recorded rather than hidden.** The builder's `opening_bound.impossible` branch,
which R3 documented as unreachable defence in depth, **is now a live path**: the opening allowance is
reduced by the margin too, while the up-front estimate never reasons about the margin, so a playlist
whose containers under-report clears that estimate and arrives with less than the margin to spend —
measured, refusing before any FFmpeg is started. The source comment and the test that asserted
unreachability are both corrected to assert the opposite.

Preserved and verified unchanged: the reached-bound refusal, the exact sample-count verification, the
1 ms duration cross-check, the whole-selection validation, the consumption-boundary identity
re-check, `RenderCancelled` propagating untyped, and the single `finally` that removes every owned
path on every terminal path. An ordinary playlist still produces a **byte-identical** master —
verified against one built with no `-fs` anywhere, same SHA-256 — and `music_repeater` passes no
`written_bytes` at all, because it writes one artifact against a fresh measurement.

**One stale assertion inherited from R2 is repaired, test-only.** R4's full-suite run surfaced
`test_build_mixed_master_still_discards_a_partial_master_on_both_paths` failing: R2 (`d3ab35a`)
deliberately replaced `except AudioMixError` with `except BaseException` in
`audio_mixdown.build_mixed_master`, so that an `OSError`, a `MemoryError` or any future failure type
could no longer leave a stray partial WAV in `session_dir` — and did not update the test that pinned
the clause *names*. It had been red on this branch for two rounds, because R2's and R3's gates were
both focused subsets that did not include that file. **The source is correct and is unchanged**; the
test now asserts the guarantee rather than the spelling (`RenderCancelled` still named, a catch-all
present, no bare `except:`, every clause discarding and re-raising), and a latent bug in the test
itself is fixed on the way — `ast.unparse(h.type)` raises on a bare `except`, so its own
bare-except check could never have been reached to fail.

### Auto Repeat to Fit R3 — the first write is bounded, and a geometry has two instruments — 2026-11-29 (as written; see the release note above for what actually shipped)

R3 of roadmap item 7a, a bounded final gate. R2's resolver, rendering behaviour, voice placement and
accepted GUI presentation are preserved exactly; **no timeline, extraction or assembly module is
touched** — `video_processor.py`, `ffmpeg_processing.py`, `frame_lock.py`, `stage6_av_planner.py` and
`music_repeat.py` are byte-identical to the installed baseline `c369934a`.

**A gate predicts a length; the first PCM write is the one boundary with no trustworthy length yet.**
R2 guarded it with an estimate, and two holes an estimate cannot close were reproduced on the R2 tree
before anything was changed:

- an **unusable** estimate made the gate vacuous. `master_bytes(0.0)` is `0`, a zero requirement
  skips the space comparison entirely, and the verdict returned `ok` having compared nothing — and
  `gui.py` passes exactly that, `float(beat_info.get('audio_duration') or 0.0)`, whenever the key is
  missing. `0.0` is not `None`, so R2's `is not None` test armed a gate that protected nothing;
- an **underestimate** admitted a write larger than its own budget: a 1 s estimate on a
  292 096-byte allowance decoded 3 456 102 bytes, 11.83×.

So the artifact is now **bounded as well as predicted**. `audio_master.decode_write_bound` returns
the smaller of the WAV format ceiling and `free − reserve`, and it rides both decodes as FFmpeg's own
`-fs`. The ceiling applies even when the volume cannot be measured, because a 32-bit `data` size is a
property of the format rather than of a disk; an unmeasured volume therefore bounds nothing further,
so **a valid input is never rejected for want of an estimate** — only on a figure that was measured.
An unavailable measurement and a measured insufficiency stay different answers.

**The bound alone would be worse than no bound, and that is measured.** FFmpeg honours `-fs` by
stopping and exiting **0**, then rewrites the WAV header to match what it actually wrote — so the
short file's header, declared payload and probed duration all agree with each other and disagree
only with the source. A 12.0 s source under a 1 000 000-byte limit produced 1 056 870 bytes declaring
3.669333 s, and R2's format, truncation and header-versus-probe checks **accepted all three** as a
complete canonical cycle. `WriteBound.reached_by` compares the produced size against the limit
instead, before any geometry is read; FFmpeg overshoots by at most one packet and a natural finish
stops at its own true size, so `produced >= limit` is an exact discriminator. Silently shortening the
operator's music is a worse failure than refusing.

The **playlist** per-track decode carried the identical exposure — `_refuse_impossible_sizes` sums
the tracks' *container* durations — and takes the identical bound and refusal. Both callers resolve
the free-space figure **once** and hand it to the gate and the bound together.

**An unreadable header is no longer permission to skip the exact check.** R2 returned early when the
cycle's frame count or the master's header could not be read, leaving the sample-count equality
unperformed while the render continued as though it had passed — and one dropped sample is 0.021 ms,
well inside the 1 ms duration tolerance that was then the only authority. R16 already had a second
instrument; R3 gives this module the same one. `measure_cycle_geometry` tries the bounded RIFF parse
and then ffprobe's `duration_ts` in a `1/sample_rate` time base, and a genuine double failure
**refuses** — for the decoded cycle and the repeated master alike. The reading rule moved to
`audio_master.parse_probe_geometry` (with `PROBE_GEOMETRY_ENTRIES` beside it, because the query and
the parse are one contract) and `music_playlist_builder.probe_frame_count` delegates to it: moved,
not copied, for the same reason the calculator was in R2 — `music_repeater` may not import a module
named for playlists, and a test guards that by substring.

**The 1349-frame finding R2 left open is classified, not fixed.** One Variant Lab candidate published
1349 frames against 54.000 s of audio. The artifact was recovered and measured (1349 frames,
53.960000 s video, 54.000000 s audio) and the same recipe's three later runs published 1350 at
54.000000. Twelve fresh renders — six automatic, six manual 3× — all produced **1350**, video equal
to audio, clean decode, and **one** video checksum across all twelve: an automatic repeat is
pixel-identical to a manual one, so automatic mode is not the variable. The only code path able to
accept a short segment is `ffmpeg_processing`'s explicit `verdict.exact or not verdict.measured`
branch, which the root `CLAUDE.md` already records as deliberate and which exists verbatim in the
installed baseline. Classified as a **pre-existing, previously accepted baseline limitation**, with
one new observation: that branch emits **no diagnostic**, which is why the specific occurrence cannot
be attributed from the retained evidence. Making it observable is a rendering-core change and is
deliberately left to its own task.

### Auto Repeat to Fit R2 — capacity and integration hardening — 2026-11-29 (as written; see the release note above for what actually shipped)

R2 of roadmap item 7a. V1's resolver, rendering behaviour and accepted GUI presentation are
preserved exactly; what changes is **where a capacity gate sits and what it counts**.

**The four write boundaries are now guarded, and each counts the right artifacts.** V1 ran its
capacity verdict *after* `music_repeater.prepare_cycle` had already decoded a full-length canonical
PCM master, so the one write automatic mode makes before a count exists was unguarded. The
**manual** Single Track repeat — which R16 explicitly left open, recording that fixing it needed a
task permitted to change `music_repeater.py` — had no WAV-format or scratch-capacity check at all.
And the **mixed voice master** had none on any path, including the plain 1× Audio Layers render,
the oldest of the four shapes. There is now one gate at each boundary:

| boundary | gate | certainty |
|---|---|---|
| the joined playlist master | `music_playlist_builder._refuse_impossible_sizes` | estimated |
| the decoded cycle (**first PCM write**) | `music_repeater.cycle_capacity` | estimated |
| the repeated master | `music_repeater.repeat_capacity` | guaranteed |
| the mixed voice / SFX master | `audio_mixdown.mixdown_capacity` | guaranteed |

**Occupancy is not requirement.** Every gate now asks how much more must be *written*, not how much
the job holds at once — free space already excludes everything on disk. R16's playlist gate
compared occupancy against free space and so demanded `(N + 2) × cycle` at a moment when the
playlist master, one of those cycles, was already written; it also omitted the mixed master, which
coexists with the repeated one. It was therefore wrong in **both** directions at once: over-
demanding by a cycle without voice, under-demanding by `N − 2` cycles with it. `capacity_for` lost
its `playlist` parameter, because once the figure stopped counting the joined master the flag
changed nothing at all, and `1x` is no longer an unconditional pass — automatic mode has already
decoded a cycle by then and will still mix a full-length master.

**The one calculator moved to `beatsync_fork/audio_master.py`** — moved, not copied, with every name
re-exported from `music_playlist`, so no caller and no pinned message changed. The rename is
load-bearing: R10 must not know a playlist exists, and importing a shared calculator out of a module
called `music_playlist` would have broken the guard that protects exactly that claim.
`MIN_FREE_SCRATCH_BYTES` moved with it, for the reason `MAX_MASTER_BYTES` already lived in a pure
module.

**Artifacts are verified rather than assumed, and lifetimes are honest.** `getsize() > 0` accepts a
decode killed part-way, so a truncated, non-canonical or header/ffprobe-disagreeing cycle is now
**refused**; the repeated master is checked by **exact sample count**, not a tolerance. Both
`music_repeater` phases and `build_mixed_master` clean up on **every** exception, where each
previously caught only the two types it anticipated. The decoded cycle is released the moment the
repeated master exists, rather than coexisting with the mixdown. An **unmeasured** quantity is
still never a refusal, everywhere.

**Classification is unchanged in meaning.** `MusicRepeatRequestError` (format ceiling) is a
subclass of `MusicRepeatError`, so every existing handler keeps working and the new `SHARED_FATAL`
clause is ordered ahead of it; `AudioMixCapacityError` subclasses `AudioMixError` and needs no new
GUI handler. Manual and automatic refusals carry different wording, because an automatic operator
cannot act on "lower the repeat count".

**A flaky test fixture was made deterministic.** `test_l1b_verdict_order_survives_inverted_completion`
staggered eight threads by `0.02 × (8 − index)` seconds, so the inversion it asserts rested on a
20 ms margin that thread-start jitter closes; it was measured failing on its own self-check. It now
holds source `k` behind source `k+1` with an event chain, so descending completion order is a
property of the construction. **No production library-preparation behaviour changed, and the
inverted-completion assertion is intact.**

Verified with a real browser playlist auto-repeat render (3× chosen, 1350 frames, 54.000000 s video
and audio, `pcm_s24le`, clean decode, soundtrack order `A B C A B C A B C` read back out of the
published audio) and a real two-candidate Variant Lab batch (3× resolved per candidate, one
terminal notification envelope, manual slider at 7 ignored, shared impossible placement stopping
the batch with one candidate not attempted). **The native Add tracks dialog remains unverified** —
the launcher fixture replaces only the PowerShell child that holds it.

### Auto Repeat to Fit Voice Layers V1 — 2026-11-29 (roadmap item 7a; as written; see the release note above for what actually shipped)

R7.3's **fourth** overflow mode, and the resolver `.claude/rules/music-repeat.md` recorded as the
one thing it was waiting on. One sentence of product: *if my voice clips do not fit, play the music
again until they do* — choosing the **smallest** repeat count in 1…30 that places **every** clip in
full, decided by **actual placement feasibility** and never by summing durations.

**Not merged, not installed, not owner-tested.** This entry records source work on
`feat/auto-repeat-to-fit-v1`; the installed baseline remains `c369934a`.

New: `src/beatsync_fork/auto_repeat.py` (pure: it decides a *number*), `tests/test_auto_repeat.py`
(101 tests) and `.claude/rules/auto-repeat.md`. Changed: `src/gui.py`, `src/ui_content.py`,
`src/music_repeater.py` (split into `prepare_cycle` / `repeat_prepared_cycle`, with
`build_repeated_music` unchanged in every observable respect) and
`src/beatsync_fork/music_playlist.py` (one capacity calculator, generalised peak shape and
parameterised prose). **`src/beatsync_fork/audio_mix.py` is not modified at all**, which is what
keeps Strict / Skip / Trim byte-for-byte what they shipped with.

What makes it correct rather than merely plausible:

- **the shipped planner is the oracle.** `audio_mix.plan_voice_placements` is called unmodified
  under `strict`, which returns a plan only when every clip got a whole legal placement — so
  "feasible" and "strict succeeds" are the same question. Measured: a 20 s clip against a 30 s cycle
  whose drop-free stretches are at most 17 s long is refused at **all thirty** counts, while every
  duration sum would admit it at 1×. The control is `avoid_drops=False`, where it fits at 1×;
- **ascending, exhaustive, minimal.** No bisection — feasibility is not known to be monotonic for
  this planner, because repeating the music tiles the *avoided* spans too. 30 counts cost 19 ms;
- **Stages 1–5 run once.** The resolution sits immediately after the one `analyze_beats_auto` call,
  which is the earliest safe point: the beat grid and sections the planner needs are produced by
  Stages 1–3 *inside* that same call, so resolving earlier would mean a second analysis pass. One
  decode of the music serves the whole search, and only the chosen count is ever concatenated;
- **the manual slider is neutralised, never read.** Automatic mode forces the pre-resolution count
  to 1 at the render boundary, so the operator's own value survives in their session while provably
  influencing nothing — and the slider is disabled by `interactive=`, **never** `value=`, so
  switching back to another mode restores their number exactly;
- **capacity refuses before the write.** One calculator, given this feature's own peak shape — the
  mixdown moment is `2N × cycle`, larger than the concatenate moment for every `N ≥ 2`, and
  automatic mode always has voice — and its own prose. **This closes the pre-existing single-track
  repeat-capacity exposure** R16 recorded as belonging to "a task permitted to change
  `music_repeater.py`", for the automatic path;
- **Variant Lab needed no code change**, and that is verified rather than assumed: the declaration
  rides on the already-batch-frozen `voice_overflow`, which the batch wrapper never assigns.

Measured end to end with real FFmpeg on an isolated candidate: **3× / 2× / 1× / 3× (playlist)**
chosen, each independently re-derived as minimal by a second analysis plus the real planner;
**900 / 600 / 300 / 1350** frames published, exact against the frame-locked contract, with audio and
video identical to six decimal places; every output fully decoded; the voice measurably present in
the final **mix** at ×2.71–×2.95 the music-only loudness in every planned window; the repeated
playlist's order measured as **A → B → C → A → B → C → A → B → C**; and a 361 s clip refused
`SHARED_FATAL` with nothing rendered. **12 of 12 mutation controls caught.**

Known limitations, recorded rather than fixed: a *manual* 30× single-track repeat is still
unguarded for capacity, and the *manual* Repeat Playlist gate still counts only the concatenate
moment — both pre-existing, both outside this feature's scope. No arbitrary target-duration
feature, no second placement algorithm, no CLI flag.

### Released — 2026-11-29 (R15-B Folder Batch V1 + R2 + R3 merged as `16241b68` and installed)

PR #118 (head `65e0c138`) merged into `main` as the ordinary two-parent merge commit
**`16241b68`**, and installed as the current production release. The merged tree is `b76b7906` —
**byte-for-byte the tree the acceptance run tested**, because a merge commit's tree is the merge
result and `main` was a direct ancestor of the candidate, so no unreviewed source entered `main`.
Three commits landed: V1 (`36b6ae4c`), R2 (`60571ae4`) and R3 (`65e0c138`).

**Owner approval is EVIDENCE-BASED, and that distinction is the point of this paragraph.** The
owner authorised the merge and the install after reviewing the delegated acceptance package
(`OWNER_EVIDENCE_REVIEW_APPROVED_MERGE_INSTALL`). **The owner did not personally perform an attended
playtest.** Nothing in this repository should be read as claiming manual owner testing of R15-B.

What the approval rests on, all of it machine-measured rather than observed by a person:

- a delegated GUI acceptance run through the real served application in a real browser —
  **22 PASS, 0 FAIL, 4 NOT VERIFIED**, all four of the latter being human-only checks;
- one further admission defect found during that run, reproduced, fixed, pushed and re-verified on
  the committed build (R3, below);
- the final targeted regression gate: **1627 passed, 12 skipped, 0 failed**, with the real-FFmpeg
  tier enabled rather than skipped;
- **897 published clips fully decoded** across 11 real batches, with channel layout preserved per
  source, every manifest agreeing with the disk, no staging artifacts, no leftover checkpoints and
  no source file modified;
- a real cancellation that terminated and reaped the live FFmpeg child and kept every clip already
  published;
- a competing request refused with no second job admitted, and the invocation-identity protection
  exercised in both directions;
- the recursive Audio Review handoff verified, including that it does **not** scan on its own;
- all 25 files in the evidence integrity manifest verified by SHA256.

**Accepted limitations, carried into the release rather than closed.** The owner reviewed these and
explicitly declined a further development cycle for them:

- the **native Windows toast was never observed**. Chrome's permission for the test origin was left
  at `default` on purpose, because granting it would have changed the owner's own browser profile;
  the dispatcher correctly constructed zero `Notification` objects, and exactly one truthful
  envelope per admitted batch was measured instead. A dispatched envelope is not a toast;
- the **native Browse… dialogs were not exercised** — every path was typed;
- **subjective listening quality was not assessed**. Decoding proves well-formed audio, not that the
  cuts land in sensible places;
- **no manual owner playtest was performed**;
- the **transient panel delivery-order residual remains**: a Cancel and the generator's terminal
  frame are separate HTTP events whose delivery order the server does not control. The render panel
  carries the same residual;
- **Count Files may retain an earlier scan result after the input folder changes.** Presentation
  only — it is a stale read-out, not a batch-execution defect, and the batch itself always discovers
  against the folder it is actually given.

### 2026-11-29 — R15-B Audio Cutter Folder Batch V1 (as written; see the release note above for what actually shipped)

One **Start Folder Batch** press cuts a whole folder of recordings — supported audio files *and*
audio-bearing video containers — with no per-file approval. Written on
`feat/r15b-audio-cutter-folder-batch-v1` and published as a **draft** pull request.

**Historical note.** This entry was written on the day the work was done, when it was true that the
feature was *"not merged, not installed, and not owner-tested"*. Two of those three have since
changed — it merged as `16241b68` and is installed — so the original status line has been corrected
rather than left to be read as current. The third is still true in the strict sense: there was no
attended owner playtest, and approval was evidence-based. The dated body below is unchanged.

**Added**

- `src/beatsync_fork/audio_batch.py` — the pure batch bookkeeping: eleven per-source outcomes, the
  five terminal classes plus the non-terminal checkpoint status, the collision-safe output layout,
  the totals fold, the manifest payload, the per-format output-size estimate, and every sentence the
  operator reads. Stdlib-only; reads no clock, starts no process, touches no file.
- `src/beatsync_fork/audio_batch_activity.py` — the live activity panel's wording and honesty rules.
  Stdlib-only; reads no clock.
- `src/audio_batch_export.py` — the filesystem and FFmpeg half: a **cancellable** child, the probe,
  the detection pass, the staged-and-validated clip export, discovery, root resolution, the batch and
  per-source directories, the manifest and the bounded checkpoint.
- `.claude/rules/audio-batch.md` — the operative subsystem contract.
- `tests/test_audio_batch.py`, `tests/test_audio_batch_loop.py`,
  `tests/test_audio_batch_ffmpeg.py` — **191 tests across three deliberately separate tiers** (75 / 100 / 16).

**Changed**

- `src/gui.py` — a **Mode** radio on the existing Audio Cutter tab (Single File, default, or Folder
  Batch) with two visibility groups; the batch's four registrations; the per-source loop and its
  presentation wrapper; the admission mutex and the one-slot cancellation token; one notification
  translator. `_cut_progress_html` gained one keyword-only `elem_prefix` **whose default reproduces
  the pre-R15-B markup byte for byte**, because a document-wide `id` may appear once and this is the
  third panel that renderer builds. `CUT_ACTIVITY_JS`'s selector gained **one token**.
- `src/ui_content.py` — the Folder Batch strings, and one appended clause to
  `INFO_AUDIO_OPEN_IN_PREVIEW` noting that a batch hands over the whole batch folder with subfolders
  included.
- `src/beatsync_fork/desktop_notify.py` — `JOB_AUDIO_CUTTER_BATCH` and its label.
- `src/gui.py` (`_on_audio_cut`) — its body is **unchanged**; the tail is wrapped in the shared
  admission mutex and a `finally` that releases it.

**It composes rather than duplicates, and that is the substance of the change**

The cut itself is `audio_cutter`, called unchanged once per source. `BatchSettings.as_settings()`
returns the **exact** dict shape `gui._audio_settings` produces for a single cut, pinned against that
resolver's own `Return` node by test — so a batch source and a single cut with the same numbers are
provably analysed by the same code, and the six cutting controls are the *same widgets* rather than
copies. Imported rather than re-derived: `CutterJob` / `CutterCancelled` (one cancellation
vocabulary), `StorageExhausted` and all of `disk_guard` (one storage classifier),
`raw_cutter_export.measure_free_space` (one free-space measurement with its three hard-won
properties), `input_manager.scan_folder` (all-or-nothing traversal, deterministic order, NTFS
reparse-point pruning from PR #88), `clips_review.normalize_folder_text`, and
`raw_cutter_batch`'s `safe_component` / `checkpoint_every` / `should_checkpoint`.

**The review handoff is R15-C's, entirely.** `audio_handoff_state`, `audio_open_preview_btn` and
`_on_audio_open_in_library` are untouched; the batch writes a `MODE_BATCH` record, which is what
makes `cut_handoff.recursive_for` answer `True` — exactly right, because one folder per source means
Audio Review has to recurse to see the clips at all. There is no second review surface, no second
button and no second source-discovery engine. `.claude/rules/audio-review.md` anticipated this.

**R15-A stayed cancelled, and the claim is measured rather than asserted**

Each source contributes one result from its **first** audio stream. No stream enumeration, no
per-track naming or manifest dimension. The real-FFmpeg tier builds an MKV whose first audio track
is **mono** and whose second is **stereo**: channel layout is preserved by omission (no `-ac` in any
branch of `build_extract_command`), so the published channel count *is* the answer to which stream
was decoded. Measured — source `a:0=1ch, a:1=2ch` → published **1ch**, **one** output folder, **one**
manifest row. A stereo source separately stays `2ch`.

**Three defects found by running it rather than by testing it, and what each cost**

1. **The staging extension** — see below. Found by the real-FFmpeg tier.
2. **A green tick over a qualified run.** The one-line status box read `✅ Batch finished.` while
   the panel directly above it read `Batch finished with failures` in its failed tone and the
   summary listed both problem sources. Four renderings of one classification; one disagreed. The
   line is now selected from the terminal **class**, and a regression test asserts all four agree —
   a test that checked only one of them is how it reached a browser.
3. **A `Cancelling` state the loop could never publish.** Measured: a cancelled run went
   `running` → `cancelled` 301 ms apart with no `cancelling` frame. The stop is observed inside the
   runner, which raises, and the loop breaks straight to finalisation — there is no yield in
   between. The **Cancel event** publishes it now, exactly as UX-RENDER-ACTIVITY R2/F2 made it do
   for the render panel, reusing the job's own `data-job-token` so the browser's clock is corrected
   rather than restarted. A first attempt carried the last frame's `job_ms` verbatim and rendered
   **`00:00` seven seconds into a run**; the figure is recomputed at press time and now reads
   `00:07`.

And one defect found by **launching** the app, which no test could have caught as written:
`_AUDIO_BATCH_PANEL: Dict[str, Any] = {}` at module level. A module-level annotation is evaluated
at import (PEP 526) and `gui.py` imports `Dict` but not `Any` — so every test passed and the
application would not start, because the AST harness injects `Any` for the extracted bodies'
benefit. A **general** guard now walks every top-level statement of the real file and requires each
name it evaluates to be a builtin, an import (including everything `from ui_content import *`
really binds) or module-level-bound; it was proved to fail on the defect before being relied on.

**The staging defect, found by the real-FFmpeg tier and findable no other way**

Clips are staged and validated before publication, and the **first** end-to-end run failed on **all
five sources at once** with *"Error opening output files: Invalid argument"*. FFmpeg infers its muxer
from the output extension when no `-f` is given, and a staging name ending in `.part` is not a
format — so nothing was written at all. The marker now sits *before* the extension
(`.clip_part_001.a1b2c3d4e5f6.part.wav`), which is the rule `raw_cutter.staging_filename` already
records for video clips, for the identical reason. An `-f` override was rejected:
`build_extract_command` is shared with Single File and its argv must stay byte-identical there. Tier
2 could not have caught this — its fake child writes bytes to whatever path it is handed.

**A real stop, which the roadmap entry required before any control could be called Cancel**

`raw_cutter_export.detect_scenes` checks its token *before* a blocking `subprocess.run` and not
during it. `audio_batch_export._run_cancellable` launches with `Popen`, **polls the token while the
child is alive**, and terminates → grace → kills → **reaps**. The handle is the authority, never a
pid: FFmpeg and FFprobe start no grandchildren, so `terminate()` on the handle this module created
is sufficient *and* stronger containment than a pid handed to `taskkill` — there is no identifier
here that could name another process. Its stderr is drained by a thread, because `silencedetect`
emits two lines per silence and a poll loop that left tens of kilobytes in the pipe would deadlock
the child at the buffer limit; measured with 40 000 stderr lines (>400 KB) and no deadlock.

Measured on a real FFmpeg child: cancellation fired from inside a `Popen` spy the instant the real
detection child existed → `poll()` not `None` (reaped) and not `0` (terminated, not completed),
nothing written, run over in well under the source's own decode time.

**Admission: a new, NARROW mutex, deliberately not `_RENDER_LOCK`**

It serialises exactly what the accepted scope asked — Single File against Folder Batch — and nothing
else. The Audio Cutter touches neither `input/processing` nor `output/` nor a render's sources, so
joining the render mutex would have been the *"globally serializing unrelated operations
unnecessarily"* the scope forbids, and would have forced a seventh holder onto a count pinned at six.
All four registrations carry `concurrency_limit=None` and join no group: on the pinned
`gradio==6.19.0` a shared lane of 1 holds a competing click **undelivered** and then runs it in full,
so the mutex can only refuse an event the queue actually delivers. `_AUDIO_BATCH_JOB` is separate
from `_cutter_job` — sharing that slot would give the Raw Cutter's Cancel the power to stop an audio
batch and vice versa.

**Honest counts, including one the Raw Cutter batch had no need for**

A video with **no audio stream** is `skipped` with a stated reason, never `failed`: a folder of
silent screen recordings is an ordinary thing to point this at. "FFprobe failed" and "there is no
audio stream" are told apart from the **raw probe output**, because `parse_probe().has_audio` answers
`False` for both — correctly for a single cut, and as two different facts for a batch report.
`skipped` also joins `completed` / `no_clips` / `partial` on the "this went right" side of the one
notification, so such a batch is not announced as a failure of a run that did exactly what it should.

**A served-page GUI smoke, on an isolated instance beside the live one**

Chrome over HTTP against the candidate on its own port, with `gui.PREFS_PATH` and the Stage-5 store
redirected into the task workspace and the launcher **refusing to serve** if any resolved location
pointed into the production checkout. Production was measured before and after and is untouched:
still serving on 7860, `preferences.json` unchanged (881 B, mtime three days earlier), 14 235 cache
records unchanged, checkout clean at `751ca553`.

Verified in the browser: the mode radio and both groups; **switching modes discarding nothing** (a
source path, an output folder and a non-default −42 threshold all survived a round trip); Count
Files; a real six-source batch with **27 distinct elapsed readings** from the browser ticker, a
monotonic `0/6 → 6/6` bar, measured `Completed 2 / 6 (33%)` and `Clip 2 / 3` rows, and the three
button states interlocking and restoring; Cancel landing **301 ms** after the press with honest
counts, no orphan FFmpeg process and no surviving staging file; and the handoff navigating to
**Media Library → Audio Review** with the exact batch folder, **subfolders ticked**, scanning
nothing until Scan Folder was pressed and then finding the clip nested one level down.

**Gradio queue behaviour was measured, not cited.** A competing **Start** from a genuine second
browser session, while the first held the mutex, was **refused in 110 ms** in words, with an empty
result box and an output root that was never created — not held undelivered and run afterwards,
which is what a shared `concurrency_limit=1` lane was measured doing to renders in this same
application. A same-session duplicate produced **one** batch folder, never a delayed second run.

**Verification — three tiers, and conflating them would make a false claim in either direction**

1. **75 imported-code tests** over the two stdlib-only fork modules.
2. **100 tests executing the real shipped `gui.py` and `audio_batch_export.py` bodies** against a
   synthesised namespace. Real in that tier: the loop, the outcome ladder, the three storage clauses,
   the cancellation clauses, the terminal classification, staging, clip validation, the no-replace
   `os.rename`, the measured containment check, `shutil.disk_usage`, `disk_guard`, `scan_folder`, the
   manifest and checkpoint writes, the handoff record and the notification translator. **Replaced:
   the FFmpeg children, and nothing else.**
3. **16 opt-in real-FFmpeg tests** (`BEATSYNC_TEST_FFMPEG`), which is where the audio is measured.

The real tier, on portable FFmpeg 8.1.2 over 9 synthetic sources: 7 completed, 1 skipped
(`no_audio_stream`, a real silent MP4), 1 failed (`unreadable_source`, real text bytes under a `.wav`
name); **17 clips published and 17 / 17 fully decoded to null with clean stderr**; `pcm_s16le` / `s16`
at 48 000 Hz throughout; **0.0 ms** planned-versus-published segment duration; all three formats
written with the right codec and decoding cleanly.

**No drive was filled**, and none needed to be: the storage condition is injected at the seam that
classifies it — the module-level floor the between-clip gate resolves at **call** time, which is
exactly why that resolution is call-time and not a default expression.

Three harness lessons are recorded in `.claude/rules/audio-batch.md` rather than left to be
rediscovered: extract the exception classes **once** and share the objects (a re-`exec`'d class is a
different class, so a test raising its own copy would make a correct tree look broken); execute into
a **real registered module's** `__dict__`, because `@dataclass` resolves string annotations through
`sys.modules`; and inject only at seams the product can actually reach — the first draft raised
`OSError(ENOSPC)` from the runner, which the shipped code catches and reports as a `MediaRun`, so
that state does not exist.

**Two existing guards were EXTENDED, and both strengthened in the same edit**

A full-suite run caught them and both were doing their job — refusing a new module-level name until
somebody argues for it. `test_the_handoff_is_session_state_and_never_a_process_global` gained
`_AUDIO_BATCH_HANDOFF`, **and now proves** that both permitted names are frozen tables of
`fork_handoff.OUTCOME_*` constants rather than mutable slots for a path.
`test_no_new_coordinator_was_introduced` gained the two admission locks **by exact name and exact
value**, asserts the two slots are exactly `None` and `{}`, and keeps the `ScanCoordinator` ban
absolute for every name — which is the part of R15-C's rule that is genuinely about the review page
lifecycle, as opposed to the Audio Cutter's job admission, which did not exist when it was written.

**What it does not do**

No second review surface, source-discovery engine, silence planner, format table, cancellation
vocabulary or storage classifier. No new top-level tab, progress or notification coordinator,
environment variable, or `subprocess.run` call site in `gui.py`. No change to any render, playlist,
Raw Cutter or Audio Review behaviour. It reaches no Stage-5 request, Qwen prompt, persisted record or
cache identity — `CACHE_CONTRACT_VERSION` and `ANALYSIS_VERSION` are untouched — and grants no
cleanup, deletion, migration or retention authority. Nothing is ever deleted to recover space, and a
cancellation adds no delete path.

**A remembered batch-input folder was evaluated and declined.** The accepted scope made it
conditional (*"only if needed"*). The folder that matters is where clips **land**, and the batch
reuses the existing `AUDIO_CUTTER_OUTPUT` destination for that. Adding a remembered *input* folder
would have meant either a fifteenth positional input to `_on_save_folder_prefs` — whose fourteen
inputs map positionally onto fourteen parameters followed by two defaulted ones several suites pass
positionally — or writing `preferences.json` from inside a long-running job handler. Neither is
justified by a pre-filled text box; the reasoning is recorded in `src/beatsync_fork/user_prefs.py`
where the key would have gone.

### Fixed — 2026-11-29 (R15-B R2: the Audio Cutter's Cancel stopped the wrong job, and its admission could be outrun)

Two findings against the V1 candidate (`36b6ae4c`), both **reproduced as observable behaviour before
anything was changed** by driving the real shipped handler bodies. Added to the same draft PR #118.

**F1 — a Cancel had no idea which job it belonged to.** `_on_audio_batch_cancel` took **no
arguments** and reached the process-global `_AUDIO_BATCH_JOB` directly, so it was a stop aimed at
whatever happened to be installed when the click landed. Three measured consequences:

- a **delayed Cancel belonging to a batch that had already finished cancelled the NEXT batch** —
  reproduced as `job_b.cancelled == True` after batch A's own press;
- a **second browser session**, which had never started a batch, cancelled the owner's batch **and
  received the owner's rendered panel in its own page** — another operator's source filename,
  position and counts. The stop was the obvious half; the read was the worse one;
- a **refused** competing Start still drives `_on_audio_batch_run_ui`, and its frames went to the
  shared panel slot: first its own `Discovering files` frame with a **fresh `job_token` and
  `job_ms: 0`**, then its terminal frame **cleared the slot outright** — after which the owner's
  Cancel could not render a `Cancelling` frame at all. So a competing click destroyed the running
  batch's panel facts.

The fix is the mechanism this application already uses for renders (`_active_render_slot`), reused
rather than reinvented. `_AUDIO_BATCH_JOB` holds `(invocation_id, job)`; the id is minted per
admitted batch with `uuid4`, published into that page's own `gr.State` on the first running frame and
cleared on the terminal one; and the Cancel registration's **one** input is that string. Every slot
accessor is identity-scoped — `_clear_audio_job` takes the panel facts out with the token on the same
guarded lines, `_publish_audio_panel` writes only when the **job** slot names the invocation, and
`_audio_cancel_requested` cannot read another batch's flag. **Cross-session refusal is structural
rather than a check:** a page that never ran a batch holds `''`, which matches nothing, so there is no
session comparison to get wrong. Everything the V1 browser measurement established is preserved — the
job token is reused and never minted, both clocks are recomputed at press time, and a press with
nothing running answers `gr.skip()` rather than `''`.

**F2 — slow preflight ran ahead of admission, so a conflicting click could become a second job.**
V1 ran the whole preflight *before* taking `_AUDIO_CUT_LOCK`, on the argument that a refused batch
should hold nothing. The argument was right about the goal and wrong about the cost: that preflight
contains an `-encoders` child, two `realpath` resolutions and **a full recursive folder scan** —
minutes on a real library — and the single cut's version runs a real FFprobe of the operator's file.
Reproduced: a competing Start whose scan **began** during an active job and completed after that job
released the lock went on to **acquire it**, creating a batch directory and publishing three clips
where the press should have been refused. The non-blocking `acquire` is now the **first** thing both
entry points do; only pure widget resolution stays outside it. Measured after the fix: the competing
press never reaches discovery at all and launches **zero** children.

Every refusal message and the validation order are unchanged in both modes, so the only behaviour
that differs is which answer a *contended* press gets — the truthful busy refusal instead of a probe
it was never going to be allowed to use. A refused batch still creates no directory and announces
nothing; it now also holds the mutex for the few milliseconds the validation takes and gives it back
from the preflight's own `finally`, including under `GeneratorExit`. **The batch body was not
re-indented or re-ordered:** two scopes rather than one, so the loop, the storage clauses, the
cancellation clauses and the single finalisation are untouched.

**And a third, latent, closed by the same edit.** `validated` flips **after**
`plan_item_directories` and `_audio_tools()`. V1 ran those two unprotected between
`_install_audio_job` and its `try`, so a missing FFmpeg raised there, **stranded the mutex**, and
locked the operator out of *both* Audio Cutter modes until the application was restarted.

**Verification.** `tests/test_audio_batch_admission.py` is new (23 tests) and **19 of its 23 were
proved to fail on the pristine `36b6ae4c` tree** before being relied on; the other four are
preservation and new-structure guards that correctly pass on both. Two positive controls come first,
because a fix that refuses everything is not a fix: the owning session's Cancel still lands, reuses
its token and renders `00:07`; and an admitted batch still runs. The refusal case asserts the owner's
facts are **byte-identical** before, during and after a competing press. Fifteen existing tests in
`tests/test_audio_batch_loop.py` were updated to the new contract — the arity of the slot accessors,
the Cancel input, and the button indices, which moved from 4–6 to 5–7 because the invocation id is
the fifth output.

**Residual, stated rather than swept.** A Cancel and the generator's terminal frame are two separate
HTTP events, and the server does not control their delivery order. The identity check closes the
stale, cross-session and already-finalised cases deterministically, but a press whose read lands in
the sub-millisecond window before the terminal frame clears the facts can still be delivered after
it. The render panel carries the same residual for the same reason.

**What it does not change.** No cutting algorithm, output format, layout, manifest, checkpoint,
storage classification, notification count or handoff behaviour. The mutex stays narrow and no second
admission coordinator was introduced — unrelated render work is still not serialised. R15-A remains
cancelled. It reaches no Stage-5 request, Qwen prompt, persisted record or cache identity, and grants
no cleanup, deletion, migration or retention authority.

### Fixed — 2026-11-29 (R15-B R3: a refused Start disarmed the Cancel of a batch that was still running)

Found during the **delegated GUI acceptance run** against candidate `60571ae4`, while closing out
the one admission concern a static review had raised. It is confirmed, not theoretical, and it is
the defect R2 introduced while fixing a larger one.

R2 made the Folder Batch's invocation id **per-session**, which was right. It then had a *refused*
press publish `''` into that `gr.State`. The assumption was that a refusal belongs to some other
page — but **a refusal is delivered to a session that may have its own batch running**. Measured in
a browser on `60571ae4`: a rapid double-press on **Start Folder Batch** delivered the refusal's own
frames — the *"An Audio Cutter job is already running"* status line **and** its `not_run` activity
panel — into the very session whose batch was live. Blanking the id there **disarms that session's
Cancel for a batch that is still running**, until the owning generator's next running frame happens
to rewrite it.

The window is one frame. Across many small sources that is about a second; on a **single large
recording** it is the whole of the `detecting silence` pass — which is precisely when an operator
reaches for Cancel.

**The fix is the one this application had already made elsewhere.** `UX-RENDER-ACTIVITY R2/F1` hit
the identical problem on `render_invocation_state` and resolved it by having refusals yield
`gr.skip()`, recording the reason in those words: *"a refusal is DELIVERED while another render may
be live in the same session, and blanking that string would disarm Cancel for a render still
running."* R15-B did not inherit that correction. It does now: a press holding no invocation id
yields `gr.skip()` for that output on every frame including its terminal one, and only an
**admitted** batch may clear the slot.

Two tests pin both directions, because a fix that wrote nothing at all would break Cancel outright:
a refused press must write nothing, and an admitted batch must still publish its id on every
running frame and still clear it on the terminal one. Both were **proved to fail on `60571ae4`**
before being relied on.

Scope: eight lines of `gui.py` in `_on_audio_batch_run_ui`. No admission, cancellation, cutting,
layout, manifest, notification or handoff behaviour changed; the mutex is untouched; no second
coordinator; R15-A remains cancelled.

### Released — 2026-11-29 (UX-RENDER-ACTIVITY V1 + R2 merged and installed as `eecce21e`)

PR #117 (head `fd49eb99`) merged into `main` as the ordinary two-parent merge commit
**`eecce21e`**, and installed as the current production release. The merged tree is `94701224` —
**byte-for-byte the tree the owner tested**, because a merge commit's tree is the merge result and
this one equalled the candidate exactly, so no unreviewed source entered `main`.

The owner completed the attended playtest on build `fd49eb99` with **8 / 8 checks passing**: the
activity panel's appearance, the live elapsed timers and animation, the render control interlocks,
the competing-render refusal from another browser tab, the `Cancelling` presentation, safe
termination and control restoration, Variant Lab batch activity, and a successful and playable
rendered video. Checks 4 and 5 are the two R2 added — the first is the disposition the owner
rejected in V1, and the second is the state V1 could not show at all without resetting the clock.

The playtest ran against an isolated candidate instance carrying two **launcher-only** injected
delays (`UXRA_SLOW_STAGE5=8`, `UXRA_CANCEL_LINGER=4`) so that a silent Stage-5 interval and a
sub-second stop were long enough to observe. Neither reaches production, and that is structural
rather than configured: the string `UXRA_` does not occur anywhere in the released tree, so the
shipped code cannot read either name. Verified absent from the process, user and machine
environments as well.

Installed by fast-forwarding `runtime/digitalunion-main` from `4f247fb7` to `eecce21e`. Verified
unchanged across the install: preferences (`sha256 624181BB…`, all nine saved folders and the
`suffix` collision policy), the Video Review journal and snapshot (`30A07CD1…`, `E68074458…`),
10 rendered outputs, the 8.86 GiB portable runtime (`python.exe` `EF8F5102…`, `ffmpeg.exe`
`1326DDE4…`), and **both** analysis caches — 14 235 local and 11 798 shared records, none added
and none removed. The served GUI reports build `eecce21e` with no `(modified)` suffix, an **Idle**
activity panel reading *"No render running."* over seven grey stage pills and no progress bar, a
static `ELAPSED 00:00`, Create Music Video correctly disabled behind the unconfirmed source gate,
and Music Playlist available with the repeat control relabelling to **Repeat Playlist**. No render
was started in production.

Limitations accepted by the owner for this release: **no ETA, no whole-render percentage and no
processing speed** — the completed-stage figure is a count and is labelled as one; a greyed-out
control is a courtesy and **not** a security or concurrency boundary, the server refusing on its
own; **reloading the page mid-render does not cancel the render** (the render continues, the lock
stays held, and the reloaded page legitimately clears the source confirmation); and the desktop
notification was **not** observed in a browser, because Chrome had not been granted notification
permission in that profile and the setting was deliberately not changed — "exactly one per batch"
remains covered by the suite against the real batch code rather than by observation.

Gate evidence: the whole suite measured **11 994 passed / 28 skipped** (exit 0) on the accepted
tree. The run began after the last tracked-file write and finished before the install, and the
candidate worktree was clean at `fd49eb99` throughout, so the suite's subject was the released
tree itself.

### Changed — 2026-11-28 (UX-RENDER-ACTIVITY R2: a competing render is REFUSED, not postponed)

**Source implemented and tested. NOT merged, NOT installed, NOT owner accepted.**

The owner rejected V1's disposition of the cross-session case: a render request made during an
active render waited in the Gradio concurrency lane and then started automatically — unacceptable
for the accidental-render prevention the feature exists to provide, even though simultaneous
execution was prevented throughout.

**Re-measured in the real application, over HTTP, on the same pinned `gradio==6.19.0`,** with
`_RENDER_LOCK` wrapped in a logging proxy so a refusal and a non-delivery could be told apart (from
a browser they look identical). V1 had measured a standalone Gradio probe; the real app was worse:

```
                                            BEFORE                 AFTER
repeated Create, same session      2 admitted, 0 refused   1 admitted, 2 refused
repeated Variant Lab render        3 admitted, 0 refused   1 admitted, 2 refused
Create then Variant Lab            2 admitted, 0 refused   1 admitted, 1 refused
Variant Lab then Create            2 admitted, 0 refused   1 admitted, 1 refused
two browser sessions competing     2 admitted, 0 refused   1 admitted, 1 refused
a fresh page during a render       2 admitted, 0 refused   1 admitted, 1 refused
                                   -----------------------------------------
                                   14 admissions, ZERO refusals in seven cases
```

Every second click became a second render, admitted between 69 ms and 9.2 s after the first
released — the lane did not prevent a second render, it postponed one, and `_RENDER_LOCK` was never
consulted while a render was running. **A duplicate click in the SAME session behaved identically**,
so V1's recorded "a same-session duplicate is discarded" was a browser-side `trigger_mode: "once"`
effect and never an admission property.

**Both render registrations now declare no shared `concurrency_id` and `concurrency_limit=None`** —
the identical correction MEDIA-VERIFY-S2-A R3 already applied to the Verify event, for the identical
measured reason. The competing event is delivered, `_RENDER_LOCK.acquire(blocking=False)` refuses it
(2.6 ms from join to refusal), and no request admitted later. `RENDER_CONCURRENCY_ID` is **deleted**
rather than left empty, and with it `render_activity.STATUS_QUEUED` — a presentation vocabulary must
not be able to render a state its producer can no longer reach.

**Three further corrections, each driven by what delivering the event exposed:**

* **A refusal no longer blanks `render_invocation_state`** (`gr.skip()`, not `''`). Latent while the
  queue was swallowing the click; once delivered, a second click in the session that owns the
  running render would have blanked the id, and Cancel — whose entire input is that string — would
  have reported "nothing to cancel" for a render still in flight.
* **The interlock's lock half writes nothing when a render is already running.** It used to publish
  a fresh reporter (resetting the owning page's visible clock to `00:00`) and grey a page whose
  click was certain to be refused (which then had nothing to re-enable it). Its restore half now
  compares the live render's *identity* against the one the page holds, instead of asking whether
  any render is running anywhere.
* **`Cancelling` is prompt, and neither clock resets.** The active-render slot carries the live
  reporter beside its lifecycle, so the Cancel event renders from the same object the next pipeline
  frame will use. Measured in a browser during a silent interval: the chip arrived **84 ms** after
  the press with `data-job-token` and `data-phase-token` unchanged and `data-job-ms` carrying the
  real reading (39975 ms, not zero), then froze at the terminal `Cancelled`. V1 had rejected
  widening Cancel's `outputs` precisely because the panel it could then build would have reset the
  clock; making the live reporter reachable removed that objection rather than accepting it.
* **The Variant Lab batch terminal states its own recorded counts.** A real two-candidate browser
  batch whose second candidate failed locally came to rest on a bare `Completed` chip — correct
  about the event, thin enough to read as "both worked". The terminal panel now carries
  `outcome.headline()`, the batch's own figure and the same string the status line is built from.

Measured across that batch at 100 ms: one job token with `data-job-ms` monotonic across both
candidates, the phase clock resetting per phase and per candidate, `4 / 4 (100%)` → `0 / 4 (0.0%)`
at the boundary with nothing inherited, the terminal chip appearing exactly once, and the
interlocked controls unlocking only 103 ms after it. A mid-render page reload was measured not to
cancel the render, not to release the mutex, and not to leave the replacing page disabled.

### Added — 2026-11-28 (UX-RENDER-ACTIVITY V1: a long render looks active, and the render controls interlock)

**Source implemented and tested. NOT merged, NOT installed, NOT owner accepted.**

The owner reported that during a long render — above all Stage 5 against thousands of sources — the
Render tab's only sign of life is a four-line `Status` textbox, and a textbox that has not changed
for twenty minutes is indistinguishable from a frozen application. This is the third time this
repository has answered that observation and deliberately the third time it has answered it the
same way, splitting the two questions that conflating produces a lying panel:

```
"is this running?"     a state chip, a CSS @keyframes, and a BROWSER-anchored clock --
                       all three true for as long as a worker lives, all three costing
                       NO measurement at all
"how far has it got?"  ONLY ProgressView.active_measurement(). Absent otherwise.
```

**New.** `src/beatsync_fork/render_activity.py` — pure, stdlib-only, clock-free: the eight-state
lifecycle vocabulary, the determinate/indeterminate track, the stage pills, the batch position and
every honesty rule. `ProgressView.completed_stages()` — a second read-only projection beside
`active_measurement()`. In `gui.py`: `_RenderActivityReporter` (the two clocks and the measurement
age, reusing `raw_cutter_activity.ActivityClock` rather than reimplementing a third two-timer
clock), `_render_interlock_lock` / `_render_interlock_restore`, `_render_is_active`, the
`render_activity` `gr.HTML` panel directly above the Status box, and `RENDER_ACTIVITY_CSS`.

**Unchanged, and that is most of the point.** `process_video` keeps its 3-value yield contract and
its **unbounded** `status_queue.get()`; `video_analysis.py`, `video_processor.py`, `auto_mode/*`,
`ffmpeg_processing.py` and every creative, playlist and cache module are untouched; no stage,
phase, event, cache key, identity or frame-lock behaviour moved. **No poll, timer, coordinator,
background worker or endpoint was added anywhere** — the clocks are advanced by the browser, so a
forty-minute silent Stage 5 stretch stays visibly alive while the server yields nothing.

`CUT_ACTIVITY_JS` gained **one selector token and one uniform field triple** (the measurement age,
which needed no new logic because its token changes when a new measurement arrives). Raw Cutter
behaviour is byte-for-byte unchanged, and `app.load(fn=None, …)` is still four registrations.

**Four pinned-Gradio measurements shaped the design** rather than assumptions about `concurrency_*`
semantics — the trap this repository has already paid for once (S2-A R3):

- a **same-session** duplicate click on an event already running in the `concurrency_limit=1` lane
  is **DISCARDED**, measured with the client-side disable deliberately bypassed. So **no**
  server-side duplicate-render gate was built: it would have been machinery for a defect that does
  not exist on this version;
- a separate instant `.click` registration runs **60 ms before** the slow handler is entered, which
  is why the interlock's disable half is a second registration and the render event's own `fn`,
  `inputs` and emitted shape are byte-identical;
- a `.then()` link runs **after** the generator's `finally` — 30 ms after the mutex release — which
  is what makes *"stay disabled until the worker and its subprocesses have actually stopped"*
  structural rather than hopeful. A terminal yield could not promise it, because it runs inside the
  `try`;
- a **cross-session** render click is **queued, not refused**, and admitted **33 ms after** the
  first render releases. `_RENDER_LOCK` held throughout and the two renders never overlapped, so
  this is a **visibility** gap and not a safety one. Recorded rather than closed with a new
  cross-session subsystem; the waiting session is told `Queued` instead of being shown nothing.

**The interlock set is derived from the six non-blocking `_RENDER_LOCK.acquire()` callers**, not
from sweeping the UI. Create Music Video, Render Selected Variants, Verify Sources and Sample Decode
are disabled while a render runs. The two Raw Cutter buttons deliberately are **not**: both already
have their own server-managed interactive state, so a render event writing them would be a second
authority over one widget, and restoring them would mean guessing `interactive=True` — which offers
Run with no plan. They keep their own accurate refusal instead. The Audio Cutter holds no mutex at
all, and source confirmation cannot reach a render in flight.

**Fixed on the way — a real hole.** Scan and Confirm take no mutex, so they run happily while a
render does, and `_source_ui_updates` is the *other* authority over Create Music Video's enabled
state. Re-confirming sources mid-render therefore re-enabled Create from a completely unrelated
handler. Its one expression is now `state.is_confirmed() and not _render_is_active()`.

**Nothing here is an authorization boundary.** `_RENDER_LOCK.acquire()` remains the sole admission
authority, `RenderLifecycle` the sole cancellation authority, `_RENDER_LOCK.locked()` is still
called nowhere, and `_render_is_active()` is a total diagnostic that answers `False` when it cannot
read the slot.

**Recorded rather than claimed closed:** the `Cancelling` chip lags the status line by one pipeline
frame (Cancel's `outputs` stay exactly `[status_output]` — widening them would have reset the
elapsed clock); an abandoned render leaves its panel reading `Running` in that browser page until
the page is replaced; the cross-session queued render is reported, not refused; and reduced motion
was verified by stylesheet inspection, not emulation.

`tests/test_render_activity.py` adds 111 focused tests across the three tiers. Full contract:
`.claude/rules/render-activity.md`.

### Released — 2026-11-28 (R16 Music Playlist Mode V1 merged and installed as `ff3a5ba9`)

PR #116 (head `271f6b43`) merged into `main` as the ordinary two-parent merge commit
**`ff3a5ba9`**, and installed as the current production release. The merged tree is `961b6486` —
byte-for-byte the tree the owner tested.

The owner completed the attended playtest on `271f6b43` with **7 / 7 checks passing**: the native
Windows **Add tracks** dialog, the playlist editing controls, Single Track mode, Playlist 1×
rendering, Repeat Playlist 2× rendering, Source Input Gate preservation, and the empty-playlist
refusal. The first of those is the path no automation could reach — an OS modal cannot be clicked
by browser automation, and every pre-release record said so.

Installed by fast-forwarding `runtime/digitalunion-main` from `13cdfa48` to `ff3a5ba9`. Verified
unchanged across the install: preferences (`sha256 624181BB…`, mtime untouched), all nine saved
folders, the `suffix` collision policy, 10 rendered outputs (217 302 020 bytes), the portable
runtime, and **both** analysis caches — 14 151 local and 11 798 shared records, none added and
none removed. The served GUI reports build `ff3a5ba9` with no `(modified)` suffix, Single Track as
the default, and the Repeat Music / Repeat Playlist headings switching with Music Source.

Limitations accepted by the owner for this release: playlist audio analysis repeats per render
(the temporary soundtrack has a fresh identity); 200 tracks maximum; the playlist WAV-format and
scratch-capacity limits remain enforced as refusals; no crossfade, DJ mixing, loudness mastering,
per-track repeat or CLI expansion; and the pre-existing Single Track **Repeat Music** capacity
limitation remains outside R16's scope.

### Fixed — 2026-11-28 (R16 R2 final hardening: three ways the playlist preparation was quietly wrong)

A focused pass over the R16 V1 candidate `f8d6aa0a`, closing three findings. **Each was reproduced
against that candidate first** with a deterministic fake FFmpeg — 13 of 13 reproduce there, 0 of 15
on the fixed tree.

**F1 — a failed, timed-out or cancelled decode left its partial WAV behind.** The cleanup list was
appended to *after* a decode had succeeded and been validated, but FFmpeg creates its output the
moment it starts writing. All four paths leaked, and an unexpected fault after the join left the
master too, because the master was discarded only inside `except (PlaylistError, RenderCancelled)`.
Every invocation-owned path is now registered **before** anything can create it, through a helper
that registers and returns in one expression, and one `finally` with a success flag covers every
terminal path. The function now catches **nothing at all**, which is both simpler and stronger: no
exception of any type can be re-typed, so the `PlaylistInputError` / `PlaylistBuildError` split and
`RenderCancelled`'s unchanged propagation are preserved by construction rather than by enumeration.
The children are already reaped by `_run`'s own `finally`, which on Windows is the difference
between a delete and a sharing violation.

**F2 — "verified" sometimes meant "estimated".** When a WAV's `data` chunk sat past the bounded
header read, the builder fell back to the source containers' durations, scaled them, and handed
them to the render report as track boundaries. There is now a **second instrument**: for PCM the
stream's `time_base` is `1/sample_rate`, so ffprobe's `duration_ts` *is* the sample count — no
rounding — verified against a real 288 000-frame master, including a file whose header exceeded the
bounded read. If neither instrument can measure an artifact the render is **refused**. The
estimated branch is deleted rather than left unused. Separately, the render-admission freeze used
to lose rows in silence: a malformed entry made a three-track queue render as two, and a 205-track
queue rendered its first 200. The freeze now reports `submitted` / `usable` / `over_limit` and the
gate refuses on any of them — the 200-track limit is still enforced, now **visibly**. And the
identity validated by the preflight is re-checked at the **consumption boundary**, minutes later,
so a track replaced while Stage 5 ran can no longer become part of the soundtrack unannounced.

**F3 — Repeat Playlist could ask for a file that cannot exist.** The capacity check knew nothing
about the repeat count and R10 has no capacity or format check of its own, so a 20-minute playlist
at 30× passed every gate, wrote **10.4 GB past the 3.9 GB one-WAV ceiling**, and failed only on
R10's own duration check *after* the write. The peak now counts all three artifacts that coexist —
the playlist master, R10's copy of it and the repeated master, `(N + 2) × cycle` — against the real
free space, and the format ceiling is checked against `N × cycle`. Two gates: an **estimate** before
the decode so an impossible job costs nothing, and a **guaranteed** one from the measured cycle
before R10 is handed the file. The verdict records which it was, so an estimated pass is never
phrased as a promise. Refusals are actionable (`Lower the repeat count to 11x or less`) and the
slider's read-out shows the same verdict before the operator commits. `music_repeater.py` is
untouched: Single Track and Repeat Music behave exactly as before, and a 30× single-track render of
a very long song keeps its pre-existing, now-documented exposure to the same ceiling.

36/36 real-FFmpeg builder checks, 18/18 rendered measurements, 1 579 focused regression tests.

### Added — 2026-11-28 (R16 Music Playlist Mode V1: several songs as one ordered soundtrack)

Create Music Video can now take an **ordered playlist** instead of a single track and treat it as
one continuous soundtrack for beat analysis, shot planning and rendering. **Single Track remains
the default and is structurally the pre-R16 render.**

**The architecture is one sentence: the playlist master simply *is* the music file.** The queued
tracks are frozen at render admission, each is decoded to the canonical 48 kHz / stereo /
`pcm_s24le` PCM, those runs are stream-copied into one soundtrack master, and `local_audio_path` is
rebound to it — immediately before `analyze_beats_auto`. Everything downstream is unaware a
playlist happened, which buys four things without a line of new code in any of them:

- **Stages 1–5 run ONCE over the whole soundtrack** — one beat grid, one section pass, one cut
  selection, one Stage-5 library.
- **Repeat Playlist repeats the WHOLE ordered playlist**, settling the question R16's roadmap entry
  deferred. R10's cycle has always been "whatever audio file you were handed", and by the time
  `build_repeated_music` runs that file is the complete soundtrack. `music_repeat.py` and
  `music_repeater.py` carry no playlist parameter, import or branch; the single change is an
  optional `label` on `summary_line` so the panel can say `REPEAT PLAYLIST` when the control did.
- **No playlist name reaches Stage-5 cache identity, a Qwen request, the prompt or a persisted
  record.** `CACHE_CONTRACT_VERSION` stays `stage5_cache_v3`, `ANALYSIS_VERSION` stays
  `auto_av_analysis_v8_llama_vulkan_batched`, and no cache payload gained a field.
- **`video_processor.py` and `ffmpeg_processing.py` are untouched** — the frame-locked timeline is
  derived from whichever audio file the renderer is handed.

**Verification is the master's SAMPLE COUNT, not a tolerance.** The one-command concat *filter* was
rejected for the reason `-stream_loop` was rejected for Repeat Music: it needs no intermediates and
makes the result unmeasurable. Decoding each track separately means every track's contribution is a
byte run whose frame count is a fact on disk, so the master's count must equal their **sum,
exactly** — and the measured track boundaries in the render report are real offsets rather than a
cumulative sum of container metadata. A header that cannot be parsed is a third answer
(*unmeasured*), never a refusal, which is `frame_lock`'s rule restated.

**Failure is loud and never partial.** The whole selection is validated before Stage 1 and the
first unusable entry raises: a missing, moved, **replaced** (size/`mtime_ns` checked), empty,
unsupported or undecodable track fails the render rather than yielding a shorter soundtrack, and an
empty playlist in playlist mode is refused rather than falling back to the Single Track picker.
`PlaylistInputError` → `SHARED_FATAL`, `PlaylistBuildError` → `UNKNOWN_FATAL`, and `RenderCancelled`
propagates unchanged through both.

**The UI** adds a Music Source radio, a read-only queue table, a position-valued selector and seven
buttons — Add tracks (the native multi-select dialog, no upload and no copies), Remove, Move Up,
Move Down, Shuffle, Sort by Name, Clear. Shuffle is an explicit **seeded, one-time** reorder
performed on the press, so there is no randomisation anywhere on the render path; the seed is shown
so an arrangement can be recreated. The repetition control is renamed to *Repeat Playlist* by a
sibling heading rather than by writing the slider, which must stay a zero-writer widget.

**Measured, end to end, with the real portable FFmpeg and a real browser:** single-track output is
**frame-checksum identical to pristine `13cdfa48`** (`cd9f9bad…`, 150 frames, audio PCM
`b79826cc…`); a 3-track playlist published 450 frames against a contract of 450 with video and
audio 0.0 ms apart; voice landed in three windows past the first track; 2× produced
**A B C A B C**, not A A B B C C; a browser-driven NVENC render published 551 of 551; a Variant Lab
pair rendered byte-identical audio with different video; and a confirmed video source snapshot
survived every playlist edit. 11,845+ tests pass. Full contract and every measurement:
`.claude/rules/music-playlist.md`.

**Not in V1, deliberately:** crossfades, DJ mixing, automatic loudness mastering, per-song repeat,
and a CLI flag.

### Fixed — 2026-11-28 (Raw Cutter R4-D R2: three ways the disk-full protection was still telling the operator something untrue)

A focused remediation pass over the R4-D candidate `45957e7c`, closing three findings. Each was
reproduced against that candidate first; **21 of the cases below fail there**, each on its own
assertion.

**F1 — an ESTIMATE could refuse a job, and the refusal sounded certain.** `disk_guard.evaluate`
declined a job when the measured free space would not hold `largest_clip_bytes` plus the floor, and
said *"Not enough room for even one clip"*. That figure comes from the **source's** average
bitrate, while the clips are re-encoded (`libx264 -crf 20` / `h264_nvenc -cq 21`) and may be
downscaled by the output profile — so it is not a bound in either direction. Measured on real
media rather than argued: a high-bitrate source estimated **16,560,966 bytes** and the four clips
actually written came to **5,306,740** — the estimate overstating by **3.1×**. On the candidate
that job was refused; it now runs, warns, and says why the estimate may be off.

So the rule is now **only a measurement can refuse**. Both estimates are advisory. The 64 MiB floor
is unchanged and still refuses — and the two refusal *causes* are no longer the same sentence: a
volume reporting **zero** free is `REFUSAL_VOLUME_FULL` and is told it is full; anything between
zero and the floor is `REFUSAL_INSUFFICIENT_HEADROOM` and is told, in so many words, that the drive
is **not** full and this tool simply will not start a clip that close to the edge. The cause is
also published as a value on the verdict, so no caller has to read the sentence to learn it — the
same rule R2 applies to the terminal cause.

**F2 — a confirmed full volume at the CHECKPOINT was read as an ordinary write failure.**
`write_batch_checkpoint` returned an error string for every failure, so the batch could only learn
"the checkpoint write failed": it switched checkpointing off and **carried on scheduling sources**
onto a volume that had just failed to absorb a few kilobytes of JSON. Every one of those sources
then failed — the 2026-11-16 incident, reached through a boundary the first pass did not cover.

The defect was in the *composition*, not in either half: an adapter reporting a failed write as a
string is defensible, and a handler that reacts to a string by disabling checkpointing is
defensible. So the test that proves it stubs **neither** — the real `write_batch_checkpoint` runs
against a real directory and a real `OSError(ENOSPC)`, the real `_on_cut_batch_run` reacts to
whatever it does, and the assertion is how many sources reached FFmpeg: **8 before, 1 after.**

A confirmed full volume now raises `StorageExhausted` there, exactly as `prepare_item_directory`
already did; **every other failure still returns a string and still leaves the batch cutting**,
because a permission, a vanished directory or a serialisation fault is a statement about that one
write and not about the run. The same gap was found and closed at `prepare_batch_directory` and
`prepare_run_directory`, which answered a full drive with `"Could not create the batch folder:
[Errno 28] No space left on device"` — the one sentence from the incident report nobody could act
on. `write_batch_manifest` was examined and deliberately **left alone**: nothing is scheduled after
it, it is called from a `finally` where raising would mask the terminal path being reported, and
its message already names the drive. Six boundaries now raise, every one guarded by
`disk_guard`'s classifiers and never by a substring of a message — asserted structurally.

The handler catches the checkpoint's stop inside `record` rather than letting it propagate, because
`record` is also called from inside both of the loop's own `except` clauses, where an escaping
exception would either re-report a stop already being reported or discard the fatal error that
clause exists to re-raise. It sets a flag the loop honours at the **top** of the next iteration —
provably before the next source is probed, detected, planned, given a folder or handed to FFmpeg.

**F3 — the stop told the operator how many clips THIS SOURCE had written, not the batch.** The
wording was composed at each raise site, before the current source had been recorded, so the only
count in scope was the current one — zero, in the case that matters. A batch whose first source
wrote 11 clips and whose second filled the drive before publishing anything therefore reported
**"No clips were finished before it stopped"** directly beneath a summary table reading *"Clips
exported 11 of 11 planned"* and a button offering *"11 clip(s) written"*. Two authorities, and the
wrong one was the one that makes a finished run look lost.

The facts are now carried as structure and rendered **once**, after every outcome is in `items`,
from `summarise(items, total).clips_written` — the same fold the table, the manifest totals, the
progress bar, the handoff and the notification already read. Not a second counter: the existing one
asked one more question. Fixed at all three seams that can stop a batch, and the ordering that
caused it is now the thing under test.

**Also:** a storage stop met before the batch has a directory at all now publishes its terminal
class, so the panel, the activity strip and the notification name the drive instead of falling back
to the generic "Batch did not run". An *ordinary* refusal with no directory still lands on that
panel, unchanged.

**Verification.** A real-browser smoke (Chrome, isolated instance, production untouched) drove
Analyze → Cut Video with one injected disk-full attempt **after** a real publication: 2 real FFmpeg
children and 1 injected failure, **no attempt 4, 5 or 6**; the kept clip verified by FFprobe frame
count and a full decode; Review these clips enabled and landing on the right folder while scanning
nothing; Cancel disabled; Cut Video available for a retry; exactly one terminal notification,
`partial`. Real FFmpeg executions are logged separately from injected failures, and notification
constructor calls separately from OS delivery, which was suppressed — so neither is overstated.

---

### Added / Fixed — 2026-11-27 (Raw Cutter R4-D: the output drive filling up is now a diagnosis, not fifteen hundred broken videos)

**The incident this is for, 2026-11-16.** A Folder Batch attempted 15 sources; 5 completed, 1 was
partial, **9 were reported as failures as though their footage were broken**. FFmpeg returned
`-28 (No space left on device)` over and over; 580 of 1,137 planned clips (8.2 GB) were written,
and then `batch_manifest.json` itself could not be saved — with `[Errno 28]` as the whole of the
explanation the operator got. Nothing in the trace supported a finding of corrupt source video.
The tool had no way to say *the drive is full*, so it said *this video failed*, once per remaining
clip.

**Reproduced before anything was written.** On pristine `71403afa`, with FFmpeg's real disk-full
stderr injected at clip 3 of a 6-clip plan and the real exporter running: **6 export attempts, 4
identical failures, no stop.** After the fix: **3 attempts** — the third being the one that
diagnosed it — and a `StorageExhausted` stop. An ordinary encoder failure still attempts all 6 on
both trees, which is the distinction the whole feature turns on.

**New pure module `src/beatsync_fork/disk_guard.py`.** It decides; it never acts. It opens no file,
starts no process, reads no clock and — notably for a module about free space — **calls no
`shutil.disk_usage`**: the one measurement lives in `raw_cutter_export`, which is what keeps every
branch of the policy testable with no disk to fill. It owns the error classification, the single
floor, the qualified estimate and every sentence the operator reads.

**What changed, and the reason each choice is the way it is:**

- **The capacity preflight measures the RESOLVED volume.** `realpath` first, so an `output\` that
  is a junction onto a larger drive — a legitimate, measured-working setup here — is measured where
  the bytes actually land. A destination that does not exist yet is measured at its nearest
  existing ancestor, which is what lets a doomed batch be refused **without first creating the
  folder it would have written into**. An unreadable volume answers *unknown*, never zero: refusing
  on absent evidence would stop jobs that are fine.
- **The folder batch is refused pre-admission** — before the mutex, before any probe, before any
  scene detection. Single Video is refused before the encode but **after** its analysis, because
  `_on_cut_analyze` does not know the output folder and widening its pinned `inputs` is a bigger
  change than this feature is. That limitation is recorded rather than worked around.
- **One floor, and the trade-off is stated rather than hidden.** Below `MIN_FREE_EXPORT_BYTES`
  (64 MiB) nothing is attempted, so a clip that *might* have fitted into less is refused with a
  measured reason instead of attempted. That is the better failure: an MP4 is not finished until
  its trailer and `moov` atom are written *after* the last packet, and a clip whose tail is lost
  still exists, still has non-zero size and still probes as having a video stream — exactly the
  damage `_validate_output` is least able to see.
- **A total estimate that does not fit is a WARNING, never a refusal.** It comes from the source's
  own bitrate, and the clips are re-encoded, so it is neither a floor nor a ceiling. Every headroom
  figure the operator is shown carries the sentence that it was measured just now and is not a
  guarantee — composed into the note by the module, so no call site can show the number without it.
- **The stop is classified from POSITIVE evidence only** — FFmpeg's own disk-full wording, or an
  `OSError` the OS marked `ENOSPC` (or the two Windows disk-full `winerror` codes, for an error
  built from a raw Win32 code without the errno translation). Never from a return code, a missing
  file or an empty output, because all three are also what an ordinary encoder failure looks like.
  The stderr markers are **whole sentence fragments**: FFmpeg quotes its input and output paths, so
  a marker short enough to occur inside a folder name (`disk full`, `no space`, `enospc`) could
  stop a healthy batch and report a wrong cause. A miss costs one more clip attempt; a false
  positive costs the operator a run and a wrong diagnosis.
- **Its own outcome and its own terminal class.** `OUTCOME_STORAGE_FULL` and
  `TERMINAL_STORAGE_FULL` are deliberately distinct from `export_failed` (which means "the encoder
  could not produce these clips" — a statement about the footage) and from "an unexpected error"
  (the tool breaking). That conflation is precisely what made the incident read as nine broken
  videos. The source it stopped on is **partial** if it published anything; later sources are
  **not attempted**; and the headline, the progress panel, the activity read-out, the handoff
  record, the manifest and the one notification are six renderings of that one class. A storage
  stop can resolve to PARTIAL or FAILED and **never to SUCCESS** — structurally, since no success
  branch exists on that path.
- **`storage_full` outranks `cancelled` and is outranked by a crash.** A batch that crashed after
  the drive filled still crashed. But a Cancel pressed while watching the run stop is the operator
  reacting to the stop rather than causing it, and reporting that as a clean cancellation would
  hide the only fact worth acting on.
- **Completed results are safe, and there is no automatic recovery at all.** Nothing deletes a
  clip, a cache, an output or a source file to free space. Staging, the atomic no-overwrite
  publication and post-encode validation are unchanged; **Review these clips** still offers the
  clips that really exist, because a full drive is a reason to stop writing and never a reason to
  withhold footage the operator already has; and a later attempt still gets a fresh output folder.
- **Bounded recoverable progress.** A per-source checkpoint reuses the existing manifest payload
  builder with `in_progress=True` — no second coordinator, no second schema, no second set of
  totals — capped at 50 writes per batch however many sources it has, and skipped for the last
  source, which finalisation follows immediately. It lands on its **own** filename
  (`batch_manifest.partial.json`), and that is the mechanism rather than a convention: the
  authoritative name never holds an incomplete document, **and** the final write's no-replace
  `os.rename` cannot collide with it. Had the checkpoint used the real name, every checkpointed
  batch would have ended by reporting its own record as lost. A checkpoint carries
  `complete: false` and a non-terminal `in_progress` status, and forces `cancelled`, `fatal_error`
  and `output_storage_full` empty, so it can never assert an outcome nobody measured. It is
  discarded when the final write succeeds and **kept** when it fails — which is the case it exists
  for. One checkpoint failure is final: a full volume does not empty itself while a batch waits.
- **A lost record says so in plain words.** The final write's failure now names a full drive
  instead of quoting `[Errno 28]`.
- **`prepare_item_directory` RAISES on a full volume** rather than returning an error string.
  Everything else there still returns `(path, error)`, so no existing refusal changed shape. The
  asymmetry is the point: an error string is a statement about *this source*, and the caller rightly
  carries on to the next — which for a full drive means carrying on to fail identically on every
  remaining one.
**Two defects of its own, both found by its own verification rather than guessed at:**

- **`measure_free_space` tested for an empty path too late.** `os.path.abspath("")` returns the
  **current working directory**, which for this application is its own install folder, so a blank
  destination would have been measured on the wrong volume and could have admitted a job that
  should have been refused. The emptiness test moved ahead of `abspath` — the same trap
  `_normalize_folder_text` was written for.
- **`evaluate`'s floor was captured at definition time.** Written as
  `floor: int = MIN_FREE_EXPORT_BYTES`, it made the preflight and the exporter's between-clip gate
  two readers of one constant that could disagree, because the gate reads the module attribute at
  call time. Found by the GUI smoke: raising the floor to inject an unwritable volume changed the
  gate's answer and left the preflight on the old value, so the job was **admitted and then
  stopped three clips later** instead of being refused. Now `floor=None` resolving inside the
  body, with a test that pins call-time resolution.

**Verification.** `tests/test_raw_cutter_disk_full.py` (68 cases) plus 29 handler cases added to
`tests/test_raw_cutter_batch.py` and `tests/test_cut_handoff.py`. The real adapter is reached by
AST extraction with its real `shutil.disk_usage`, real staging writes and real no-replace rename;
**no drive is ever filled**, the condition is injected as FFmpeg's own stderr or as a real
`OSError(ENOSPC)`. Non-vacuity measured against pristine `71403afa`: 45 of 68 and 20 of 29 fail
there, and every case that passes is a named scope invariant or regression pin. A real-FFmpeg smoke
on synthetic media verifies published clips by **FFprobe plus a full decode** — never by exit code,
which this repository has been bitten by before — and confirms the attempt counts (3 vs 6) against
real argv. An isolated served-GUI smoke on a real `gradio` instance confirms the app constructs and
serves, that a healthy drive is not refused, that the headroom line carries its qualifier, and that
an unwritable drive is refused with no run folder created and Cut Video still available.

No parameter was removed or redefined, the manifest schema name is unchanged, `SegmentResult`
gained one field with a default, and `terminal_status` / `summary_text` / `manifest_payload` each
gained keyword-only arguments defaulting to the pre-R4-D answer.

### Fixed — 2026-11-27 (Settings Preference Consistency R2: a stale page load could revert a newer choice, and Save defaults carried the policy)

R1 (below) closed the *immediate* programmatic echo with an equality guard on each option handler.
A review of the remaining risk found the guard cannot close a **delayed** one, and that a second,
unrelated route wrote the policy as well. Four orderings, all reproduced against the R1 candidate
`97a056b9` before anything changed.

**L1/L2/L3 — the delayed echo.** The guard compares the value arriving at the handler against
what is stored *at the moment it arrives*. When another session changed the setting in between,
the two genuinely differ, so the guard passes and the **stale** value is written. Reproduced end
to end in a real browser by holding the page-load reader open for ten seconds, which only widens
a window that normally lasts milliseconds:

```
21:28:18  _on_collision_policy_change('suffix')   <- tab B's first choice
          [page-load snapshot computed = 'suffix', held]
21:28:48  _on_collision_policy_change('skip')     <- tab B's DELIBERATE choice
21:28:54  _on_collision_policy_change('suffix')   <- the held snapshot lands and reverts it
```

The operator's tab still displayed `skip` while the application was suffixing, and a cheerful
*"Saved…"* toast was the only sign. The same shape applied to the notification toggle (a load
taken before another tab switched it ON wrote `off` back), and to Reset defaults' own echo.

**The fix is the registration, not the handler.** Both option controls moved from `.change` to
**`.input`**, which fires only for a user gesture. R17-A had declined this swap on the grounds
that it was "an event this repository has not measured against the pinned `gradio==6.19.0`" — so
it was measured, in a real browser, on that exact runtime: an `app.load` write fired `change` and
**not** `input`; a button write (what Reset does) fired `change` and **not** `input`; a click on
the control fired **both**. And neither programmatic writer ever needed the handler to run —
Reset persists the whole option set through `empty_options()` itself, and `_settings_on_load` only
paints what is already stored — so the swap removes the echo rather than racing it. Replaying the
identical ordering on the fixed tree produces **no third call at all** and the operator's `skip`
survives. The equality guards are kept as an inner check on redundant user-driven writes; they are
no longer the protection, and their docstrings now say so rather than claiming otherwise.

**L4 — Save defaults carried the collision policy.** `pref_collision` was an input to
`pref_save_btn.click`, so pressing Save submitted whatever the radio happened to show *in that
tab*. An older tab whose operator edited one folder and pressed Save therefore reverted a policy
chosen elsewhere and never touched there — reported as an unqualified success. It is no longer an
input. `_on_save_folder_prefs` keeps the parameter with its `None` default, which already meant
"leave the options exactly as they are", so this removes a write rather than adding a behaviour.
Verified live: a stale tab displaying `suffix` pressed Save defaults, the edited folder saved, and
the stored policy stayed at the other session's `skip`.

Nothing else moved. No new preferences subsystem, no new option key, no schema change, no new
component, endpoint or `app.load`; `SKIP`/`SUFFIX` resolution, `collision.py`, both sorters and
every R17-A notification path — the ledger, the envelope, the session key, the outcome translators
— are untouched. Explicit user changes to either option still persist immediately and still do not
disturb one another.

**Deliberately not claimed:** a page load still *paints* from a snapshot taken when it began, so a
tab can briefly **display** a value another session has since changed. It cannot **write** it,
which is the point; the stored setting stays correct and the next load is right. The R2 evidence
widened that window to ten seconds artificially to make the ordering observable.

`tests/test_settings_pref_consistency.py` grows to **36 tests**; the 8 new ones assert about
*delivery* — which listener is wired — rather than only about handler arithmetic, because a test
that called the handler directly with a stale value would report a defect on a tree that does not
have one. **7 of the 8 fail against the R1 candidate `97a056b9`**, each on its own assertion; the
eighth is a deliberate regression pin that must pass on both.
`tests/test_desktop_notifications.py`'s two listener-identity assertions follow the toggle to
`.input`.

### Fixed — 2026-11-27 (Settings Preference Consistency R1: a stale collision radio, and a failed reset that lied)

Two Settings defects, both measured on `main` at `2097822a` before any source changed, and both in
the same place: the gap between what `preferences.json` holds, what the handlers read, and what the
panel shows.

**F1 — a fresh browser session could display the wrong collision policy.** `pref_collision` is
built with `value=resolve_policy(_option(COLLISION_POLICY))`, and `create_ui()` runs **once per
process**, so that expression is evaluated once and baked into the config every later session
receives. Reproduced against real `gradio==6.19.0`: with `skip` stored at startup, the operator
picking *Add a numbered suffix* in one tab, and `suffix` then genuinely saved and in force, a fresh
tab was served `skip` — the radio said a name clash would be **skipped and reported** while both
sorters were **suffixing**. R17-A had already found this exact defect for the notification checkbox
and fixed it with one server-side `app.load`; the radio two components away was left carrying it.

Fixed by **widening that existing registration** rather than adding another: the authorised
`app.load(` count is pinned at five and "exactly one non-JavaScript `app.load`" is an asserted
contract. `_settings_on_load` now writes the checkbox, its sentence and the radio, and it is a
**composition of the readers that already existed** — `_notify_settings_on_load()` and
`_collision_policy()` — so no setting acquires a second interpretation.
`_notify_settings_on_load` keeps its two-value shape, because Reset defaults unpacks it. The
construction-time `value=` is deliberately kept: it makes the first paint right without waiting for
a round trip.

**A page load is not a settings change, and making it one was the trap.** Gradio's `.change` fires
for a *function update* as well as a gesture, so the correction re-enters
`_on_collision_policy_change` — which, unlike its notification sibling since R2, had no "a write
that changes nothing writes nothing" guard. Measured on `2097822a`, its absence cost three separate
things: Reset produced a **second** save and a **second** toast on top of its own; a page load
would have rewritten `preferences.json` and toasted a save nobody asked for; and worst, a tab
serving the stale `skip` wrote it **back** — silently reverting a policy the operator had
deliberately changed in another tab. The guard compares **resolved** policies through
`_collision_policy()`, never the raw widget value and never the defaults table, so a hand-edited or
corrupt stored value is corrected on screen without being rewritten on disk.

**F2 — a Reset defaults that could not be saved misrepresented what the app was still configured to
do.** The nine folder boxes came back empty and the radio came back at its default, over a
`preferences.json` that still held every one of the operator's real values. R17-A R2 recorded this
as a known *"pre-existing R8 reporting inaccuracy … deliberately left for a separate decision"*;
this is that decision. It was also worse than inaccurate: because the misreported radio value is a
programmatic write, `.change` handed it back to the unguarded handler and the default policy was
**genuinely persisted** — a reset the operator had been told *failed* silently performed part of
itself, announcing *"Saved: … will be skipped and reported"* as the only sign. The failure path now
repaints from the same readers the panel is **constructed** from (`_pref` per box,
`_collision_policy()`, `_notify_settings_on_load()`), so it shows what is still in force and nobody
retypes nine paths that were never lost.

Nothing else moved. No new preferences subsystem, no new option key, no schema change, no second
`app.load`, no new component, endpoint, `inputs` or `outputs` list beyond the one radio added to the
existing load registration — and **`SKIP` and `SUFFIX` resolution, `collision.py` and both sorters
are untouched**. Folder defaults are cleared only by a reset that actually succeeds. Desktop
notifications survive a collision-policy change and the policy survives a notification change, both
re-pinned. Deliberately **not** claimed: a stale tab the operator *presses Save defaults on* still
submits what is on its screen, which is a gesture rather than a silent revert.

`tests/test_settings_pref_consistency.py` adds 28 tests that execute the shipped handler bodies
against the real `user_prefs` store on real temporary files, with save failures injected at the one
call the handler makes. **18 of the 28 fail against pristine `2097822a`**, each on its own
assertion; the 10 that pass there are scope invariants (the schema, the option keys, the `app.load`
count, the retained `value=`) and R17-A behaviours this suite pins against regression, so none is
vacuous. The real-`gradio` before/after that measured F1 in the first place is preserved with the
task evidence. `tests/test_desktop_notifications.py`'s shared namespace gained the `_pref`,
`_collision_policy` and `fork_collision` the widened handler bodies now need, and its one-server-side-
`app.load` contract test follows the renamed function while still asserting the count is one.

### Fixed — 2026-11-26 (R17-A R4: a Variant Lab batch never sent its notification)

The attended job-notification playtest found that a finished **Variant Lab batch** announced
nothing at all. Two real two-candidate batches, both reporting *2 / 2 succeeded*, produced **zero**
notifications, while a Raw Cutter folder batch run immediately afterwards in the same browser tab
and session delivered normally — so the ledger, the session key, the chained drain, the hidden
envelope and the client dispatcher were all healthy, and the batch was the only broken producer.

**One name, used for two different things.** `render_selected_variants_guarded` takes the injected
`gr.Request` as its last parameter, and then opened its body with

```python
request, refusal = fork_render_batch.build_request(...)
```

which **rebound that parameter** to the batch's own `RenderBatchRequest`. Every later use —
`request.count`, `request.candidates` — was correct for the batch record, and the terminal
`_notify_render_batch(request, outcome)` was not: it handed the publisher an object with no
`session_hash`, so `_notify_session_key` answered `''` and `_notify_publish` returned at its
`if not key` guard. **No exception was raised**, because a record that cannot be attributed to a
session is refused by design — the safe direction for the cross-session leak the ledger exists to
prevent, and the invisible direction for this. The batch's own record is now `batch_request`, and
the injected session reaches the publisher unchanged.

Nothing else moved. The selection, lifecycle, mutex, concurrency, cancellation, continuation policy
and every output are identical; the session-identity guard was not weakened; no component,
endpoint, `inputs` or `outputs` list was added; and the ledger and notification subsystem are
untouched.

**The suite could not see it, and that gap is closed too.** The translator was tested directly with
a correct fake request, the one test that executed this handler's real body *stubbed*
`_notify_render_batch` to a no-op, and the producer-call assertion pins a **call count** read off
the AST — the call was there, exactly once, and nothing asserted what was passed to it. Sixteen new
tests now execute the shipped wrapper against the real translator, publisher, ledger and drain,
covering success, partial failure, cancellation, total failure, a refused batch, session isolation,
consume-once and the application toggle — plus a structural rule, applied to **all seven**
producers, that none of them may rebind its injected `request`. Measured against the pre-fix
`bdb342fd`, nine of those sixteen fail (the headline one with *"expected one batch notification,
got 0"*); against the correction all sixteen pass.

**Verified in Chrome against the shipped build**, on a storage-isolated instance: one real
two-candidate Variant Lab batch produced **exactly one** envelope and **exactly one**
`new Notification(...)` call, tagged `beatsync-<id>`, with a Raw Cutter folder batch retained as a
positive control in the same session.

### Fixed — 2026-11-26 (R17-A R3: the two notification diagnostics were not repeatable or responsive)

The owner granted Chrome's permission, received a **real Windows notification** from their first
"Send test notification", and then saw nothing from any click afterwards. Two separate defects, both
in the Settings panel's diagnostics and neither anywhere near a job's terminal path.

* **The test notification carried one fixed tag, so every click after the first replaced its
  predecessor silently.** It was `beatsync-test`, always, and two notifications sharing a tag are
  one notification as far as the Notification API is concerned: the second replaces the first in
  place, with no banner and no sound. The constructor had been returning normally every time. Each
  deliberate click now mints a fresh tag, `beatsync-test-<clock>-<counter>`, so each is a new
  notification rather than an edit of the last one. **A real job's tag is untouched** — still
  `beatsync-<id>` from the per-event identity, so the browser-level collapse that sits underneath
  the client ledger still guards a genuine duplicate. (`renotify` was considered and rejected: it is
  specified for `ServiceWorkerRegistration.showNotification`, this feature has no service worker by
  accepted scope, and with a unique tag there is nothing left for it to re-alert.)
* **Neither diagnostic button acknowledged a click at all.** "Send test notification" discarded the
  one fact it had — whether the constructor was even reached — and "Re-check browser status"
  delegated to a painter that returns early when the permission state has not changed, which is the
  overwhelmingly common case. Both were indistinguishable from dead buttons. All three diagnostic
  buttons now write a timestamped line into the panel, and the timestamp is load-bearing rather than
  decorative: a repeated identical answer is only *visibly* a new answer if something on the line
  moves.

The success wording describes the **request**, never the delivery: *"Test notification requested
successfully. Whether it appears is Windows' decision — Focus Assist, Do Not Disturb or a
notification setting can still suppress it."* A constructor that returned proves only that the
browser accepted the call. Each refusal names its own obstacle and its own fix, because an unasked
permission, a denied one, an unsupported API and a constructor that threw need four different
things from the operator — and an unrecognised result reads as *unknown*, never as a success.

No server call, endpoint, component, `inputs` or `outputs` list was added: the three diagnostic
registrations are still `fn=None` with empty `inputs` and `outputs`, the acknowledgement is a second
`div` inside the one component that has no server-side writer, and it ships **empty** so a freshly
loaded page carries no stale claim about a browser action that never happened.

**Verified in Chrome against the shipped build**, on an isolated instance whose preferences and
Stage-5 record store were redirected into a task workspace: with the real Notification API and a
`default` permission, a test click produced the correct refusal line and **no permission prompt**;
two Re-check clicks four seconds apart produced the same sentence with two different timestamps;
with a recording stub, three clicks produced **three constructor calls with three distinct tags**
where the pre-R3 code produced three calls with **one**; the granted, denied, unsupported and
constructor-threw paths each produced their own sentence; a replayed job envelope still delivered
nothing and still used `beatsync-<id>`; and a fresh page load produced zero notifications, zero
permission requests and an empty feedback line.

**Still not claimed:** an OS-visible Windows toast. The Chrome profile holding the owner's grant for
`http://127.0.0.1:7860` is not the profile the automation drives, and granting one is a human action
on browser UI — so everything up to and including the constructor call is verified and whether
Windows drew a toast is not.

### Fixed — 2026-11-26 (R17-A R2: three outcome-accuracy defects in the notification layer)

R17-A's own rule is *"do not announce success while the result is unknown"*. A focused review of
PR #112 found three of its seven job families breaking it. All three fixes are in the **translation**
layer: no job's result, progress, cancellation or concurrency behaviour changed, no event source,
component, `inputs` or `outputs` list was added, and `CACHE_CONTRACT_VERSION` / `ANALYSIS_VERSION`
are untouched.

* **A Raw Cutter folder batch whose every source failed announced `finished with problems`.**
  `raw_cutter_batch.terminal_status` answers `completed_with_failures` for *any* failed source —
  correct for the headline, wrong for an outcome, and a batch of three unreadable files with no
  clips on disk arrived there too. Its four terminal classes now split: `cancelled` and `failed`
  describe the **run** and stay translated; `completed` and `completed_with_failures` mean the run
  reached the end of its frozen list and are **folded from the measured counts**. `no_clips` and
  `partial` ride out of the same `summarise` fold, so a run that merely found nothing worth
  exporting is not reported as a failure either, and a source that put 7 of 10 clips on disk still
  counts on both sides. A clean batch whose **authoritative record could not be written** is now
  qualified too — the headline, the activity panel and the summary all said the record was lost
  while the notification alone said `finished`.
* **Reset defaults left the Settings panel stating a setting the application was not using.**
  `user_prefs.empty_options()` returns the toggle to `off` in `preferences.json` **and** in the
  in-memory options the delivery gate reads, while the handler wrote neither the checkbox nor the
  sentence beside it. Both are now written, from `_notify_settings_on_load()`, which also makes the
  persistence-failure path report the setting that is genuinely still in force.
* **…and a programmatic component write was persisting itself.** Gradio's `.change` fires for a
  function update as well as a user gesture, so `_notify_settings_on_load` — which corrects the
  checkbox for every new browser session — re-entered the save handler: **opening a tab rewrote
  `preferences.json` and raised an "ON" toast for a page the operator had only just loaded.** The
  handler now returns early when the resolved boolean already matches the stored one. `.change` is
  kept rather than swapped for `.input`, exactly as `pref_collision.change` is.
* **A library analysis pass whose shared Qwen worker died announced `Library analysis finished`.**
  Real GPU minutes, nothing cached, no exception — and therefore no failure marker for
  `library_prep.is_failure_report` to recognise. The new `library_prep.analysis_run_outcome` reads
  the analyzer's own current-run counts (`qwen_incomplete_jobs_this_run`, the job tally, and
  `source_count` against what was submitted) and answers `complete` / `incomplete` / `unknown`;
  the last two are both reported as `finished with problems`, and **an absent or unrecognised
  verdict is never a success**. It travels in a caller-owned sink written on the success path and
  read after the worker thread is joined — no new field on `PrepSessionState`, no write path, no
  second analyzer call, no record read.

Two smaller corrections found while verifying the above:

* **Two items sharing an id inside one envelope each called the `Notification` constructor.** The
  dispatcher's `delivered` snapshot was read once before the loop and never updated, so only the
  durable `localStorage` ledger was right. Measured in Chrome against the pre-fix script: **3**
  constructor calls where the shipped one makes **2**.
* **`_notify_cut`'s crashed branch could raise into a finished job's terminal path.** It compared
  `(written or 0) > 0`, outside `_notify_publish`'s guard. Translator arithmetic now goes through
  the pure, total `desktop_notify.total_count`, and a property test exercises every shipped
  translator with values no call site produces.

**Verified at runtime on real media** through an isolated instance whose preferences *and* Stage-5
record store were redirected into a task workspace — the owner's `state/preferences.json`, both
analysis caches, `input/processing`, `input/gradio_uploads` and `output/` all measured unchanged:
a real failed folder batch announcing **failed**; real successful and **cancelled** batches
announcing truthfully; a real **incomplete** analysis announcing `finished with problems`; Reset and
a page load each leaving `preferences.json` byte-identical. Separately and headless, one short
render published **200 of 200 planned frames** at 8.000000 s against 8.000000 s of audio and decoded
clean. Whole suite: **11 398 passed, 25 skipped**.

**Still not claimed:** an OS-visible Windows toast. Chrome's permission for the origin is `default`
and granting it needs a human click on browser UI automation cannot reach, so everything up to and
including the constructor call is verified and whether Windows drew a toast is not.

### Added — 2026-11-26 (R17-A: optional desktop notifications when a long job finishes)

One Windows desktop notification, through the already-open Chrome tab, when an **authoritative**
long-running job reaches a terminal state. **OFF by default**, saved with the other application
options in `state/preferences.json`.

Seven event sources, each reading the classification its own subsystem already publishes: the music
video render, the Variant Lab batch, the Raw Cutter (single and folder batch), the Audio Cutter, and
Library scan and analysis. Four outcomes — success, partial, failed, cancelled — with safe counts:
`BeatSync — Raw Cutter batch finished with problems · 27 completed, 1 failed`.

**No service worker, Push infrastructure, daemon, background poller, timer or browser extension**,
and no new job or progress coordinator. All five client scripts register `fn=None` and contain no
network call of any kind; the browser is *told* when a job finished rather than asking.

```
a job's terminal path  -> _notify_<family>(request, …)   translate a typed class, never derive
                       -> _notify_publish(…)             one uuid4 id, one bounded session ledger
.then() on the SAME click
                       -> _notify_drain(request)         POP; apply the saved toggle
                       -> notify_envelope (hidden)       one JSON envelope
notify_envelope.change(js=…)
                       -> dispatch()                     dedupe, then new Notification()
```

**Nothing about any job changed.** Not one producing handler's `inputs`, `outputs`, emitted arity or
generator shape was touched: delivery is a chained event, and the owning browser session arrives as
an **injected** `gr.Request` appended last to seven signatures and present in no `inputs` list. The
ledger is keyed by session, so one operator's job can never be announced to another's tab, and
`_notify_publish` cannot raise into a terminal path — a notification is a courtesy, a job's result
is not.

**Content cannot leak a location, because no caller may supply text.** `desktop_notify.build` takes
a job token, an outcome token and integers; the words come from its own tables. An unknown job kind,
an unknown outcome or an unusable id answers `None` rather than the cheerful default, and a count
that is not a whole non-negative `int` is dropped rather than guessed. Measured live: the Audio
Cutter's failure report shows the full `E:\…` path on screen and the notification does not.

**Three duplicate guards, none relying on another**: one id minted per terminal event, a drain that
*pops*, and a bounded `localStorage` ledger written **before** the send and shared across tabs.

**The panel states what it can and cannot promise.** The page has to stay open; Focus Assist, Do Not
Disturb and Chrome's own settings can suppress a toast; BeatSync can neither revoke nor restore a
Chrome permission. `Notification.requestPermission()` has one implementation and one route to it —
a button — so a page load, a render and a saved-toggle change can none of them produce a prompt.

**One pre-existing defect fixed on the way.** `save_preferences` replaces the whole file and fills
any option key the caller omits with its default, so the single-key writes in
`_on_collision_policy_change` and `_on_save_folder_prefs` were harmless only while there was one
option. With two, picking a collision policy switched notifications back off. Both now pass the
complete set; verified live — `"collision_policy": "suffix"` survived a toggle write.

**Three defects were found by the live smoke and fixed before the first commit**: a gate-refused
render announced "render failed" (it records `SHARED_FATAL` exactly as a real failure does, so
`RENDER_STARTED_KEY` now tells them apart); the browser-status line never painted on Gradio's
lazily-rendered Settings tab; and a second browser session was served a stale toggle, rendering
"OFF" while the gate was delivering.

**Verified.** The whole suite passes. `tests/test_desktop_notifications.py` adds 196 cases over
four tiers — the pure policy exhaustively, the real `user_prefs` store, the shipped ledger and all
six outcome translators AST-extracted from `gui.py` and **executed**, and the five client scripts
structurally. Live on Windows with Chrome, against an isolated instance and synthetic media:
genuine completed Raw Cutter, Audio Cutter and Library scan jobs each produced exactly one truthful
notification; a genuine failure produced a failure notification with no invented counts; a
gate-refused render produced none; the toggle gated delivery; duplicates, empty and malformed
envelopes were suppressed; and a second tab received nothing from the first tab's job.

**What the smoke could not establish, stated plainly.** Chrome's permission was never granted —
that needs a human click on browser UI nobody authorised — so what is verified is the notification
API **invocation**, not an OS-visible Windows toast. The automation could not produce a genuinely
backgrounded tab. No successful full render or Variant Lab batch was run live, because
`create_music_video` clears a process-global directory the owner's running instance shares; their
terminal points are covered by the executed tests instead. A cancelled job was not reproduced —
the synthetic fixtures finish in under a second.

### Fixed — 2026-11-23 (UX-PREP-VISUAL-PROGRESS R1 remediation: two source-review findings on PR #111)

Both findings are defects in the entry below, found by source review before the change reached the
installed app. Neither touches the progress architecture: no event, stage, phase, counter, cache
write, checkpoint, classification or Analyze behaviour changed, and the component inventory is
still **516**.

**F1 — the panel claimed nothing had been written, and that was false for Analyze.** R1 shipped
`PANEL_READONLY_FOOTER = "Nothing has been changed on disk yet."` as the default footer of the
Scan/Analyze running panel, on the stated belief that it held "for all four operations". It does
not: `video_analysis.analyze_video_sources` calls `_checkpoint_cache` → `_save_cache` →
`json.dump` **inside its `as_completed` loop**, so each source's record lands on disk the moment
that source finishes. From the first completed source onward the panel was telling the operator
the opposite of what the backend was doing — and the cancellation contract already said so in as
many words: *"Records checkpointed before the Stop stay on disk."*

The constant is **deleted** and `footer` now defaults to empty. Removal rather than rewording,
because a footer whose truth depends on which operation is running is a conditional claim the next
operation to gain a write path silently falsifies, and `activity_panel_html` cannot see which
backend it is describing. A caller that wants a reassurance must supply it and owns its truth;
Scan and Analyze supply none. `WORKING_FOOTER` is untouched and remains correct — its only
consumers are Verify and Sample, which genuinely write nothing at all.

The root inaccuracy was in the prose too, and is corrected: `prep-activity.md` framed "no cache
write" as a property of all four operations, when it is a property of *the activity stream*.
"Analyze's writes stay on the existing checkpoint path" describes where they go, not whether they
happen.

**F2 — the unmeasured state painted a completed-looking bar.** The indeterminate track rendered
its fill at `width:100%` in solid `#2f81f7` — the identical bar a genuinely complete `N / N`
paints — so a phase nobody had counted looked *finished*. That is this item's own defect inverted:
R1 set out to stop a determinate zero reading as idle and shipped an indeterminate state reading
as done.

```
nothing measured  ->  <div class="bs-prep-track bs-prep-indeterminate">  + sweep, NO fill element
measured          ->  <div class="bs-prep-track" aria-valuenow="...">    + fill at the exact %
```

Emitting no fill beats dimming one: there is then no element whose width could be read as a
quantity at all. The determinate case is untouched at both ends — a measured `0.0%` stays empty
and a measured `100.0%` stays full, because both are things something counted. The animated
full-track sweep, the running chip and the pulsing dot are all preserved, and the stylesheet
needed no change.

**Verified.** The focused suite grew from 65 to **78 tests**, all passing, including an in-flight
**Analyze** regression driven through the shipped `_run_prep_in_worker` with real `ProgressEvent`s
(the defect was a *default*, so the renderer looked fine in isolation and the call site is what
picked the claim up), a parametrised determinate-fill test at 0 / 2.5 / 23.6 / 50 / 100 %, and a
structural test that the deleted constant cannot return. 1,784 passed / 4 skipped across the
visual-progress, prep-activity, library-preparation, media-verify, media-sample, GUI-seam,
progress-core/phases/sequence/truth, cache-panel, inventory-panel, tabs, build-identity,
instruction-map, runtime-dependency and fork-identity suites. Component inventory re-checked at
**516 = 516** with no `elem_id` added or removed and byte-identical CSS.

Re-measured in the served sandbox (`gradio==6.19.0`, port 7881, 40-file synthetic library, Qwen
disabled): the indeterminate frame now renders **no fill**, its track still measures `8 × 1803 px`
with its only child removed, the sweep still animates and its computed `background-position-x`
still advances; `0 / 40` keeps a 0 px fill while animating; `40 / 40` keeps a full 1803 px fill;
the terminal **Completed** and **Failed** panels stop both animations; and **no frame of any
operation renders a footer**. HTML escaping, Markdown sanitization and the reduced-motion block are
all unchanged.

**Not re-measured:** the previously recorded intermittent failure in
`test_library_missing_sample.py` was checked only far enough to rule out a relevant regression —
that suite contains zero references to `prep_activity`, is ordered before the visual-progress
suite, and passes. Its cause remains unknown and is not claimed otherwise.

### Changed — 2026-11-22 (UX-PREP-VISUAL-PROGRESS R1: Prepare & Verify looks alive without lying about progress)

**UX-PREP-ACTIVITY made Scan and Analyze speak through a silent phase; they still were not
visible.** The owner reported the consequence from the installed GUI on 2026-11-22: a Scan of 6,363
sources shows `0 / 6363 (0.0%)` for several minutes, and the only sign of life is a small
`Working… (03:27 elapsed)` line *below* a ten-line report box and the Analyze button.

**Both halves of that are real, and only one of them is a defect.** The count is **true**:
`classify_library_sources` emits its start event with `current=0, total=len(sources)` and then runs
`_compute_cache_paths_parallel` over the whole library, which emits nothing until the per-source
verdict loop begins. So the figure is a measurement of a counter that genuinely has not advanced,
and suppressing it, smoothing it or starting it somewhere other than zero would replace an honest
reading with a comfortable one. The **silence** is the defect — a determinate bar parked at 0.0% is
indistinguishable from a dead button.

The fix separates two questions the old line conflated:

```
"is this running?"     ->  a state chip + a CSS animation -- true for as long as the worker is
                           alive, and costing no measurement at all
"how far has it got?"  ->  ONLY measured counts, and absent when nothing measured one
```

They are not alternatives. **A 0%-filled bar still carries the sweep**, because the count being zero
is not evidence that nothing is happening.

**The motion lives in CSS, declared once.** `PREP_ACTIVITY_CSS` carries one `@keyframes`; the server
emits one frame a second, so an animation driven by the frames would step once a second and read as
a stutter, and a browser-side timer would mean another JS installer plus per-element state a Gradio
re-render destroys. Measured in a served sandbox: while a **single** server frame — the `0 / 8000`
one — was on screen for 680 ms, the sweep's computed `background-position-x` took **17 distinct
values**, with no network traffic and no script. The sweep is a **sibling** of the fill spanning the
whole track; the first attempt put it *on* the fill, where a determinate `0 / N` renders a
zero-width element and the animation dies at exactly the count being complained about.

**The notice moved to where the press happens** — from below the Analyze button to directly beneath
Scan Library, above the report box, which keeps the detailed `ProgressView` view one line further
down as detail under a summary. It is a layout move and nothing else: same widget, same name, same
type, same `elem_id`, same position in `prep_outputs`, same four-tuple arity, no component added or
removed (a base-vs-candidate build measured **516 = 516** with no `elem_id` changed). It may not
move further and may not become `gr.HTML`: four other suites slice `gui.py` raw between
`LABEL_PREP_SECTION` and the literal `prep_status = gr.Markdown`, and one requires the batch-size
widget to stay inside that span.

**The terminal state is classified from structure, never from prose.** `library_prep` gained
`FAILURE_PREFIX`, `is_failure_report()` and `REFUSAL_NOTICE` — one definition each, so the reader
and the writer cannot drift — and refusal wins over failure, because a declined run never started
and so cannot have failed. `_prep_ui_updates` gained three keyword-only arguments that **exactly
one** caller passes: the terminal frame, the only code that observed an operation finish. Every
widget `change` handler therefore renders the neutral idle panel, so an invalidation can never leave
a green `Completed` chip over the scan it just invalidated. **An abandoned stream claims nothing** —
nothing is yielded from a `finally`, so a closed generator emits no terminal frame at all.

**The phase and the counts come from this operation's own events.**
`ProgressView.active_measurement()` is a new read-only projection of already-folded state, added so
the figures can be had without either wrong alternative: reaching into `_stages`, or parsing them
back out of `render()`'s text. It reports one `_PhaseView`, so nothing carries across a phase
boundary and an uncounted phase reports `None` rather than zero. This does **not** reintroduce the
UX-PREP-ACTIVITY R2 cross-operation defect: `_prep_phase` is still never read here — that slot
belongs to the mutex-holding Verify and Sample — and a test drives a real Verify publishing
`PHASE_MEDIA_HEADERS` while a Scan ticks, asserting the Scan panel never shows it.

Nothing was invented: no ETA, no rate, no throughput, no completed-file count and no percentage that
is not computed from two measured integers by the single `measured_percent` arithmetic. Unknown
status fails closed to *idle* — never to running, which would animate over a dead worker, and never
to completed, which is the one answer a caller must not get by accident. An idle panel with nothing
to say renders as the empty string rather than an empty card, which is the blank-space half of the
complaint.

```
beatsync_fork/prep_activity.py    +  STATUS_IDLE/RUNNING, PANEL_STATUSES, STATUS_LABELS,
                                     measured_percent, terminal_status,
                                     activity_panel_html, status_panel_html
beatsync_fork/progress_view.py    +  ActiveMeasurement, ProgressView.active_measurement()
beatsync_fork/library_prep.py     +  FAILURE_PREFIX, REFUSAL_NOTICE, is_failure_report()
gui.py  PREP_ACTIVITY_CSS         NEW scoped stylesheet, appended to the Blocks css
gui.py  _prep_ui_updates          ->  three keyword-only arguments; renders the panel
gui.py  _run_prep_in_worker       ->  the notice is the panel; the terminal frame is classified
gui.py  prep_status               ->  MOVED above the report box (layout only)
tests/test_prep_visual_progress.py  NEW  65 tests
```

**Verified.** Whole suite green — **11,131 passed, 28 skipped**, run in two halves because the full
127-file suite exceeds a 10-minute command ceiling. One **intermittent, unexplained** failure was
seen once during the work, in `test_library_missing_sample.py::test_t16_a5s_report_block_is_byte_
identical_with_and_without_the_sample`; it did not reproduce in two later runs of the identical file
list, passes in isolation and beside its neighbours, did not appear in a base-worktree control run of
the same list, and is ordered **before** the new suite so it cannot be caused by it. Recorded rather
than explained. Served smoke on the real `gradio==6.19.0` against a
synthetic 8,000-file library with Qwen disabled, in an isolated clone — never the owner's media
library and never the shared analysis cache — producing RUNNING at 91 ms, the determinate `0 / 8000`
frame with the animation still advancing, the climbing counts, the terminal **Completed** panel with
the animation stopped, and the **Failed** panel for an absent folder with Analyze left disabled. The
production checkout was byte-identical before and after across `input/`, `output/` and `state/`.

**Recorded rather than claimed closed.** `gr.Markdown`'s sanitizer **strips every `data-*`, `role`
and `aria-*` attribute** — measured. `class` and `style` survive, so the animation, the tones, the
determinate fill width and the state class all work, and the state and the measurement are readable
as text; but the ARIA progressbar semantics do not reach the browser. They are still emitted, and the
tests assert them on the server-side markup **only**. `sanitize_html=False` would make them live and
is deliberately not taken. A sustained minutes-long silent phase was not reproduced in a browser (the
synthetic files are 1 KB, so the identity pass is instant, and the HOT storage reserve was reached so
the library was not grown) — that case is asserted server-side instead. Reduced motion was verified
by CSSOM rule inspection, not by emulation. Analyze's panel was verified server-side only.

### Added — 2026-11-18 (UX-ZERO-KEEP: Video Review can file a page with nothing worth keeping)

**The deployed keep-only workflow had no answer for a bad shoot.** Marking the good clips and
pressing Confirm is right when at least one clip *is* good; the shared `SortPlan.can_sort` wants a
Keep, so a page on which the operator marked every clip Discard still refused, and the on-screen
instruction — *"Mark at least one clip to Keep"* — was one they could not follow. Reported by the
owner from the installed GUI on 2026-11-18 and recorded as roadmap item **UX-ZERO-KEEP**.

**Two routes forward, and one of them is new UI.**

```
0 Keeps, >= 1 explicit Discard   ->  Confirm, then the ordinary batch-bound Proceed
0 Keeps, no decision at all      ->  "Discard all loaded clips", then the same Proceed
>= 1 Keep                        ->  unchanged, and the bulk action REFUSES rather than overriding
```

`SortPlan` gained three **named** properties — `has_rejected`, `can_sort_discard_only` and
`can_discard_whole_page` — and `can_sort` itself is **untouched**. That is deliberate rather than
conservative: `gui._on_audio_confirm` is admitted by the same property, so widening it would have
silently changed a second review surface nobody asked to change. One copy of a safety rule carrying
two meanings is the same hazard as two copies carrying one.

**A page with no decision on it at all still refuses an ordinary Confirm**, and that is a
requirement rather than a leftover: a page nobody has judged must not be filable by one press.
`clips_discard_all_btn` is the explicit statement that it is all rubbish, so the operator no longer
has to reject a token clip to unlock a button.

**It is a third entry point and not a third transfer.** `_clips_discard_all_frames` sets one
keyword-only flag and `yield from`s `_clips_confirm_frames`, so the destination re-validation, the
single-flight claim (R13), the F-1 snapshot re-read under the reservation, the F-2 identity rule,
the one transfer engine (`iter_sorted_clips`), `collision.py` and the page-generation rule are all
reached through exactly the code Confirm reaches them through. `discard_all` is **not a widget
value**, and Gradio passes a click's `inputs` positionally, so the browser cannot ask for the bulk
rule through the one input the handler takes.

**Which confirmation was agreed rides on the arming token, as a prefix.** `arm_token` /
`read_arm_token` / `DISCARD_ALL_ARM_PREFIX` are text in, text out — no path, no identity, no
decision, no clock — and they authorise nothing: a token whose signature no longer matches a freshly
derived plan fails the comparison and the gate is shown again. A bare signature still means the
ordinary sweep, so no previously armed batch changes meaning. One Proceed, one Cancel.

Preserved, each asserted rather than assumed: the two-step exact-count confirmation (the bulk path
needs a gate **agreement** unconditionally, even when every clip is already explicitly rejected —
though an *ordinary* arming that still matches the plan satisfies it, so a bulk press made while one
is held sorts on its first press, measured and pinned by test: sound because `bulk` is read nowhere
past the gate and the rule admits only a zero-Keep page, where both paths move the same clips to the
same folder); same-volume
no-overwrite `os.rename` with nothing deleted and nothing overwritten; destination validation on
every press against the folders carried on the view; single-flight against duplicate, replayed and
concurrent presses; truthful partial results with the remaining clips left in place and retryable;
**no durable decision written by the sweep**, so an unswept clip comes back `PENDING`; and the
loaded, server-authoritative page as the only thing "all" can mean — never the folder, a later page,
an earlier page or another browser session's page.

Two smaller corrections fall out of it. `plan_preview_lines` names the Media Library only when
something is actually going into it — with zero Keeps the old form printed an arrow at a folder the
batch does not write and `iter_sorted_clips` does not create (byte-identical for Audio Review, whose
gate is only ever reached with a Keep). And Confirm's enabled state, still derived from
`store.counts()` in the same two functions and nowhere else (R5-P3 / F8), is now
`counts[SELECTED] > 0 or counts[REJECTED] > 0`, with the client-side readiness hint tracking it so
it cannot announce an enable that is not coming. `clips_discard_all_btn` deliberately carries no
`interactive=` of its own: a second server-managed button state would mean widening every frame this
tab's handlers emit, for presentation, and the authorization boundary here is never a widget.

**Verification.** 26 new tests in `tests/test_clips_zero_keep.py` driving the shipped handlers
against a real filesystem, a real durable store, the real registry and the real transfer guard,
including an eight-press deterministic concurrency case (the winner is held at its first
`note_progress` until every press has been through admission, so "exactly one sorted" is a statement
about concurrency rather than about scheduling luck) and a real NTFS junction for the
destination-revalidation case. `tests/test_clips_gui_integration.py`'s keep-only admission test is
**replaced** by its two successors (zero-decision refusal, and zero-Keep-plus-one-Discard proceeding)
rather than deleted, and the enabler-derivation and client-readiness guards now pin both halves of
the new rule. `tests/test_gui_tabs.py`'s exact registration count goes 6 → **7** — the guard exists
so a seventh registration is reviewed deliberately rather than slipping in, and it now also pins
*which* registration the seventh is, because an exact count satisfied by a different seventh button
would be a guard reporting a review it never had. Whole suite: **10,991 passed / 25 skipped**. No
runtime, model, cache or installer change; nothing about *where* a file goes changed.

Full contract: `.claude/rules/clips-preview.md` ("Three admission rules, one transfer") and
`.claude/rules/video-review-transfer.md` ("A third entry point").
### Fixed — 2026-11-19 (UX-PREP-ACTIVITY R2: an activity notice may only describe its own operation)

**Accepted source-review finding on PR #109.** R1's Scan/Analyze activity notice was built with
`phase=_prep_phase_now() or fork_prep_activity.PHASE_WORKING`, so it read the one global
`_prep_phase` diagnostic slot. **That slot is written only by the mutex-holding Verify and Sample
impls.** Scan and Analyze take no lock — they run on their own unlimited Gradio lanes through
`prep_scan_btn.click` / `prep_analyze_btn.click` — so they genuinely overlap a Verify or a Sample,
across events or across sessions, and a silent Scan tick rendered:

```
Scan Library — Reading media headers..   (00:01 elapsed)
```

One operation's phase under another operation's name, which is precisely the truthful-phase
requirement the item exists to satisfy. Reproduced deterministically on the shipped seam before the
correction (`_run_prep_in_worker` AST-extracted, a Verify phase published into the shared slot, one
forced poll tick), and confirmed gone after it.

**The correction is scoping, and it is one line of behaviour.** `_run_prep_in_worker`'s notice now
names `fork_prep_activity.PHASE_WORKING` unconditionally. Scan and Analyze lose nothing: their real,
detailed phases are already in the report box through `ProgressView`, and this line's job was only
ever to prove the operation is alive through a stretch that emits no `ProgressEvent`.

**R1's single-global argument was not wrong, it was over-claimed.** `_RENDER_LOCK` admits one
operation at a time, so at most one phase is load-bearing *among the operations that take the lock*.
The participant that broke it was a **reader** outside the lock. The slot is now scoped to the
mutex-holding path on both sides:

```
WRITERS  _verify_sources_impl, _sample_decode_impl,
         _verify_sources_frames, _sample_decode_frames     -- all hold _RENDER_LOCK
READERS  _activity_frames                                  -- runs only inside those two generators
```

`test_every_writer_and_reader_of_the_phase_slot_holds_the_mutex` pins both as **exact sets** rather
than banning a name, so a future read from an unlocked path fails in the suite rather than in front
of an operator.

**What this did NOT add:** no new coordinator, mutex, slot, phase vocabulary, progress protocol,
GUI component or output. `ProgressView`, worker lifetime, the join-before-release ordering, the
revision pin, the staleness rule, the four terminal states and both events' lanes are untouched;
`beatsync_fork/prep_activity.py` is unchanged.

**Verification.** Six new tests in `tests/test_prep_activity.py` (section 5b), driving the shipped
Scan/Analyze path over the **same namespace** as the verification seam — deliberately one shared
`_prep_phase`, because a second namespace would give each family its own slot and the test would
pass vacuously. Covered: the forward leak for Scan *and* Analyze; the reverse direction with a real
Verify stream and a real Scan stream alive simultaneously, each keeping its own phase and operation
name; no phase outliving a terminated operation into a later Scan tick; and the two structural
pins. Five of the six fail against the pre-fix line; the sixth confirms the already-correct
post-termination behaviour the review also asked to check.

### Added — 2026-11-19 (UX-PREP-ACTIVITY R1: Prepare & Verify shows trustworthy in-flight state)

**Two of the four Prepare & Verify operations had no in-flight state at all.** Scan Library and
Analyze already streamed structured `ProgressEvent`s through `ProgressView`. **Verify Sources and
Sample Decode were plain functions returning one final string**, wired with
`show_progress='hidden'` — so an accepted click and a dead button were indistinguishable for as
long as the work took, and the work is a bounded sweep over a library that can hold thousands of
files. Owner-approved roadmap item **UX-PREP-ACTIVITY** (draft PR #107).

A function cannot say "working" and then work. That is R13's observation about Video Review's
Confirm, and it is answered the same way:

```
prep_verify_btn -> _verify_sources_frames   generator; _on_verify_sources_click = collected form
sample_btn      -> _sample_decode_frames    generator; _on_sample_decode_click  = collected form
both            -> _activity_frames         ONE shared stream: worker thread + bounded poll
```

**The two collected forms are kept with their exact signatures and string returns**, because
`test_media_verify.py` calls them directly and compares by equality and an AST test pins the
parameter list. The buttons are wired to the generators; a caller that does not need frames does
not have to care that they exist.

**`inputs` and `outputs` are unchanged on both events.** `outputs=[prep_verify_report]` is pinned
five ways across two accepted suites, and both report boxes are `gr.Textbox`, so the indicator is
**plain text inside the one existing box** — no second component joins a pinned outputs list, and
the isolation contract (verification writes its own report and nothing else, so it can neither
enable a render nor move the preparation state machine) survives untouched.

**The mutex, the holder token, the revision pin and the staleness comparison moved one function
inwards and are otherwise identical** — same calls, same order, same `finally`, same
clear-then-release, same acquire/release site counts, `_RENDER_LOCK.locked()` still nowhere. The
AST tests that pinned them now name the generators, which is where those steps actually happen.

**The join is before the release, and that ordering is load-bearing.** `progress-events.md` states
that a generator's lifetime is its worker's lifetime because the caller's mutex is released the
moment the generator returns. Verify and Sample hold `_RENDER_LOCK` across the stream, so an
abandoned event that released it while the worker was still issuing FFprobe reads would let a
render start into exactly the D0 disk contention the mutex exists to prevent. `_activity_frames`
joins in its own `finally`, and `yield from` closes it first — so join, then the staleness
decision, then clear the phase, then clear the token, then release. **Abandoning the event
therefore waits for the work; that is not a cancellation and nothing is built on it as one.**

**The honesty rules are the point.** Elapsed is always a real `perf_counter` reading and the pure
module reads no clock at all (a test walks its AST for one). Counts render only as two real
non-negative integers with `total > 0` — `bool` rejected first, since it subclasses `int` — and
anything else falls back to indeterminate, because a count the module accepts becomes a determinate
figure on screen. **No ETA, no rate, no throughput, ever**, not even when counts are known.
Verify and Sample publish phases rather than counters, so a test asserts no frame of theirs shows a
percentage or a `done / total`. The pulse is mechanical rather than decorative: a Gradio update
byte-identical to the previous one is **not delivered** (the hazard the R5 grid nonce exists for),
so without it a frame that rendered the same would simply not arrive and the panel would freeze
while work continued.

**Four terminal states stay distinct and verbatim** — the report, `SOURCE VERIFICATION FAILED` /
`SAMPLE DECODE FAILED`, the busy refusal naming the real holder, and the superseded notice. The
stream decorates none of them. **A refusal emits exactly one frame and no activity frame**: an
indicator for work that was declined is the dead-button complaint inverted, and a test asserts the
refusal still captures no revision, pins nothing, performs no work and does not run later when the
mutex frees (the S2-A R3 defect, restated for this stream).

`_prep_phase` is one lock-guarded module string shaped exactly like `_lock_holder`, and a single
global is sound **for the reason the R5 revision pin is sound**: `_RENDER_LOCK` admits one
operation at a time, so at most one phase is ever load-bearing. It is diagnostic only — nothing
branches on it — and it is cleared in the `finally`, so a later operation can never show an
earlier one's phase. Sample's phases come from wrapping the two injected seam callables rather than
restating `run_sample_check`'s sequence, and the keyword set reaching it is still exactly
`{probe, decode}` with two positional arguments, so the resource policy is **still enforced by
omission**.

**Scan and Analyze: `_run_prep_in_worker`'s event wait was unbounded**, so between two
`ProgressEvent`s it yielded nothing and a phase emitting no event (a cold library's identity pass,
a Qwen worker loading its model) left the panel frozen with nothing to distinguish working from
wedged. It is now a one-second poll emitting a measured activity notice into the existing
`prep_status`, so the preparation event wiring stays byte-identical. A timeout is not a sleep: an
event arriving mid-interval is applied immediately.

`media_verify.py`, `media_sample.py`, `library_prep.py` and `video_analysis.py` are **untouched** —
no new cache write, no new probe, no new classification, no changed verdict, no new coordinator, job
manager or background service, and nothing new in `gr.State`.

**Verification.** `tests/test_prep_activity.py` — 38 tests in two halves: the pure module as
ordinary imported code (every honesty rule, the bool/float/`None` count matrix, elapsed
truncation, the pulse, the no-clock and no-runtime-import AST guards), and the **shipped handlers**
through `test_media_verify.py`'s own seam loader — the real mutex, token, pin and staleness
comparison with only the disk work stubbed. Those include a multi-tick silent phase asserting
frames advance with a non-decreasing measured clock, all four terminal states proven to be four
different strings, a counting-lock test proving exactly one release on both the success and the
exception path, a two-thread duplicate press admitting exactly one, and a `KeyboardInterrupt` that
propagates while still releasing everything. Whole suite: see the task report for the figure.

Full contract: `.claude/rules/prep-activity.md`.
### Changed — 2026-11-19 (UX-BROWSE-LAYOUT R1: folder pickers belong to their own fields)

**Two surfaces, one cause, and only one of them was cosmetic.** Owner-approved roadmap item
**UX-BROWSE-LAYOUT** (draft PR #107): a Browse button that does not read as belonging to any
particular field.

**Media Library → Video Review was the real defect, and it was a correctness one.** It still had
the shape R8 Final Polish had already removed from Settings — a row of fields, then a row of
buttons underneath. Both buttons in that lower row carry `scale=0`, so they bunched at its left
while the two fields they filled spanned the row above: **the picker for Discarded sat directly
under the Media Library field**, and the clips-folder picker sat under a row whose other half was
the subfolders checkbox. Every picker pointed at the wrong thing — which is the one sense in which
a layout can be *incorrect* rather than merely ugly, because the operator cannot tell what a
control does.

Fixed **structurally**, so it does not depend on the stylesheet landing: one field per row with its
own picker immediately after it, which is the pattern Settings and the Audio Cutter already use. A
button in the same row as exactly one field, directly after it, belongs to that field however the
row is painted. The subfolders switch moved to its own row — it is a scan option, not that field's
picker.

**Settings was already one field per row** (R8), so what remained there was vertical, and the cause
was read off the pinned build rather than guessed: `gr.Row` defaults to `equal_height=False`, which
renders the class `unequal-height`, whose only rule in gradio 6.19.0 is `align-items: flex-start`.
A labelled field's block is [label][input][info], so top-aligning the row puts the button level
with the **label** — floating above the input it fills, with the input's own height of empty space
beneath it. That is the detached button in the screenshots.

`BROWSE_ROW_CSS` is that half, and it is deliberately the four weakest rules that do the job:
`align-items: flex-end` so the button moves from the top of the field's block to the bottom, level
with the input instead of the label above it; `flex: 0 0 auto` so it does not grow into the field's
space;
`min-width: 0` so the **field** may shrink below its content width, which is what actually stops a
long placeholder forcing the row wider than the viewport; and `flex-wrap: wrap` so a row that still
cannot fit wraps instead of overflowing. A `max-width: 640px` query then makes that stacking
deliberate rather than incidental — full-width field, full-width picker beneath it. That breakpoint
is gradio 6.19.0's own most-used one (12 rules in the shipped stylesheet, more than any other), so
this reflows on the same scale as the surrounding app instead of introducing a competing one.

Scoped to one class (`bs-browse-row`) carried by exactly **twelve** rows — nine in Settings, three
on the review tab — and used by nothing else, so it can reach no other control. No absolute
positioning, no negative margins, no pinned heights and no colour: the same reasoning the build-id
rules already record, namely that layout arithmetic tuned against one Gradio version is what
silently overlaps something in the next one. Every property degrades to ordinary flex behaviour if
the surrounding markup changes.

**Nothing about behaviour moved with the markup.** Same widgets, same `elem_id`s, same labels, same
`info=` helper text on the fields themselves, same saved-preference reads through `_pref`, and the
pickers are still wired by the **one** existing loop over `(button, field)` pairs with a **single**
`.click(fn=_browse_folder, inputs=[_target], outputs=[_target])` registration — so there is still
exactly one copy of the browse behaviour, and each button still sends and receives only its own
field. Video Review's decisions, confirmation gate, single-flight transfer, scanning and path
validation are untouched; loading Settings still reads no directory.

**Verification.** `tests/test_browse_layout.py` — 26 tests, split to match the fix: the structural
half (every repositioned control keeps its `elem_id`; the three review pickers and the six named
Settings pickers are still paired with *their own* field in the shared wiring table — a pair table
being exactly where a re-layout can mis-pair a button while the markup still looks right) and the
stylesheet half, asserted as *what the page declares* (every selector scoped to the one class, the
class used by nothing else, the overflow and stacking rules present, and bans on positioning,
margin arithmetic and colour). `tests/test_gui_tabs.py` gains the Settings pairing rule **extended
to Video Review**, which never had it, plus a per-row assertion that no row holds two pickers —
the pair-by-pair rule cannot see that failure on its own, and it is the one that caused the
mispairing. Whole suite: see the task report for the figure.

**The `flex-end` fix is partial, and stated as such.** It puts the button level with the input only
for a field with no `info=` helper text — eight of the nine Settings fields. Where `info` is present
(the three review fields, and the render destination) the field's block extends below the input, so
the button lands level with that helper line instead. No cross-axis rule can do better: the
overshoot is text *inside* the field's own block, and the alternatives are height arithmetic or
dropping helper text the roadmap requires be kept with its field. Bottom-adjacent beats
floating-above-the-input either way, and the structural pairing carries the association regardless.

**The stylesheet half is NOT visually accepted.** These tests prove the rules are declared, scoped
and registered; they do not prove the rendered result, and the roadmap requires real Gradio 6.19.0
at desktop and narrow widths for that. No GUI smoke was run — see the task report.

### Fixed — 2026-11-13 (R15-C / F-5: a stale page turn republished the folder the operator left)

**The F-3 fence below was threaded into the page turn as well, and there it could never work.** The
epoch answers *"has a retirement happened since I read it?"*, which is the right question for a
scan. A page turn reads it when the turn runs — **after** the handoff that retired its page — so the
comparison matched and the stale page came straight back live.

Measured on `cd2449ed`, the merged main, with the F-3 fence present and working. Four orderings,
**two of them with no threading at all**, because a queued Gradio event normally runs after the one
before it has finished:

| ordering | stale turn published | Confirm on it |
|---|---|---|
| `Next` after a completed handoff | `Page 2 of 2.` — live page, 1 servable tile | `✅ Sorted all 1 clip(s).` — 1 real file left folder A |
| `Previous` after a completed handoff | `Page 1 of 2.` — live page, 2 servable tiles | `✅ Sorted all 2 clip(s).` — 2 real files left folder A |
| `Next` suspended mid-handler on a barrier | same | same |
| `Previous` suspended mid-handler on a barrier | same | same |

A **fifth** ordering — suspended between the fence and the mint — was already safe via the epoch,
which is exactly why the hole survived review: the one interleaving a reviewer reaches for was the
one that was covered.

**The correction asks the right question rather than the same question earlier.**
`ClipRegistry.new_session` gained `expected_page`, compared in the same locked step that mints via
the private `_require_live_page`, so a publication that **replaces** a page is admitted only while
the page it replaces is still the owner's live one. One question per path, and neither parameter is
derived inside `gui.py`:

```
Scan              expected_epoch only   -- no source page exists to ask about
page turn         expected_page only    -- a continuation; the epoch cannot see its own retirement
post-sort rescan  expected_epoch only   -- its source page was deliberately claimed a moment ago
```

`expected_page` defaults to `None`, so every Clips Preview call site is byte-identical. No new
coordinator, lock, thread or second notion of "the current page"; `_require_live_page` is private
and called only from `new_session`, because a public entry point would invite exactly the
check-then-act pattern F-3 and F-4 were. The turn's `_audio_page_epoch` read is **removed** rather
than kept as defence in depth — it is a comparison that always matches, which reads as a fence and
is not one.

One consequence worth stating: the fence makes a turn **single-use**, so a double-clicked `Next`
carrying the same stale view is refused rather than revoking the live page its predecessor just
published. That is strictly better than the old behaviour, under which whichever response arrived
last decided what the operator saw and the loser's grid answered `403` on every tile.

**Verification.** 26 new tests, **19 of which fail against `cd2449ed`**; the 7 that pass are the six
positive controls plus the already-safe ordering, so nothing passes for the wrong reason. The
behavioural proof is tree-agnostic — one harness run against both trees, measuring real files moving
on the baseline and not on the candidate — and all six positive controls are **byte-identical**
between the two trees: ordinary paging in both directions, an edge press that publishes nothing and
therefore retires nothing, a scan started after a handoff, a refused handoff, a second browser
owner, and the re-scan after a successful sort. One draft of the stale-Confirm test passed against
the baseline for the wrong reason — an empty payload trips the sweep gate rather than page authority
— and now decides every clip on the page it is given.

Full contract: `.claude/rules/audio-review.md` ("F-5: the epoch is the wrong question for a PAGE
TURN").

### Fixed — 2026-11-13 (R15-C / F-3 and F-4: two lifecycle races that moved files)

**Revoking the page was necessary and was not sufficient.** R15-C's retirement revokes the owner's
registry session, which closed the case where a Confirm is *submitted* after a handoff. Two orderings
survived it, and a bounded remediation cycle reproduced **both** on `534cdb6f` with `threading.Event`
barriers — never sleeps, never a probabilistic race — and **both moved real files.**

**F-4 (MAJOR) — a read cannot gate a mutation.** `_audio_page_is_live` is a read, and between it and
the first `os.rename` the real code merges the payload, plans the sort, renders a gallery and
validates both destinations against the filesystem. A handoff landing anywhere in that window revoked
the page *after* the read and the sort moved the clips regardless: three left folder A under a
terminal frame reading `✅ Sorted all 3 clip(s).` This is R13's own F-1 lesson, which
`.claude/rules/video-review-transfer.md` already states — *"a read cannot refuse anything, because
what it reports may change before the caller acts on it."*

**F-3 (MAJOR) — and the previous review's classification of it was wrong.** A scan of folder A that
finished after a handoff to folder B published A as a **live page with tiles** while the folder box
named B, and a Confirm on it moved all three files. The R15-C review recorded this as
"presentation-only, authority is consistent". It was not: the republished page carried a fresh, live
registry session, so it was fully actionable. The earlier wording is corrected in place above rather
than quietly dropped.

**The corrections reuse what already exists; no new coordinator, lock or thread was added.**

*F-4 is closed by claiming the page instead of reading it.* `ClipRegistry.claim_page` is one locked
test-and-set: it verifies the page is live, retires it, and hands back its entries.
`_audio_confirm_core` calls it **after every refusal and immediately before `_audio_sort`**, so a
refused destination or an unarmed sweep still leaves the page usable — and a collision failure still
leaves the clips retryable on screen, because the handler re-scans afterwards (verified live). The
registry lock is **not** held across the renames: the entries come back and the filesystem work
happens outside, because a lock held across a batch would stall every other session's media request.
A set comparison against the view's own clip ids follows the claim as defence in depth.

*F-3 is closed by a per-owner page epoch inside the registry.* The first attempt put a
`ScanCoordinator` generation *beside* the registry and checked `is_current` in `_audio_load_view`
before `_audio_publish` — and **a barrier between that check and the mint reproduced F-3 a second
time**, because the two live under different locks. So `revoke_owner` now advances a per-owner epoch
*and* revokes the sessions in one locked step, and every event that can publish — Scan, a page turn,
and the re-scan a successful sort performs — reads `owner_epoch` at its **start** and threads it to
`new_session(expected_epoch=…)`, which compares it **in the same `with self._lock` block that mints
the session**. `_audio_load_view` deliberately does not check it: a check there would be one more
check-then-act. `expected_epoch=None` is the default, so every pre-existing Clips Preview call site
is byte-identical, and `revoke_owner` is called only by the audio retirement.

**The admitted-batch policy is now explicit, because the task required it be.** A batch that *wins*
the claim finishes and reports truthfully. The operator pressed Confirm on a page they held;
abandoning the batch half-way is the one outcome with no honest description. Nothing is left
actionable afterwards — the claim retired the page — and the handoff never claims to have prevented
it. Measured as a third ordering alongside the two unsafe ones.

**One honesty defect was fixed with them.** A superseded scan used to lead with "Found 3 audio
clip(s) under:" and then state a page count of zero. The supersession note is now the whole report.

**Verification.** 10 new tests, of which **9 fail against `534cdb6f`** (the tenth,
`test_no_new_coordinator_was_introduced`, is a preservation control that must pass on both sides).
The behavioural proof is tree-agnostic: one harness, run against both trees, measured files moving on
the baseline and not moving on the candidate, with positive controls — ordinary Confirm, the two-step
sweep, a normal scan *after* a handoff, a refused handoff, and cross-owner isolation — holding
throughout. Focused regression across every suite that touches the registry, plus the startup and
cache-safety seams: **1815 passed, 5 skipped.** The 10,918-pass full suite was not repeated, as
instructed.

**Served-page GUI smoke, in a task-owned sandbox on port 7882** with the production interpreter as a
read-only dependency provider (no runtime copy; `cleanup_on_startup()` never called; 28 isolation
assertions passed): the handoff filled the exact run folder and scanned nothing; the retired page's
media route went `206` with real bytes → **`403 unknown_session`**; a Confirm on it refused; **a new
scan of that same folder afterwards worked normally**, which is the control proving the epoch fences
only an in-flight scan; the two-step sweep moved nothing until Proceed and then exactly 1 kept / 2
swept; all three collisions were refused with occupants byte-identical at unchanged mtimes and the
clips still retryable; and **cross-owner isolation was proven with two real browser sessions** —
owner B's handoff left owner A's page live at `206`.

**What is still not claimed.** The in-flight orderings are proven by deterministic barriers offline,
**not** raced in a browser: response ordering at the client boundary was not established, and this
entry does not pretend otherwise.

### Changed — 2026-11-12 (R15-C: one place to review exported audio)

**Two surfaces reviewed exported audio clips, and now there is one.** The Raw Audio Cutter carried
its own Keep/Discard gallery — a second pair of destination folders, a second Confirm, a second
sweep gate and a second sort — doing the same job as **Media Library → Audio Review** on the same
files. R15-C removes it. The Audio Cutter exports and hands off; Audio Review reviews.

This is the first functional increment of R15 (Audio Cutter V2). **R15-A (all audio tracks of a
video) and R15-B (Folder Batch) are not started**, and nothing here anticipates them beyond leaving
the shared core parameterised.

**What was removed, and it is removed rather than hidden.** The widgets
(`audio_gallery`, `audio_counts`, `audio_decisions`, `audio_confirm_btn`, `audio_proceed_btn`,
`audio_sweep_cancel_btn`, `audio_enable_hover`, `audio_library_folder`, `audio_discarded_folder`
and their Browse buttons, `audio_destination_status`, `audio_clip_name`, `audio_player`,
`audio_file_report`), the four handlers (`_on_audio_confirm`, `_on_audio_proceed`,
`_on_audio_cancel`, `_on_audio_destinations_change`), the surface constant `_AUDIO_SURFACE_CUT`,
and three `gr.State` slots. A disabled button is not a boundary, and a surviving
`_on_audio_confirm` would have been a second unreferenced path to `_audio_confirm_core` that could
still file an operator's clips.

**What was deliberately NOT removed, because over-deleting was the real risk here.** Every shared
function the two surfaces used — `_audio_confirm_core`, `_audio_sort`, `_audio_render`,
`_audio_load_view`, `_audio_merge_payload` and the rest — is untouched, as are
`beatsync_fork/audio_review.py`, `audio_library.py`, `audio_cutter.py`, `clips_review.py` and
`audio_media_server.py`. Audio Review runs on exactly the engine it ran on before. The removed
names are *prefixes* of real surviving widgets (`pref_audio_library_browse`,
`audio_preview_library`), so the test suite pins the removal in **both** directions.

`_AUDIO_CUT_REGISTRY` and its `/r7audio` middleware mount are **also kept, as a decision rather
than as leftovers.** Nothing publishes a page into that registry any more, so the prefix answers
`403 unknown_session` for every request — but `audio_review.MEDIA_PREFIX_CUTTER` is still the
module-level *default* prefix for `media_url` and `gallery_html`, so un-mounting it would leave
that default pointing at a route Gradio would 404 instead. Narrowing a reviewed authorization
boundary is its own change with its own evidence, not a side effect of deleting a tab's widgets.

**The handoff is now a record, and that closes a defect rather than just moving a value.**
`audio_run_dir_state` was a bare path string written whenever a run directory had been **created**,
so an export in which every single clip failed still offered its empty folder for review and the
operator pressed Scan Folder on nothing. It is replaced by `audio_handoff_state`, carrying the
existing `beatsync_fork/cut_handoff.py` record — the Raw Cutter's own type, **reused rather than
copied** — whose `build()` answers `None` below one published clip. So the offer and the gate are
one object, `clips=` must be the count that actually reached disk, and a record coming back out of
session state is re-validated through `read()` as the untrusted input it is. The record also carries
the outcome, so a cut with failures is reported as partial instead of clean, and the cut report
gains one line offering the review.

**A successful handoff retires whatever Audio Review was holding.** This is the audio half of the
R11 F-1 hazard and it is a real one: filling the folder box with a new folder while the gallery, the
counts and an armed sweep all still described the *previous* one meant that pressing Confirm sorted
the previous folder — and an armed sweep moved its unmarked clips into Discarded — while every
visible label named the new one. **Both refusal paths retire nothing** — a mis-press must not cost
an operator the page they were working on.

**The first attempt at that retirement was wrong, and independent review measured it.** It wrote an
empty view into `audio_preview_state` and called that the mechanism. A `gr.State` write only changes
what the **next** event is handed, and Gradio gives a handler its arguments at submit time — so a
Confirm or Proceed **already in flight** still carried the previous folder's live page. Reproduced
deterministically on `77184e44` with real files and the real registry: three clips left the retired
folder under a terminal frame reading `✅ Sorted all 3 clip(s).` (F-1), and the retired page stayed
fetchable over the media route afterwards (F-2).

The correction uses the mechanism `.claude/rules/clips-preview.md` already requires — *"anything
that needs to retire a page must call this rather than add a second notion of 'the current page'
beside it"*. `_audio_retire_page` calls the registry's own **`revoke_owner`**, the audio sibling of
the Clips Preview's `invalidate(owner)`: per-owner, not a decision, and it **clears the page's clip
map**, which is why one revocation closes the decision path and the HTTP path together.
`_audio_page_is_live` is the gate, and it asks the **registry** rather than the view — as gate 1b in
`_audio_confirm_core`, before the payload is merged, before the plan is derived, before the
destinations are validated and before any sort. Revocation happens **before** the repaint, because
the repaint is the slow part to reach the browser. The handoff therefore takes an injected
`gr.Request` again: a revocation has to know whose page to retire, and the earlier reasoning that
this handler "owns no per-owner page" is exactly what left the retirement unable to stop an event
already in flight. No new coordinator, no generation counter, no second review engine.

**Measured both ways, with the positive control that makes it falsifiable.** Against the published
head the delayed Confirm moves the files; against the corrected tree it refuses with
`AUDIO_PAGE_RETIRED_TEXT`, every clip stays put, and the media route answers `unknown_session` — and
in both trees an **ordinary** Confirm with no handoff still sorts correctly (1 kept, 2 discarded),
so the gate is not simply refusing everything.

**One residual was left open here and has since been closed — see the 2026-11-13 entry.** It was
recorded as "bounded to presentation", and **that classification was wrong**: a follow-up cycle
reproduced the stale scan republishing folder A as a live page *with tiles* and a Confirm on it
moving all three files. The correct account, and the correction, are in
*Fixed — 2026-11-13 (R15-C / F-3 and F-4)* below.

**Navigation is still not an action.** The handoff scans nothing, classifies nothing, sorts nothing
and moves nothing; the one filesystem question it asks is a single `isdir`, asked at press time
rather than cached, because a record describes a job that finished and not a disk that has stayed
still since. A folder that has gone is reported, never repaired and never silently replaced by a
parent that still exists.

**Unchanged:** cutting, silence detection, the three output formats, output filenames, the exclusive
`exist_ok=False` run directory, the manifest, the plan table and the cut report. Audio Review's
Keep/Discard, no-overwrite `os.rename`, destination validation and two-step unmarked sweep are
untouched, and it remains independently usable after a restart with no cut in the session — its
folder box is still editable and `Scan` still reads nothing belonging to the cutter. Settings still
owns the saved `AUDIO_LIBRARY` / `AUDIO_DISCARDED` voice-pair keys and Audio Review's destinations
still fall back to them, so removing the boxes that *displayed* those preferences orphaned neither.

**One cost removed and one capability given up, both stated.** Publishing the cutter's page ran an
FFprobe duration pass over every exported clip to label its tiles, plus a `stat` per clip for the
span map; with no tiles, that work is gone rather than hidden. The thing genuinely lost is the tile
label showing *where in the original recording* a clip came from — the one fact the folder-based
surface cannot know. It was a deliberate trade: those timings are still on screen in the Cutter's
own plan table and still recorded in the manifest.

**Tests.** 65 assertions in `tests/test_r15c_audio_review_consolidation.py` — 57 for the increment
and 8 added by the independent review for F-1/F-2, including the deterministic negative control and
its positive control — plus the seam
suites updated where they pinned the removed surface. Measured against the pristine parent
(`892b9607`) rather than asserted: **43 of the 57 fail or error there.** The 14 that pass are the
*preservation* controls — Audio Review still usable, the shared core intact, the manifest contract,
the real renderer surviving the empty view the retirement hands it, the grid nonce that makes that
repaint deliverable, the R14 inventory panels, the PR #100 startup upload protection, the saved
voice-pair keys and the Raw Cutter's own handoff wording — which is exactly what makes them controls
rather than coverage.

Three things worth recording about *how* it was verified. First, `create_ui()` is never executed by
the suite, so an orphaned widget reference would surface only as a `NameError` in the operator's
browser; a scoped undefined-name walk over the real `create_ui` body confirms all **802** distinct
Name loads resolve.

Second, the whole Blocks tree is then **actually built against the real pinned Gradio 6.19.0**, from
the production portable interpreter, read-only, with no server started and nothing written to the
production installation. That hazard fails silently *toward* production — `python313._pth` lists
`..\..\src`, which resolves to the production `src` — so `logger.__file__`, `ROOT_DIR`, `INPUT_DIR`,
`OUTPUT_DIR`, `gui.__file__` and `ui_content.__file__` are all **asserted inside the sandbox before
anything else runs**, and the script aborts having built nothing if any of them is not.
**513 components, every removed `elem_id` absent and every kept one present** — against a base
control that makes the delta measured rather than inferred: the same build on the pristine parent
gives **546**, with `audio-gallery` and `audio-confirm-button` both *present*. The −33 is the 18
removed widgets plus the containers and static blocks that went with them, and 546 also matches the
running production app's own `/config` count. This is a construction test and **not** a served-page
smoke test; the two are not conflated, and no served GUI smoke was performed.

Third, two of the new guards were themselves written wrong first and say so in
their docstrings: a substring check for `audio_library_browse = gr.` matched the *surviving*
`pref_audio_library_browse = gr.Button(`, and a `protected_dirs` source slice landed inside the
comment explaining the protection. Both now resolve over the syntax tree — both are instances of the
trap this repository has recorded repeatedly, reproduced by writing the guard the lazy way. The whole
suite is green.

### Fixed — 2026-11-12 (R14-R1: building the interface no longer creates the shared cache folder)

**Starting the GUI materialised a configured shared analysis-cache folder.** Nothing had to be
clicked. `analysis_cache.resolve_location` creates the configured folder when its parent exists —
correct for an analysis, wrong for a read-out — and the Cache Management category list is built at
**UI construction time** precisely so a shared folder can be *named* in its description. So
resolving the location in order to describe it also made it.

Reproduced on `2b414ae7` in fresh processes, with `BEATSYNC_SHARED_CONFIG` pointing at a synthetic
configuration and a task-owned folder whose parent existed and whose leaf did not:

```
import logger / paths / video_analysis / gui        -> NOT created
gui._analysis_category_explanation()                -> CREATED
gui.create_ui()                                     -> CREATED
```

**The chain in the report that prompted this was named slightly wrong, and the real one is one
function longer.** There is no `_resolved_cache_location` in `gui.py`; what runs is
`create_ui()` → `_analysis_category_explanation()` → `_cache_categories()` →
`_analysis_cache_location()` → `video_analysis.resolve_cache_location()` →
`analysis_cache.resolve_location()` → `os.makedirs`. The `_cache_categories` hop matters, because
it is also what Inspect and Clear reach, which is why the fix had to land there rather than at the
single construction-time call site.

**The correction is to separate resolving from creating, not to add a second resolver.**
`resolve_cache_location` gained a keyword-only `make_dirs` that it forwards verbatim;
`analysis_cache.resolve_location` has always accepted one, and its own default is the real
`os.makedirs`, so **`None` means unchanged**. A read-only caller now passes a refusing `make_dirs`
through the new one-line `gui._analysis_cache_location_readonly()`. The refusal is
`library_cache_location.RefuseDirectoryCreation` — the mechanism R14-A stage A4 already injects for
exactly this reason, **reused rather than re-implemented**, and constructed per call because it
records being asked. There is still exactly **one** resolver: a caller computing the location for
itself could show one folder while Stage 5 wrote to another, which remains the most misleading
thing this feature could do.

**Four read paths moved; two deliberately did not.** `_cache_categories`, `_analysis_cache_notes`
and `_on_inspect_shared_cache` resolve read-only, which also covers the construction-time
description and Cache Management's Inspect and Clear. Moving `_cache_categories` as a unit is what
stops Inspect and Clear disagreeing — had only one refused, the first click would have materialised
the folder the other had just reported absent. `_on_save_shared_cache` and
`_on_import_analysis_cache` keep the creating resolver: Save is the operator explicitly configuring
the folder, and Import must have a destination to copy records into. Both are pinned by test so the
scope of this hotfix stays visible.

**A refused creation narrows what the result may be read for, and that is handled rather than
hoped.** The resolver still returns `available=True` and the configured path for a folder it was
refused permission to create — the right answer to *"where would the next analysis write?"* and the
wrong answer to *"does it exist now?"*. So presence is never taken from it: both read-outs render
from an independent measurement, and the **existing** wording already reports absence truthfully
(`nothing cached yet` from `cache_admin.report_lines`, `This folder does not exist yet. It is
created the first time an analysis runs.` from `STATUS_SHARED_CACHE_MISSING`). **No operator-visible
string was added or changed**, and the shared-cache warning is unchanged: the category description
is byte-identical to `INFO_CACHE_ANALYSIS_SHARED.format(path=…)`, asserted by test.

**Nothing else moved.** Verified by comparing docstring-stripped executable bodies against
`2b414ae7`: exactly `resolve_cache_location` in `video_analysis.py` and `_analysis_cache_location`
plus the three read paths in `gui.py` changed; `_cache_path`, `_video_signature`,
`_cache_entry_is_complete`, `_checkpoint_cache`, `_save_cache`, `_shared_cache_report`,
`_analysis_category_explanation`, `_on_inspect_cache`, `_on_clear_cache` and `cleanup_on_startup`
are untouched. `CACHE_CONTRACT_VERSION = "stage5_cache_v3"` and
`ANALYSIS_VERSION = "auto_av_analysis_v8_llama_vulkan_batched"` are unchanged, `make_dirs` appears
in no identity primitive, both Stage-5 entry points still call the resolver with **no** argument and
therefore still create the folder, the local fallback expression is unchanged, and the PR #100
`gradio_uploads` startup protection is untouched. **No cache record was read, written, moved or
deleted, and no cache was cleaned or migrated.**

`tests/test_cache_creation_side_effect.py` (29 tests) executes the real `gui.py` and
`video_analysis.py` bodies against a synthesised namespace over the real fork modules and the real
`ui_content.py` strings, asserting **filesystem state** rather than a mocked call, with a `mkdir`
spy patched onto `os` itself — because "the folder is absent" and "creation was never attempted" are
different findings. It covers the existing-folder, absent-leaf-with-live-parent, disconnected-storage
and unreadable-configuration shapes, and repeated construction. Group F is the **negative control**:
it rewrites the three fixed call sites back to `_analysis_cache_location()` and requires the folder
to be created again — and that rewrite was proven **byte-identical, on executable statements, to the
committed `2b414ae7` source** for all three functions, so the control reproduces the real defect
rather than an approximation of it.

### Added — 2026-11-11 (R14-B S2: twenty confirmed-missing paths, so the figure can be checked)

**S1's count was believable and unverifiable, which is the same thing as unusable.** The owner's
first real run of the source-state preview — `J:\New folder\Cuts`, 5,741 media files,
122,334,222,752 bytes, 1,546 duplicate basenames (names, *not* verified content duplicates), the
record pass stopping on its 2,000-record ceiling — reported *"at least 50 records with
confirmed-missing source paths"*, alongside 42 records with no matching source verdict, 8
unresolved, at least 734 out of scope and at least 587 from another cache-contract generation.
Every one of those is a floor, deliberately. None of them can be checked by hand, so none of them
can be trusted enough to act on later.

S2 prints up to **twenty** of those paths in the same read-out. That is the whole feature.

**It is display only, and the absences are the design.** The population is the finalised verdict
tuple S1 already produced; the admission test is A1's own `library_inventory.confirmed_missing`,
which reads `LeafVerdict.published` — so `MISSING_PROVISIONAL`, a non-final `MISSING_CONFIRMED`,
`UNKNOWN`, `ACCESS_DENIED`, `ROOT_UNREACHABLE`, `NOT_INSPECTED` and `PRESENT` are all excluded by
**that function** rather than by a second rule written in `gui.py`. Out-of-scope paths cannot reach
the renderer at all, because only `SCOPE_IN` records were ever probed — which is why it contains no
containment test to get wrong. No new classification, **no new filesystem call, no second record
read, no new widget, no new event, no raised ceiling**, and nothing written anywhere.

**Paths, not records.** Several records may name one source — the owner's library has 1,546
duplicate basenames, so this is not hypothetical — so the sample deduplicates on `normcase` and
reports a count of *distinct paths*, stating in the same sentence that this is **not** the record
figure A5 reports below and that the two are not interchangeable. Measured live on a synthetic
library: `25 DISTINCT source paths … (from 27 confirmed-missing verdicts)`, with A5 independently
reporting `at least 27 records (lower_bound)`. **A5 remains the only authority for every aggregate,
exactness label and lower bound**, and a test asserts its report block is *byte-identical* with the
sample removed — if it were not, the display would be feeding the engine instead of reading it.

**Bounded, deterministic, and labelled as a sample.** `F3_SAMPLE_MAX_PATHS = 20`; the remainder is
named (`BOUNDED SAMPLE: 5 further distinct paths are not listed … never a complete list`). Ordering
is by the normalised path, so the same pass shows the same twenty whatever order the records
happened to be read in — pinned by feeding the renderer a reversed verdict tuple and requiring
identical output.

**Untrusted record text cannot corrupt the read-out.** `video_file` comes out of a JSON file this
application has no guarantee of having written, so every line goes through
`ffmpeg_diagnostics.bound` — the existing, tested helper that collapses control characters and
whitespace and truncates with an ellipsis — rather than a new escaper. A line that came back
changed is **marked**, because a real Windows path contains no control character: a rewritten line
means the record holds something unexpected and the text is not safe to use as a path. The residual
is stated rather than overclaimed: with the control characters gone the injected text is inert, but
it is still text and can still *read* like a heading — it simply cannot start a line, since every
sample path is indented and no newline survives.

**And it still refuses to authorise anything:** *"A missing source path does NOT authorize deletion
of its cache record."* The file may have been renamed or moved rather than deleted, more than one
installation may use these records, and nothing in the panel distinguishes those cases. There is
still no delete, clean, migrate or repair control, and the sample is not an instruction to build
one.

`tests/test_library_missing_sample.py` (new, 32 tests) covers: several records naming one source;
the twenty-path cap with the remainder named; order independence from verdict order; out-of-scope
exclusion (asserted over the filesystem spy's calls, not just the text); every non-qualifying
verdict kind including disconnected and inaccessible storage; mid-pass root disappearance, where
S1's end-of-pass check retracts the findings and the sample must print nothing; both default-off
gates, where no path text appears at all; A5's block byte-identical with the sample stripped out;
nothing written on any gate combination; and the renderer naming no filesystem function. Two
negative controls keep it honest — removing the sample makes the path assertions fail, and
bypassing `confirmed_missing` makes a provisional path appear.

Touched: `src/gui.py` (one new `_f3_*` renderer, eleven constants, one guarded call site),
`tests/test_library_missing_sample.py` (new), `tests/test_library_inventory_panel.py` (the renderer
registered in `F3_FUNCTIONS`, so every structural ban in that suite covers it — the reverse pin
added in S1 requires this), `ROADMAP.md`.

### Fixed — 2026-11-11 (a failed upload retirement is no longer permission to delete)

**A normal start deleted the operator's uploaded music and printed that it had kept it.** On
2026-11-11, during an authorized deployment restart, `cleanup_on_startup` emitted its only line:

```
⚠️  Could not set aside the previous uploads, so they were left alone:
    [WinError 5] Access is denied:
    '…\input\gradio_uploads' -> '…\input\retired_uploads\20261111_212009'
```

and then hard-deleted a **114,522,906-byte** browser-uploaded MP3. No Recycle Bin trace;
`input\retired_uploads` stayed empty, so nothing was retired. The loss was zero bytes only because
a byte-identical original existed on another volume and had been SHA256-compared **before** the
restart — a precaution, not a mechanism.

**R8 protected the retirement's destination and left its source unprotected.** `protected_dirs`
was `{audio, video, video_analysis_cache, retired_uploads}`; `gradio_uploads` was not in it, and
the sweep immediately after the retirement is `shutil.rmtree(..., ignore_errors=True)` over
everything else. So the failure path of the function that exists to *preserve* uploads was the
only path on which the folder was still there to be deleted — and `ignore_errors=True` made it
silent. The two halves of the bug were a bare `'gradio_uploads'` literal in two unrelated places:
the retirement's source, and a protected set that never mentioned it.

**The fix is one name and one set member.** `GRADIO_UPLOADS_DIR_NAME` is now a module constant
beside `RETIRED_UPLOADS_DIR_NAME`, read by both the retirement and the sweep, and it is in
`protected_dirs` **unconditionally**. Unconditional rather than only-on-failure is deliberate and
costs nothing: a successful retirement has already renamed the folder away, so the name is simply
not in `os.listdir(input_base)` when the sweep runs. There is no outcome to inspect, no value to
thread back from the retirement, and therefore no way for the two to disagree. The recreation of
the active uploads folder still runs on both paths.

**What it is not:** no recovery path, no retry, no copy, no relocation, no new upload or cleanup
coordinator, no fourth `os.rename`, and no new exception handling — the two `except` clauses are
untouched, so an unexpected failure is still reported rather than swallowed. `processing/` and
stray top-level files in `input/` are still swept, and the other four protected directories are
unchanged. **The operating-system refusal behind the `WinError 5` was never identified and nothing
here guesses at it** — an unexplained refusal is precisely the case that must not escalate into a
deletion.

**Why the existing tests did not catch it, which is the part worth keeping.** Two assertions
covered this area and both stayed green through the incident:
`test_the_upload_retirement_is_a_move_and_never_a_deletion` asserts no delete call is reachable
*inside* `_retire_previous_uploads` — true then and true now, because the deletion was in the
caller — and it asserts `cleanup_on_startup` mentions `RETIRED_UPLOADS_DIR_NAME`, i.e. that the
*destination* is protected. Nothing asserted anything about the source surviving.

`tests/test_upload_retirement.py` (new, 18 tests) therefore executes the **real** bodies of both
functions against a synthetic `input/` tree with a shimmed `os`/`shutil`, injects the incident's
own `OSError(EACCES, winerror=5)` on the rename, and inspects the bytes left on disk. On
`143191933f32` eight of them fail, including the plain statement of the incident: *"the uploaded
file was destroyed after the retirement failed"*, printed alongside the "left alone" message. It
also pins the successful retirement (moved, not copied; no-replace on a name collision with the
clock frozen), the unreadable-folder early return, three consecutive failed starts, a real
Windows **junction** standing in for the uploads folder (its target must lose nothing), that
`processing/` is still swept on both paths, that the sweep still contains both disposal calls so
the protection cannot be a blanket skip, a mutation control proving the new protected entry is
what saves the files, and a cross-module pin that the protected name is still the folder
`paths.GRADIO_TEMP_DIR` actually sends uploads to.

Touched: `src/gui.py` (one constant, one set member, two literals replaced by it, docstrings),
`tests/test_upload_retirement.py` (new).

### Added — 2026-11-11 (R14-B S1: the read-only source-state preview)

**R14-B's first increment is a hand-off, not an engine, and that is the whole point.** A5
(`library_cache_report`) has accepted `source_verdicts` and `library_roots` since it was written,
and its source axis joins on `library_inventory.LeafVerdict.published == MISSING_CONFIRMED`. F-3
supplied neither, so that axis answered

```
D source confirmed missing: not assessed -- no finalised source verdict was supplied,
                            so nothing is known about any source file
```

on **every** run. There was therefore no preview of possible cleanup anywhere in the application:
not a withheld one, not a partial one — the question was never put. This increment puts it, by
gathering the evidence A5 was already waiting for. It adds no second measurement, no second
classifier, no cleanup engine and no actuator, and it does not duplicate Cache Management, whose
Inspect button measures *this application's own caches* and answers a different question.

**One new widget: a second default-off tick.** The panel is now five widgets and no sixth — a
folder box, **two** default-off ticks, one Build button and one read-only read-out. Raising it
from four was deliberate: reading this installation's own records and going out to look for the
operator's media are questions about two different folders, so folding the second into the first
would have changed what an already-shipped control does for anyone who ticks only it. The new tick
is **subordinate** — source state is a question *about* records — and ticking it alone reaches no
filesystem at all, reporting that no record was read instead of going looking anyway.

**Four properties carry the safety, and none of them is new code.**

- **`SCOPE_IN` only.** A3 already decided which records name a source inside a root A1 positively
  observed, so the new helper reuses that verdict rather than writing a second containment test.
  A record whose source lies elsewhere is **never probed**, which is what keeps the pass inside
  the folder the operator typed and means a library nobody selected is never discovered. The
  record on a disconnected drive — the case R14-B names explicitly — stays `scope_out` and is
  reported as *"describes a source outside the folders inspected"*, never as an orphan. A test
  asserts its path reaches no filesystem call at all.
- **A missing finding cannot escape unfinalised.** `classify_leaf` answers `MISSING_PROVISIONAL`
  and `LeafVerdict.published` renders that as `UNKNOWN`; only `retract_subtree` settles clause
  (d2). That same call is the **mid-pass-disconnect guard**: if the library root went away during
  the pass, every provisional *and* every already-confirmed finding is taken back to `UNKNOWN`
  rather than leaving a subtree of confirmed deletions behind. The helper returns the finalised
  tuple and never `pending`, pinned structurally — **and it settles clause (d2) against an
  observation taken after the evidence**, which is the correction described under *Fixed on
  independent review* below.
- **Bounded, and a reached bound is named.** `F3_SOURCE_MAX_RECORDS = 2000` and
  `F3_SOURCE_MAX_DIRECTORIES = 500`, as module constants rather than widget values — the same rule
  the record bounds follow, so no resource ceiling is in the operator's hands. They charge work
  **attempted**. Records beyond a bound are reported with their source state *unestablished*, never
  as present.
- **It decides nothing.** Every figure, exactness label and withholding below the heading is still
  A5's. On the measured fixture A5 publishes `source confirmed missing: at least 1 records
  (lower_bound)` with its own population breakdown, its own `limitation: 1 eligible records had no
  supplied source verdict`, and its own floor note — and it still prints *"No reclaimable-space
  figure is offered, and nothing here is a recommendation to remove any file."* **No byte total is
  produced by this increment**, because A5 refuses one at that exactness, and no invented total
  replaces it.

**The default path is measurably unchanged.** `bind_observation` keeps exactly **one** call site;
it gained two keyword arguments whose values are empty tuples on every path that gathered no
evidence, and `bind_observation(inventory=i)`, `bind_observation(inventory=i, source_verdicts=(),
library_roots=())` and `bind_observation(inventory=i, source_verdicts=(), library_roots=(root,))`
were measured to produce **byte-identical** report lines. So an operator who never ticks the new
box sees what they saw before.

**A measured blind spot in the F-3 test contract was closed on the way through.**
`test_i10` pinned `F3_FUNCTIONS ⊆ gui.py`'s declared functions but **not** the reverse — and every
structural ban in that suite (no subprocess, no shared-cache contact, no mutating vocabulary, the
`bind_observation` call-site count) is only ever as wide as that tuple. `_f3_source_verdicts` was
written, and the entire 106-test suite stayed green, **before** it was registered: the new helper
sat outside every ban and nothing said so. The tuple is now pinned in both directions, so the next
`_f3_*` helper cannot repeat it. This is the same class of defect as F-3's own N-1 and N-2
findings, and it is recorded rather than quietly fixed.

**What this still does not claim.** A record whose source is gone is **not** a record the read-out
says may be deleted: the source may have been renamed or moved, more than one installation may use
these records, and nothing here distinguishes those from a deletion — the read-out says exactly
that, next to the figure. No deletion, quarantine, rename, move or migration is offered or
performed. The **R-1 creation hazard is untouched and unexpanded**: it lives in `create_ui()` →
`_resolved_cache_location()` → `video_analysis.resolve_cache_location`, which creates a configured
shared-cache folder at UI build time; this increment calls no resolver, and both R14-A panels
continue to report `configured_not_created` and *"this report created nothing"*. The alias
limitation on the record half, and the still-outstanding third location fact
(`THIRD_LOCATION_FACT_NOT_DELIVERED`), are unchanged.

**Fixed on independent review — F-7: clause (d2) was settled on a stale observation.** The first
published version of this increment handed `retract_subtree` the `RootState` that
`inspect_library` had probed *before* any record was read. `RootState.positively_observed` is a
frozen field, not a live probe, so that established only that the library folder was there when the
read-out **started** — while `F3_SOURCES_NOTE` told the operator, in words, that a confirmed-missing
finding "additionally requires the library root to have still been reachable when the pass ENDED".
`test_s10` had pinned the *call* to `retract_subtree` and said so explicitly ("the behavioural case
needs a disk that disappears"), which is exactly the assurance the call alone does not give: the
guard is only as fresh as the state it is handed. Reproduced by substituting A1's own
`probe_root` answer for any observation taken after the first listing — the read-out went on
publishing `source confirmed missing: at least 1 records` with the root unreachable. Each root with
findings is now observed **once more** when its own sub-pass finishes, and clause (d2) is settled
against that. A re-observation that cannot be taken, or that no longer resolves to the same
location, is handed on as-is: `retract_subtree` then declines jurisdiction and every provisional
finding publishes as `UNKNOWN` — the fail-closed direction. Cost is one directory listing of the
root per pass, only when there is something to finalise. Pinned by `test_s20` (the observation
happens after the listings, and exactly once per root, so it cannot become a per-record probe) and
`test_s21` (both `ROOT_UNREACHABLE` and a plain hold retract the finding, because
`positively_observed` wants a positive verdict and not merely a reachable anchor — A1's own F-2).
**No other behaviour changed**: with the root genuinely present the figures are identical, and the
unticked read-out is byte-for-byte what it was.

Touched: `src/gui.py` (one new `_f3_*` helper, nine new constants, one new checkbox, one appended
registration input, two signatures, one block comment), `tests/test_library_source_preview.py`
(new, 35 tests), `tests/test_library_inventory_panel.py` (four pinned counts updated, the tuple
pinned in both directions), `tests/test_gradio_runtime_compat.py` (the fifth elem id and the third
input).

**Verification status, stated rather than implied.** The 35 new tests, the F-3 suite, the adjacent
A1/A3/A5 suites and the opt-in real-Gradio 6.19.0 build all pass, and the served interface was
driven through all four gate combinations against a task-owned server on synthetic fixtures: 546
components (exactly one widget more than before), both ticks `value=False` as served, the Build
dependency's inputs exactly `[folder, records, sources]`, two genuinely-missing sources published
as `at least 2 records (lower_bound)`, the offline-drive record reported as out of scope with its
path absent from the read-out entirely, and two identical clicks producing one identical read-out.
That is **not** owner acceptance, and no real library or production cache was inspected at any
point.

### Fixed — 2026-11-10 (final assembly no longer dies on a constant: FUN R11 Assembly Budget)

**A 1h59m render was discarded 81 seconds from completion.** Final assembly ran under a
hardcoded `timeout=300`, and a render of 2,187 segments (14,865,314,550 bytes of clips, a
7157.666667 s frame-locked timeline) was killed by `subprocess.TimeoutExpired` at exactly
300 s. Forensics on the abandoned file: `ftyp`, then a 64-bit `mdat` whose declared size
plus the 32-byte `ftyp` equalled the file length **exactly**, and **no `moov`**. So the mux
had written all 16,922,008,592 bytes and patched the box size; only the index was missing.
Re-running the identical argv with a sufficient bound completed in **381 s** — 219 s of mux
plus **162 s of `+faststart` rewrite**. The render died in the faststart pass, which the old
constant never budgeted for, and two hours of extraction were thrown away.

**300 s was never a property of the workload.** Assembly cost is dominated by bytes moved,
and the bytes are set by the operator's music length and source resolution — quantities the
code can *measure* before the child starts. `src/beatsync_fork/assembly_budget.py` (new,
stdlib-only, pure) derives the bound from the real `os.path.getsize` total of the segments
about to be read, plus the `pcm_s24le` stream the plan implies, times the traversals the
chosen argv actually performs.

Load-bearing details:

- **`+faststart` is budgeted explicitly, not absorbed.** It re-reads and rewrites the
  finished file to move `moov` ahead of `mdat` — a whole extra read and write of the output,
  and the pass the incident died in. `faststart=True` is passed only where `+faststart` is
  genuinely on the command line.
- **The 300 s constant is preserved as the FLOOR.** Any render whose measured workload
  implies less keeps exactly the historical prompt-failure behaviour, so short renders are
  bit-for-bit unchanged in this respect. `MIN == 300` is asserted by a test.
- **A finite ceiling, never unbounded.** `MAX = 21,600 s`. A stalled FFmpeg must still die,
  be reaped and be reported; a timeout helper is not a licence to wait forever. A test drives
  payloads up to 10^18 bytes and asserts the result stays inside `[MIN, MAX]` and is always
  an `int`.
- **A timeout now names the workload it measured.** `describe_assembly_timeout` reports the
  byte totals, the faststart pass and the throughput floor, printed *at the point of failure*
  as well as before the run. A timeout that names no workload is how the constant survived
  this long.
- **No silent re-encode after a genuine timeout.** The fallback is gated on
  `returncode != 0`; a timeout *raises* from `_run_media_command` after the child has been
  killed **and reaped**, so it never returns and never reaches the fallback. Silently
  re-encoding ~17 GB after a slow assembly would convert a late render into an hours-long
  one. A test asserts exactly **one** child is started on the timeout path.
- **Four other latent constants in the same function went with it.** The ProRes audio
  extraction was bounded at `120 s` — unable to transcode a long track at all, since a 2 h
  timeline is ~2.06 GiB of PCM — and the re-encode fallback at `600 s`, unreachable for any
  long render. Each now scales on the term that actually governs it; the re-encode carries an
  extra per-output-second encode term because it is compute-bound, not I/O-bound.
- **The throughput floor is derived from measurement, not taste.** The mux moved ~31.8 GB of
  combined read+write in 300 s (~106 MB/s aggregate) on the incident volume; the floor is set
  at 16 MiB/s, roughly a 6× margin — low enough that a contended mechanical drive never trips
  it, high enough that a stalled child still dies.
- **Nothing else moved.** `-shortest`, the planned `-t` at the frame-locked plan length,
  `pcm_s24le` @ 48 kHz, `+faststart`, `-c:v copy`, the frame-lock invariant and PR #96's
  source-capacity eligibility are all unchanged and pinned by tests. The budget decides *how
  long to wait*, never whether an output is valid: `rc=0` with a zero-byte file is still
  rejected, because this incident's own artefact proves a nonempty MP4 is not a render.

`tests/test_assembly_budget.py` — 31 tests. The pure arithmetic is imported and tested
directly on a bare interpreter; the behavioural tests compile and execute the **real**
`concatenate_videos_ffmpeg` and `_run_media_command` bodies against hand-built namespaces,
following `test_extraction_failure_context.py`. A stalled child is a real subprocess
(`sys.executable -c "time.sleep(600)"`), so the kill-and-reap path is exercised with no
FFmpeg at all. One opt-in real-FFmpeg test concatenates three decodable segments and asserts
the published frame count, the pcm_s24le stream and a clean full decode.

### Added — 2026-11-09 (visible version and running build id)

**The header now says which BeatSync this is and which source revision it was actually loaded
from.** Two lines, built once at startup:

```
🎵 BeatSync Engine v0.1.0
Running build: `e6a7c0cd` · Digital Union
```

and the same two facts in the browser tab title, so a screenshot of a window identifies what
produced it. The version alone could not distinguish two machines on the same release running two
different commits, which is the situation this was hard to diagnose from.

**The version is the existing `FORK_VERSION`, reused and not restated.** There is deliberately no
second version constant: a product version is a release decision, and two places to state it is how
the screen and this record start disagreeing. The three display templates live in `ui_content.py`
with every other string in the app; `0.1.0` appears in neither `gui.py` nor `ui_content.py`.

**The build identity is resolved by one new stdlib-only fork module,
`src/beatsync_fork/build_identity.py`** — read-only, bounded, windowless, and injectable, so every
branch is executed on a bare interpreter with no `git` and no repository. It lives in the fork
package rather than in `gui.py` because it needs a `git` child process and `gui.py`'s
`subprocess.run` site count is pinned at exactly two; that count, the three authorised
`app.load(js=…)` installers, the ten `gr.Tab`s and the `gr.Blocks` keyword set are all unchanged.

Four properties, each of which is the honest answer rather than the convenient one:

| Situation | Reported |
|---|---|
| this root is a git worktree, tracked files clean | `e6a7c0cd` |
| tracked files differ from that commit | `e6a7c0cd (modified)` |
| commit known, modification state **not measurable** | `e6a7c0cd (unverified)` |
| no git, no metadata, a foreign worktree, or a non-commit answer | `Build unknown` |

* **A worktree is believed only when it IS the application root, and only when the environment
  cannot move it.** `--show-toplevel` is compared — resolved, case-folded, exact equality, never a
  prefix in either direction — against `ROOT_DIR`. A portable install dropped inside an unrelated
  repository would otherwise have reported *that* repository's commit as BeatSync's own; measured
  against a real nested checkout, it reports `Build unknown` instead. The path comparison alone was
  **not sufficient**, which independent review measured and which is corrected below.
* **`(unverified)` is a genuine third state and is never collapsed into clean.** That is the one
  direction that would turn a modified build into a confident-looking clean one.
* **Nothing is ever invented.** Not a placeholder SHA, not the version, and in particular not
  `UPSTREAM_BASELINE_COMMIT` — a real 40-character id sitting in the same package that would look
  entirely plausible in the header while answering a different question. Untracked content is not a
  modification either (`--untracked-files=no`), because `bin/`, `input/` and `output/` are runtime
  directories and a fresh install is full of them.
* **It is the LOCAL revision.** No network request, no remote, no `fetch` or `ls-remote`, and
  GitHub's current `main` is never substituted — which is wrong in exactly the case the feature
  exists for, a machine running something that was never pushed. No branch name is read either
  (no `symbolic-ref`, no `--abbrev-ref`), which is what makes a detached HEAD work by construction;
  verified against a real detached checkout and a real linked worktree.

**Resolved once per process.** `create_ui` calls the memoised `cached_identity(ROOT_DIR)` exactly
once; no handler, browser event, tab selection or render can reach it, asserted over every function
in the module. The label is a string on the screen: it reaches no render path, no cache key, no
Qwen request and no `beat_info`, and the module computes no identity of any kind — no `hashlib`, no
contract constant. Nothing is created, written, moved or deleted, and the operator's media,
input/output directories, shared analysis cache and configuration are not read.

`BUILD_ID_CSS` styles the second line down with two inherited properties and no layout arithmetic,
scoped to its own class.

**The git child environment is isolated, because the ownership check above was defeatable through
it.** Independent review measured that the first version of `_run_git` handed the child
`dict(os.environ)`, and `git` reads its own behaviour out of its environment. With an inherited
`GIT_DIR`, `rev-parse HEAD` answered out of a **different repository** while `--show-toplevel`
still named the application root — so the ownership check passed and the header stated a foreign
commit with no disclosure, which is precisely the confident lie this feature exists to prevent. It
needed no file corruption, no administrator and no write access to the checkout, because `git`
exports repository locators into the children it launches. Which locator, and whether it bites, was
measured per context on git 2.53.0 for Windows rather than assumed:

* `filter-branch --index-filter` exported an absolute `GIT_DIR` — the vector that borrows a foreign
  commit outright.
* A `post-commit` hook exported `GIT_INDEX_FILE`, which was enough to mislabel a clean checkout.
* `submodule foreach` exported a **relative** `GIT_DIR=.git`, benign in the measured invocation.
* `rebase --exec` and `bisect run` exported no harmful repository locator in the measured cases.

Those are measurements of one git version on one platform and are not generalised to every git.
What they establish is the finding that matters: an ordinary operator can inherit a Git-specific
variable without malice, corruption or privilege, such a variable can make the reported build
identity wrong, and the sweep below prevents that measured failure. The ordinary launch path was
never affected — nothing in this repository sets a `GIT_*` variable, and `run.bat` introduces no
`GIT_*` repository locator.

The child environment is now built by **dropping every inherited variable whose name begins with
`GIT_`** (case-insensitively) and then reinstating this module's own two settings by name. Measured
against git 2.53.0, `GIT_DIR` borrowed the commit outright, `GIT_WORK_TREE` moved the toplevel so a
legitimate install read `Build unknown`, and `GIT_COMMON_DIR` / `GIT_OBJECT_DIRECTORY` /
`GIT_INDEX_FILE` broke `status` so a clean tree read `(unverified)`. It is deliberately a **prefix
rather than a list of the variables that bite today**: the `GIT_CONFIG_*` family is inert for these
three commands in that version and is swept anyway, because enumerating known offenders leaves the
next one to be discovered in production. The sweep is equally deliberately narrow in the other
direction — `PATH`, `SystemRoot` and `USERPROFILE` still arrive, or `git` would stop being
findable; a nonstandard install depending on an inherited `GIT_EXEC_PATH` now answers
`Build unknown` rather than a wrong commit, which is the correct direction to fail in. The caller's
own environment is never modified.

Twelve hostile environments are pinned as regression tests, the original defect is reproduced
permanently against the policy that shipped, and a mutation control asserts the sweep is
load-bearing: disabling it brings the borrowed commit straight back, so the new tests cannot
quietly become vacuous. One consequence is recorded rather than hidden — `(unverified)` is no
longer reachable by breaking `status` through the environment, so that branch stays pinned by the
injected-runner test where it belongs.

**Known limitation, deliberately not fixed here.** This base revision still carries the
`show_copy_button` keyword that gradio 6.19.0 removed, so the full `create_ui()` does not build
under the pinned Gradio. That is an unrelated, separately tracked blocker and silently fixing it was
out of scope. Consequently the verification for this change is **source-level**: the keyword
`elem_classes` was measured as declared by `gr.Markdown.__init__` in the installed gradio 6.19.0
(which takes no `**kwargs`, so the check is real) and `title` as declared by `gr.Blocks.__init__`.
The live GUI was **not** started and the header has **not** been seen rendered; it becomes visible
only after a separately authorised deployment and restart.

Touched: `src/beatsync_fork/build_identity.py` (new), `src/ui_content.py` (three templates, purely
additive), `src/gui.py` (one import, one CSS constant, the `gr.Blocks` title, one resolution and two
header lines), `tests/test_build_identity.py` (new).

### Added — 2026-11-08 (R14-A F-3, Option 1: the local-only Media Library inventory)

**A2 and A3 merged with no user surface at all.** An AST census over every module under `src/`
put `inspect_library`, `inventory_lines`, `duplicate_basenames`, `forecast_destination`,
`diagnose_root`, `list_directory`, `classify_leaf` and `read_records` at **zero call sites**: two
heavily-tested stages were reachable only from their own suites. F-3 asked what to do about it,
and the owner chose Option 1 — a small, read-only, **local-only** exposure of the producers that
already exist — over both leaving them inert and building the broader historical design, whose
source-state buckets have no producer at all.

One new sibling accordion in Prepare & Verify, between the Library cache report and the
preparation section. Four widgets and no fifth: a folder box, a default-off tick, one Build
button and one read-only read-out. It publishes

* **bounded Tier-A media facts** for one explicitly named folder, through A2's own
  `inspect_library` / `inventory_lines` over the existing authoritative scanner, with
  `diagnostics=False` (no recursive diagnostic walk) and A2's own existing per-root ceiling;
* **local analysis-cache record facts**, behind the separate default-off tick, through A3's
  `read_records` rendered by A5; and
* **three separately labelled location facts.** Only the first is answered: the folder configured
  at startup. The folder a **new** analysis would select is `NOT INSPECTED` — establishing it
  takes a directory-state observation of the shared folder, which this local-only read-out does
  not make. The folder the **last** analysis actually used is `NOT AVAILABLE, and OUTSTANDING`:
  `OWNER_ACCEPTED_DEFERRED_FOR_THIS_INCREMENT; THIRD_LOCATION_FACT_NOT_DELIVERED`, see the
  outstanding item below. Neither is guessed, and the third is **not** complete and is not
  reported as a pass.

**The owner's two operational choices are structural, not defaults.** Record reading needs the
tick *and* the click: the gate is `inspect_records is not True`, so a stray `1` or `'false'`
arriving from anywhere cannot start a filesystem pass. The Discarded folder is **omitted** — not
offered, not selectable, not inspected; only one root is ever supplied and `include_rejected` is
always `False`.

**The shared analysis-cache folder's reach, stated precisely and scoped to what the
implementation establishes.** The two halves of the panel differ and must not be described
together:

* **The record half never targets it.** It uses the startup snapshot's folder *text* for exactly
  one purpose: establishing, lexically, that the folder it is about to read records from is
  **not** that folder. It never reads, lists, counts or resolves the configured folder itself,
  and never reaches the folder-creating resolver. Where the check cannot be made the record pass
  is **refused**, and three conditions do so — the local folder resolving onto the shared one, a
  Settings save having superseded the snapshot this session (so which folder is shared is no
  longer known), and a configured folder with no single absolute form (so comparing it would mean
  resolving it, which would mean contacting it). The comparison is exact normalised equality on
  both the typed and the resolved local path, never a prefix test, so `…\VideoAnalysis2` is not
  part of `…\VideoAnalysis`. A local cache legitimately junctioned onto a larger disk is followed
  and **disclosed**, because the records came off the resolved storage.
* **The media half inspects whatever folder the operator names** — including the shared folder,
  if that is the path they type. It has no notion of a shared folder, does not recognise one and
  does not refuse one. That is disclosed in the panel's own text and in the read-out.

**And the record half's check is a comparison of NAMES, not of storage — a bounded limitation,
disclosed rather than claimed away.** Two different names can denote one folder: a junction, a
symbolic link, the extended-length `\\?\` spelling, a substituted or mapped drive letter, a short
name. Distinguishing those would mean resolving the configured shared path, which the approved
R-3 boundary forbids, so they are **not disproved**. A configured shared folder that is itself a
junction onto the local cache's real target, and the extended-length spelling of the same folder,
were reproduced and are known **not** to be refused; drive substitution, mapped drives and short
names were **not** measured and are not claimed safe. The read-out states this where the records
are reported, and the operator is told the practical precaution: if the local and shared folders
may be two names for one folder, do not enable record reading. **No claim of physical
shared-cache non-contact is asserted anywhere in this feature's code, tests or documentation** —
the only places such a sentence appears at all are the regression guard's own ban patterns and the
counterexamples it assembles to prove it fires, and quoting a false sentence in order to forbid it
is not asserting it. The gate's behaviour is unchanged by this wording — the limitation was always
there and is now written down.

**Four of A3's optional observations are deliberately not requested, and each absence is stated
in the read-out rather than inferred from a missing line.** `looks_reusable` and `read_text` are
both `None`, so no record is re-opened by the delegated transport check and no alternative file
transport exists; `is_complete` and `require_ai` are both `None`, so record completeness stays
unassessed — outside a render there is no established analysis mode to judge for, and a figure for
a question nobody asked is not a figure. The contract generation is passed **in** from
`video_analysis` through the deferred import the cache Import handler already uses, and when it
cannot be read that axis is unassessed rather than zero.

Reading is bounded well below A3's own defaults — 4 000 entries, 2 000 records, 1 MB per record,
32 MB in total, 100 reported names — expressed as module constants rather than widget limits, so
no resource ceiling is in the operator's hands. The bounds charge work **attempted**, they are not
a wall-clock, peak-memory or exact-byte ceiling, and whichever one was reached is named.

**No number in this panel is its own.** A2's and A5's read-outs own every figure, each with its
unit, its exactness and the population it answers for; what the panel writes is labels, states,
refusals and words. A refused or limited pass publishes **no** count rather than a smaller one, no
bucket is summed, nothing unestablished is rendered as a zero, and no A4 observation is bound
beside a local record inventory — that would put two populations in one report.

Separate call graph from the A6 panel by contract: no helper carries the `_a6_` prefix (every such
name is pinned into A6's own ban tuple), A6 cannot reach this handler, and this handler reads
exactly three **pure, no-disk** A6 helpers — the startup-snapshot parser, the supersession latch
reader and the unambiguous-absolute-path gate — rather than keeping a second copy of a gate whose
equivalence to the resolver is already proved over a measured table.

**Outstanding, by owner decision, and named rather than buried.** *The location the last analysis
actually used* is **NOT DELIVERED** in this increment. `video_analysis` already produces the fact
and returns it per invocation; no part of the interface keeps it, so delivering it would mean the
**analysis/render handler retaining the value it already receives**, after which this read-out
would only read what that handler kept — the panel writes nothing itself and no render-path change
is part of this increment. The line therefore reads `NOT AVAILABLE, and OUTSTANDING`, and the
three-location-fact requirement is recorded as
`OWNER_ACCEPTED_DEFERRED_FOR_THIS_INCREMENT; THIRD_LOCATION_FACT_NOT_DELIVERED`.

Touched: `src/gui.py` (new constants, **eight** new `_f3_*` helpers plus the click handler — nine
new functions, of which eight carry the prefix — one accordion, one registration),
`tests/test_library_inventory_panel.py` (new).

#### Corrections applied after independent review (R2)

The R1 independent review of this candidate returned `CHANGES_REQUIRED` on five findings, all of
them about what the increment *claimed* plus two coverage gaps. No behaviour changed: the gate,
the comparison, the bounds, the call sites and the widget set are what they were, and the only
executable addition is two `lines.append` calls that emit new disclosure text.

* **The unqualified isolation sentence is gone** (above). It was false two ways, both reproduced:
  typing the shared folder into the media box enumerates it — one operator keystroke, no alias
  needed — and a configured shared *text* reaching the local cache's storage under a different
  name is not refused.
* **A repository-carried, opt-in runtime check now exists**: `tests/test_gradio_runtime_compat.py`.
  It skips unless `BEATSYNC_TEST_GRADIO=1`; opted in, an absent or mismatched `gradio==6.19.0` is
  a **failure, not a skip**. It censuses every `gr.*` call in `src/gui.py` against the real
  `inspect.signature`, and it builds `create_ui()` once in a child process with `LOCALAPPDATA`
  and `BEATSYNC_SHARED_CONFIG` redirected into a task-local directory. A build is **not** a
  live-server smoke and not user acceptance; nothing calls `.launch()` or binds a port.
* **Two proven test vacuities are fixed.** `test_e6` built a look-alike fixture, never used it as
  the local cache and ended in a tautology; it now configures the shared folder as a strict
  string prefix of the local cache path, in both realistic spellings, and asserts the pass runs
  once on the intended folder. A new `test_e13` covers the **typed** arm of the comparison, which
  had none. Each was measured RED under the matching mutation of the shipped source and GREEN
  with it restored byte-for-byte.
* **The mutation accounting is corrected.** The suite carries **ten** distinct mutators, all of
  them used, referenced **thirteen** times across **twelve** call sites, and they mutate
  **AST-extracted copies of function bodies, in memory**:
  `src/gui.py` is never written to and therefore never restored. The earlier "seven mutations …
  restored byte-identically" conflated this with a separate external file-mutation harness, whose
  results are distinct evidence.

#### Corrections applied after the second independent review (R3)

The R2 independent review of the remediated candidate closed F-2, F-3, F-4 and F-5 on its own
measurements and returned `CHANGES_REQUIRED` on two further findings, both of them about the claim
R1 had already ruled out. No behaviour changed: the AST delta of `src/gui.py` against the R2 head
is **zero executable function bodies**, and the only `src/gui.py` edit is inside one block comment.

* **A seventh location was carrying the sentence, and this record denied it (N-1).** The R2 sweep
  corrected the checkbox label, the panel info text, the `gui.py` block comment, two `gui.py`
  docstrings, the read-out and this file — but `tests/test_library_inventory_panel.py`'s own module
  docstring still stated, unchanged since the R1 head, that *this panel never reads, lists, counts,
  measures or resolves the shared folder*. That paragraph is now scoped the same way the rest of
  the increment is: the record half never **targets** the folder and compares **names**, the media
  half inspects whatever it is given, and the alias residual is named with its measured,
  unverified and unmeasured cases kept apart. Two universal statements that the surviving
  docstring had falsified — this file's "no claim … is made anywhere" and the `gui.py` comment's
  "is not written anywhere" — are corrected to say **asserted**, and both now name the one
  legitimate exception: a regression guard necessarily quotes the sentence it forbids.
* **The guard that was supposed to prevent this could not see the repository's own wording (N-2).**
  `test_e16` banned four literal substrings in four constants; the phrasing above differs from one
  of them by the single inserted word *measures*, and the review proved the blind spot was about
  the phrasing rather than the file by planting that exact sentence into `INFO_LIBRARY_INVENTORY`
  — an operator-facing constant the test guards — and watching `test_e16` still pass. The literal
  pins are kept, and a **structural** matcher is added beside them: a negation that directly
  governs a *list* of contact verbs, which catches the R1 wording, the `measures` variant, the
  passive form and the original pronoun-object form alike. It runs over a widened surface — every
  `F3_*`/`LABEL_LIBRARY_INVENTORY*`/`INFO_LIBRARY_INVENTORY` constant, the eight F-3 docstrings,
  the F-3 block comment **and this suite's own module docstring**, the surface whose absence let
  N-1 survive. Scoped statements and quoted counterexamples are exempt by construction, because a
  guard that forbade *"the record half never reads, lists, counts or resolves the configured
  folder itself"* or the media half's affirmative disclosure would make the honest text
  unsayable; `test_e16b` asserts exactly that, and `test_e16a` asserts every matcher can fire,
  from claims assembled at runtime so no banned literal sits in the file for a scanner to find.
  The extraction is deliberately scoped to the F-3 block: `gui.py` carries a **pre-existing**
  `main` comment about A6's unticked default-off report that a whole-file scan would flag.

Touched: `src/gui.py` (one block comment), `tests/test_library_inventory_panel.py` (module
docstring, `test_e16` strengthened, `test_e16a`/`test_e16b` added), `CHANGELOG-FORK.md`.

### Fixed — 2026-11-08 (the application did not start on the pinned Gradio)

**`gr.Textbox` has no `show_copy_button` parameter on `gradio==6.19.0`.** Gradio 6 replaced it
with `buttons`, so the keyword raises

```
TypeError: Textbox.__init__() got an unexpected keyword argument 'show_copy_button'
```

while `create_ui()` is building the interface — the whole application failed to start. Measured
against pristine `main` `2a7dcb01e0f1b247a4b8bd91033b799592aa8e89` (`src/gui.py` blob
`171ab573a9d6b06ecf9d47c1dff997583952b30b`) on the real library.

It went unnoticed because `gradio` cannot be imported on a bare interpreter, so every existing
assertion about that widget is an AST assertion about source text the real library rejects. The
intent — an operator can copy the read-out — is preserved by the replacement parameter rather
than dropped. Production is unaffected: it runs `e6a7c0cd255c527c83b651e43c893bfc98418943`, which
predates the widget.

**Pinned two ways, both of them now in the repository.** A bare-CPython AST assertion on keyword
names catches this one parameter returning; `tests/test_gradio_runtime_compat.py` — opt-in behind
`BEATSYNC_TEST_GRADIO=1` — catches the *class* of defect, because it checks every `gr.*` keyword
in the file against the real signature and builds `create_ui()` on the real library. The first
version of this entry claimed the second half while it existed only as a local verification step
outside the repository; that is corrected, and the check is committed and has been executed.
Measured on the pinned runtime: 571 `gr.*` calls, 1183 keywords validated against a signature, 43
accepted only by the runtime across six named `callee.keyword` pairs, nothing unknown and nothing
dynamic; pristine `main` fails the build with the `TypeError` above, this tree builds 544 blocks.

Touched: `src/gui.py` (one keyword, in the R14-A A6 read-out box),
`tests/test_gradio_runtime_compat.py` (new, opt-in).

### Fixed — 2026-11-08 (Short-Source Eligibility R1: a segment is only given a source that can fill it)

**The owner's render stopped with three failed clips, and the planner was the one at fault.** Clip 5
was allocated a 5.280-second frame-locked slot at 25 fps and handed `424.mp4`, a 5.133-second file:
132 output frames committed, 128 available, short by four frames (0.160 s). The extraction worker
refused it before FFmpeg ran — correctly — and `create_music_video` then refused to concatenate an
incomplete timeline, also correctly. Reproduced as pure data from the pinned source; **no decoded
frame count or rendered playback is claimed anywhere below.**

**Three things had to be true at once, and the middle one is the real defect.**

```
_adjusted_score      penalty only below 55% of the slot -> 5.133/5.280 = 97%, silent
                     and it reads candidate["duration"], the capped ANALYSIS WINDOW
_materialize_clip    max(source_duration, video_duration) inflates the shortfall away
create_clip_parallel refuses pre-extraction                                    <- correct
create_music_video   refuses to concatenate                                    <- correct
```

The planner was measuring the wrong quantity, not measuring it too leniently. `candidate["duration"]`
is the length of the Stage-5 analysis *window*, which Stage 5 caps; the length of the **file** was on
every candidate all along as `candidate["video_duration"]`, written from the same FFprobe duration the
worker later reads, and scoring never consulted it. Above the cap every candidate in any library reads
as short — so a "penalise short candidates harder" fix would refuse every render whose segments exceed
the cap, however long the real sources are. Just below it, a file barely longer than its own window
reads as unlimited, which is exactly `424.mp4`.

**Eligibility is now decided on the file, in output frames, at the real output rate.** `_source_frames`
converts `video_duration` to output frames and `_can_fill_segment` compares it against the slot —
`int(round(have * fps)) >= int(round(need * fps))`, mirroring `_materialize_clip`'s own `final_duration`
floor so the number compared is the number the plan records. No probe, no new import, no new score
penalty: `_adjusted_score` still has exactly nine `score -=` sites and the planner's module import set
is unchanged.

**The rate is the timeline's own rate, and there is no default.** `create_music_video` publishes the
`fps` that built the frame-aligned timeline onto the shared `beat_info` bus, and
`output_frame_rate` is its single reader — the same shape as `creative_profile`. Absent means *the
guarantee was not requested*, so every existing caller and test keeps today's behaviour exactly; a rate
that was supplied but is zero, negative, non-finite or unparseable **fails closed** with `ValueError`,
because output-frame eligibility against a rate that is not one would be a guarantee about nothing. The
rate travels on the bus rather than as a planner-call keyword because three suites pin that call's
keyword bundle by exact equality; `build_planned_clip_sequence` and `_choose_candidate` still gained the
optional `output_fps` parameter for direct callers.

**An ineligible candidate is denied the win, never the draw — and that distinction was measured, not
assumed.** A pre-filter that drops candidates before scoring changes which jitter each remaining
candidate receives in the legacy branch, and changes both the weight normalisation and
`select_index`'s single-eligible early return in the seeded branch. On a 48-segment synthetic matrix it
re-edited renders that were already fine: **30 of 46 (65.2 %)** eligible winners changed at seed 0, and
1–3 at seeds 381944 / 101 / 4242. So the legacy branch still draws `rng.random()` for **every**
candidate in the original order and only skips the comparison, and the seeded branch runs
`select_index` against the **unchanged** full score list, keeping that winner when it fits and
re-drawing from the **same** `rng` only when it does not. Measured across seeds 0 / 381944 / 101 / 4242
at 25 and 30 fps, two pool shapes, 768 segment decisions in total: **0 of 400** already-viable
segments changed winner, **368 of 368** physically impossible winners repaired, **0** short sources
leaked through.

**No eligible source is a refusal before any worker starts, never a silent fallback.**
`SegmentSourceCapacityError` names the segment (1-based and 0-based), the frames and seconds it needed,
the best capacity actually available and the shortfall, labels the figures as duration-derived
estimates, and says what to change. This matters because the alternative is worse than the bug:
dropping an unfillable segment makes the plan shorter than the timeline, which discards the plan
*whole* and sends the render to legacy random sampling — a path with no view of a source length at all.
A render with **no** visual candidate library still returns `[]` and falls back exactly as before; that
fallback remains duration-blind and is left so deliberately.

**Both existing guards are kept as the backstop.** `video_duration` can be stale, and
`ffmpeg_processing.get_video_duration` returns a 10.0-second fallback when its probe fails, so an
unmeasured length is treated as *unmeasured rather than short* — the planner declines to judge and the
worker, which actually probes the file, decides. R10's rule reused: an unmeasured count is never a
refusal. Nothing pads, loops, stretches, duplicates or truncates a source frame, no beat boundary
moves, and the frame-locked timeline, cancellation, render locking and the Source Input Gate are
untouched.

**Known and deliberately not fixed here.** `_materialize_clip` coerces `video_duration` with a bare
`float()`, so a record carrying a string, list or dict there raises during planning — true on pristine
`main`, a malformed-record defect rather than a capacity one, and pinned by a test so the finding
cannot be lost. The two other clips that failed in the field report were never characterised.

**One existing test was red at R1; R2 resolved it under its own authorization.** This paragraph
records both states, because the first one is the history and the second one is the current truth.

At R1, `tests/test_stage6_console_reporting.py::test_the_stage6_planner_is_unchanged_from_merged_main`
asserted `git diff 079e9b31 -- src/auto_mode/stage6_av_planner.py` is **empty**, freezing the planner
byte-identical. That guard was *appropriate for the older reporting-only change it shipped with*,
whose whole point was that it did not touch the planner — but it reddens for **any** planner edit, so
it was logically incompatible with this fix. Measured then on one variable: the node passed on
pristine `main` and failed on this branch. R1 was not authorized to touch that path, so it reported
the red node rather than widening into it.

**R2 then re-pointed the baseline with explicit owner authorization** to this branch's published
candidate commit `1828569ebe2a4f5b351e6c44b013e7df3dd56b1b` — a pinned historical Git object, not a
fabricated hash — and renamed the node
`test_the_stage6_planner_is_unchanged_from_the_approved_baseline`, because what it now asserts is
weaker and different: unchanged from the **approved** baseline, not unchanged since the merged main
the reporting-only change branched from. The node was not deleted, skipped, or weakened into an
unconditional pass, and any *further* planner change still reddens it. Measured on a disposable
worktree, never on the candidate source: **GREEN** with the planner unchanged, **RED** for a
behavioural mutation (`>=` → `>` in `_can_fill_segment`), and **RED** for a comment-only mutation —
which a byte freeze has to do, or "no unreviewed planner drift" reads stronger than it is.

**The corrected gate can SKIP, and a SKIP is not a PASS.** Its baseline is a commit on this branch,
so until that merges, a checkout holding only `main` — the installed production checkout, a fresh
clone, a reviewer who has not fetched the branch — cannot reach the object: the node skips there
instead of passing, and asserts nothing at all in that case. Once the baseline is an ordinary
ancestor of `main`, the gate runs everywhere again.

`src/auto_mode/stage6_av_planner.py`, `src/video_processor.py`,
`tests/test_short_source_eligibility.py` (new, 71 tests, synthetic and media-free),
`tests/test_stage6_console_reporting.py` (R2: the baseline re-point and rename described above).

### Added — 2026-11-01 (Video Review R13: the transfer is visible, truthful and single-flight)

**Pressing Confirm in Video Review used to start moving files with no acknowledgement at all.** Two
consequences the owner named in one sentence: a long transfer looked like a dead button, and an
impatient second click was a second submission. R13 makes the *existing* transfer observable and
single-flight. It adds no tab, no button, no second review surface, no second transfer engine, no
second naming policy, no subprocess and no background service.

**The handler is now a generator, because a function cannot say "working" and then work.**
`_clips_confirm_frames` is what `clips_confirm_btn` and `clips_proceed_btn` are wired to, and the
frame shape is the contract rather than a detail:

```
any refusal, and the sweep gate   ->  exactly ONE frame, and NO slot claimed
a real sort                       ->  Working, bounded progress, terminal
```

A spinner for an operation that moves nothing is the dead-button complaint inverted, so the gate
gets no Working frame and claims no slot — a gate the operator never answers must not leave the
page marked busy. `_on_clips_confirm` is kept as the collected form that drains to the last frame,
which is exactly the pre-R13 return value; seventeen existing assertions hold unchanged.

**Single-flight is a server-side test-and-set, in a new pure module.**
`src/beatsync_fork/transfer_guard.py` is stdlib-only — one `threading.Lock`, a bounded map of plain
records, no filesystem, no thread — so the admission rule is *executed* in tests rather than
asserted about. A disabled HTML button is a courtesy that does not survive a second browser tab, a
replayed event or any caller that never saw the UI, which is the same reasoning `_RENDER_LOCK`
already embodies for renders; and `if not busy: start()` is a check-then-act race that passes a
single-threaded test and fails a concurrent one.

The operation identity is written out rather than left implicit:

| Component | Exclusive? | Why |
|---|---|---|
| `owner` | **yes** | a duplicate submission is always a duplicate from the same owner |
| `root_key` | **yes, across owners** | two tabs have two owner keys and could otherwise sort one folder at once |
| `generation` | no | re-scanning must not entitle a second *concurrent* transfer |
| `signature` | no | diagnosis only |

`transfer_in_progress` and `folder_in_progress` are separate codes because they mean different
things to an operator: told "this page is already being sorted" about somebody else's session, they
would go looking for a press they never made. The lock is **never held across a file operation** —
one held across a batch of renames would block the `_clips_view` read the decision endpoint
performs on every classification, so a tile click would hang instead of being refused. Release and
progress are both **token-matched**, so a transfer finishing late cannot un-busy the page a newer
one is sorting. `concurrency_limit=None` is unchanged on both registrations and is load-bearing: a
lane of 1 would leave the duplicate press **queued** rather than refused, which is the measured
S2-A R3 trap and strictly worse than a refusal now.

**Progress is counted, never predicted.** `iter_sorted_clips` is `sort_decided_clips`' own body
yielding each `MoveOutcome` *after* its move has happened or been refused, so the numerator is
recorded fact — and `sort_decided_clips` is now a list of what it yields, with its signature and
return type untouched, so there is one engine and not two orderings. `moved` and `done` are both
shown rather than one standing in for the other, because a skipped clip is done and was not moved.
The report closes on **moved / skipped / failed / of total**, with a deliberate refusal
(`occupied`, `in_use`, `missing`, `changed`, `cross_volume`) kept apart from an unclassified
failure — collapsing them would make a healthy no-overwrite refusal read as a malfunction. There is
no rate, no percentage, no estimate and no time remaining, and `should_emit` reads **no clock**: a
throttle driven by elapsed seconds would make the frame sequence depend on how fast the disk is,
which is exactly the unverifiable progress this change replaces. `PROGRESS_FRAME_BUDGET = 50` caps
the frames and the **last outcome always emits**, so the closing figure is a measurement rather
than a rounded stride.

**A classification and a sort are mutually exclusive, and the first attempt at this was wrong.** A
transfer captures its decision snapshot before it moves anything, so a decision that lands outside
that snapshot would be honoured by the screen and ignored by the batch — the operator would watch a
clip they just marked Keep land in Discarded, with the durable record agreeing with neither.

The first version of this change read `_CLIPS_TRANSFERS.busy(...)` in `_clips_decide` and then
committed — the very check-then-act shape the admission rule above exists to remove. Independent
review (**F-1**) reproduced the consequence deterministically on the shipped handler, in both
directions: a classification that passed the read *before* a transfer was admitted still committed
*after* it, was answered `ok: True`, was durable, and was invisible to the batch, with **both halves
reporting success** — `PENDING→SELECTED` swept into Discarded and `SELECTED→REJECTED` moved into the
Media Library, each under a terminal frame reading `✅ Sorted all 3 clip(s).` Measured windows: a
confirm side of about 0.7 ms against a `_clips_decide` of about 5.6 ms, so the commit side dominates
and widens under journal contention. The exposure is a **misfiled, not a lost** clip: nothing is
deleted, nothing overwritten, and it is recoverable by moving it back.

**A post-admission snapshot re-read does not close it, which was measured rather than assumed.**
Against a probe carrying only that re-read, a classification suspended inside its own commit
re-read as *unchanged* and became durable immediately afterwards; the transfer moved the file by
the stale snapshot anyway. So the correction is two halves, and neither is sufficient alone:

| half | closes | mechanism |
|---|---|---|
| `TransferGuard.begin_decision` / `DecisionInFlight` | a decision **straddling** admission | one locked test-and-set, sharing `begin`'s lock and its two rules |
| the snapshot re-read under the reservation | a decision that **completed** between the snapshot and admission | `snapshot_of(identities) != snapshot` → refuse, moving nothing |

What that buys is a statable invariant rather than a narrower window: **once `begin` has returned a
reservation, no durable decision touching any identity on its page can be in flight and none can
start until it is released — whatever owner or root it arrives under**, so a snapshot taken after
admission is the batch's final truth. Neither call ever waits — both raise, and the caller turns
that into an explicit retry, because a conflict is a sub-10-millisecond coincidence between two
human-paced actions and a queue would add a blocking path to save nobody any time.

**The conflict unit is the clip, not the folder, and the first version of that was wrong too
(F-2).** The owner rule asks whose press it is and the folder rule asks which directory; neither
asks which *clips*. Two review sessions that scanned an **ancestor and a descendant** of one tree
have two owner keys and two different `root_key`s — and the same clip in both batches under the
same durable decision identity, because a decision is keyed on the file and not on the path it was
reached through. Independent review reproduced the consequence on the corrected F-1 tree: a
classification accepted from the child page was answered `ok: True`, was durable, and was ignored
by a sort already running on the parent page, which filed the clip by its older snapshot —
`accepted=True durable=REJECTED landed=library`, under a terminal frame reading
`✅ Sorted all 4 clip(s).` The exposure is again a **misfiled, not a lost** clip.

The correction is **one more rule inside the same atomic decision**, not a second mechanism: a
transfer reservation carries the bounded, frozen set of decision identities on its page, a decision
claim carries the one identity it may change, and `_conflicting_transfer` applies owner, then
folder, then **identity overlap** — all under the one existing lock, with `isdisjoint` so nothing is
allocated inside it. `begin` additionally compares the pending-decision map against its own page,
because a decision in flight holds no active record to be scanned. Three consequences beyond the
reported defect: two *transfers* over an overlapping batch are now excluded as well (both would
`os.rename` the same path); a root `realpath` cannot resolve still protects its clips, which the
folder rule could never do; and the refusal is its own code and sentence (`clip_in_progress`,
`CLIPS_TRANSFER_CLIP_BUSY_TEXT`) because the folders really are different and saying "this folder"
would send the operator to the wrong one. `gui._clips_transfer_busy_text` is now the only place a
code becomes a sentence, and `TransferGuard.conflict` is the advisory read both the screen and
`busy()` go through, so presentation cannot drift from the authority.

**Stated exactly, because the point of F-2 was an over-broad claim.** The protection is over
durable decision *identities*. A clip reachable under two **different** identities is not
detected — two hard links to one set of bytes are two identities, and that is not attempted. Path
aliases are a different thing and are covered: junctions, `..`, case and trailing separators
collapse to one `root_key` and one identity, measured against a real NTFS junction. And the rule is
identity overlap rather than a path-prefix test, so two nested folders whose pages share no clip
stay completely independent.

`_clips_decide` still answers `transfer_in_progress` through the existing `refuse(...)` helper, so
nothing is appended, no revision moves, and the already-authorized page is handed the server's own
record to resync from. Every reason is checked, because the second tab never saw a greyed-out tile.
The decision slot is released in a `finally` covering refusal, `StaleWrite`, a durability failure
and a defect — a slot that outlived its decision would refuse this owner's transfers until the app
restarted. Both claims are a window, not a latch: each ends with the operation that took it, and a
released transfer frees its clips in the same instant.

**The R11 interaction is decided, not left to chance.** A page can stop being current *while the
sort runs* — a newer scan, or the Raw Cutter's "Review these clips" retiring it through
`ScanCoordinator.invalidate`. The moves are **not** abandoned: the operator pressed Confirm on that
page, and aborting mid-batch for an unrelated navigation action would leave a partial sort for no
reason. But re-enumerating the retired root would hand the browser a page the server no longer
holds, reinstating the exact defect R11 closed. So the generation recorded at admission is read
again at the end, and the two branches are the two `_on_clips_scan` already has: still newest,
publish the next batch; superseded, repaint the **authoritative** page. That is the R5-P3 / F1 rule
applied to a transfer, which is why no second notion of "the current page" was introduced — a test
pins that the handler names `_CLIPS_SCANS.is_current` and reaches no other coordinator method.

**Unchanged, and deliberately so:** the two-step sweep confirmation and its single-use signature;
the sweep writing **no** durable decision; one same-volume no-overwrite `os.rename` with the refusal
enforced by the call itself; `os.replace` still never used; nothing deleted; a cross-volume request
still refused in words rather than degraded into a copy; `validate_roots` on every press against
the destinations carried on the view; `move_decided_clip` and `collision.py` not modified at all.
Single-flight is also what makes the named collision hazard unreachable — a second concurrent run
of one batch could otherwise take the next free suffix and leave `clip0000_01.mp4` beside
`clip0000.mp4`.

**64 new tests.** 21 execute the admission rule on a bare interpreter, including 24 real threads at
a barrier proving exactly one press is admitted, and the no-clock and no-filesystem guards are AST
checks rather than substring scans — the prose explaining each ban contains the banned token, and
this repository has tripped its own substring bans that way five times. 43 drive the real,
`ast`-extracted handler frame by frame against a real filesystem: Working-before-the-first-move
checked against the disk, every intermediate numerator checked against how many files had actually
gone, a duplicate press started from inside the first press's progress loop, two browser sessions on
one folder, a replayed event, a classification refused mid-sort with the durable record proven
untouched, an exception injected into the second of three moves, an abandoned generator, and both
R11 cases. Full suite **9349 passed, 9 skipped**.

**Two things recorded as open rather than claimed closed.** There is **no Cancel for a transfer**:
abandoning the Gradio event does stop the loop and release the slot, but that is a dropped frame and
not a cancel anybody pressed, and it must not be described as one. And the progress figure is
server-side text with no browser tick, so between two emitted frames the number on screen is stale
by up to one stride — never wrong, but not advancing either.

A documentation correction came with it: `.claude/rules/clips-preview.md`'s Confirm section still
said Confirm "moves nothing, and there is no code behind it that could". That was true of R5-P1 and
has been false since R5-UX V3 shipped sorting. It is corrected, with the P1 statement preserved as
history in the section that is actually scoped to P1.

### Added — 2026-11-01 (Raw Cutter R11: "Review these clips" hands over the finished job's own folder)

**The button that takes you from a finished cut to Video Review now hands over the directory that
job actually wrote, instead of the parent folder it sits in.** The navigation half shipped in R8 and
is unchanged — one button selects Media Library → Video Review, fills in the folder box, and
deliberately scans nothing. What was wrong was *which* folder arrived: the button read the
`cut_output` widget, because the Raw Cutter kept no run-directory state the way the Audio Cutter's
`audio_run_dir_state` does. An operator who had cut three times was handed all three, with
subfolders forced on. R8 recorded that as an accepted accuracy trade whose price was the Cut
handlers' positionally pinned return signatures; R11 pays that price.

A new session-scoped `cut_handoff_state` carries a plain dict of primitives:

```
{'directory': str, 'recursive': bool, 'clips': int, 'mode': 'single'|'batch', 'outcome': str}
```

`run_directory` for a single video, `batch_directory` for a batch — in both cases the directory the
job's own `prepare_*_directory` created, published by the handler that created it. It is never
inferred from a timestamp, reconstructed from the output-root text or parsed out of a status
message, and there is deliberately **no fallback** to the parent folder, the output root or the
working directory.

Four properties are structural rather than things a terminal path has to remember:

- **A job that published no clips offers nothing.** `cut_handoff.build()` answers `None` unless a
  directory was named *and* at least one clip reached disk, so a run that created its folder and
  then failed every clip cannot invite the operator to review an empty folder. `read()` re-applies
  the same gate to a record coming back out of session state, which is untrusted input on the way
  in — and rebuilds it, so a tampered `recursive` flag is corrected to the value its mode implies
  rather than honoured.
- **Counts are published clips, never planned ones.** A single run counts its own validated
  `on_complete` results; on a cancellation that is the callback's list, because the exception
  discards `export_segments`' return value. A batch carries `summarise(...).clips_written` out
  through the sink it already writes. `plan.count` and `clips_planned` are reachable from neither.
- **Starting a cut clears the previous job's record** — including a refused or crashed attempt, and
  including every running frame — so no job can be presented as the result of a different one.
- **The outcome is the same classification everything else uses.** For a batch it comes from
  `fork_cutter_batch`'s `TERMINAL_*` vocabulary, so the review prompt is a fourth rendering of the
  one classifier the headline, the manifest and the activity panel already share, never read off a
  status string.

Recursion follows the job's shape — off for a single video, on for a batch — rather than being
hardcoded on. A partial, cancelled or crashed job offers review only if clips exist, with wording
that says which happened: a stopped job is never described as finished, and a job with failures is
never described as clean. A crash does **not** discard clips already on disk, and a lost manifest
does not withhold review of clips that exist.

The button ships `interactive=False` and becomes available when a job has published clips. Pressing
it performs exactly one filesystem call, `os.path.isdir` — a single `stat`, not a walk — so a folder
moved or deleted since the cut is **reported** rather than repaired or silently replaced. Scan
Folder remains the operator's own action: nothing is scanned, probed, moved, renamed, deleted or
re-decided by the handoff.

| | Before | After |
|---|---|---|
| Folder handed over | `cut_output`, the parent | the job's own `run_directory` / `batch_directory` |
| Include subfolders | always on | off for single, on for batch |
| Available | always | once a job has published clips |
| After a failed or refused cut | still offers the previous job | cleared |
| Zero clips written | offers the folder | offers nothing |
| Editing the output box afterwards | redirects the finished job's review | cannot: the record is frozen at job end |

Implementation: a new stdlib-only `src/beatsync_fork/cut_handoff.py` owning the record and every
rule above; `_cut_handoff()` in `gui.py` returning the state and the button's availability as one
set, for the same reason `_cut_buttons` does; `_on_cut_run` widened 5 → 7 outputs and
`_on_cut_batch_run_ui` 6 → 8, both with the new pair inserted between the payload and the three
button states, because the button set is the tail of every emitted expression. `_on_cut_batch_run`
— the reviewed batch core — keeps its name, signature, body and 2-tuple arity; it gained two sink
writes at the one place that already knew the facts. No new tab, no second review engine, no
duplicate folder selector, no transfer mechanism and no new endpoint.

49 new tests across `tests/test_cut_handoff.py` and `tests/test_raw_cutter_batch.py`, including the
repository's **first executable harness for `_on_cut_run`**: the shipped handler run against a
synthesised exporter and a real temporary filesystem, so the handoff's behaviour on every terminal
path — success, partial, cancelled before and after the first clip, crashed before and after, and
three refusals — is measured rather than inferred from the syntax tree.

### Fixed — 2026-11-01 (Raw Cutter R11 / F-1: handing over a new folder retires the old review page)

**Pressing "Review these clips" no longer leaves the previous folder's clips one click from being
sorted.** The first R11 implementation wrote the folder box, the recursion flag, the two tab
selections and the report — and nothing else. Everything that makes a review page *actionable* is
derived from the server's per-owner page rather than from those widgets, so the grid, the counters,
Confirm and a sweep the operator had already armed all went on describing the folder they had just
navigated away from.

Measured on the candidate with real media, folder A scanned and kept, a finished job in folder B:

| After the handoff to B | Before | After |
|---|---|---|
| Pressing Confirm | sorted **A** — "✅ Sorted all 2 clip(s)" — into the Media Library | refused: "Nothing has been scanned on this page." |
| Pressing Proceed on a sweep armed on A | moved 1 of **A**'s clips to the Library and its 2 unmarked clips to Discarded | refused; all three of A's clips stayed put |
| Pressing Refresh | repainted **A**'s gallery, counts "Kept 2", Confirm available | the empty state, Confirm unavailable |
| A scan of A still in flight | republished A as the current page | cannot publish; A stays retired |
| The server's current page | still A, while every visible label said B | none, until the operator scans |

The correction is a new `ScanCoordinator.invalidate(owner)` — `begin()` + `discard()` collapsed into
**one locked step**, so there is no interval in which a stale page is still the newest — called by
the handoff before it repaints. The view is the authority, so Confirm, Proceed and the decision
endpoint refuse because the page is gone, **not** because a button went grey; the seven appended
outputs (grid, counters, Confirm, both halves of the sweep gate, its signature, its prompt) are
consequences of the retirement, and the empty state they carry is the one Refresh already renders,
so Refresh cannot resurrect the page either. `_on_cut_open_in_library` widened 5 → 12 outputs, with
all five original positions unchanged.

Nothing else changed. Durable decisions are untouched — the coordinator holds pages, not decisions,
so A's kept marks are still there when A is scanned again — retirement is per-owner, so a second
browser session keeps its own page, and a **refused** handoff retires nothing at all: both refusal
paths leave every review output exactly as it was, because a mis-press must not cost an operator
the page they were working on. The handoff still performs exactly one `os.path.isdir` and still
scans, probes, moves, renames and deletes nothing. 14 further tests in `tests/test_cut_handoff.py`.

### Fixed — 2026-11-01 (Clips Review and Audio Review: an unnamed review folder is refused, not guessed)

**Scan with nothing but quotation marks in the folder box no longer reviews the application's own
install directory.** The same defect PR #83 fixed in the Raw Cutter was still present in both review
surfaces, reached by a different shape of input. `discover_clips` and `discover_audio` tested
`folder.strip()` for emptiness and only *then* stripped the surrounding quotation marks, so text
that was nothing but quotes passed a test it would have failed one step later, arrived at
`os.path.abspath("")` — which returns the current working directory, the app's own folder — and was
enumerated as a perfectly ordinary review folder. That is what a Windows "Copy as path" paste leaves
behind once the path between the quotes has been deleted.

Measured on `ffb828a1`, with the process running in a stand-in install directory holding bundled demo
media and a finished render. Seven input shapes enumerated that directory in **both** functions:

| Folder text | Before | After |
|---|---|---|
| `""`, `"`, `""""` | 2 files, root = the application directory | refused, no root reported |
| `"   "`, `  "  "  `, `" "` | 2 files, root = the application directory | refused, no root reported |
| `%VAR%` for a variable set to `""` (quoted or not) | 2 files, root = the application directory | refused, no root reported |
| `""`, `"   "` (already-blank text, `None`, `7`) | already refused | refused, unchanged |
| absolute, quoted, padded, relative, `%VAR%`, `~` | resolved | resolved, unchanged |

The fix is `clips_review.normalize_folder_text`, applied **before** either function makes a path
absolute, so the emptiness test happens while there is still an empty value to see. Two orderings in
it are the whole correction and both are pinned by test: strip the quotation marks and *re-test*, and
expand environment variables and `~` inside the normalizer so the caller tests the **post-expansion**
value — which is why `%VAR%` for an empty variable is now refused too, a case the quote-only report
did not name. `str()` is deliberately not applied to a non-string, because `str(None)` becomes the
literal path component `None` and the operator is then told that a folder called `None` was not found.

`audio_review` calls the core's normalizer rather than defining a second one, the same way it already
shares the registry, the six authorization gates and the `Discovery` record with it — so a refusal
cannot be right on one tab and wrong on the other. Each function keeps its own existing refusal
wording ("Enter the folder that holds the clips." / "…the audio clips."), its deterministic
`input_manager.scan_folder` ordering and its media allowlist.

**Separately verified, and not defective:** the post-PR #83 Raw Cutter was re-measured against the
same `%VAR%`-expands-to-empty concern, through its real `discover_batch_sources` and
`resolve_batch_roots` rather than through its helper alone. All four quote-only and empty-variable
shapes refuse at both entry points, because PR #83's normalizer already expands before it returns and
both callers test the returned value. No Raw Cutter change was needed or made.

Nothing about media serving, authorization, file transfer, `ReviewStore`, the durable journal or the
sort/filing path is touched: the refusal happens before the scan, and a test asserts the normalizer
is reached only from discovery and is named nowhere in either media server, in `audio_library` or in
`collision`. A further structural test pins it as a text function — no `abspath`, no probe, no
listing, no move, no process.

### Fixed — 2026-11-01 (Raw Cutter: an unnamed Folder Batch folder is refused, not guessed)

**Start Batch with a blank folder field no longer cuts the application's own install directory.**
Found during R12 production acceptance: pressing Start Batch with nothing in the folder box did not
refuse. `resolve_batch_roots` validated only the *output* folder, so the input went straight to
`os.path.abspath("")`, which returns the current working directory — the app's own folder. It
recursed from there, discovered 25 videos (Gradio's bundled demo media plus a finished render) and
started cutting them; the operator cancelled after 11. Nothing was overwritten — output goes to the
chosen output folder — but the work was never asked for.

The fix is one shared normalizer applied **before** either path is made absolute, so the emptiness
test happens while there is still an empty value to see. It refuses a missing, blank,
whitespace-only or quote-only folder, and `str()` is no longer applied to a non-string — `str(None)`
became the literal path component `None`, and the operator was told a folder called `None` was not
found. Count Videos never had the bug, because it hands the typed text straight to discovery, whose
own check has always fired; the two entry points now agree. A refusal returns before the filesystem
scan, before the render mutex and before any batch directory or manifest exists.

Valid input is untouched and measured as such: absolute paths, legitimate relative paths, quoted
paths, `~` and `%VAR%` expansion, junction resolution and the output-inside-source nesting refusal
all behave identically before and after.

### Added — 2026-11-01 (FUN R12: Raw Cutter live Activity & Performance panel)

**When the Raw Cutter spends minutes on one file, the screen now says how long it has been
working.** R4-B already gave it a truthful progress bar, named phases and per-clip counts; what was
missing was a timing read-out, and it was missing worst exactly where it mattered. Measured in a
real browser against a 24-minute 1080p source: the server emitted **one** frame and then went
silent for the whole **9.95 s** scene-detection pass (`data-job-ms` stayed at 28 throughout), which
is precisely the window an operator reads as "hung".

A compact panel now sits directly below the existing bar, in **both** Single Video and Folder
Batch, reporting the current phase, a status indicator, total elapsed, current-phase elapsed, the
file, `Source N / Total` and `Clip X / Y` where they are known, FFmpeg activity, and the encoder.
During that same 9.95 s pass the displayed elapsed advanced **00:00 → 00:08** while the bar stayed
indeterminate (`data-pct="-1"`) — no number was invented, and no percentage, rate or completion
prediction was added anywhere.

- **No new component and no new progress system.** The panel is an HTML fragment appended inside
  the existing progress panel, so no handler's emitted arity and no `outputs` list changed, and
  omitting it leaves the pre-R12 panel byte-identical. `_on_cut_batch_run` keeps its name,
  signature, body and every reviewed terminal path.
- **No backend polling, no new endpoint, no background service.** One `setInterval` per page
  (`CUT_ACTIVITY_JS`, registered with `fn=None`) reads the panel's own `data-*` figures. It is
  anchored rather than incremented, so a Gradio re-render cannot restart the count, and a terminal
  panel is frozen by the server (`data-running="0"`) rather than by the browser's judgement.
- **Nothing is claimed that was not measured.** `Qwen: Not used in Raw Cutter` rather than a red
  *Offline* for a component this workflow never asks for; `GPU usage: Unavailable` rather than a
  sampled percentage, with the encoder named separately — `gui.py` keeps exactly two audited
  `subprocess.run` call sites. FFmpeg activity is stated per phase from what each step really runs.
- **A `Finalizing` phase was built, measured at 1 ms and removed**, because announcing it displaced
  the terminal panel's only useful phase figure.
- **Observational only.** Scene-detection thresholds, cut planning, FFmpeg arguments, output names
  and directories, batch manifests, both cancellation behaviours, job admission and the render
  mutex are untouched, and Analyze still never arms Cancel.

New: `src/beatsync_fork/raw_cutter_activity.py` (pure, clock-injected, stdlib-only) and
`tests/test_raw_cutter_activity.py`. Roadmap: R12 (this) and R13 (Video Review transfer overlay,
planned, deliberately not implemented here).

### Fixed — 2026-10-31 (FUN R10 A/V End Alignment: the timeline no longer plans past the audio)

**The published video could end up to two frames before its own music.** Found in the owner's real
3x render: the frame-locked timeline planned **20852** frames and the file carried **20850**, ending
at 834.000000s under an audio master of 834.063688s — a 63.7 ms gap, more than one frame interval at
25 fps.

**Not a Repeat Music defect, and no frames were lost in extraction.** `build_frame_aligned_cut_timeline`
derives its end from `seconds_to_frame_count`, which **rounds**, so music whose length is not a whole
number of output frames yields a timeline ending up to half a frame *past* the audio. Final assembly
muxes with `-shortest`, which then discards the overhang. Measured on the real render body, at both
1x and 3x:

| encoder | planned | published | discarded |
|---|---|---|---|
| `cpu` (libx264 `ultrafast`, no B-frames) | 501 / 1502 | 500 / 1501 | **1 frame** |
| `h264_nvenc` (B-frames, `has_b_frames=2`) | 501 / 1502 | 499 / 1500 | **2 frames** |

The owner's render was NVENC — the UI default — which is why it lost two. Extraction was exact
throughout: the same NVENC render on music that *is* a whole number of frames published 500 of 500,
so the FUN R10 Final Frame Fix's per-segment guarantee held and nothing under-delivered.

**Why no existing test or acceptance render caught it.** Every R10 fixture (`music_20s.wav`,
`music_4s.wav`, the 60 s control) is an exact multiple of the output frame interval at every profile
rate, so `round` landed exactly on the audio end and `-shortest` had nothing to discard; and every
profile render used the `cpu` path, which loses one frame rather than two. The condition needs music
that does not divide into frames **and** the default encoder. `media/music_overshoot.wav` —
the owner's own music trimmed to 961 019 samples (20.021229 s) — reproduces it at 20 s.

**The correction has two parts, because the clamp alone only moved the problem.** Stepping the
timeline's end back fixed the frame count but flipped the sign of the gap: `-shortest` then
undercut the *audio* instead, by an inconsistent 0, 1 or 2 PCM packets — 50.7 ms on a 60 s render and
**77.3 ms** on a 14-minute one. So the frame-locked plan is also passed to final assembly and becomes
an explicit output-side `-t`, which cuts both streams at exactly the planned position.

| | frames | video | audio | V−A |
|---|---|---|---|---|
| before, nvenc 3x | 1500 | 60.000000 | 60.063688 | −63.7 ms |
| clamp only, nvenc 3x | 1501 | 60.040000 | 59.989333 | +50.7 ms |
| clamp + `-t`, nvenc 3x | **1501** | **60.040000** | **60.040000** | **0.0 ms** |

Properties:

- **The published frames do not change on the path that was already correct.** The frame the clamp
  gives up is precisely the one `-shortest` was discarding, so a `cpu` render publishes the same
  count from the same segments; an NVENC render regains the extra frame it was losing.
- **`plan == published` at every rate and repeat count measured**, and at 25 fps — the owner's
  profile and the reported defect — video and audio durations are **equal**, across
  {cpu, nvenc} × {1x, 2x, 3x} and for both frame-aligned and non-aligned music.
- **Bounded to a single frame, and the clamp is inert when the audio is frame-aligned** — so every
  existing fixture, and the accepted 1x baseline, are untouched. Verified with the whole correction
  in place: the 1x control's **600** coded frame checksums are identical to the accepted R10 baseline
  and its audio PCM SHA-256 still matches `efec99d1…6465143` to the byte.
- **`-shortest` is kept**, no frame is padded or duplicated, no audio is resampled, re-timed or
  pitch-shifted, and the beat grid, Stage-5 analysis and cache identity are untouched.
- **`timeline_seconds` is a defaulted parameter placed before `lifecycle`**, which C3-R1A's seam
  contract pins last. `None` is the previous behaviour exactly.

**One residual, measured and deliberately not closed: ~36 ms at 720p30.** At 30 fps the assembled
segments' mp4 `stts` deltas are not uniformly 512 ticks, so the concatenated video's container
duration lands ~125 ticks (8 ms) *below* `frames / fps`. `-t` therefore sits above the real video end
and stops governing, `-shortest` governs instead, and its audio undercut reappears: 1801 of 1801
frames, but V−A = +35.7 ms (1.07 frames at 30 fps). 25 fps does not show it — the concat lands exactly
on the plan there. Dropping `-shortest` when a plan is supplied was measured and gives **−8.3 ms**,
but it removes the protection against a container that over-reports its audio duration (a CBR MP3
with no Xing header can be off by seconds, and the timeline is built from that same figure, so
truncating the video is the safer failure). That trade is an owner decision, not one to take inside
this fix.
- **No module-level name was added to the builder.** `tests/test_music_repeat.py` AST-extracts that
  function and executes it against a namespace holding only `np` and `seconds_to_frame_count`, so the
  tolerance is a literal and the clamp calls nothing — a test now pins that dependency set directly
  instead of an allowlist of unparsed call text.

Two test claims were **amended because measurement falsified them**, not because they were
inconvenient: `test_the_extended_timeline_quantises_without_accumulating_drift` asserted the timeline
ends exactly at `round(total * fps)` (its `cycle = 7.3` fixture is deliberately not frame-aligned, so
many of its thirty cases rounded past the audio), and `test_the_frame_locked_timeline_builder_is_untouched`
asserted the builder "gained nothing; it was already correct".

### Fixed — 2026-10-31 (FUN R10 Final Frame Fix: a segment asking for N frames gets N)

**A clip positioned flush against the end of its source lost its last frame.** Pre-existing, and
reproduced identically on pristine `main` (`b90c265f`) with its own extractor, so Repeat Music
neither caused it nor was required to expose it — a longer timeline simply draws more clips from the
same sources and so meets the flush-at-EOF case more often. The visible symptom was a 3x / 720p25
render measuring **1499 frames instead of 1500**.

**Cause, measured rather than inferred.** `src_b_1080p.mp4` is 30.000000 s at 30 fps (900 frames,
last PTS 29.966667). The plan asked for 29 output frames from `start=28.840000` for `1.160000` —
exactly the source's remaining content:

```
-ss 28.84 -t 1.16 -i src                      ->  34 source frames   (not 35)
  ... -vf trim,setpts                         ->  34
  ... -vf trim,setpts,fps=25                  ->  28   SHORT
-ss 27.84 -t 1.16 -i src   (1.0 s earlier)    ->  35 source frames
  ... -vf trim,setpts,fps=25                  ->  29   OK
```

So the `fps` filter is **innocent**: given 35 input frames it yields 29 every time. Accurate `-ss`
snaps the window start *forward* to the first frame at or after the seek point (28.840000 →
28.866667, frame 866), costing up to one source frame. Anywhere else in the file that is invisible,
because the window reaches 1/30 s further in and the 35th frame is there; at the end of the source
there is nothing past EOF to make it up with. A second, smaller contributor rides along: the start
is clamped with the *unquantised* duration while the extractor extends the window to
`frame_count / fps`, which at 30 fps is 1.166667 s — already 0.006667 s past the source end.

- `src/beatsync_fork/frame_lock.py` — **new, stdlib-only**: the whole contract as pure decisions.
  What the progress stream said (`frames_from_progress`, delegating the parse to `media_sample`'s
  hardened block-terminator semantics, so evidence comes from the last *completed* block alone),
  where to seek instead (`recovery_seek`), and how a shortfall is worded. `MAX_EXTRACTION_ATTEMPTS`
  is 2 — one planned window, at most one corrected one.
- `src/ffmpeg_processing.py` — `extract_clip_segment_ffmpeg_detailed` appends `-progress pipe:1`
  (free: both runner paths already captured stdout, the output goes to a file, and stderr — the
  failure summariser's input — is untouched), verifies the written count, and on a measured
  shortfall takes **one** corrected re-seek anchored on the end of the source with one *source*
  frame of lead-in. `-vframes` still bounds the output, so a corrected window can never come back
  long. A shortfall that survives returns `(False, reason)`, becoming an ordinary clip failure that
  `create_music_video` already refuses the render on. `_probe_output_frame_count` is the
  independent second reading — `stream=nb_frames`, header only, **no decode** — consulted only when
  a clip is already suspect, so the happy path costs nothing. `extract_prores_segment_random`
  carried the identical defect and the identical insufficient acceptance test (`returncode == 0`
  plus a non-empty file); it now verifies each attempt and gets the same single re-seek.
- `src/video_processor.py` — `create_clip_parallel` refuses a source too short for its planned
  segment instead of quietly shortening it. Both branches clamp the read to the source's real
  duration, which also shrank the *segment*, since the extractor derives its frame count from the
  duration handed to it. Arithmetic only — no probe, no subprocess, no loop, because that body is
  executed against a hand-built namespace by three suites.
- `tests/test_frame_lock.py` — **new**: the pure contract; the real extractor and worker bodies
  AST-extracted and executed over a recording runner (exact/short/long/unmeasured, the single
  confirmation probe, the attempt bound, cancellation from *both* attempts, the lifecycle reaching
  the retry); and an opt-in real-FFmpeg tier that re-measures the reported case, mid-file controls,
  flush-at-EOF, a too-short source, four source/output rate pairs, 29.97 fps, both fixed output
  profiles, consecutive segments and source immutability.

**The repeated-frame answer was rejected.** A real frame *can* be decoded here, so holding or
duplicating the last one would make a frame-exact timeline out of content the source never
contained. The correction moves the window; every frame in the result is a decoded source frame.

**Deliberately NOT refused: an unmeasured count.** If neither the progress stream nor the container
header yields a number, the segment keeps its historical behaviour. Refusing on absent evidence
would fail renders that are fine, which is worse than the defect.

**1x compatibility is exact, not approximate.** The 1x ordinary render's 600 coded frame checksums
are identical to both the accepted R10 baseline and pristine `main`, and its audio PCM SHA-256
matches to the byte — no clip in it sits flush against EOF, so no re-seek fires. **Measured after
the fix:** 3x / 720p25 = **1500** frames / 60.000000 s (was 1499 / 59.960000), 3x / 720p30 = 1800,
2x / 720p25 = 1000, 1x / 720p25 = 500 — every one exact, with audio and video durations equal.
Per-clip accounting over 1x / 3x / 5x timelines reports *every* clip producing exactly the frames
the timeline asked for.

**No cache change.** `CACHE_CONTRACT_VERSION` stays `stage5_cache_v3`, `ANALYSIS_VERSION` stays
`auto_av_analysis_v8_llama_vulkan_batched`, and the correction reaches no musical timeline, no
creative planner and no Stage-5 identity.

**Still open, measured and deliberately not changed here.** `stage6_av_planner` floors
`final_duration` at 0.05 s, so a 1-frame slot (0.033 s at 30 fps) is handed to the extractor as
0.05 s and extracted as **2** frames. The extractor is exact for what it was asked, the surplus is
absorbed by final assembly's `-shortest` (all four renders above are exact), and correcting the
floor would change content in renders that are currently correct — so it is recorded as a separate
item rather than folded into this fix.

### Added — 2026-10-31 (FUN R10: Repeat Music 1x-30x)

Play the selected song up to thirty times and render a full-length music video whose later
repetitions contain **newly planned shots**. Concatenating repeated copies of one render is
explicitly not the feature.

- `src/beatsync_fork/music_repeat.py` — **new, stdlib-only**: the 1..30 control and its
  `normalize_repeat` type boundary (mirroring `creative.normalize_control`), the repeated geometry,
  the pre-render `00:20 x 5 = 01:40` read-out with its long-render / temporary-disk warning, and
  the whole timeline extension. Its one sibling import is `audio_mix.format_clock`, so there is a
  single clock formatter rather than two that can disagree.
- `src/music_repeater.py` — **new, runtime**: one FFmpeg decode of the first audio stream to
  `pcm_s24le` / 48 kHz / stereo, a concat-demuxer stream copy of that exact byte run `N` times, and
  a duration verification against `N x cycle` that **fails the render** rather than letting a
  mis-sized master shift every later cut. `-stream_loop` was rejected: it loops the compressed
  *input*, so the decoder's delay/padding handling becomes part of the result. Its own small
  cancellable runner, its own `MusicRepeatError` (deliberately not an `AudioMixError`), and scratch
  that lives in `session_dir` and is discarded on success, failure and cancellation alike.
- `src/gui.py` — a `gr.Slider` (1-30, step 1, default 1) directly below the Audio File control plus
  a live Markdown estimate; one `.change` handler writing only that read-out, registered on both the
  slider and the audio input. `repeat_music` is appended **last** to both render click lists and to
  all three handler signatures, so no pre-existing positional index moved. Normalised once at the
  render boundary. **Every statement the feature adds to `_process_video_impl` sits behind a repeat
  guard**, so a 1x render resolves neither new module — a test walks the real AST and asserts it.
- `src/video_processor.py` — `--repeat-music`, with the six creative flags' no-`type=` discipline.
  It refuses to combine with `-s`/`-e`: trimming the analysis window and repeating it have two
  incompatible readings, and `create_music_video` would re-apply the window to the repeated master.
  `main()`'s unchanged tail moved verbatim into `_main_render` so the master's lifetime can be a
  `try/finally` around it. `create_music_video` itself is **untouched** by this feature.
- `src/ui_content.py` — `LABEL_REPEAT_MUSIC`, `INFO_REPEAT_MUSIC` and the read-out's empty state.
- `tests/test_music_repeat.py` — **new**: the control boundary, 30x geometry exactness, the tiling
  rules, the extended bus against the **real** `smart_mix.project_structure` and
  `audio_mix.project_sections` / `plan_voice_placements`, the **real** frame-locked timeline over
  1/2/3/5/30 cycles at three frame rates, the **real** Stage 6 planner proving later cycles differ,
  the runtime argv builders, and the GUI/CLI wiring contracts.

**1x is verified content-identical to pristine `main`** (`b90c265f`, a clone, the same interpreter,
a hash-identical FFmpeg, the identical argv): one `framemd5` digest, one audio PCM hash, and an
empty diff over 83 normalised pipeline-fact lines. The container hash differs, and a same-code
control shows why — Matroska writes a random SegmentUID, so two runs of pristine `main` differ too.

**Measured:** 2x / 3x / 5x produce exactly 1200 / 1800 / 3000 frames and 40 / 60 / 100 s at 30 fps;
30x of a 4 s fixture produces 3600 frames and 120.000000 s with peak memory 482 MB against 475 MB at
1x. The three cycles of a 3x master are byte-identical PCM. Over a 3x timeline the real planner
changes 10 of 11 and 11 of 11 cuts against cycle 0, deterministically.

**No cache change whatsoever.** `CACHE_CONTRACT_VERSION` stays `stage5_cache_v3`, `ANALYSIS_VERSION`
stays `auto_av_analysis_v8_llama_vulkan_batched`, no payload gained a field, and the repeat count
does not exist as a value in the render body until after Stage 5 has returned.

### Changed — 2026-10-29 (Stage-5 Cancel: Cancel actually interrupts video analysis)

**This supersedes C3-R1A's `BOUNDARY_ONLY_CANCEL` contract for Stage 5**, after a real owner
incident: an entire video library was selected by accident against a cold cache, Cancel was
pressed, and Stage 5 kept working for about an hour because the only boundaries were *before* and
*after* the whole `analyze_video_sources` call. The original argument — one Stage-5 call can hold
GPU minutes, so killing it mid-inference abandons a model process and discards paid-for work —
turned out to argue for stopping it *properly*.

- `src/video_analysis.py` — gains an optional trailing `lifecycle=None` on `analyze_video_sources`,
  `_analyze_single_video`, `_measure_windows`, `_read_ordered_frames` and the Qwen seams, matching
  the position every other C3-R1A seam uses. `None` is byte-for-byte today's behaviour. Checks
  fire during the cache-identity phase, the record scan, between sources, every 32 decoded frames
  and every 16 scored windows. Six `except RenderCancelled` clauses sit ahead of broad handlers
  whose recovery paths would otherwise have continued the run — most importantly the parallel
  block's serial retry, which would have re-run the cancelled source once per remaining source.
- `src/auto_mode/__init__.py` — passes the token into Stage 5, and names `RenderCancelled` **first**
  in the Stage-5 `except Exception`. Without that clause a cancellation became "video analysis
  failed" and the render continued into Stage 6 on fallback sampling, producing a video from random
  clips for someone who had just pressed Cancel.
- `src/ffmpeg_processing.py` — `detect_video_scene_changes` gains the same optional `lifecycle`, so
  the FFmpeg pass that decodes the whole source file is cancellable mid-child.
- `src/beatsync_fork/qwen_progress.py` — `stream_worker_process` takes an optional zero-argument
  **cancel predicate** (never a lifecycle object; this module is stdlib-only by rule) and, on
  cancellation, terminates the invocation's own **process tree** so the worker's `llama-server`
  grandchild does not survive. New `terminate_process_tree(pid)`: containment is the pid argument,
  not a filter. Timeout behaviour, orphan included, is deliberately unchanged.
- `src/beatsync_fork/render_worker.py` — `RenderCancelled` gains an optional structured `phase`,
  and the one value `PHASE_VIDEO_ANALYSIS`, so the status panel can say **"Render cancelled during
  video analysis"** without parsing a message. It names a phase, never an outcome.
- `src/gui.py`, `src/ui_content.py` — the new status wording, and a correction: the Cancel copy
  used to promise that "an AI scene-analysis step finishes its current call first", which was true
  of the old design and is now false.

Measured in an isolated playtest on real media: **0.016 s** when the Stop landed inside frame
decode, **0.037 s** between sources, **0.451 s** on the 7-worker parallel path, **0.204 s** during
a stand-in Qwen worker (whose grandchild was confirmed gone). A cancelled cold run kept 16 of 48
records; the next run reported exactly 16 cache hits and the survivors were byte-identical.
Cancellation adds **no cache write path and no delete path**, and the completion rule is unchanged.

### Added — 2026-10-29 (Shared Analysis Cache: one Stage-5 cache across BeatSync versions)

The Stage-5 cache directory was derived from `logger.ROOT_DIR`, so every checkout kept its own and
a new playtest started cold against a library production had already analysed.

**A location change, never a migration.** Stage-5 identity never contained the directory, so a
record written by one installation was always lookupable by another under the identical filename.
`CACHE_CONTRACT_VERSION` and `ANALYSIS_VERSION` are untouched and no record was invalidated.

- `src/beatsync_fork/analysis_cache.py` — new, stdlib-only: the per-user configuration at
  `%LOCALAPPDATA%\BeatSync\shared-config.json` (**outside every checkout**, which is the feature)
  with a mandatory `BEATSYNC_SHARED_CONFIG` test override; the per-invocation `resolve_location`,
  whose parent-must-exist rule separates "a new folder on a live disk → create it" from "the drive
  is unplugged → report it and use the local cache"; the record-filename *shape* test; a flat
  `measure`; and an additive `import_records` whose no-replace guarantee is an `O_CREAT | O_EXCL`
  create. It computes **no cache identity** and **deletes nothing**.
- `src/video_analysis.py` — `resolve_cache_location()` resolves once per invocation and both
  Stage-5 entry points thread the directory into `_cache_path`. `_video_signature` does not receive
  it. The retained Qwen worker request/response JSON stays local. A new pre-flight line reports
  total sources, cached, needing analysis, whether AI is on, and the resolved folder — the five
  facts that make an accidentally cold library obvious before the expensive part starts.
- `src/gui.py`, `src/ui_content.py` — Settings → **Video analysis cache**: folder + native Browse,
  a switch, Check, Save, the reuse limitations stated plainly, and a one-time **Import existing
  cache**. Cache Management now acts on the resolved folder and warns, by name, that a shared cache
  is read by other installations before it is cleared.

Measured across two app roots sharing one folder: the first analysed 8 sources cold in 3.243 s; a
different root, in a fresh process, reported **8/8 cache hits in 0.053 s**. Import against the real
production cache copied 2,086 current-generation records, skipped 3,985 older-generation ones and
920 worker files, failed 0 — and production came out byte-identical.

### Added — 2026-10-17 (Raw Cutter Batch V1: a whole folder, one press)

A second input mode inside the existing **✂️ Raw Cutter** tab — not a fifth tab. **Single Video**
keeps the V1 workflow unchanged (Analyze / Preview, then Cut Video, with the staleness gate);
**Folder Batch** processes an entire directory automatically, with no per-file preview and no
confirmation step. One Start Batch press does the whole folder.

The product decision behind it: process many sources into usable clips with minimal operator
interaction — *detect what we can, cut what we can, skip short unusable shots, and keep going*. A
missed gradual transition is an accepted limitation, not a reason to block the batch.

It adds **no second planner and no new detection**. `probe_source`, `detect_scenes`,
`plan_segments` and `export_segments` are the V1 functions, called unchanged once per source;
sensitivity mapping, the quality-first shot policy, the skip rules, NVENC/CPU selection, Remove
Audio and the staged no-replace publication are all untouched. What is new is bookkeeping.

- `src/beatsync_fork/raw_cutter_batch.py` — new, pure, stdlib-only: the nine-outcome vocabulary,
  the collision-safe output layout, the totals, the manifest payload and every line of report text.
  Reads no clock, touches no file, starts no process.
- `src/raw_cutter_export.py` — batch discovery (reusing `input_manager.scan_folder` with
  `detect_duplicates=False`, so a folder of multi-gigabyte footage pays no fingerprinting cost),
  junction-resolving root containment, the batch and per-source directory creation, and the
  manifest write.
- `src/gui.py` — the mode selector, the batch controls, the sequential loop, phase-level progress
  and the batch Cancel. The execution settings are **shared** with Single Video mode, so there is
  one sensitivity, minimum, maximum, Remove Audio and output folder on the screen, not two.

Safety properties, each tested:

- **One mutex acquisition for the whole batch.** It reuses the existing process-global
  `_RENDER_LOCK` as a sixth call site, so a batch and a music-video render can never run together.
  Acquiring per source would deadlock on the second file — the lock is non-reentrant on purpose.
- **One broken source never ends the batch.** Unreadable, detection-failed, planning-refused and
  no-usable-shots sources are recorded and the next source starts. A partially exported source is
  reported as PARTIAL and never as complete.
- **Nothing is ever overwritten.** One `RawCutter_Batch_<timestamp>` folder per run with
  `exist_ok=False`, a separate folder per source mirroring the input structure, and uniqueness
  decided across the whole frozen input list — so `cameraA/video01.mp4` and `cameraB/video01.mp4`
  cannot collide even though their clips share filenames.
- **An output root inside the source tree is refused**, with both roots resolved through junctions
  first, so a batch cannot re-ingest the clips it just wrote.
- **Cancel stops at the next safe boundary**, starts no further source, keeps every finished clip,
  deletes no output folder, and reports which sources were completed, partial and never attempted.
- **`batch_manifest.json`** carries one record per *discovered* source — including the ones a
  cancellation meant were never opened — and is written from the `finally`, so it survives a
  failure or a stop.

Source files are opened read-only and never modified. No render, Qwen, Stage-5 cache or
output-promotion behaviour changes.

### Added — 2026-10-16 (Raw Cutter V1: pull the usable shots out of one long video)

A fourth top-level tab, **✂️ Raw Cutter**, between Creative Studio and Advanced Tools. It takes one
long source video, finds the cuts that are already in it, and writes the usable shots out as
separate files — footage prep for *before* anything enters the media library.

It is deliberately a tool *beside* the render pipeline, not a branch of it. It needs **no audio
track, no confirmed source set, no prepared Stage-5 library and no render**, and it reaches none of
them: a structural test walks all three handlers and fails on any mention of `process_video*`,
`analyze_beats_auto`, `create_music_video`, the promotion helpers, `resolve_for_render`,
`RenderLifecycle`, the Stage-5 cache identity constants or any creative-state module.

```
Source video      one absolute path, read in place -- nothing is uploaded or copied
                  mp4 · mkv · mov · m4v · avi · webm
Output folder     each run gets its own fresh <stem>_raw_parts_<timestamp>\ subfolder
Sensitivity       0-100, default 50   (50 IS the detector's existing 0.27 threshold)
Minimum length    seconds, default 5    the shortest shot worth keeping
Maximum length    seconds, default 300  the longest single clip to write
Remove audio      default ON, and it removes the STREAM (`-an`), not just the signal
```

**Quality first, not coverage first.** The Raw Cutter curates footage; it is not an archive tool.
A **shot** — the continuous interval between two confirmed scene changes — is the unit of the whole
policy:

* A shot shorter than the minimum is **skipped entirely**. Nothing is ever merged across a scene
  change to reach the minimum, because that produces a clip that cuts in the middle, which is the
  one thing nobody wants in a source library.
* A shot longer than the maximum is divided **inside itself**, so every piece still comes from one
  continuous take and the division costs nothing in continuity.
* **Gaps between exported clips are intended output**, not a defect. The report says how much was
  skipped and why.
* A plan with **zero** clips is a legitimate analysis result about footage with nothing worth
  keeping. It is not an error — and Cut Video declines it rather than writing something unusable.

Worked examples, which are also the regression tests: a 14 s source cut at 10 s exports `[0,10]`
and skips the 4 s tail (**not** 7+7 across the cut); a 32 s source cut at 30 s exports `[0,30]` and
skips 2 s; one continuous 14 s take at max 10 s becomes `[0,7]` and `[7,14]`; a lone 4 s shot
exports nothing and says so.

The invariants that replace complete coverage, all enforced in production rather than only under
test: **no exported clip ever spans a confirmed scene change** (structural — clips are built inside
one shot), **every exported clip satisfies both bounds** (there is no "flagged short" escape
hatch), clips stay inside the source and never overlap, and the plan is deterministic.

**Detection failure is not zero cuts.** `ffmpeg_processing.detect_video_scene_changes` returns `[]`
for both, which is right for Stage 5 and a lie here — it would present a failed detector as one
giant time-split clip and call it the footage's own structure. `raw_cutter_export.detect_scenes` is
a separate small wrapper around the same FFmpeg invocation that reports `succeeded` explicitly.

**Two actions, and cutting never starts by itself.** *Analyze / Preview* probes, detects and plans,
then shows the source details, a kept/skipped summary and a per-shot table — it writes nothing.
*Cut Video* re-probes the live file and recomputes the plan signature from the live widgets,
refusing a plan that no longer matches. `Remove Audio` is deliberately **not** in that signature: it
changes how a clip is exported, never where it begins or ends.

**Export safety.** Argument lists, never shell strings. FFmpeg writes to a **task-owned staging
file** carrying a per-attempt token, and only a validated staging file is published by a single
same-directory `os.rename` — which on Windows raises `FileExistsError` rather than replacing, so
the collision check and the move are one indivisible step and a second run can never destroy the
first's output. **The destination is never deleted on any path**; the only thing ever removed is
our own staging artifact. No `-vf`/`-s`/`-r`, so resolution, aspect ratio and frame rate are the
source's. H.264 MP4 via NVENC when available, `libx264` otherwise.

Cancellation is cooperative, observed between clips, and the completed count is accumulated through
a callback — `export_segments` raises on a stop and an exception discards its return value, so the
report would otherwise claim nothing had been written after several clips were already on disk.

**Concurrency reuses the one existing mutex.** The Raw Cutter is the **fifth** `_RENDER_LOCK`
acquirer and the **fourth** named holder, joining renders, Verify Sources and Sample Decode.
Cutting re-encodes a long source against the same drive a render extracts clips from, and D0 traced
clip-extraction timeouts to exactly that contention. One non-blocking acquire gives both directions
— a cut refuses during a render, and the render path already refuses while the lock is held without
caring who holds it — and **no render code changed**. The alternative, a private cutter lock plus
`if not _RENDER_LOCK.locked()`, is the check-then-act race this repository bans outright.

**Transition (Edge Cleaner) trimming is DEFERRED, and the measurement is recorded** in
`docs/claude/raw-cutter-edge-cleaner.md`. FFmpeg's `scene` score was measured against four
synthetic fixtures and is structurally the wrong signal: a 2-second cross-dissolve peaks at `0.140`
while ordinary camera motion with no edit at all reaches `0.045` and peaks at `0.061`, so no
threshold separates them — and because `scene` compares *adjacent* frames, a longer (better)
dissolve scores *lower*, which is backwards. No speculative detector was shipped, and no dormant
scaffolding was left behind. The document carries a concrete long-baseline proposal for V2 and
states the honest limitation: an edge-only pass can never find a dissolve in the middle of an
interval the first detector missed.

Fast keyframe-aligned stream copy was deferred for the same reason — it is only honest if the
report says which clips moved to a keyframe and by how much. Every clip is re-encoded and
frame-accurate.

Tested on synthetic fixtures through the real FFmpeg binary: the four worked examples end to end,
hard cuts detected, short shots skipped rather than merged, long takes divided internally, `-an`
verified to leave **no audio stream in the container**, every exported clip probed as playable, the
original byte-identical afterwards, collisions refused without overwriting, **a foreign file at the
destination surviving a failed export**, no staging artifact left behind on success or failure, and
cancellation reporting exactly the clips that reached disk.

### Changed — 2026-10-16 (GUI Refresh Phase A: three tabs)

The whole app was one scrolling column with six collapsed accordions. Create Music Video sat far
below the fold, and the two newest features — Random Freestyle and the Stage-6 shot diagnostics —
were among the easiest things in the interface to miss. The interface is now three tabs:

```
⚡ Quick Render     everything one ordinary render needs      3:2 against the video preview
🎨 Creative Studio  AI Director · Variation Seed · the six Creative Controls · Freestyle · Variant Lab
🔧 Advanced Tools   Audio Layers · Smart Mix · Media Library Preparation
```

**This is a pure re-parenting.** Every component definition, keyword argument and event
registration moved verbatim inside new `with` blocks; only the enclosing containers and the
indentation changed. No handler was rewritten, no positional `inputs` list reordered, and no
execution setting was duplicated — there is still exactly one widget per control, which
`tests/test_gui_tabs.py` asserts for every widget the refresh moved. A widget's tab has no bearing
on which handler reads it, so the Creative Preset can sit on Quick Render and still write the six
sliders in Creative Studio through its existing, unchanged `.input()` graph.

**AI Director and Freestyle are no longer collapsed.** That was the actual complaint: they looked
like options you could overlook. Variant Lab, Audio Layers, Smart Mix and Media Library Preparation
stay collapsed — they are long, occasional configuration rather than entry points, and each one's
collapsed state is independently pinned by its own subsystem suite.

**Quick Render's controls sit in two sub-columns, and that was measured rather than styled.**
Stacked in one column the tab ran to 1980 px and put Create Music Video at y=1714. The audio picker
and the Video Source group alone account for 877 px of that, so tightening the settings could never
have recovered it. Side by side: 1481 px, button at y=1032. Still not above a 1000 px fold — that
is stated rather than glossed — but the whole render workflow is now one short scroll instead of
being buried under six accordions.

**New: an "Active optional settings" read-out on Quick Render**, so arming something in another tab
is visible from the render screen. It is deliberately a read-out and not a settings authority: it
writes nothing, no render path reads it, it stores no state, and it is recomputed from the live
widgets every time the tab is selected, so it cannot go stale. It is bound to the tab's own
`.select()` rather than to `.change()` on a dozen widgets — the six creative sliders carry exactly
one `.input()` registration each by pinned contract, and the Freestyle widgets write only their own
summary, so feeding a cosmetic read-out from them would add a second binding to widgets whose
single binding *is* the contract. It does not echo the Creative Preset, whose radio is on the same
screen.

Verified in a real browser at 1500×1000 against an isolated runtime (no production media, cache or
output directories): all three tabs render and switch, zero console errors, AI Director open on
arrival while the four bulky blocks stay collapsed, and arming Freestyle in Creative Studio then
returning to Quick Render is correctly reported on the read-out.

### Fixed — 2026-10-16 (GUI Refresh A / R1: the read-out told three small lies)

The "Active optional settings" box answered two questions itself that belong to the subsystems that
own them, and got both wrong in the same direction — claiming a render would be changed when it
would not:

* **Freestyle ON with every section on `Base`.** The checkbox was the whole test. But `Base` means
  "inherit the live global value", so the declaration has no overrides, `is_active()` is False and
  the renderer takes the ordinary global path. The gate was never the checkbox; it is
  `enabled AND overrides` — the single question Stage 4 and Stage 6 both ask. The read-out now asks
  the real declaration, through the **V2** builder, so ten `Random` sections are not misread as ten
  `Base` ones.
* **Smart Mix with a folder and roles but Amount 0.** Amount was ignored entirely. Amount 0 is a
  hard off-branch however many roles are ticked, which is exactly what `SmartMixConfig` says, so the
  verdict now comes from `smart_mix.plans_anything_from(...)` — a new total helper that answers the
  question through the real record. `gui.py` deliberately does **not** construct a `SmartMixConfig`
  of its own: a seam test pins exactly one construction from widget values in that file, because two
  places collapsing widgets into a config is two chances to disagree about what the widgets mean.

The third was staleness rather than a wrong answer, and the fix was to **delete a line**. The
read-out refreshes on tab selection, so anything the *Quick Render tab itself* can change could
leave it showing an old assessment — and exactly one thing could: the Creative Preset, which writes
all six sliders. It fed the "Creative Controls away from neutral" line.

That line was also redundant, and provably so: `PRESETS["Balanced"]` is six 50s — `DEFAULT_CONTROL`
six times — and `matching_preset` recomputes the selector from the live sliders on every write. So
"some control is off neutral" is *exactly* "the selector does not read Balanced", and that selector
sits on the same tab, permanently correct. Removing the line loses no information and closes the
hole at its source.

The alternative, a second `creative_preset` registration to refresh the line, was implemented and
then rejected: rebuilding the whole string needs `sfx_folder`, `sfx_roles` and `sfx_amount` wired
into a `creative_preset` event, which one seam test forbids outright, and it would have taken the
selector to two registrations against a pin that exists to keep it at one. A fix that has to relax
two guards in order to restate a value already on screen is the wrong fix. Both guards remain
un-relaxed, and a test now pins that the selector still carries exactly one handler.

Everything the read-out still reports lives in another tab, so the `.select()` that fires on the way
back keeps all of it current — it cannot be stale about anything it says. No new binding was added
to any slider, no feedback loop is possible (it writes one read-only textbox that triggers nothing),
and it remains informational with no execution authority.

Verified by executing the real handler body against the real fork modules — not by asserting widgets
exist, since all three failures had perfectly good structure and a wrong answer — plus a browser
check: the default screen reports nothing active, and arming Freestyle with its ten `Random`
defaults reports ten edited section types, with zero console errors.

### Added — 2026-10-16 (Random Freestyle V2: a sixth section style that generates)

Freestyle V1 asked the user to assign one of four named presets to each of ten section types by
hand, and shipped with every dropdown on `Base`. V2 adds a sixth choice and makes it the default:

```
Base                 inherit the live global control            (V1, unchanged)
Balanced / Cinematic / Dynamic / High Energy
                     the four named recipes                     (V1, unchanged)
Random               GENERATE this section's five numbers        <- V2, now the default
```

**`Random` is a seeded generator, not a model.** It runs no inference, loads no weights and asks
nothing of the local text model — it is arithmetic over a stable pseudorandom stream, and it is
labelled Random Freestyle everywhere rather than AI. A future AI-assisted section director is a
separate feature with a separate contract.

**It generates real numbers, not a preset pick.** Each section type draws its own values for the
five permitted controls inside a *character band*: calmer intros and outros, harder drops and
finales, near-neutral `body` (Stage 3's label for a track it could not divide). Bands overlap so two
seeds differ audibly without either becoming wrong, and none spans the full 0-100 — an
unconstrained draw is what makes "random" feel broken rather than experimental. A test pins that a
generated intro stays calmer than a generated drop at every seed.

**Reproducible, and domain-separated.** Generation is a pure function of `(seed, section_type)`. The
stream is seeded with a *string*, because CPython derives `random.Random(str)` through SHA-512 — not
through `hash()`, which PYTHONHASHSEED randomises per process; a tuple seed would have been exactly
that trap. Each section type draws from its own stream, so the planner's `_stable_rng` sequence is
untouched and adding a section type cannot shift the numbers another type already produced.

**`Surprise me`** rolls a new Variation Seed through the existing `variation.random_seed()` and
previews what the generated sections become. It **does not rewrite the dropdowns**, and that is the
central UX decision: the dropdown is the user's *intent*, where `Random` means "this may be
regenerated" and a named style means "I fixed this". Replacing a `Random` entry with the concrete
style it produced would destroy that distinction and make the next press a no-op for that section.
So the dropdowns are an input to the handler and never an output — which also keeps Freestyle's
"nothing ever writes a Freestyle widget programmatically" invariant intact. Manual selections never
reach the generator at all, so regeneration cannot disturb them by construction rather than by care.

Because generated values are a pure function of the **global** Variation Seed, "give me a different
roll" and "move the seed" are necessarily the same action; the button's help text says so plainly.
No Freestyle-local seed was introduced — V1 kept the Variation Seed global so the one number a user
writes down still describes the whole render, and `freestyle_seed` stays banned by name.

**`freestyle.py` is byte-for-byte unchanged.** The generator is a sibling module,
`beatsync_fork/freestyle_random.py`, because `test_freestyle.py` pins that module's **exact** import
set and scans its source for forbidden substrings — a generator needs a pseudorandom import that pin
forbids. Keeping V1 untouched means every guarantee its suite already proves (the five-field record,
the structurally absent Micro Cuts and Variation Seed, canonical ordering, the one-way dependency on
`presets`) keeps holding without being re-argued.

Resolution happens once, at the one existing conversion `auto_mode._resolve_freestyle`, which gained
a `seed` parameter defaulting to the legacy `0` so every pre-V2 caller keeps its signature and its
result. Stage 4 and Stage 6 receive a single already-resolved declaration off `beat_info` and neither
learns that a generator exists. Repeated section types still share one rule
(`REPEATED_SECTION_POLICY` unchanged): there is one draw for `drop`, and every drop in the track uses
it — per **type**, never per occurrence.

Unchanged: Freestyle OFF output, every manual Freestyle behaviour (a screen with no `Random` entry
produces exactly V1's declaration, at any seed), the creative presets and global sliders, Variant Lab
and AI Director contracts, Stage-5 cache identity and Qwen analysis, source confirmation and render
safety, and the render/output paths. `CACHE_CONTRACT_VERSION` stays `stage5_cache_v3` and
`ANALYSIS_VERSION` stays `auto_av_analysis_v8_llama_vulkan_batched`.

Two pinned seam matrices were extended by **exactly one entry each**, by exact list rather than
relaxed to containment, following the precedent AI Director V1 set: the Variation Seed writer matrix
(five → six, adding `surprise_btn.click`) and the `random_seed()` minting-site list in
`test_variant_lab.py` (three → four, adding `_on_surprise_me`). Both additions are *surfaced* draws —
the seed lands in the visible Variation Seed box and is previewed in the same response.

**R1 — the summary told the opposite of the truth, and it was the default screen.**
`_on_freestyle_change` still resolved the screen through V1's
`FreestyleDeclaration.from_styles`, whose `override_from_style("Random")` answers `None` because
`Random` is not a preset name. Ten Random sections therefore read as ten *Base* sections, and the
panel printed *"every section is set to Base — this render is exactly what it would be with
Freestyle off"* while `auto_mode._resolve_freestyle` was building ten active generated rules. Since
V2 made `Random` the default, every user enabling Freestyle would have seen it. Found by independent
review.

The fix is a V2 formatter, `freestyle_random.summary_text(enabled, styles)`. It takes the **styles**
rather than a declaration, because once a `Random` section is generated its rule is indistinguishable
from a hand-picked one — a declaration cannot say which sections will be regenerated. It reuses the
V2 generator as the single source of truth and duplicates none of its logic.

**It prints no generated number.** Values depend on the live Variation Seed, which has six
legitimate writers, so a number copied into the live panel would stop being true the moment any of
them fired. A `Random` row names its *source* instead. Numbers appear only in `describe_resolved`,
reached from Surprise me, which states the exact seed that produced them. Like V1's formatter it
takes **no global control as an argument**, so "the read-out cannot print a stale global" stays
structural; a test pins that with string literals blanked, since the user-facing copy legitimately
mentions the seed while explaining where values come from.

Also corrected: Surprise me with Freestyle **off** claimed *"this render is unchanged"*. False in the
half that matters — the Variation Seed is global and the button really did move it, so the next
ordinary render varies too; only the section rules are inactive. It now reports the new seed and says
exactly that.

No `variation_seed.change` handler was added, deliberately: Gradio fires `.change()` on programmatic
writes too, so one would re-render the summary immediately after Surprise me wrote the seed and
clobber the preview it had just produced — the feedback-loop failure mode, avoided rather than
debugged later. Sixteen regression tests reproduce the defect itself (summary versus the
declaration the renderer actually uses, across disabled / all-Random / mixed / all-Base screens)
rather than only asserting which widgets exist.
### Added — 2026-10-16 (Stage-6 P3: shot variety in the final GUI panel)

The planner's three shot diagnostics now appear in the success panel:

```
Shot variety: 72 distinct shots · Top shot 4.1% · HHI 0.0182
```

`shot_count`, `top_shot_share` and `shot_hhi` have been on `plan_summary` since P1 and on the
console `Sources used:` line since P2 — but the GUI never read them, so an operator who renders
through the UI could not see how the selected cuts were spread across the available shots. A real
41-source production render reproduced exactly that: the metrics were computed and then discarded.

**Reporting only.** Every value is re-read straight off `render_info["plan_summary"]`, which
`summarize_clip_plan` already computed. Nothing is recomputed, no plan is re-derived and no cache is
consulted, so the panel can never become a second authority on what a plan contains — a structural
test asserts the body carries no `Counter`, `_shot_metrics`, `summarize_clip_plan`, `sum(` or `len(`.
The same clamps and the same omission rule as `video_processor._planner_sources_line` apply, so the
two surfaces cannot disagree.

**These are not a quality score**, and the wording deliberately avoids implying one: a low shot count
can be the right answer for a short track or a small library, and a high one does not make an edit
good. A test pins the absence of `quality`, `score`, `better`, `warning`, `limit` and similar from
the rendered text — consistent with L0's rule that there are no thresholds, warnings or caps.

A metric that is absent, `None`, `NaN`, infinite or unparseable is **omitted**, never rendered as a
fabricated `0.0%`; a measured zero *is* shown, because `_shot_metrics`' own empty-plan early return
produces exactly that shape. A pre-P1 `plan_summary` carrying none of the keys renders the panel
byte-for-byte as before, and a malformed one (`None`, a string, a list) is survivable.

`_finite_metric` is a deliberate gui-local twin of `video_processor._finite_diagnostic` rather than
an import of it: `_scale_diagnostics_block` is AST-extracted and executed against a synthesised
namespace by `tests/test_scale_diagnostics.py`, so every name its body uses must come out of
`gui.py`, and `video_processor` cannot be imported on a bare interpreter at all. This module already
carries `_fmt_stage_seconds` alongside `beatsync_fork.input_report.format_seconds` for the same
reason.

No new Gradio widget, no new state, no change to source selection, Stage-6 planning, scoring,
rendering, cache identity or Qwen. Existing success-message lines are unchanged and still assert
byte-for-byte in the pre-existing tests.

### Fixed — 2026-10-16 (MEDIA-VERIFY-S2-A R2: truthful Stage-5 cache reporting in Verify Sources)

The Verify Sources cache section asserted the opposite of the truth. Against a folder whose three
sources had **no** cache records at all it printed `Reusable cache (PREPARED): 0`,
`New or changed: 0` and then **`Every source has a reusable Stage-5 cache record.`** — naming none
of the three sources that actually needed analysis. Found in the S2-B D2 production GUI smoke and
independently reviewed as four MAJOR findings.

**Root cause: the report rendered a vocabulary the producer never emits.**
`video_analysis.classify_library_sources()` emits the **values** of `library_prep.PrepStatus` and
`NeedReason` (`needs_analysis`, `new_or_changed`, `incomplete_or_invalid`,
`source_identity_unavailable`), while `format_verification_report` compared against their member
**names** (`"NEW_OR_CHANGED"`) at five sites. Uppercase never matched, so all five filters were
permanently unreachable for genuine data: the two reason counts always rendered `0` and the three
per-source detail blocks were always empty. `gui.py` passes the classifier's output straight to the
formatter, so there was no normalisation layer anywhere to absorb the mismatch.

A **second, independent** cause made the positive claim unsafe on its own terms: it was gated on
`not (changed_rows or incomplete_rows or unavailable_rows)` — the *absence* of populated error
lists. Three empty lists are also what an unrecognised vocabulary, a missing key and a
**zero-source library** produce, so a valid folder containing no supported video printed the same
positive sentence. That branch survives the vocabulary fix and needed correcting separately.

The five comparisons now reference the authoritative enums, which are imported rather than
restated — `beatsync_fork` modules may build on each other, and a second spelling of a status is a
second source of truth this module has no authority to mint. No normalisation layer was added:
accepting a spelling the producer cannot emit would only hide the next drift. The positive claim
now requires affirmative evidence from `_all_sources_prepared` — a non-empty classification set,
agreement between the folder count, the classifier's `source_count` and the number of
classifications, every item's status actually `PREPARED`, `prepared_count` equal to the item count,
and both `needs_analysis_count` and `unavailable_count` zero. The same predicate guards the
qualified cross-phase wording, which is also a universal claim: a library where only one of three
sources was prepared may not report that every source *had* a record either.

Scope is the report sentence and its filters. **Unchanged:** cache keys, the Stage-5 completion
rule, `classify_library_sources()` semantics, the classifier's aggregate counts (still printed
verbatim), the `MAX_REPORT_DETAIL_LINES = 25` bound, report section order, the position-alignment
guard, the `UNVERIFIABLE` backend branch, the independent media-health section, the
metadata-versus-decode disclaimer, and the module's read-only nature — the only OS call remains the
`os.stat` behind the fingerprint.

Also corrected: a recognised status now renders as its member name in the cross-phase sentence
(`Classified as PREPARED`), while an **unrecognised** value is passed through unchanged so it stays
visibly unknown instead of being promoted to a recognised cache state.

**Deliberately deferred (MINOR-3):** arithmetically contradictory classifier totals are still
reported verbatim with no dedicated integrity banner. Reconciling them in the report would publish
a classification nobody ran, which the R3 contract forbids. What R2 fixes is only that such totals
can no longer earn a positive claim.

The test fixture was the reason a passing suite missed all four findings: `_cache()` built
*uppercase* statuses and reasons, matching the unreachable comparisons, so fixture and defect
agreed with each other and with nothing in production. That shape is one **neither** consumer
handles — `library_prep.SourceClassification.from_mapping` fail-closes it to
`SOURCE_IDENTITY_UNAVAILABLE` and discards the reason. The fixture is now derived from the enums,
and a fidelity test pins that by enum round-trip plus an AST pass over the helper body (skipping
its docstring, which discusses the historical spelling by name).

Nineteen test node IDs were added — sixteen test functions, one of them parametrised four ways.
**Four** of them are named `test_negative_control_*`: three build an in-memory mutated copy of the
module (uppercase `NEW_OR_CHANGED`, uppercase `SOURCE_IDENTITY_UNAVAILABLE`, and the restored
absence-of-error-lists gate) and assert the specific named regression catches each, while the
fourth drives an intentionally unfaithful local fixture. Two further mutation classes — uppercase
`INCOMPLETE_OR_INVALID` and reverting the readable-status display — were exercised only in
disposable out-of-tree scripts, not committed as test functions; the earlier wording of this entry
said "five negative controls" and so conflated committed test cases with those experiments.

No test was added to make that number true. Instead the independent R3 review measured what the
committed suite actually protects: all five specified mutation classes were applied to disposable
copies of the source and tests and the real committed suite was run against each. None survived.
Every class is killed by permanent committed assertions — including uppercase
`INCOMPLETE_OR_INVALID`, which has no dedicated negative control but fails two existing tests. So
the committed coverage is one control short of the original claim and no weaker in substance.

No existing test was removed, renamed, skipped or weakened; all 182 pre-existing tests in the file
pass unchanged, the two that asserted the uppercase member name needed no behavioural change
because the readable-status fix preserves their meaning. Suite: 6357 collected / 6349 passed /
8 skipped, from 6338 / 6330 / 8 — independently re-measured in R3, where the 8 skips are 2
elevation-dependent symlink tests plus 6 uniform `test_micro_cuts` parameter pairs on both sides.

Offline only — no Gradio, FFmpeg, Qwen, GPU, media or production data is involved in this
correction. A mixed-state runtime acceptance is still required: the original S2-A acceptance used a
fully cached library, which is the one case that reported correctly and so could never have caught
this.

### Fixed — 2026-10-15 (MEDIA-VERIFY-S2-B P2 runtime R1 MINOR-1: seek validation reaches the core)

GUI runtime acceptance on the pinned `gradio==6.19.0` found one defect, and it was only findable at
runtime. The Sample Decode seek control carried `minimum=0` on the stated theory that a widget bound
is a client-side courtesy while `run_sample_check` owns the authoritative rejection. **That theory
was wrong.** Gradio enforces the bound server-side: `Number.preprocess` calls
`raise_if_out_of_bounds`, so entering `-5` raised
`gradio.exceptions.Error: 'Value -5 is less than minimum value 0.'` **before
`_on_sample_decode_click` was entered at all**. The operator therefore saw a framework error toast
instead of the diagnostic's own report, and the accepted core's finite-and-non-negative branch was
unreachable from the UI — a status the offline suite proves reachable and the GUI could never show.

`minimum=0` is removed from that one widget. Nothing replaces it: no GUI-side validation, clamping
or normalisation is added, because a second opinion about what a valid seek is would be exactly the
duplication this integration exists to avoid. The decision returns to the accepted core, which
refuses a negative or non-finite seek as `SAMPLE_INVALID_REQUEST` **before any `stat`, FFprobe or
FFmpeg child** — so no resource policy is widened and no work is started. `value=1.0`, `step=0.5`,
the label and the `elem_id` are unchanged, as are every other `gr.Number` in the application, the
event registrations, the handler, the mutex and holder attribution, the scoped revision map and the
30-output-frame / 20 s probe / 30 s decode / 60 s budget limits.

The regression test that asserted `minimum=0` now asserts its **absence**, reading the widget's own
`ast.Call` keywords instead of a text window so a bound reappearing in any spelling or order is
caught; it also pins out `maximum`, which would pre-empt `SAMPLE_SEEK_OUT_OF_RANGE` in the same way,
and asserts the keyword set is exactly `{value, step, label, elem_id}` so the control cannot grow
into a resource knob. The core tests proving a negative and non-finite seek are refused with zero
decode children are untouched. No test was added, removed, skipped or weakened: the suite stays at
6338 collected / 6330 passed / 8 skipped.

Verified in a real browser against the isolated app: seek `-5` now returns
`SAMPLE_INVALID_REQUEST` in the report textbox with no Gradio error toast, zero FFprobe and zero
FFmpeg children, and the mutex, holder token and revision pin all released; the positive control at
seek `1.0` still produces `SAMPLE_OUTPUT_FRAMES_OK` with 30 of 30 output frames.

### Added — 2026-10-15 (MEDIA-VERIFY-S2-B P2: the Sample Decode GUI integration)

The accepted sample-decode diagnostic is now reachable from the UI. **Sample Decode — Check One
Video** sits inside the Media Library Preparation accordion, immediately after Verify Sources: one
operator-entered `.mp4`/`.mkv` path, one seek position in seconds (default `1.0`), one explicit
button, one read-only report. No library dropdown, no browser upload, no bulk mode, no automatic
decode on an input change, and no Cancel control.

The accepted core and the FFmpeg seam are **untouched** — `src/beatsync_fork/media_sample.py` and
`src/ffmpeg_processing.py` keep their exact blobs from `c3e1a273`. The GUI contributes no
classification, no stream selection, no progress parsing and no subprocess handling: it calls
`run_sample_check(path, seek, probe=probe_media_metadata, decode=sample_decode_video)` and shows
`format_sample_report(verdict)` verbatim, so all fifteen statuses, all four execution states and
both disclaimer sentences survive to the operator. `SAMPLE_OUTPUT_FRAMES_OK` is never rendered as
"healthy" or "verified", and the text says "up to 30 **output** frames" because `-frames:v` bounds
output while decoder pre-roll is unbounded and invisible.

**The resource policy is enforced by omission rather than validation.** The orchestrator call
carries no keyword beyond `probe=` and `decode=`, so 30 frames / 20 s probe / 30 s decode / 60 s
budget / one source / one worker all come from the module constants — there is no parameter a widget
value could reach, and no frame, timeout or budget control exists. The 60 s budget gates scheduling
and is nowhere described as a wall-clock deadline.

**S2-B is the third holder of the one `_RENDER_LOCK`, and that broke the two-holder boolean.**
`_verification_running == False` meant "a render" **by elimination**, which was only ever true
because the render path never marked itself. With three holders it is false in both new directions: a
render refused during a sample decode would have claimed another render was running, and S2-A would
have called a sample a render. `_lock_holder_now()` replaces the boolean and reports
`render` / `verify` / `sample` / unknown from two **positive** sources — the explicit diagnostic
token, and the **existing** `_active_render_slot` as evidence of a render.

Reusing the slot is the load-bearing choice. `_install_active_render` is called by a mutex-owning
wrapper immediately after its acquire and `_clear_active_render` immediately before its release, and
the Cancel path only ever reads or clears it, so an installed slot means a render owns the mutex.
That keeps `process_video_guarded` and `render_selected_variants_guarded` **byte-identical** to the
pre-S2-B implementation, which keeps every render lifecycle, cancellation and generator-shape
regression valid unchanged. A first attempt added four `_mark_lock_holder` calls to those wrappers
instead; it was **measured to break 62 tests** across four AST-extracting harnesses, which is the
evidence behind this design rather than an aesthetic preference. Tests now assert the AST identity
of both wrappers against the pinned commit, and that no holder mark reappears in either.

Absence of evidence is reported as **unknown** with neutral text, never as a render: an acquire and
the holder becoming observable are two statements, so an empty token with no installed slot is a
genuine window. The two attribution locks are taken **sequentially and never nested**, so no
acquisition order exists to get wrong. The lookup is diagnostic only — a stale, missing or delayed
answer can word one refusal and nothing more, because `_RENDER_LOCK.acquire(blocking=False)` remains
the sole admission authority.

**Two revision scopes share the one bounded map.** S2-A invalidates on folder/recursive, S2-B on
file/seek, and cross-invalidation would be a wrong answer rather than a conservative one, so the key
became `_scoped_key(session, scope)` with a NUL separator. Every revision function, the
active-session pin and the eviction loop are reused **byte-identical**; scoping happens only at the
two key-production sites. The R5 eviction correction therefore needed no restatement — it rests on
the mutex permitting one operation at a time, not on the key shape. `_VERIFY_REVISION_CAP` stays
512, now spanning both scopes.

`sample_btn.click` carries no `concurrency_id` and `concurrency_limit=None`, matching the Verify
event for the same measured reason: on the pinned `gradio==6.19.0` a shared lane leaves the event
queued and later runs it automatically against click-time values, and a lane of 1 would re-create
that for a second click. `sample_report` is the only component any sample event writes; the section
appears in no `source_outputs` and no `prep_outputs`, consults no classifier, reads no cache, starts
no Qwen worker, writes no media, and puts nothing concurrency-shaped into `gr.State`.

88 new tests — 86 in `tests/test_media_sample.py` (249 → 335) and 2 in
`tests/test_gui_guard_seam.py` (91 → 93); the full suite goes 6250 → 6338 collected, 6242 → 6330
passed, 8 skipped either way, with **zero** tests removed. They cover the nine-cell caller × holder
attribution table, the unknown-holder window, slot-derived render attribution and its install/clear
boundaries, three-way exclusion over a real `threading.Lock` with real threads, mutex/holder/pin
release after an exception and a `BaseException`, cross-scope isolation in both directions, and the
eviction and ABA regressions re-proved for the sample scope. Eleven assertions in
`tests/test_media_verify.py` were migrated for the scoped key and the holder token — three now
assert the holder token directly instead of inferring "no leak" from a refusal message, and four now
exercise the real marking contract rather than an inference. No test was weakened or skipped.

**P2 code acceptance is not GUI runtime acceptance.** No Gradio was started, no FFmpeg or FFprobe
executed, and no real media touched. Actual click behaviour, immediate refusal under a live render,
input-change stale suppression and two-browser-session isolation on `gradio==6.19.0` remain a
separately authorized milestone.

### Fixed — 2026-10-15 (MEDIA-VERIFY-S2-B P1-M2: the two residual R5 minor findings)

The final independent review of PR #61 passed it with zero blockers and zero majors, and the PR was
merged as `4feaa74d`. It also left two minor findings, accepted at merge as non-blocking for P1 and
**mandatory before P2 acceptance**. Both are closed here, in the same two code paths the earlier
corrections used. No P1 contract moves: the fifteen statuses, four execution states, stream
selection, the progress parser, the 30-frame cap, the three stability observations, timeout and
exit-code precedence, the whole argv and `src/ffmpeg_processing.py` are all untouched.

**MINOR-1 — a malformed exit code no longer carries untrusted frame evidence.** The conversion that
rewrites an unreadable decode record into a seam error was preserving its `stdout`, so a record with
a non-int-coercible `returncode` *and* a full 30-frame terminal block produced a report showing
`Observed output frames: 30` beside a `Decode:` line stating that no FFmpeg child was confirmed to
have started. That is the **same defect class as the R4 blocker, in the opposite direction**: one
report, two lines, sourced from facts of different strength. A record whose exit code cannot be read
is not a completed decode record, so its progress stream is not evidence; the `stdout` is now
dropped with the code, `observed_frames` stays `None`, and the line reads "not established" exactly
as it does for a refused spawn. `stderr` survives — bounded diagnostic context is not a measurement
— and the malformed value is quoted in the detail.

The fix is deliberately one keyword argument, and the existing guards are what keep it narrow: a
genuine `timed_out` never reaches that branch, so a timeout's partial progress (the evidence most
worth having, and the reason `lifecycle=None` was chosen) is preserved; a legitimate non-zero exit
has a readable code, so its frame evidence is untouched. A test pins both against the over-broad
alternative of discarding `stdout` whenever the result is not clean.

The finding was **not reachable through the shipped seam** — `sample_decode_video` does
`int(result.returncode)` on a `subprocess.run` result, which is always an int — so this is
hardening against the P2 GUI caller and any future decode adapter, not a live operator-facing bug.

**MINOR-2 — the report-consistency matrix now reads the report.** It compared the `Decode:` line
against `verdict.observed_frames` while its docstring claimed it compared the two rendered lines.
The consequence was measured, not theorised: a formatter rendering `min(observed, requested)`
passed all 241 tests, hiding the one case the pin exists for — an observed count **above** the
request, which is not a cosmetic oddity but the actual evidence behind
`SAMPLE_EVIDENCE_UNTRUSTWORTHY`, since it contradicts `-frames:v`. Both frame quantities, the
result and the requested count are now read via `_field(report, …)`; the verdict field is the
expectation, never the measurement. A third rule joins the matrix: a `Decode:` line denying
confirmed child-start evidence may not print a count either.

8 new tests (241 → 249 in `tests/test_media_sample.py`; full suite 6242 → 6250 collected, 6242
passed, 8 skipped), including the mandatory 31-against-30 case, a parametrised malformed-exit-code
sweep over five unreadable values, and a guard that the legitimate timeout and non-zero-exit paths
keep their progress. Six disposable negative controls — the old stdout-preserving conversion, a
formatter clamp, a malformed code promoted to zero, a timeout promoted to success, a refused spawn
claiming a child start, and a lost final stability observation — are each caught by a behavioural
assertion. No FFmpeg or FFprobe was executed; portable-build acceptance of `-progress`,
`-fps_mode passthrough` and `-f null -` remains **UNVERIFIED**.

### Fixed — 2026-10-15 (MEDIA-VERIFY-S2-B P1-R4: DecodeExecution truthfulness)

A second independent review of the R2 commit below confirmed all sixteen of its corrections and
found **one new blocker, introduced by the R2 fix for the first one**. `DecodeExecution` was
derived from the status label — anything that was not `SAMPLE_OUTPUT_FRAMES_OK` became
`RAN_WITHOUT_FULL_OUTPUT`, whose operator prose asserted that the full requested output had not
been produced. That inference does not hold. Tiers 1–6 of `classify_decode` outrank every frame
tier, so five outcomes are reachable with a terminal block reporting the **full** requested count:
`SAMPLE_OUTPUT_WITH_DECODER_ERRORS`, `SAMPLE_SOURCE_CHANGED`, `SAMPLE_EVIDENCE_UNTRUSTWORTHY`,
`SAMPLE_TIMEOUT` and `SAMPLE_FFMPEG_FAILED`. On the first of those the report contradicted itself:
a `Detail` line confirming all thirty frames were produced, an `Observed output frames` of 30, and
a `Decode` line denying it. That is the same class of defect as the R2 blocker it replaced — a
false statement of fact in the one surface whose entire purpose is truthful reporting.

The correction is a rename and a rewording, not a redesign. `RAN_WITHOUT_FULL_OUTPUT` becomes
**`RAN_WITHOUT_CLEAN_RESULT`** ("an FFmpeg child ran, but no clean sample verdict was established;
see the result and observed output frames"), which asserts only what its branch establishes: a
child ran, and the sample did not earn the sole positive status. Frame completeness stays where
the evidence is — `observed_frames`, reported on its own line. Nothing else moved: the fifteen
statuses, the four-member execution model, the progress parser, the 30-frame cap, stream
selection, stability observations, precedence, `WorkBudget` and the argv are all untouched, and
`src/ffmpeg_processing.py` is byte-identical to the P1 commit. `decoder_was_launched` keeps its
exact contract — true for `RAN_WITHOUT_CLEAN_RESULT` and `REQUESTED_FRAMES_PRODUCED`, false for
`NOT_REQUESTED` and `START_NOT_CONFIRMED`.

Unlike the two R2 blockers this one was **not pinned by a passing test** — the correction left all
232 existing assertions green. The suite simply never built the case that mattered: its
walks-every-status test only ever paired a non-clean status with a count *below* the request
(a timeout with no output, an underfill at 3), where a shortfall claim happens to be true. The
transferable lesson is about parametrised tests: when one axis is exhaustive, check that the
*other* axis is varied too, or the exhaustive one creates false confidence. Twelve new assertions
close it, including a full execution-state × status matrix that cross-checks the `Decode` line
against the `Observed output frames` line of the same report, and a guard that no execution prose
except `REQUESTED_FRAMES_PRODUCED` may make a quantitative claim at all.

### Fixed — 2026-10-15 (MEDIA-VERIFY-S2-B P1-R2: independent-review corrections)

An independent adversarial review of the P1 commit below reproduced two blocking defects, four
major ones and six minor ones against the shipped code. All sixteen are corrected here, inside the
same five paths. The P1 architecture is unchanged: the fifteen-status taxonomy, highest-resolution
stream selection with lowest-index tie-breaking, selected-stream metadata validation, duration
provenance, the cross-phase fail-closed gate, three stability observations, timeout and exit-code
precedence, inconclusive underfill, the no-FPS-division rule, the dup/drop policy and the whole argv
are all preserved, and `_run_media_command` with `lifecycle=None` is still the only execution path.

Two of the defects were **pinned by passing tests**, which is what made them merge blockers rather
than follow-ups: correcting the behaviour required correcting the test that had encoded it.

- **Reports no longer claim a decode that did not happen.** `SAMPLE_ONLY_TEXT` was appended to every
  report in the declarative past tense ("one sampled window of one stream *was decoded*"), making it
  a false statement of fact on `SAMPLE_SOURCE_MISSING`, `SAMPLE_INVALID_REQUEST`, `SAMPLE_NOT_RUN`,
  `SAMPLE_BUDGET_EXHAUSTED`, `SAMPLE_SEEK_OUT_OF_RANGE` and every other non-executed outcome. It is
  now hypothetical ("*even a successful sample* checks only one short window of one stream"), true
  of every report, and present **exactly once** — the success detail no longer embeds a second copy.
  What actually happened is a new `DecodeExecution` field and its own report line, distinguishing
  *not requested* / *start not confirmed* / *ran without a clean result* / *requested frames
  produced*. (The third member was named and worded differently as shipped in R2; see the R4 entry
  above for why that wording was itself false and how it was corrected.)
- **Progress evidence is read from one completed block.** The parser kept a single last-seen-value
  dictionary across the whole stream, so `frame=30 / progress=continue / progress=end` reported
  `frames=30` for a terminal block that carried no count — and `SAMPLE_OUTPUT_FRAMES_OK` could be
  granted from it. Keys now accumulate per block, the `progress` marker completes a block, and all
  evidence comes from the last completed block alone. Nothing is inherited: a missing terminal
  `frame` stays `None`, a malformed one is never replaced by an earlier valid one, an earlier
  `progress=end` is superseded by a later block, and an earlier `dup_frames=0` is not a measurement
  of the final block. A trailing partial write completes no block.
- **`MAX_SAMPLE_FRAMES` is a hard ceiling**, not just the default. `requested_frames` of 31, 1000 or
  10^20 previously reached the decoder; all are now `SAMPLE_INVALID_REQUEST` with no child started.
  The pure orchestrator is the single owner — `build_sample_decode_command` stays a serializer and
  does not re-decide policy, and no future GUI validator is relied upon.
- **Attached-picture evidence survives into the report.** `SelectedStream.attached_pic` was computed
  and then discarded before the verdict, so a lone cover-art stream was selected and tested while
  the operator was never told. It now travels to `SampleVerdict` and the report states it, and says
  why it matters: a one-frame attached picture legitimately underfills a 30-frame request. The
  fail-closed policy for multi-video containers containing an attached picture is unchanged.
- **The diagnostic is total for ordinary failures.** `decode` was contained but `probe` was not, so
  an injected or real probe raising `OSError`/`RuntimeError`/anything escaped a function documented
  as "total by construction"; so did an unexpected `stat` failure, a malformed probe exit code, a
  malformed decoder outcome and a non-string path (a bare `TypeError`). Each is now a classified
  verdict that fails closed. Containment is `except Exception` — **never `BaseException`**, so
  `KeyboardInterrupt` and `SystemExit` still propagate. A malformed or absent exit code becomes a
  seam failure, never a zero. `fingerprint_source` and `probe_media_metadata` are untouched.
- **`decoder_was_launched` no longer claims a child that never started.** It returned `True` for
  `SAMPLE_NOT_RUN` — a refused spawn, and on the pre-decode path an *FFprobe* that could not start
  before any decode was requested. It now reads `DecodeExecution` and never a status label.
- **Minor:** `elapsed_seconds` is the whole check on every path with the decode call in its own
  `decode_seconds` (it previously meant "whole operation" on early returns and "decode only"
  afterwards); regular-file (`S_ISREG`) and `SUPPORTED_VIDEO_EXTENSIONS` validation before FFprobe,
  the extension list **imported from `input_manager`** rather than restated, matched
  case-insensitively so `.MP4`/`.MKV` pass; an unselected stream reports "unknown"/"not established"
  instead of `0x0` and `0.000`; duplicate absolute video stream indices fail closed, while an
  ordinary resolution tie between distinct indices stays resolvable by the lowest-index rule.

The file mode comes from the baseline observation's own `stat` result, so the stability bracket is
still exactly three observations and `os.stat` is the only `os` use in the module — a test pins
that. The correction adds 86 tests (6144 → 6230 collected, 6222 passed, 8 skipped), and sixteen
disposable mutations each re-introducing one of these defects are all caught by a behavioural
assertion. Portable-build acceptance of `-progress`, `-fps_mode passthrough` and `-f null -` remains
**UNVERIFIED**: no FFmpeg was executed.

### Added — 2026-10-15 (MEDIA-VERIFY-S2-B P1: sample-decode diagnostic core and FFmpeg seam)

A bounded answer to the question S2-A deliberately cannot answer. `MEDIA_METADATA_OK` means the
container header parsed; a file whose header is intact and whose middle is shredded passes it. S2-B
takes **one source, one seek position** and makes the decoder actually produce frames there.

**P1 is the pure core, the execution seam and the tests only.** There is no Gradio control and no
event handler — the UI and per-session stale-result suppression are P2 — and nothing here runs
FFmpeg: both child processes arrive as injected callables, so all fifteen statuses are reachable on
a bare interpreter with no FFmpeg, no FFprobe and no media. S2-A's behaviour is unchanged.

- **New `src/beatsync_fork/media_sample.py`** (stdlib-only, per CLAUDE.md's hard rule): fifteen
  statuses whose single positive member is `SAMPLE_OUTPUT_FRAMES_OK`, renderer-equivalent stream
  selection, a total `-progress` parser, the classifier and the operator report.
- **New seam in `src/ffmpeg_processing.py`**: `build_sample_decode_command` (a pure argv builder,
  assertable without running anything) and `sample_decode_video`, which reuses the existing
  `_run_media_command` with `lifecycle=None`. No new subprocess implementation, no new
  `RenderLifecycle`, no new cancellation authority.

**It validates the stream the renderer would actually decode, not the first one.** `classify_probe`
selects the first `codec_type == "video"` stream and validates *that* stream; FFmpeg's documented
automatic selection — which the renderer gets, since `extract_clip_segment_ffmpeg_detailed` passes
no `-map` — takes the highest-resolution stream, ties broken by lowest index. Those differ on a
multi-video container, so gating the decode on `classify_probe` would both refuse files whose
unselected first stream has a bad duration and bless a stream nobody validated. `probe_media_metadata`
is reused for FFprobe execution, timeout and launch-error semantics **only**; the selected stream is
validated on its own metadata, pinned by absolute index, and every verdict records that index plus
the duration's provenance (stream or container — not interchangeable). Genuine ambiguity (no usable
index; two or more video streams where any is an attached picture or lacks geometry) fails closed. A
pixel-area tie is resolvable, not ambiguous.

**No frame-rate arithmetic anywhere.** An earlier design diagnosed end-of-file from
`seek + frames/fps` versus the reported duration. `classify_probe` returns `METADATA_OK` without
ever validating `fps`, so that divisor can legitimately be `0`; `r_frame_rate` is a base/maximum
rate that for VFR sits far above the true average, which biases the test toward *claiming damage* on
healthy files; and for VFR the quantity is not the time span of those frames at all. Underproduction
is therefore always `SAMPLE_UNDERFILLED_UNVERIFIED` — inconclusive, never damage, never confirmed
EOF — reporting observed and requested counts. A test walks the classifier AST and fails on any
division by a frame rate.

**Evidence handling is deliberately pessimistic.** Timeout and non-zero exit are judged *before* any
frame count, so partial progress reaching the requested total can never become success. `-frames:v`
bounds **output** frames, and `-ss` pre-roll frames are decoded but never counted, which is why the
status says "output frames" rather than "decoded" or "verified". `-fps_mode passthrough` replaces the
renderer's `cfr` because CFR can reach the count by duplicating one good frame. Missing
`dup_frames`/`drop_frames` are UNKNOWN — never converted to zero, never read as proof of zero —
while an explicitly positive one downgrades the result. Three `(size, mtime_ns)` observations bracket
the work; a change before the decode suppresses the child entirely, since the metadata that chose the
`-map` target describes bytes that are gone, and a failed post-decode observation fails closed.
`change_window` and `stability` are separate fields so a timeout that also saw the file move keeps
both facts.

Bounds are conservative policy, not measured optima: 30 output frames, FFprobe 20 s (S2-A's constant,
reused), decode 30 s, 60 s scheduling budget, one source, one worker. The budget gates scheduling and
is re-measured after the last pre-decode stat so no child starts without room for its full timeout;
`os.stat`, process creation, termination and post-timeout pipe draining sit outside it, so **no hard
end-to-end bound is claimed**. `_run_media_command`'s stderr capture remains unbounded in principle.
**Portable-build acceptance of `-progress`, `-fps_mode passthrough` and `-f null -` is UNVERIFIED**
pending a separately authorized integration test.

143 new tests (6001 → 6144 collected). Contract: `.claude/rules/source-verification.md`.

### Fixed — 2026-10-14 (MEDIA-VERIFY-S2-A R5: an active verification's revision could be evicted)

A second independent review of this branch passed with no blocker and no major finding, and
confirmed both R3 corrections, but reproduced one remaining correctness defect in the
stale-report suppression that R3 added. It is corrected here. Nothing else changes: Stage-5 cache
identity and payloads, the classifier, source fingerprinting and cross-phase stability, the
FFprobe argv, the 20 s per-file timeout, the 600 s budget, the four-worker cap, the bounded
submission window, the report's cache/media separation, the immediate-refusal behaviour,
`RENDER_CONCURRENCY_ID`, the Cancel lane, Scan/Analyze, Stage-4/6 and rendering are all untouched.

**The bounded revision map could drop the entry of a verification that was still running, and
absence reads back as revision zero.** `_verify_revision` returns `0` for a key that is not
present, which made "this session was invalidated" and "nothing has changed" the same observation:

1. Session A clicks Verify with no map entry yet, so it captures revision `0`.
2. A's folder changes. `_bump_verify_revision` stores `A = 1`.
3. `_VERIFY_REVISION_CAP` other sessions invalidate their own folders. A — whose verification is
   still running — is evicted as least-recently-touched.
4. The terminal check reads A again, finds it absent, and gets `0` back. `0 == 0`, so the report
   describing the folder the operator has already left is published as current.

Measured against the pre-correction branch: 511 competing sessions were safe, 512 published the
stale report, and the same hole had an ABA form — an entry evicted at revision N and recreated at
N by a later invalidation. R3's code comment and the scoped rule both asserted the opposite
("eviction ... can never let a stale report be published as current"); that claim was simply
wrong, and the owner chose to fix the behaviour rather than weaken the documented guarantee.

The correction uses an invariant that already exists instead of adding a mechanism. `_RENDER_LOCK`
permits at most **one** verification at a time, so at most one session's revision is load-bearing
at any instant. `_verify_active_session` — a plain string, capacity one — names that session for
exactly the span of its own run, and the eviction loop in `_bump_verify_revision` skips it. The cap
still bounds the map *including* the pinned entry: when the cap is exceeded there are always at
least `_VERIFY_REVISION_CAP` droppable keys, because only one key can ever be pinned. Other
sessions evict exactly as before, reads still never insert, a session that never edits its folder
still never appears, and once the run ends the entry is ordinary and evictable again.

Two orderings are load-bearing and both are now fixed by tests as well as by comments.
`_begin_verify_session` pins and captures the baseline in **one** locked step, and only on the
accepted path — pinning and reading separately would let an invalidation land between them and be
folded into the baseline, and capturing before the mutex would make a *refused* click leave state
behind. `_end_verify_session` compares and then unpins in one locked step, called from the
`finally` that also releases the mutex, so success, a reported exception, a `BaseException`
propagating out of an abandoned request and a withheld stale answer all drop the pin exactly once.
Because both statements sit inside the same critical section the two orders behave identically
today — a reviewer's mutation of exactly that swap survived the suite — so the source order is
pinned by a structural test, against the day the lock block is ever split.

Also corrected, from the same review: the test seam `_load_concurrency_seam` injected
`_VERIFY_REVISION_CAP = 512` as a literal of its own instead of reading `src/gui.py`. That made
the eviction tests blind to the production constant — the reviewer mutated the shipped cap to `2`,
which makes this defect trivially reachable, and all 151 tests stayed green. The seam now reads the
real module-level assignments, and a test pins the shipped value. One existing test's comment
claimed "an active session keeps reading its own" revision; a running verification reads its
revision exactly twice, at the start and at the end, and that false model of the lifecycle is why
eviction of a running entry looked impossible. The comment is corrected and the test now says what
it actually covers.

No new module, no new Gradio component, no schema change, no persistence, and nothing live in
`_verify_revisions`, the pin or `gr.State`. Tests: 5992 passed, 8 skipped (6000 collected), from
the 5962/8/5970 pre-correction baseline — exactly +31, all in `tests/test_media_verify.py`
(151 -> 182). Skips unchanged. Eight targeted mutations applied, all eight caught, including the
exact pre-correction eviction body, the unpin/compare swap, capturing before the mutex, a leaked
pin, and the cap mutation that previously survived.

### Fixed — 2026-10-14 (MEDIA-VERIFY-S2-A R3: two independently reproduced defects in Verify Sources)

An independent review reproduced two MAJOR defects against the S2-A commit. Both are corrected
here, on the same branch, with no change to Stage-5 cache identity, the classifier, the FFprobe
command, the probe timeout, the work budget, the four-worker cap, rendering, or the Scan/Analyze
workflows.

**1. Cache classification and FFprobe could describe different versions of a file, reported as one
complete verification.** A click answers the cache question and then the media question, and S2-A
bracketed source stability only around the FFprobe call. A file overwritten *after* it was
classified and *before* it was probed therefore reported `PREPARED` (the old bytes) beside
`MEDIA_METADATA_OK` (the new bytes), under one "Verified at" header, `STATUS: COMPLETE`, "Every
source has a reusable Stage-5 cache record." and "No metadata problems found in any source." — two
confident verdicts about two different files, with nothing marked uncertain. This is precisely the
case the feature exists to catch, and the window is the whole remainder of the cache phase, not a
few milliseconds.

`_verify_sources_impl` now takes one cheap `(size, mtime_ns)` observation per source
(`media_verify.fingerprint_sources`) **before** calling `classify_library_sources`, and passes them
positionally into `verify_media_health(..., baselines=...)`. `_verify_one` compares three
observations instead of two — baseline, pre-probe, post-probe — and any disagreement is
`MEDIA_CHANGED_DURING_CHECK` whatever the probe said, with the new `MediaVerdict.change_window`
recording which window (`CROSS_PHASE` / `DURING_PROBE` / `BOTH`, never collapsed). A test asserts
no code path can pair a change window with `METADATA_OK`.

The report tells the truth about what that means without inventing anything: the classifier's
counts are printed **verbatim and never silently adjusted** (subtracting changed sources would
publish a classification nobody computed), a dedicated
`Changed after classification - cache verdict INCONCLUSIVE` block names each affected path with the
verdict it was given, the clean-cache and no-problems sentences are withdrawn, and an
`INCONCLUSIVE:` line sits beside the `COMPLETE` banner with both window counts.
`VerificationRun.complete` is deliberately unchanged — it is about probe coverage, which really was
complete. `CHANGE_DETECTION_LIMIT_TEXT` is now carried in every report: this compares size and
modification time only, it catches an accidental overwrite, and it is not whole-file
byte-integrity proof. One extra `os.stat` per source; no file opened, no hash, no second identity
formula, nothing persisted.

**2. Gradio queued Verify Sources behind a render instead of refusing it, and a queued run could
overwrite a newer invalidation.** S2-A gave the Verify event
`concurrency_id=RENDER_CONCURRENCY_ID, concurrency_limit=1`. Measured on the pinned
`gradio==6.19.0`, `Queue.get_events()` skips a concurrency group already at its limit and leaves
the event **in the queue** — so the handler never reached `_RENDER_LOCK.acquire(blocking=False)` at
all. It was entered only once the render finished, ran automatically against the folder captured at
*click* time, and overwrote the "the library folder changed" notice the operator's own edit had just
produced. Both busy messages were unreachable, and the scoped rule promised an immediate refusal
nobody could observe. Mutual exclusion itself was never broken.

`prep_verify_btn.click` now carries no `concurrency_id` and `concurrency_limit=None`, so its handler
always executes and the mutex really is the gate. `None` rather than the default of 1 because a lane
of 1 re-creates the same defect one step in, queuing a *second* Verify click instead of letting the
mutex refuse it; a refusal is microseconds, so an unlimited lane costs nothing. Re-measured in an
isolated fixture driving the shipped handlers: Verify refused in 0.19 s against a 5 s render and
never auto-ran afterwards; a render clicked during verification was refused in 0.31 s. Both render
events keep their lane, and `CANCEL_CONCURRENCY_ID` is untouched.

The residual race — the folder changing *while* a verification is genuinely running, since the
`change` listeners have their own lane — is closed by a **per-session** revision.
`_on_verify_invalidate` bumps the revision for `gr.Request.session_hash`; the click captures it
before starting and returns `PREP_VERIFY_STALE_TEXT` instead of its report (or its failure text, which
names a folder too) if it moved. Session-scoped deliberately: one process-global counter would let a
folder edit in one browser session invalidate a legitimate, still-running verification in another,
and a fixture proves both directions. `_verify_revisions` is a bounded `str -> int` map (cap 512,
least-recently-touched eviction, entries created only by a real invalidation, reads never insert) —
`demo.unload` was measured not to fire for a closed client on this version, so the bound is the
cleanup rather than a hook that does not run. No `gr.State`, no persistence, no live object in the
map, and `prep_state` / `source_state` are untouched.

**Refusals now name the real holder.** `_verify_busy_message()` returns the new
`PREP_VERIFY_ALREADY_RUNNING_TEXT` when another verification owns the mutex and
`PREP_VERIFY_RENDER_BUSY_TEXT` when a render does — telling the operator a render is running when
none is was a wrong answer. `VERIFY_BUSY_MESSAGE` no longer says renders "wait for it": the render
path refuses on a non-blocking acquire and never queued. A test bans "wait for it", "queued",
"will start automatically" and similar from all three strings, because promising that a declined
request will take its turn is the same class of inaccuracy this correction removes.

Tests: 5962 passed, 8 skipped (5970 collected), from the 5905/8/5913 S2-A baseline — exactly +57,
all in `tests/test_media_verify.py` (94 → 151). Skips unchanged. Nineteen targeted mutations were
applied and all nineteen are caught, including two gaps this work closed: R2's MINOR that deleting
the bounded submission window left the suite green (counting probes that have *entered* cannot see
the window, because the thread pool caps that number either way — the new test records `submit`
calls on the real executor while every worker is blocked), and the previously unpinned busy-message
wording. Eight existing tests were adjusted for the new `request` parameter and the two distinct
refusals; none was weakened.

### Added — 2026-10-14 (MEDIA-VERIFY-S2-A: Verify Sources — read-only cache and media health)

**A new "Verify Sources" button in the Media Library Preparation accordion answers two questions
about the library folder without touching anything.** The owner sometimes overwrites previously
analysed video files; until now the only way to find out what that cost was to start a preparation
run and watch Qwen re-analyse, or to start a render and watch it fail. Verification answers it from
cache records and container headers instead.

The two questions are reported **separately**, because they are independent properties — an
overwritten file is perfectly readable *and* has no reusable cache:

* **CACHE VERIFICATION** — sources classified, reusable (`PREPARED`), new-or-changed,
  incomplete/invalid record, identity unavailable, plus the exact problem paths. This goes through
  the existing `video_analysis.classify_library_sources()`; there is no new cache key, no second
  completion rule, no record written and no Qwen worker launched.
* **MEDIA HEALTH** — one bounded FFprobe metadata read per source, reporting
  `MEDIA_METADATA_OK` / `MEDIA_UNREADABLE` / `MEDIA_NO_VIDEO_STREAM` / `MEDIA_INVALID_METADATA` /
  `MEDIA_PROBE_TIMEOUT` / `MEDIA_CHANGED_DURING_CHECK` / `MEDIA_NOT_CHECKED`, plus the exact problem
  paths. These are report labels only; none is a cache-generation token.

Four honesty boundaries are the substance of this change, not decoration:

* **A metadata read is never sold as a decode guarantee.** Every report carries "Metadata readable —
  full video decoding not verified." FFprobe parses headers; it does not decode frames. The D0
  failure that motivated this milestone (a truncated MP4 with no `moov` atom) *is* caught, but a
  file with an intact header and a shredded middle is not. A test forbids the words "intact", "no
  corruption" and "fully verified" from appearing in any report.
* **A probe timeout is not a corruption verdict.** A mechanical drive under concurrent load times
  out for reasons unrelated to the file's bytes, so a timeout reports *unverified* and says so.
* **A skipped source is never a successful one.** The overall work budget stops *scheduling*;
  everything unreached becomes `MEDIA_NOT_CHECKED` with its own reason and the run is labelled
  `PARTIAL / INCOMPLETE`.
* **An unprovable Qwen backend identity is `UNVERIFIABLE`, not a damaged cache.** No per-source
  cache verdict can exist in that state, so none is invented — printing "0 reusable" would be a
  fabricated verdict.

**Bounded by construction.** At most four concurrent FFprobe children (D0 measured 1.50 s → 0.59 s
at four workers on a 41-file sample of the owner's mechanical source drive; beyond four a 5400-RPM
spindle seeks rather than reads), submitted through a sliding window so a 2,000-source library never
queues 2,000 work items, a 20 s per-file timeout, a 600 s overall budget, and every started child
reaped before anything is reported. D0's ~30 s full-library extrapolation was never measured on the
whole library and is **not** restated as a guarantee; the committed benchmark measures harness
overhead (~0.05 ms/source) on synthetic fixtures with a stub probe.

**Render exclusion reuses the existing mutex rather than adding a second one.** Verification and
rendering read the same drive, and D0 traced clip-extraction timeouts to exactly that contention, so
`_on_verify_sources_click` takes the process-global `_RENDER_LOCK` non-blockingly: Verify refuses
while a render runs, and a render refuses while Verify runs — the latter needed no change to the
render path, because it already refuses when the lock is held and does not care who holds it. One
`acquire(blocking=False)` is the test and the acquisition in one indivisible step, where
`if not lock.locked(): start()` would have been a check-then-act race, and a second lock would have
had to be ordered against the first. The release is in a `finally`, so an exception or an abandoned
request cannot leave the app permanently refusing renders. A running render is never signalled,
throttled or terminated. Nothing — no lock, thread, process handle or cancellation object — is
stored in `gr.State`.

Verification is deliberately **not** serialized against the preparation Scan/Analyze buttons: those
are the operator's own long-running clicks in the same accordion, and overlapping a bounded
read-only probe sweep with one costs disk throughput only, unlike a render with a hard per-clip
timeout.

A source that changes while it is being probed is `MEDIA_CHANGED_DURING_CHECK` **whatever the probe
said, including a clean read** — the bytes FFprobe described are not the bytes now on disk. Nothing
is deleted, rebuilt or re-analysed in response. The `(size, mtime_ns)` bracket detects an overwrite
and is not presented as proof of whole-file byte identity, exactly as Stage-5's bounded fingerprint
is not.

The report writes to one dedicated textbox and nothing else — not `status_output`, `video_output`,
`process_btn`, `source_state`, `render_invocation_state`, `director_proposal_state`,
`variant_batch_state`, the render-outcome state, `prep_outputs` or any element of `source_outputs`.
Changing the folder or the subfolder setting clears the report through its own `change` listeners,
leaving the preparation state machine untouched; the report header always names the folder, the
recursive setting and the verification time so it cannot be mistaken for a different snapshot. No
persistent report file is produced.

Unchanged: Stage-5 prompt and semantics, cache filenames and payloads, backend identity, completion
rules, audio analysis, Stage-4 cut selection, Stage-6 source selection and scoring, creative controls
and presets, AI Director, Variant Lab, the S1 render failure diagnostics, render cancellation, master
no-replace promotion, share/preview publication, the 120 s extraction timeout, the zero retry count
and the FFmpeg argv. `src/video_analysis.py` and `src/video_processor.py` were not modified at all.
All five protected contract constants are verified unchanged by test:
`stage5_cache_v3`, `auto_av_analysis_v8_llama_vulkan_batched`, `stage5_job_partial_v1`,
`_CACHE_IDENTITY_WORKER_CAP = 16`, `DEFAULT_ANALYZE_BATCH_SIZE = 100`.

Out of scope here, by design: full-file decoding, targeted multi-window decode, automatic cache
repair or invalidation, automatic render retry, and any Stage-6 change.

Tests: 5905 passed, 8 skipped (5913 collected), from the 5806/8/5814 merged-main baseline — exactly
+99: 94 new cases in `tests/test_media_verify.py` (381 → 386 in `tests/test_library_preparation.py`
accounts for the other 5), skips unchanged.
`tests/test_no_runtime_dependency.py`'s stdlib allowlist gained `concurrent` (still stdlib, still no
runtime dependency) and `tests/test_gui_guard_seam.py`'s busy-refusal check now also pins
`_busy_message()`'s fallback to `RENDER_BUSY_MESSAGE` — a stronger assertion than the substring it
replaced, not a weaker one.

### Changed — 2026-10-13 (MEDIA-VERIFY-S1: a failed clip names the source it was reading)

**A failed FFmpeg extraction now reports which source video failed, and where in it.** Before this
change the operator saw only:

```
Clip 4 failed: FFmpeg extraction failed: FFmpeg timed out after 120s
1 clip(s) failed; refusing to concatenate an incomplete timeline.
```

A forensic investigation of exactly that failure, on a real 2,038-source render, could establish
*that* output segment 3 was killed — its retained temporary MP4 had no `moov` atom, and its size sat
exactly on a 3 MiB write-buffer boundary — and could **not** establish which of the 2,038 sources it
had been reading. The clip plan is not persisted and the temporary filename's suffix is a `uuid4`,
so the source identity was simply gone. The same failure now reports:

```
Clip 4 (internal index 3) failed after 120.4s | Source: J:\...\0_312.mp4 |
Source start: 12.480s | Source duration: 1.960s | Target segment duration: 1.960s |
Output FPS: 25.000 | Encoder: h264_nvenc | Reason: FFmpeg extraction failed: FFmpeg timed out after 120s
```

Every value was already in the clip worker's scope at the moment of failure and was being discarded.
Nothing is re-derived: no planner re-run, no source re-chosen, no seed drawn, no probe issued.

Three decisions worth recording:

- **Both clip numbers are stated.** The existing user-facing numbering is 1-based while the retained
  temporary files are 0-based, and reconciling "Clip 4" against `temp_clip_3_*` consumed real
  investigation time. The number is the *output segment* index — never a position in the source
  library.
- **A pre-extraction failure reports `unavailable`, not `0.000s`.** When the source-duration probe
  raises, no seek position was ever resolved; a fabricated zero would read as "we sought to the
  beginning and that failed", which is untrue. The target segment duration *is* known at that point
  and is still reported.
- **The truncation budget was widened at the two clip-failure sites only** (1024 chars). A Windows
  path can be 260 characters by itself and the bound applies to the whole line, so at the previous
  240 the newly added path would have pushed the real timeout reason off the end — a diagnostic
  evicting the diagnosis. The FFmpeg stderr budget itself is unchanged.

> **Corrected 2026-10-13 under MEDIA-VERIFY-S1-R3 (accepted independent review finding MAJOR-1):
> the widened budget alone did not deliver that promise.** The first implementation ordered the
> fields path-first and reason-last, and `_short_error` keeps the beginning of a line while cutting
> the end. With 247 characters of fixed scaffolding the path had ~769 characters of headroom, after
> which the trailing fields were evicted: measured, the timeout reason disappeared at a 900-character
> source path and the path itself at 1024. The shipped regression test used a 252-character path
> composing to 499 of 1024 — a margin of 525 — so it never reached the boundary its name claimed to
> guard.
>
> Two separate corrections, because the two surfaces have different requirements:
>
> * **Field order.** Now label → reason → bare filename → timings → FPS → encoder → full absolute
>   path LAST. The reason can no longer be pushed out by any path length, the bare filename survives
>   any truncation of the line, and only the one genuinely unbounded field sits where truncation
>   lands. The reason prose is bounded separately inside the describer so a megabyte of stderr still
>   cannot reach the panel, while a long path no longer competes with it for the same allowance.
> * **The terminal error keeps the first failure WHOLE.** It now uses a dedicated invocation-scoped
>   `first_failure_detail` — the untruncated worker detail, captured once under a guard — instead of
>   the bounded `clip_failures[0]`. `gui.py::_process_video_impl` applies no truncation to that
>   message, so the complete absolute path does reach the operator. `clip_failures` stays bounded for
>   the progress panel.
>
> Verified at source-path lengths 45 / 260 / 500 / 750 / 770 / 900 / 1024 / 1500 / 4000, plus long
> Unicode paths: the reason, the filename and the complete path all survive at every length, the
> bounded warning stays inside its limit, and any truncation is explicitly marked. Eight mutations of
> the failure surfaces were each caught by the tests.
>
> Also removed the duplicate clip identification R2 recorded (`clip 4: Clip 4 (internal index 3) …`),
> since the composition was being touched anyway. Behaviour, timeout, retry count, argv, cache
> identity and the incomplete-timeline refusal are all still unchanged.

**This does not attempt to fix the timeout.** The 120-second bound, the zero retry count, the FFmpeg
command, NVENC parameters, worker count, frame-locked timeline arithmetic, source selection, the
worker's return tuple, the temporary-clip naming scheme and the refusal to concatenate an incomplete
timeline are all unchanged. A proposal to replace the `uuid4` suffix with a source-path digest was
**rejected**: a digest is not reversible into a path, deterministic naming alone loses attempt
uniqueness, and neither identifies a source without a trusted side mapping.

Nothing about Stage-5 analysis, Qwen, or cache identity participates: `CACHE_CONTRACT_VERSION` and
`ANALYSIS_VERSION` are untouched and `src/video_analysis.py` was not modified.

Changed: `src/video_processor.py`, `.claude/rules/pipeline-core.md`,
`tests/test_stage6_diagnostic_seam.py`, `tests/test_extraction_failure_context.py` (new).

### Added — 2026-10-12 (Deliverable Export V1-B-S2: Open Output Folder)

**One secondary button below the video preview opens this installation's `output` folder in Windows
File Explorer.** The folder holds the completed high-quality masters and any `*_share.mp4` files that
were successfully saved — a finished render's master is guaranteed, the shareable copy beside it is
best-effort — so nothing is copied, transferred or re-encoded to reach either of them.

> Corrected 2026-10-13 under V1-B-S2-R2 (accepted review finding MINOR-A): this paragraph originally
> read "Both artifacts a finished render saves are already there", which promises two permanent
> artifacts unconditionally — and contradicted the conditional V1-B-S1 paragraph three paragraphs
> below it, corrected in this same change. Two reachable SUCCESS paths save the master only: a
> refused share publication, and a preview failure that skips publication entirely. The status panel
> was already truthful in both; `src/ui_content.py`'s `INFO_OPEN_OUTPUT_FOLDER` carried the same
> overclaim and is corrected with it. Wording only — no behaviour, notification, label or
> publication change.

**A download control was rejected by the product owner**, and the rejection is better than the
feature it replaces. A `gr.DownloadButton` would have had to solve a problem V1-B-S1 already
measured: a raw `output/` path is served **403** by `route_utils.file_fetch`, so making one work
means either widening `allowed_paths` — exposing the whole output folder to every user of the app —
or copying each video into `GRADIO_TEMP_DIR`, a third copy of a file that is already durable on the
same disk. Opening the folder needs neither. There is no download button, no download endpoint, no
browser file transfer, no `allowed_paths` change, no download cache, no duplicate video and no
share-file state machine.

```
_on_open_output_folder_click()   zero parameters, returns None, writes no component
path = get_output_dir()          the fixed process-global folder -- never LAST_OUTPUT_PATH_KEY,
                                 never RENDER_OUTCOME_KEY, never the status text or the widget,
                                 and never the "latest output filename"
os.startfile                     the stdlib Windows shell verb, so NOT a new subprocess site
gr.Info / gr.Warning             feedback is a toast, so `outputs` stays exactly []
```

`inputs=[]` and `outputs=[]` are both exact and both the contract. Nothing on the screen decides
which folder to open, so there is nothing to pass in — and because no user-controlled text reaches
the OS call, there is no quoting, escaping or shell involvement to get wrong. Feedback is a toast
rather than a textbox write specifically so **this button adds no new writer to `status_output`** —
a panel that already has three, `process_btn.click`, `render_selected_variants_btn.click` and
`cancel_render_btn.click`. Opening a folder must not be able to overwrite a render's result panel.
The button takes no `concurrency_id` (it is not a render and must not queue behind one), is always
interactive like Cancel rather than gated like Create Music Video, and is absent from
`source_outputs` and `prep_outputs` — so it works before the first render of a session and no source
or preparation event can disable it.

> Corrected 2026-10-13 under V1-B-S2-R2 (accepted review finding MINOR-B): this paragraph originally
> read "so `status_output` keeps its single writer, `process_btn.click`". That panel had **three**
> writers before this change, not one — `tests/test_open_output_folder.py` asserts exactly that set,
> and the live Gradio config shows the same three. The correct statement, and the only load-bearing
> one, is that the folder button adds **no new** writer; "keeps its single writer" was both wrong and
> the weaker claim. The same inaccuracy is corrected in `src/gui.py`'s handler docstring and
> button-registration comment and in `.claude/rules/gui-integration.md`. The writer matrix itself,
> and the `inputs=[]` / `outputs=[]` registration, are unchanged.

**Three things it deliberately does not do.** It does not create the directory when missing — a
read-only user action must not write to disk, so that case is *reported*. It does not guess a
filename or open a video; it opens the folder. And **it never claims Explorer appeared**:
`os.startfile` returns as soon as the Windows shell accepts the path, so the success toast says the
request was made. Visual confirmation is a human step and is recorded as pending, not asserted.

This opens Explorer on the computer **running the BeatSync backend**, which for a loopback-only
local app is the same computer the browser is on. That is intentional. No browser-side `file://`
navigation, custom JavaScript or shell execution from a user-provided path was added, and the app
stays loopback-only with `share=False`.

Also in this change: the five accepted MINOR findings from the V1-B-S1 independent review, all
wording or test accuracy with **no publication behaviour change** — see the corrections noted
inline below and in `.claude/rules/gui-integration.md`. `M4 delivery progress` remains
`DEFERRED_BY_PRODUCT_OWNER`; no Stage 7 was invented and Stage 6 and `ProgressView` are untouched.

Changed: `src/gui.py`, `src/ui_content.py`, `tests/test_open_output_folder.py` (new),
`tests/test_delivery_share.py`, `.claude/rules/gui-integration.md`, `CHANGELOG-FORK.md`.

### Added — 2026-10-12 (Deliverable Export V1-B-S1: a permanent shareable MP4)

**A successful GUI render now also attempts one permanent, browser-playable
`output/<stem>_share.mp4` beside the high-quality master — best-effort, and not guaranteed.** It is
published whenever the session preview was produced, because the share file is a copy of that
preview: a preview failure skips it entirely, and a publication failure leaves the preview working.
The panel names whichever artifacts actually exist and never implies a fixed count of three. The
master, its single no-replace promotion and the SUCCESS commit point are untouched; the session
preview still feeds `gr.Video` and is still where it was. There is **no second transcode** — the
share file is a verified copy of the V1-A preview.

> Corrected 2026-10-12 under V1-B-S2 (accepted review finding MINOR-1): this paragraph originally
> opened "Every successful GUI render now also saves one permanent …", which stated unconditionally
> what the implementation does best-effort, and contradicted both the table below it and
> `.claude/rules/gui-integration.md`. Publication behaviour is unchanged.

```
HIGH-QUALITY MASTER   output/<stem>.<ext>               durable, authoritative, GUARANTEED
SHAREABLE MP4         output/<stem>_share.mp4           durable, subordinate, best-effort   <- NEW
PLAYABLE PREVIEW      <session_dir>/<stem>_preview.mp4  session-scoped, best-effort
```

**H1-b, the subordinate publication contract.** H1 still owns the one *authoritative* promotion.
`_publish_share_no_replace()` is a **separate helper** and must never be merged into
`_promote_output_no_replace()`: that one's `CANDIDATE_LOCAL`/`SHARED_FATAL`/`UNKNOWN_FATAL` classes
feed `RenderCandidateOutcome` and batch continuation, and a share failure must produce none of
them. It runs strictly after the commit point and only from a validated preview; it writes neither
`RENDER_OUTCOME_KEY` nor `LAST_OUTPUT_PATH_KEY`; it never reassigns `preview_path`; and it never
raises. A share failure is a delivery warning, never a render failure — so a batch's candidate 2
failing to publish cannot stop candidates 3–4.

**Why the preview is not simply moved into `output/`.** Measured against the running app:

```
GET /gradio_api/file=<GRADIO_TEMP_DIR>/…_preview.mp4  -> 206  video/mp4, Content-Range, ranges OK
GET /gradio_api/file=<output>/…master.mp4             -> 403  Forbidden
GET /gradio_api/file=<output>/…master.mov             -> 403  Forbidden
```

`route_utils.file_fetch` → `is_allowed_file` admits only `allowed_paths` plus Gradio's **created**
paths (`[upload_dir, cache_folder]`), and `gui.py` sets `GRADIO_TEMP_DIR=input/gradio_uploads`. So
"move the preview to `output/` and show that path" is not a simpler design, it is broken, and
widening `allowed_paths` would expose the whole output folder to every user of the app. The preview
stays put; the share file is an additional copy.

**Publication mechanics, and why each choice.** Staging lives **inside** `output/.beatsync-staging/`,
so the final step is always a same-directory `os.rename` and `errno.EXDEV` is structurally
impossible (still handled fail-closed regardless). The staging file is **attempt-unique and
exclusively created** (`O_CREAT | O_EXCL`) rather than a predictable `<name>.part`, which would be
a latent collision in which a second attempt truncates the first's in-flight copy and could publish
interleaved bytes that still matched its own write-time digest. Verification therefore
**re-reads the staged bytes and compares them to the bytes read during the copy**: trusting the
write-time digest confirms only what it hashed and cannot detect a short write. Containment is
measured — `realpath` + `commonpath` plus an explicit same-volume check — not a string-prefix test,
which would accept `output-evil/` for `output/`. Cancellation is checked before the copy, between
1 MiB chunks, after verification and immediately before the rename; it cannot interrupt a read
already blocked in the OS, only bound the work between checks.

> Corrected 2026-10-12 under V1-B-S2, no behaviour change (accepted review findings MINOR-2 and
> MINOR-3):
>
> * **Reparse points are resolved, not refused.** The original wording claimed junctions and
>   symlinks were "refused"; `realpath` runs first, so they are *followed* and containment is then
>   measured on the resolved location. Verified against real Windows junctions: one escaping
>   `output/` is refused by `commonpath`, one on another volume by `splitdrive`, and one resolving
>   back inside `output/` is allowed. Containment holds in every case — the stronger property. The
>   attribute check survives only as a residual guard for paths `realpath` cannot resolve, and
>   must **not** be moved onto the unresolved paths: an `output/` folder that is itself a junction
>   to a larger drive is a legitimate configuration that was measured working and would break.
> * **The digest check's scope is the bytes copied.** It detects a corrupt or short write. It does
>   not prove equality with the source at publication time: a same-size in-place mutation mid-copy
>   stages a torn read that still matches (measured), while a size-changing one is caught by the
>   pre-copy size comparison. Source stability comes from the runtime — `_RENDER_LOCK` serialises
>   renders, `session_dir` is a per-session `mkdtemp`, and the preview's FFmpeg child is reaped
>   before publication begins. The failure message now reads "does not match the bytes copied".

`os.fsync` runs before the rename, but **atomicity here means final-path visibility, not power-loss
durability** — a partial file never appears under the final name. Crash consistency is not claimed;
proving it would need filesystem-level durability testing that has not been done. An interrupted
process may leave its own unique `*.part` behind; that is acceptable, must not block later
attempts, and nothing may sweep that folder, because another invocation's `.part` may be in flight.

**Real-media validation** (read-only copy of an existing A1 preview, isolated scratch):
2,250,600 B published in **0.013 s**, `sha256 778fb8cd…` identical to the source, staging left
empty, a second publication of the same name **refused** with the existing bytes intact, and the A1
source byte-identical afterwards. Share size is **5.5 %** of a CPU master and **9.2 %** of a ProRes
master (measured on the four A1 renders), so the extra durable artifact is cheap.

**Deferred findings.** M1 — the preview-collision test was **vacuous** (it rendered with no
collision, asserted a *source string*, then re-read bytes nothing had touched) and is now real: it
pins the render clock, pre-creates the exact path, and measures that no FFmpeg child starts, the
bytes survive, the display path falls back, SUCCESS is retained and the panel says why. It was
mutation-checked — stubbing the production branch to `if False` makes it fail. M2 — the
documentation no longer claims a fixed artifact count; one artifact is guaranteed and two are
best-effort. M3 — the three stale "ProRes preview" references are corrected.
**M4 (delivery progress) is `DEFERRED_BY_PRODUCT_OWNER`, not resolved.** It is not merely skipped:
`video_processor` emits Stage 6's END before the preview begins and `EventKind.STATE` does not clear
`finished` (only `START` does), so a "Delivery" STATE event on Stage 6 renders *nothing*. Faking it
would have meant restarting Stage 6 — whose closing `end()` would overwrite the planner summary
carrying the P1/P2 shot diagnostics — or inventing Stage 7. A test asserts the share region emits
no progress event at all.

**One defect found and fixed during implementation, by a test.** The helper's `hashlib.sha256()`
construction originally sat one line above its `try`, so a broken digest backend escaped the helper
— which, after the commit point, reports a finished, promoted render as `❌ Error`. "Never raises"
is now enforced structurally by a wrapper around the whole attempt, and that wrapper still discards
the staging file the attempt had created.

No new download button, widget, slider, output key, state machine, progress stage or
`subprocess.run` site (`gui.py` still has exactly two). The durable download control is V1-B-S2 and
needs its own authorization.

Tests: 5652 passed / 8 skipped / 5660 collected → **5704 passed / 8 skipped / 5712 collected**
(+52, reconciled exactly: 51 new in `tests/test_delivery_share.py`, which exercises the **real**
AST-extracted publisher under injected faults, plus one new post-commit containment guard in
`tests/test_render_cancellation.py`; the M1 rewrite and the tightened promotion guard changed
existing tests rather than adding any). The
promotion guard was **tightened** from "exactly one `os.rename`" to an exact two-element list
naming both renames by argument, so a third durable write fails the suite.

Changed: `src/gui.py`, `tests/test_delivery_share.py` (new), `tests/test_delivery_preview.py`,
`tests/test_gui_guard_seam.py`, `tests/test_render_cancellation.py`,
`.claude/rules/gui-integration.md`, `.claude/rules/render-worker.md`.

### Fixed / Added — 2026-10-12 (Deliverable Export V1-A: a preview that actually plays)

**Every successful GUI render now produces one browser-playable H.264/AAC MP4 preview, for all four
processing modes.** The high-quality master, its single no-replace durable promotion and the SUCCESS
commit point are untouched; the preview is session-scoped and **no second durable artifact is
created** (that is V1-B, which needs its own authorization).

Three measured defects are fixed:

```
before:  preview_cmd = [FFMPEG_PATH, '-hwaccel', …, '-c:v', 'h264_nvenc', …, '-i', master, …]
         -> "Unknown decoder 'h264_nvenc'" / "Unknown decoder 'libx264'", exit != 0, no file
after:   every encoder option is emitted AFTER -i, by build_delivery_preview_command()
```

1. **The preview argv put `-c:v` before `-i`**, so FFmpeg read the encoder as an input *decoder*.
   Reproduced on the pinned FFmpeg 8.1.2: both the NVENC and CPU branches died with
   `Unknown decoder`, non-zero exit, no output. A repo-wide ordering audit found this was the
   **only** such defect in any of the 18 FFmpeg/ffprobe argv constructions in `src/`.
2. **The preview result was never checked.** `preview_path` was assigned *before* the subprocess,
   and the only fallbacks were the two cancellation branches — so a failed preview (i.e. always,
   for ProRes) returned a path to a file that was never created. The in-code comment claimed
   otherwise. The preview is now selected only when FFmpeg exited 0 **and** the file exists **and**
   it is non-empty.
3. **The non-ProRes modes had no preview at all** — they handed the durable master straight to
   `gr.Video`. Every master muxes `pcm_s24le`, which lands in MP4 as `ipcm` (ISO/IEC 23003-5) and
   is not decodable by an ordinary browser, so a finished render previewed silently. ProRes and
   HEVC masters are not AVC at all.

`ffmpeg_processing.build_delivery_preview_command(source, destination)` is the one delivery profile:
`libx264 -preset veryfast -crf 21 -pix_fmt yuv420p -profile:v high` + `aac -b:a 192k -ar 48000 -ac 2`
+ `-movflags +faststart`, with explicit `-map 0:v:0 -map 0:a:0` so a master missing either stream
fails loudly instead of yielding a silent "preview". Resolution and frame rate are preserved by
**omitting** `-vf`/`-s`/`-r` (the master is already CFR at the render's own fps), and **no level is
pinned** — a fixed `4.1` would be wrong for a 4K or high-fps master. One CPU profile serves all four
modes, so the preview never depends on NVENC; a hardware-encoded preview is a separate later
optimisation. It raises rather than ever letting the destination equal the master.

The video is **re-encoded, not stream-copied**, and that is measured: over the 18 real renders of the
P3-E2 package, copying the `-crf 0` master and swapping only PCM→AAC moved 47.1 Mbps to 44.9 Mbps — a
4.7 % reduction. Copying fixes playability and not size.

**Real-media validation** (one existing E2 master, the verified isolated portable FFmpeg, read-only):
`avc1` + `mp4a`, profile High, `yuv420p`, 1280x720 @ 25/1 and 321/321 frames preserved, audio
−16.9 dBFS, **46,947,228 → 2,770,066 bytes (5.9 % of the master)** in **0.43 s for 12.84 s of video
(29.6x realtime)**. Source byte-identical afterwards. That is one CPU-H.264 fixture — it does **not**
establish all four modes end-to-end, and real browser playback and full-length cost remain explicit
later acceptance gates.

Failure, timeout and cancellation are all contained *after* the commit point: the master stays
SUCCESS, `LAST_OUTPUT_PATH_KEY` still names the master, the display path falls back to it, and the
panel says plainly that no shareable MP4 was produced — it never claims the master is
browser-playable. **One deliberate reversal:** a `TimeoutExpired` is now caught. The pre-V1-A comment
reserved it ("a stuck encode is a different fact from a user pressing Stop"), which was defensible
while the preview was a ProRes-only convenience; after the commit point an uncaught timeout would
escape into the generic handler and report a finished, promoted render as `❌ Error`.

The status panel now names the two artifacts separately — `HIGH-QUALITY MASTER` (path, format, size)
and `PLAYABLE PREVIEW (this session only - not a permanent download)` — with sizes read off the files
just written. No new panel, widget, slider, output key, state machine or `subprocess.run` site
(`gui.py` still has exactly two, and the preview's is one of them).

Tests: 5652 passed, 8 skipped (was 5611 / 8; +41, all in the new
`tests/test_delivery_preview.py`, reconciled exactly). The new suite executes the **real** builder
and the **real** `_process_video_impl`, including a regression guard that the pre-V1-A argv ordering
is rejected by the very check the new argv passes. Four existing guards were retargeted from the
retired `if is_prores:` anchor to the delivery `try` and, where their mechanism changed, *tightened*
rather than relaxed.

Changed: `src/gui.py`, `src/ffmpeg_processing.py`, `tests/test_delivery_preview.py` (new),
`tests/test_gui_guard_seam.py`, `tests/test_render_cancellation.py`,
`.claude/rules/gui-integration.md`, `.claude/rules/render-worker.md`.

### Added — 2026-10-11 (Stage-6 P2: the shot diagnostics reach the console)

**The planner's existing `Sources used:` line now also reports P1's three shot diagnostics.**
Reporting only: no selection, score, RNG draw, clip timing, render behaviour or cache identity
changed, the Stage-6 planner is unchanged from merged main, and no console line was added.

```
   Sources used: 33 | Shots: 49 | Top shot: 9.2% | Shot HHI: 0.0327
```

P1 computed `shot_count` / `top_shot_share` / `shot_hhi` but nothing rendered them, so the metrics
existed only in the plan-summary dict. The four values are read straight off `plan_summary` — the
console is never a second authority on a plan, and nothing is recomputed in `video_processor.py`.
The metrics ride on the line that already existed, exactly as the seed, the L0 scale facts and the
Creative Profile do, so the planner block still prints four lines and the five-line CMD budget is
untouched. `top_shot_share` is rendered as a percentage with one decimal and `shot_hhi` to four,
because 0.0327 and 0.0252 are the real neutral and diversity-100 figures and two decimals collapses
both. Aggregates only: no file path and no scene index is printed.

`_planner_sources_line` and `_finite_diagnostic` are dependency-free by design — builtins only, no
`math`, no `numpy`, no module global — so `tests/test_stage6_console_reporting.py` AST-extracts and
executes the **real** functions rather than restating their formatting test-side. A segment appears
only when its value is a usable finite number, which covers both degraded shapes with one rule: a
pre-P1 or hand-built summary renders the original line byte-for-byte, and a key that is present but
`None`/`NaN`/infinite/unparseable is dropped rather than printed as a fabricated `0.0 %` — the one
direction a concentration diagnostic may never fail in. `source_count` keeps its own pre-existing
`.get(..., 0)` fallback, so the original field survives the newer ones being unavailable, and the
helper is total on a non-mapping summary because a finished render must never fail inside its own
report.

Tests: 5611 passed, 8 skipped (was 5553 / 8; +58 new, reconciled exactly).

The GUI's `Planner:` line still does **not** carry the metrics — `gui.py` is outside this slice's
authorised path, so a GUI render reports them nowhere. That remains deliberately deferred.

Changed: `src/video_processor.py`, `tests/test_stage6_console_reporting.py` (new),
`.claude/rules/creative-controls.md`.

### Added — 2026-10-11 (Stage-6 P1: shot-level diversity diagnostics)

**`summarize_clip_plan` now reports how many distinct continuous *shots* a plan selected from.
Diagnostics only — no candidate selection, score, RNG draw, clip timing, render behaviour or cache
identity changed, and no shot reuse penalty was added.**

A *shot* is `(video_file, scene_index)`: Stage 5's own within-file scene boundary, already persisted
on every candidate and until now read by nothing. Three keys join `source_count` —
`shot_count`, `top_shot_share` (a share of selected cuts, in `[0.0, 1.0]`) and
`shot_hhi` (`sum((shot_cuts / total_cuts) ** 2)`, the existing source-concentration convention).

**Why.** On the real 41-source / 509-candidate TEST1 pool, **499 of 509 candidates (98 %)** are
`scene_chunk` slices of shots longer than the 5.2 s window cap, so 509 distinct candidate ids
describe only **82 distinct shots** — and chunk siblings are near-duplicates by measurement (mean L1
**0.0299** over the six CV primitives, against **0.1749** across a scene boundary and **0.1615** for
unrelated pairs). A neutral 142-cut plan draws from **49 of 82** shots, with the most-reused shot
supplying **13 cuts (9.2 %)** and the top five supplying **26.8 %**, while the summary reported
`source_count = 33` and nothing about any of it. Adjacent same-shot cuts are **not** the problem —
measured 0 at neutral and at diversity 100, because the existing `recent_videos` deque already
blocks them; the concentration is dispersed in time, which is why no existing metric could see it.

**A source-level control is not a shot-level control, and the sign is pool-dependent.** Source
Diversity scales only the two source-level penalties. On the real pool diversity 0 → 100 moves shots
43 → 55 and `top_shot_share` 14.1 % → 6.3 %; on the synthetic test pool the same change moves shots
15 → **13** with `shot_hhi` rising at a constant `source_count`. Neither direction is a general
property, and the test asserts none — only that the metric is not a restatement of `source_count`.

- **`scene_index` is media-local, never provenance.** The path is half the key, so candidates from
  different files are always different shots however their indices compare. No filename, prefix,
  numeric ordering, parent folder or cross-file similarity is read. This is **not** Source Groups.
- **Malformed input falls back conservatively.** A real `int` only; `bool` rejected first (it
  subclasses `int`), and float/string/`None`/malformed fall back to `(video_file, None)`. That
  merges a source's unknown-shot cuts into one bucket, so `shot_count` can only be under-reported
  and concentration over-reported — the one direction that cannot flatter the edit. With no usable
  `scene_index` the metrics degrade exactly to the source-level view (measured: stripping it from
  all 509 candidates gives `shot_count == source_count == 33`).
- **Equivalence is verified against committed history, not a test-side scorer.** The planner as
  committed at `72255d86` is loaded out of git as a second module and compared on every
  pre-existing planned-clip field across seeds 0/101/4242/381944 and ten control configurations
  (neutral, Source Diversity 0/100, Semantic Emphasis 0/100, Energy Response 15/90, Motion Bias
  10/95, and a combined setting) — exact equality, no tolerance. The scorers, the
  `_stable_rng` stream, `_materialize_clip`'s timing and the `_static_base_score` evaluation count
  are compared the same way. A structural test proves no scoring or choosing function can reach the
  diagnostic, and that `build_planned_clip_sequence` still holds exactly two reuse deques.
- **The console is unchanged.** The planner's `Sources used:` line lives in `video_processor.py`,
  outside this slice's authorised path, so only the plan-summary dict and
  `render_info["plan_summary"]` carry the metrics. The five-line CMD budget is untouched.
- **No Stage-5 contact.** `CACHE_CONTRACT_VERSION` stays `stage5_cache_v3`, `ANALYSIS_VERSION` stays
  `auto_av_analysis_v8_llama_vulkan_batched`, `video_analysis.py` and the Qwen worker are
  unmodified, no cache payload gained a field and the planner's import set is unchanged.

Changed: `src/auto_mode/stage6_av_planner.py`, `tests/test_stage6_shot_diagnostics.py` (new),
`.claude/rules/creative-controls.md`.

### Fixed — 2026-10-11 (Stage-5 A2-H1: partial identity, telemetry provenance and writer cleanup)

**The five accepted non-blocking findings from the A1 and A2-S1 reviews, corrected. No behaviour
A1/A2 delivered is withdrawn: the response still always wins, recovery is still same-invocation only,
and `_qwen_job_completed` / `_cache_entry_is_complete` are still the only completion rules.**

**A declared loop position must now agree with live parent state and with its own filename.** A2-S1
gated `job_index` with `_is_count`, which admits `0` and negatives by design — that is exactly why
`_bounded_count` exists under T1 — so a partial declaring `job_index: 0` or `-999` passed, sorted
*ahead* of every honest partial, and captured the batch's backend telemetry. Measured consequence:
`model_load_seconds` reported 8.0 instead of 15.5 and `qwen_concurrency` 8 instead of 4, which then
reached a **checkpointed** record's `timings["qwen_seconds"]`. Three checks replace the one:

* `job_index` is a strictly positive non-bool integer — a worker position comes from
  `enumerate(jobs, 1)`, so `0`, negatives, floats, strings and `True` are all impossible for a
  genuine artifact;
* it equals this job's **live** position in the submitted batch, from a `job_id → position` map that
  `_complete_deferred_qwen_batch` builds by enumerating `request_jobs` — the very list handed to the
  worker. This binds the declared index to parent state instead of trusting the file, and bounds it
  by the request's job count as a consequence rather than as a separate rule. It is deliberately
  **not** `int(job_id)`: `job_id` is the source's index among *all* sources while the position is its
  place in the *submitted batch*, so the two legitimately differ whenever only some sources deferred
  — a test proves that premise before relying on it;
* the discovered path is the one legal filename for that (invocation, index, job id) triple, via the
  new `qwen_partials.path_matches`, which **recomputes** `partial_path` rather than parsing the name.
  Parsing would be a second drift-prone decoder of A1's formula, and `safe_job_id` is lossy so a
  parsed token cannot be inverted anyway.

A partial failing any of them is **refused outright**, not merely excluded from telemetry. That is a
deliberate behaviour change from A2-S1, which accepted such a file's semantics and only ignored its
index: a file whose filename and payload disagree is self-contradictory about which job it describes,
and no quantity of otherwise-valid semantics makes contradictory identity metadata trustworthy. No
genuine artifact can fail, because A1 writes the filename and the payload from one `job_index`
variable — so **no contract version bump, no migration, and every already-written A1 partial stays
readable.**

**The duplicate-handling contract is now true as written.** The A2-S1 review established that
selection followed filename lexical order while the changelog claimed "lowest `job_index` wins". With
consistency enforced, filename order, declared-index order and live batch position are the **same
ordering by construction**, so the ambiguity is resolved in the implementation rather than papered
over in prose. A stronger consequence falls out: one job id admits exactly one legal filename, so two
files can never both pass and a duplicate is now structurally impossible for valid artifacts. The
first-accepted-wins guard is retained as defence — a duplicate is refused with a printed reason and
may **never** overwrite an accepted result.

**`write_partial`'s own-temp cleanup lost its `os.path.exists` probe.** The probe was never a guard:
`os.remove` on an absent file raises `FileNotFoundError`, an `OSError`, already swallowed. It only
added a syscall, a TOCTOU window, and one statement *outside* the inner `try` that could in principle
raise and defeat the never-raise contract the block exists to honour. `mkstemp` → write → `flush` →
`fsync` → `os.replace` ordering is untouched, and because `tmp_path` is cleared by a successful
`os.replace`, a **published** partial is still never a removal candidate — the only file this can ever
delete remains the temp the current call created.

**Tests gained the fixtures the old ones could not express.** A2-S1's duplicate and telemetry cases
all used partials whose filename and payload indices *agreed*, so they would have passed under either
mechanism — they could not fail for the reason they named. The new `_write_partial(payload_index=…)`
override sets the two independently, and 20 new cases cover filename-1/payload-2, filename-2/
payload-1, zero, negative, bool, float, string, missing and out-of-range indices, duplicates under
both orderings, telemetry provenance under a malformed index, and outcome invariance when the
directory listing is reversed. 17 further cases cover the writer: `os.remove` raising
`PermissionError`, a temp already gone, cleanup failing *after* a failed `os.replace` (the real cause
still reported exactly once), a published partial never being a cleanup candidate, publication failure
remaining non-fatal through the real worker publisher, and `path_matches` itself.

One existing guard was corrected rather than relaxed:
`test_g_no_cache_identity_or_completion_function_learns_about_partials` compared against
`ast.unparse(tree)`, which keeps docstrings, so prose explaining why the parent does *not* call
`partial_path` failed the ban on calling it. It now strips docstrings — the convention used everywhere
else in that suite — and asserts the prose really does name it, so the strip stays load-bearing.

Unchanged: `_qwen_job_completed`, `_cache_entry_is_complete`, `_stored_ai_cache_is_consistent`,
`_checkpoint_cache`, `_save_cache`, `_select_ai_candidates`, `_merge_semantic`, the frozen count
helpers, `CACHE_CONTRACT_VERSION = stage5_cache_v3`, `ANALYSIS_VERSION`,
`PARTIAL_CONTRACT_VERSION = stage5_job_partial_v1`, the identity worker cap (16), the analyze batch
size (100), cache identity, the worker, the request schema, the GUI and every rules file. No new
environment variable, no deletion policy, no cross-run resume.

Tests: 5460 passed, 8 skipped (5468 collected) — baseline 5416/8/5424 plus 44 new cases (20 in
`test_stage5_a2_recovery.py`, 57 → 77; 24 in `test_stage5_job_partials.py`, 63 → 87), zero failures.

### Added — 2026-10-11 (Stage-5 A2-S1: same-invocation parent recovery from per-job partials)

**A dead Qwen batch no longer discards the jobs it had already finished.** A1 made the worker publish
one atomic JSON artifact per finished job; this is the half that reads them. When
`_complete_deferred_qwen_batch`'s shared worker returns an **unusable** response — killed, crashed,
timed out, non-zero exit, unparseable JSON — the parent now rebuilds the response envelope of the jobs
that did complete, from that **same invocation's** partials, and checkpoints the ones the existing
completion rule accepts. Previously that branch marked all of them incomplete and returned, so a
worker dying on job 100 of 100 threw away 99 jobs of finished GPU inference.

**The final response always wins, and that is enforced structurally rather than by precedence.**
Recovery lives inside the `if not semantics_by_job:` guard and nowhere else, so a usable response
never enumerates a directory, opens a partial or runs a validation — a contradictory partial is
*unreachable*, not merely out-voted. A test counts reader calls at runtime and asserts zero.

**No second completion rule, because there is no completion decision.**
`_recover_jobs_from_partials` returns one job's `semantics`/`timings` verbatim plus diagnostic
telemetry, and contains no call to `_qwen_job_completed`, `_cache_entry_is_complete`,
`_checkpoint_cache` or `_save_cache`. The recovered maps flow into the **unchanged** per-job merge
loop, which applies `_qwen_job_completed` to the **live** `selected_by_job` candidate ids. So a
recovered-but-incomplete job stays incomplete, is not cached and retries next run; a previously
complete record is never overwritten by an incomplete recovery (asserted byte-for-byte).

**Validation, never inference.** A partial is admitted only if it is a JSON object of a known
`PARTIAL_CONTRACT_VERSION`, carries *this* invocation's id, names a `job_id` in the live request,
matches the job's source through the existing `_same_source`, and has mapping-typed
`semantics`/`timings`. Every file is handled independently, so one bad partial costs its siblings
nothing — eleven rejection shapes are tested that way. A filename is never identity: `safe_job_id` is
lossy, so the payload's own `job_id` plus the source check are the authority. **Duplicate job ids are
rejected and reported, never merged or silently overwritten**: the lowest `job_index` wins, proven
stable under both write orders. Backend telemetry comes from the **highest validated `job_index`**
(`model_load_seconds` accumulates and `batch_size` is reassigned by a mid-batch slot restart), never
from enumeration order, and `peak_vram_gb` — which a partial does not carry — stays honestly unknown
rather than a fabricated `0.0`.

**It cannot fail Stage 5 and it changes no accounting.** The whole helper is contained: any failure
degrades to "nothing recovered", which is exactly the pre-A2 behaviour. R2's submission-first
`run_stats` block is untouched, the per-job loop still only *promotes*, and no counter, key or
increment was added — `qwen_jobs` is still counted once at submission and `batch_seconds` still added
once. Nothing is deleted: a recovered partial is read and left on disk.

**Scope.** `_run_qwen_worker_batch` gained one keyword-only out-parameter, `artifact_sink`, filled
with the request/response paths **before the launch** — the only way the caller can know the path,
since the invocation token embeds `time.time()` and re-minting one would point at nothing, while
globbing `qwen_batch_response_*` would cross invocations. Its return type, `event_callback` and the
retained-artifact `finally` blocks are unchanged. The legacy single-job path, the worker, the prompt,
semantic normalisation, the GUI, batch size, `CACHE_CONTRACT_VERSION = stage5_cache_v3`,
`ANALYSIS_VERSION`, `PARTIAL_CONTRACT_VERSION = stage5_job_partial_v1` and every cache key are all
untouched; cache identity is asserted byte-identical with partials littering the very directory
recovery reads. **No cross-invocation recovery and no cross-run resumability**: a source that was
never checkpointed is still simply re-analysed.

Discovery deliberately lives in `beatsync_fork.qwen_partials.find_partials`, implemented on
`os.listdir`, so `video_analysis.py` keeps containing **no** directory enumeration — that is what
holds "Stage 5 has no cache sweeper and no migration" to a mechanically tested fact, and the existing
guard asserting it passes unmodified. No `glob`/`fnmatch` import was added to the fork package
either; neither is on its curated stdlib allowlist, and a published artifact contract is not worth
widening it for.

One observable delta is pinned rather than left to be discovered: a job with **no** partial now takes
the path a job *absent from a usable response* has always taken, instead of the early return. Its
current-run counters are unaffected (`_bounded_count(None, n)` is 0), it gains in-memory `timings`
whose pre-existing `qwen_frame_count` fallback reaches no cache because the record is never
checkpointed, and it prints one extra "semantic pass incomplete" line.

Two existing negative tests were **narrowed, and strengthened in the process**:
`test_k_no_incremental_worker_response_was_implemented` and
`test_g_no_cache_identity_or_completion_function_learns_about_partials` dropped parent-side
forbidden-name lists that would now ban the feature, and gained positive structural assertions — that
recovery sits inside the unusable-response guard, that it evaluates no completion rule, that no
identity/completion/reuse function mentions a partial, and that the parent never publishes one.
`test_total_batch_failure_behaviour_is_preserved` and every D1 durability assertion pass **unchanged**.

Tests: 5416 passed, 8 skipped (5424 collected) — baseline 5359/8/5367 plus the 57 new A2-S1 tests,
zero failures.

### Added — 2026-10-11 (Stage-5 A1: worker-side atomic per-job partial artifacts)

**The Qwen worker now publishes one small JSON artifact per finished job, next to the response file it
would eventually write.** `stage5_qwen_scene_worker.main()` accumulates every job's semantics in
memory and writes its response **once**, after the whole job loop, so until now a worker that died on
job 100 of 100 discarded 99 jobs of finished GPU inference — the parent's per-job checkpointing (D1)
cannot help, because it only runs after a usable response arrives. Bounding the submission
(`library_prep.DEFAULT_ANALYZE_BATCH_SIZE = 100`) bounds that exposure; it does not close it.

**A1 is deliberately inert, and no durability or recovery improvement may be claimed for it.** Nothing
in the parent reads a partial: `src/video_analysis.py` is **byte-identical** to the base commit, and a
test asserts it mentions none of the new names. Library preparation is still not resumable — a batch
whose worker dies may still need repeating, exactly as `library_prep.py` already says. What A1
delivers is diagnostics (a failed invocation becomes forensically readable for the first time) and the
substrate for A2, which is where recovery and that documentation sentence legitimately change.

**The worker emits evidence; the parent will judge it.** A partial carries the job's `semantics` and
`timings` **verbatim** — the same objects `_run_semantics_for_video` returned and the same ones the
final response would have carried — plus `partial_contract`, `invocation`, `job_index`, `job_total`,
`job_id`, `video_file` and an optional diagnostic `backend`. It carries **no verdict**: no
`ai_enabled`, no completion flag, no requested-candidate set. `_qwen_job_completed` and
`_cache_entry_is_complete` remain the only completion rules, and evaluating either in the worker would
be the second rule `.claude/rules/stage5-cache-durability.md` forbids. A partial is therefore written
for **every** job that returns, including one that decoded nothing or produced zero valid tags —
filtering by "looks complete" would require exactly that forbidden second rule.

**Identity is the parent's, echoed.** The filename is
`{response_stem}_job_{job_index:05d}_{safe_job_id}.partial.json`, reusing the worker's existing
`_response_prefix` sibling convention (`*_llama_server_ctx*_stdout.log`, `*_llama_frames`). So partials
need no new directory, no new identity formula and no knowledge of `VIDEO_ANALYSIS_CACHE_DIR`: the
parent mints the response path once per launch and the worker only echoes its stem as `invocation`. The
job index disambiguates filenames and names the loop position; it is explicitly **not** a fix for
duplicate job IDs, which would collapse the parent's own `job_to_video`/`selected_by_job` mappings
*before* the worker is launched (they cannot today — `analyze_video_sources` numbers jobs with
`enumerate(existing, 1)`). Sanitisation is lossy, so the filename is a hint and the payload's exact
`job_id` is the authority; `safe_job_id` is pinned against the real worker `_safe_file_token` by
executing it.

**Atomicity and failure containment.** `write_partial` mirrors `_save_cache`: a **unique**
same-directory `tempfile.mkstemp` temp, `flush`, `os.fsync`, `os.replace`, best-effort own-temp
cleanup. Never a shared `path + ".tmp"` — that was the measured D1 collision where one writer's
`os.replace` published the other's payload while reporting success. `PROCESS_CRASH_ATOMICITY` is
tested for this writer rather than inherited: the target is never opened for writing at all, a failure
at serialisation or at `os.replace` publishes nothing and leaves no temp, and an already-published
partial survives a failed rewrite intact. **`POWER_LOSS_DURABILITY` is not claimed** — the temp is
fsynced, the containing directory is not. A write failure can never cost a Qwen job that has already
spent GPU minutes: everything is contained and reported as an ordinary human stdout line, catching
`Exception` only so `KeyboardInterrupt`/`SystemExit` still propagate. A missing or broken fork package
degrades to "no partials" through the same guarded import the progress protocol already uses.

**No cleanup code, by design.** Published partials live in `input/video_analysis_cache/`, which project
policy preserves deliberately — including the retained `qwen_batch_request_*` /
`qwen_batch_response_*` files. A retention policy is a separate product-owner decision; a test asserts
the only removal anywhere in the module is `write_partial`'s own temp. Expected growth is roughly a
doubling of an already-unbounded term: a partial holds the same semantics the response holds, split per
job (~8–14 KB typical, ~95–160 KB at the 120-candidate bound).

**Explicitly not in this change**, and each excluded on its own merits rather than by omission:
parent-side recovery (A2); per-job exception isolation in the job loop, whose motivating example turned
out to be false — an unopenable source does **not** raise, it returns a 0-tag job; any change to the
invocation token, which is a pre-existing hardening question and not required for A1 correctness; and
any change to batch size, cache cleanup or cross-invocation recovery. The job loop keeps its fail-fast
behaviour, the response is still one write after the loop, the legacy single-job response shape is
unchanged, no progress protocol kind was added, and `CACHE_CONTRACT_VERSION = stage5_cache_v3` /
`ANALYSIS_VERSION = auto_av_analysis_v8_llama_vulkan_batched` are untouched. No cache was invalidated
and no record gained a field.

Two existing guards were **narrowed or widened, never weakened**.
`test_k_no_incremental_worker_response_was_implemented` drops exactly one forbidden name
(`write_partial`, which the worker now legitimately calls) and gains positive assertions that the
response is still written once after the loop, that A1's publication really exists, and that
`video_analysis.py` consumes no partial — so "library preparation is not resumable" is now proven
rather than inferred from an absent string. `test_media_neutral_semantics.py`'s `stage5_side` tuple
gains the new module, extending the Stage-5-side ban on `master_seed`/`director`/`proposal`/`freestyle`
to cover it. `test_no_runtime_dependency.py`'s curated stdlib allowlist gains `tempfile` with the same
justification `copy` (L2 V1) and `statistics` (Director V2) carry; the fork package remains provably
free of the upstream runtime.

### Maintenance — 2026-10-11 (instruction-map completeness and its mechanical guard)

**Documentation and tests only — no application executable change.** No `src/` file, no
`.claude/rules/` file and no D0 evidence file was touched. Cache identity, rendering, Stage-5 worker
policy and AI processing are all unaffected: `CACHE_CONTRACT_VERSION` and `ANALYSIS_VERSION` are
unchanged, and nothing here can alter a render or a cache key.

**The defect.** The root `CLAUDE.md` nominates `docs/claude/README.md` as the map of the instruction
architecture, which makes its *Subsystem rules* table a contract rather than a convenience. Two
scoped rules had been missing from it since they were introduced: `.claude/rules/l2-stage-cache.md`
(L2 stage caching, **PR #36**) and `.claude/rules/render-worker.md` (the C3-R1A render lifecycle and
cancellation contract, **PR #37**). Both carry valid `paths:` frontmatter and both load correctly —
the rules worked, but anyone navigating by the documented route could not see that they exist. At the
base commit the table listed 19 of the repository's 21 scoped rules; it now lists all 21, of 22 rule
files total (`operating-policies.md` is the one deliberately unscoped rule and belongs in the layer
table, not among the conditional subsystem rules). The README stays a routing map: each new row
records the rule's scope, not its contract.

**The guard.** `tests/test_instruction_map.py` makes this class of drift mechanically detectable
instead of relying on review. It reads the repository files directly, imports no application module
and is stdlib-plus-pytest only, so it runs on bare CPython with the rest of the suite. It parses the
*table* under `## Subsystem rules` and inspects only its first column — deliberately not a whole-file
substring search, which would be satisfied by a rule name appearing in prose or in the
reference-document table. It asserts that every scoped rule is mapped, that every mapped basename
resolves to a real file (the reverse direction), that `operating-policies.md` appears in the layer
table and never as a subsystem rule, that every scoped rule has correctly bounded frontmatter with a
non-empty `paths:` list, and that duplicate rows fail. Malformed frontmatter — unterminated, missing
`paths:`, or an empty list — is rejected with a diagnostic that names the file and the consequence.
The frontmatter parser accepts both the quoted entries used by most rules and the bare entries used
by `l2-stage-cache.md`.

Verified against the pre-fix base commit in an isolated scratch copy: the completeness check fails
there with `scoped rule(s) missing from the Subsystem rules table: l2-stage-cache.md,
render-worker.md`. Dropping either recovered row, fabricating a reference to a nonexistent rule, and
duplicating a row each fail by name on the corrected map.

### Maintenance — 2026-10-10 (D0 residual documentation closure)

**Documentation only — no executable change.** Closes the two non-blocking follow-ups left open by
the D0-E2 merge. The accepted decision is untouched: 16 identity workers stay, the cold HDD penalty
remains an accepted trade-off, and `CACHE_CONTRACT_VERSION`, `ANALYSIS_VERSION` and
`_CACHE_IDENTITY_WORKER_CAP` are unchanged. No new measurement is claimed.

**F1 — archival harness safety warning.** `docs/claude/d0-cold-identity/README.md` now separates the
safe offline verifier from the historical runners: `verify_d0.py` is read-only, stdlib-only and needs
no elevation, while `harness/run_cold_sweep.ps1` and `harness/run_replacement_slots.ps1` require an
elevated PowerShell and purge the operating system's standby file cache **machine-wide** via
`RAMMap64.exe -Et`, so they must not be run casually on a production or actively used machine. The
archived harness itself is **not** modified. Because that README lives inside the hash-verified
evidence package, its `INVENTORY.sha256` entry is restated to the new digest/size
(`508ebbc2…`, 13713 B) and the header byte total updated; **all 17 other hashes — every measurement,
manifest, key dump, transcript, plan and harness file — are unchanged.**

**F2 — historical worker-performance docstring.** `_cache_identity_workers`' docstring in
`src/video_analysis.py` now states that its warm table is the earlier **1672**-source L1B campaign
and that D0 later measured an **1815**-source library, differing in the middle of the range
(**worker 8: 1.088 s / 6.02x versus 1.6973 s / 3.90x**) while the endpoints stayed close. Both stand
as measured within their own context; neither corrects the other. Docstring text only — the AST
excluding docstrings is identical, so no signature, constant, import or statement changed.

### Maintenance — 2026-10-10 (D0 evidence archival and documentation precision)

**No code change.** Closes the five accepted MINOR findings from the independent review of the cold
cache-identity decision below. The decision itself is **unchanged** — 16 workers stay, the cold
penalty remains an accepted trade-off, `INTER_BATCH_CACHE_SURVIVAL` and `NVME_SSD_STATUS` remain
`UNMEASURED` — and no runtime, test, script, cache-contract or analysis-version file was touched.

**M3 — the evidence is now durable.** `docs/claude/d0-cold-identity/` carries a curated, committed
package: all 17 measurement slots with raw cold/warm durations and reset telemetry, the frozen
1815-entry source manifest, one canonical ordered cache-key dump plus the SHA-256 of all 18 (the
identity-invariance proof), the pre-registration and its amendment, the run transcripts, the
measurement harness, and the D0 write-up. `verify_d0.py` recomputes all ten medians, every cold step
and warm ratio, both cumulative crossover models and **both headline digests**
(`96bc14cd…` manifest, `bed9efdd…` ordered keys) from the stdlib alone, and exits non-zero on any
mismatch. Previously this evidence existed only under `C:\tmp`, which `PCBUS-HK-v1` forbids as a sole
location. Deliberately excluded and documented: 34 zero-byte RAMMap I/O files, 17 byte-identical key
dumps (hashes retained), and per-slot telemetry folded losslessly into `measurements.json`; the
immutable full archive is named in the package README.

**M1 — `w4` versus `w8` is qualified per axis.** The earlier "worker 8 is faster on both axes" is
withdrawn as categorical. On medians w8 dominates, and its **warm** advantage is established
(completely separated samples), but its **cold** advantage is **not**: a 0.2536 s margin on ~114 s
with overlapping three-run samples — the only adjacent cold pair in the sweep that is not separated.
The practical conclusion is unchanged, because a cold tie plus a better warm still leaves w4 with no
argument for it.

**M2 — dispersion and exclusions are now disclosed.** Every accepted observation is recorded with
units. **8.20x is a median warm ratio, not a guaranteed speed-up**: worker 1's warm runs spanned
6.4925–11.7589 s, and the same three runs admit ~5.5x–15.0x. The two slots excluded by the
pre-registered `standby_after ≤ 200 MB` ceiling (`d0_a1_w1` 429.2 MB, `d0_a2_w2` 514.8 MB) are named
with their criterion; re-including them moves worker 1's cold median *up* to 99.6103 s, so the
exclusion flattered the **rejected** alternative and the crossover still lands on scan 4.

**M4 — `w8` versus `w16` is recorded as a conditional comparison.** w8 is 16's nearest rival: better
cold by a cleanly separated 1.7121 s, 2.10x worse warm (that warm leg overlaps at n=3). Under the
same cold-first / fully-warm-subsequent model w16 overtakes it at **2.9231 scans**, i.e. from the
third full scan — one earlier than it overtakes worker 1. Stated as a model, never as an observed
production threshold.

**M5 — a modelled value is no longer labelled measured.** "The absolute identity-policy difference is
measured in seconds to minutes" is corrected: **measured** is +16.2721 s on one controlled-cold scan
and −5.8080 s per warm repeat; the ~88.3 s "minutes" figure is a **19-scan model output**. No
replacement percentage is introduced.

Also recorded, without changing any historical measurement: **H2 and D0 are independent campaigns**
whose 1-vs-16 cold figures differ (98.190/115.806 s versus 99.5217/115.7938 s) because they are
separate runs — each D0 median falls inside H2's reported range for its setting, so they corroborate;
neither corrects the other, and a quoted figure must name its campaign. The **L1B 1672-source warm
table** is marked historical and superseded for the intermediate worker counts (worker 8: 1.088 s /
6.02x there versus 1.6973 s / 3.90x in D0); the matching figures in `_cache_identity_workers`'
docstring in `src/video_analysis.py` were deliberately **not** edited, since this change touches no
runtime file — realigning them is a separate proposed task. The archived `D0_RESULT.md` carries one
inline-marked correction: 100.6211 s and 110.7998 s are the **excluded** slots' cold timings, not the
replacement slots', which measured 99.1686 s and 110.0748 s.

### Maintenance — 2026-10-10 (Cold cache-identity regression decision)

**No code change.** Decides the open `COLD_PARALLEL_IDENTITY_REGRESSION` finding recorded by H2
below. The current 16-worker default is **retained**, and the measured cold penalty on a mechanical
HDD is accepted as an explicit product trade-off.

```
COLD_PARALLEL_IDENTITY_REGRESSION_STATUS = ACCEPTED_TRADE_OFF
PRODUCTION_CHANGE_REQUIRED               = NO
```

H2 had measured cold at only 1 and 16 workers, leaving open the hope of an intermediate setting with
near-worker-1 cold cost and most of the warm benefit. D0 swept every already-supported setting on the
same frozen 1815-source library (manifest `96bc14cd…`), through the same real
`_compute_cache_paths_parallel`, with the same `-Et` standby-list purge before each timed run, a
balanced order frozen before any timing, and 3 valid controlled-cold runs per setting each with its
own immediate no-reset warm control:

| workers | cold median | warm median | warm speed-up | frontier |
|---|---|---|---|---|
| 1 | **99.5217 s** | 6.6150 s | 1.00x | PARETO (best cold) |
| 2 | 110.3139 s | 3.7322 s | 1.77x | PARETO |
| 4 | 114.3353 s | 2.0465 s | 3.23x | **DOMINATED by 8** |
| 8 | 114.0817 s | 1.6973 s | 3.90x | PARETO |
| 16 | 115.7938 s | **0.8070 s** | **8.20x** | PARETO (best warm) |

The cold regression turned out to be **front-loaded at the 1→2 transition, which is the largest single
increase (+10.7922 s) — but additional cold cost remains at higher worker counts.** w2→w16 adds a
further +5.4799 s, giving +16.2721 s in total from w1 to w16; the individual steps are
`1→2 +10.7922`, `2→4 +4.0214`, `4→8 −0.2536`, `8→16 +1.7121` s, so w2 through w16 span 5.4799 s while
w4/w8/w16 form a tighter cluster spanning 1.7121 s.

Worker 1 is therefore the only setting that avoids the regression, at 8.20x warm cost, and there is
**no universally superior static replacement**: workers 1, 2, 8 and 16 all sit on the cold/warm
frontier and **only worker 4 is dominated**, by worker 8, which is faster on both axes. Nobody should
choose 4. That conclusion follows from the frontier and the measured cold-versus-warm trade-off — not
from the cold curve being flat above worker 2, which it is not. Partial concurrency is the poor
bargain: w2 already surrenders +10.7922 s of the +16.2721 s cold cost for only 1.77x of the available
8.20x warm speed-up.

Repeating the same full scan under the illustrative cold-first / fully-warm-subsequent model, worker 1
leads by 16.2721 s / 10.4641 s / 4.6561 s at 1 / 2 / 3 scans and worker 16 first leads at the fourth
by 1.1519 s (continuous crossover 3.8017 scans, i.e. more than 300 outstanding sources at the default
batch size of 100). **That is a conditional model statement, not an observed production threshold.**
`INTER_BATCH_CACHE_SURVIVAL = UNMEASURED` — a long Qwen batch runs between scans and whether it evicts
the bounded fingerprint windows was never measured, so the real mix of fully warm, partially warm and
cold later scans is unknown, and the real cumulative crossover with it. Identity evidence is stated in
absolute seconds; **no share of Stage 5 or of total preparation wall time is claimed**, because the
historical 41-source / 490.8 s Qwen figure is an order of magnitude only.

Two corrective strategies were examined and rejected on the measurements.
`STORAGE_DETECTION_REQUIRED = NO`: media type does not observe OS file-cache state, which is the
variable that decides the trade-off — a mechanical HDD can have a perfectly warm identity scan, so
"HDD → worker 1" would discard the measured warm benefit on that same HDD. There is also no seam for
it (no storage-type detection, no Win32 storage IOCTL, no `ctypes` storage code, no PowerShell storage
query, no path→volume→device mapping), so adding one is a platform dependency D0 does not support.
`ADAPTIVE_RUNTIME_SIGNAL = NOT PROVEN`: no robust production-safe cold/warm signal was measured, and
process-local invocation history is not OS file-cache authority. `NVME_SSD_STATUS = UNMEASURED`, and
the decision does not depend on SSD behaviour.

**The identity contract is unchanged.** D0 reconfirmed exact invariance: one ordered digest across all
35 identity computations at 1, 2, 4, 8 and 16 workers, with 0 `None` results, 0 exceptions, 0 manifest
drift, 0 duplicate positions and 0 cache payload writes. `CACHE_CONTRACT_VERSION` and
`ANALYSIS_VERSION` are untouched, no cache was invalidated, and
`BEATSYNC_CACHE_IDENTITY_WORKERS` remains available for benchmarking. Worker count is still execution
policy only.

This is **acceptance, not a fix** — the cold regression remains historically true and is not resolved
by code. It should be revisited only on bounded evidence: real user evidence that first-touch identity
latency is materially harming the workflow; an inter-batch cache-survival measurement showing repeated
full scans are mostly cold *and* the identity cost is product-significant; a material change to the
source-library workflow; a robust storage-agnostic cold/warm signal becoming available; SSD/NVMe
measurements revealing a different policy opportunity; or source counts growing until the absolute
regression becomes material.

### Maintenance — 2026-10-10 (H2 — controlled cold cache-identity benchmark, 1 vs 16 workers)

No code change. Closes the `NOT MEASURED` gap that *Performance — 2026-10-04 (Stage-5 Bounded Cache
Identity Parallelism R1)* shipped with, and that `.claude/rules/stage5-reporting.md` recorded as "not
a measurement of the ~103.8–110.5 s first-touch case under parallelism … do not claim a cold parallel
improvement … until one is measured on Windows against the exact candidate". It is now measured, and
**it is a slow-down, not an improvement.**

Measured on the real Windows library (now **1815 sources**, 45.7 GiB, on `J:` — a `WDC WD30EFRX`
mechanical HDD) through the real `_compute_cache_paths_parallel`, with a controlled standby-list purge
before every timed run and an immediate no-reset warm control inside every slot. Median of 3 valid
runs each, in the balanced order `1,16,16,1,1,16` frozen before any timing was observed:

| | worker 1 | worker 16 | ratio |
|---|---|---|---|
| controlled **cold** | **98.190 s** | **115.806 s** | **0.8479x — 17.9 % slower** |
| immediate **warm** control | 6.585 s | 0.767 s | 8.5838x |

The warm figure reconfirms L1B's 8.77x on a larger library; the cold figure inverts it. The groups do
not overlap — every worker-16 cold run (115.185–116.135 s) was slower than every worker-1 cold run
(97.933–103.280 s), with worker-16 spread of only 0.950 s — so this is not noise.

**Classification: `H2_RESULT_CATEGORY = D — COLD_PARALLEL_REGRESSION`, recording a new maintenance
finding `COLD_PARALLEL_IDENTITY_REGRESSION`.** The 16-worker path is a proven warm-cache optimisation,
**but** H2 establishes a cold first-touch regression on this measured mechanical-HDD workload — and
production currently applies that same default in both cache states. This entry **records** the
regression; it does not correct it, and the correction strategy is a separate future decision.

The finding is scoped deliberately: it is measured on this 1815-source mechanical-HDD library, applies
to controlled first-touch/cold cache identity, is **not** proven universal across storage devices, and
**does not affect identity correctness**. It is **not** a general regression of the parallel
implementation — warm behaviour remains strongly beneficial.

Separating what was measured from what explains it: the *measured fact* is that worker 16 is 17.9 %
slower cold on this workload. The *supported interpretation* is that the result is consistent with
seek/readahead contention on a mechanical HDD — 16 concurrent readers over scattered source files can
increase physical seeking and disrupt sequential readahead, whereas the warm result is consistent with
those bounded fingerprint reads being served predominantly from the OS file cache rather than
requiring the same cold disk access, so the `stat` plus bounded-fingerprint work parallelises cleanly.
**H2 measured the timing effect, not the storage mechanism**: it did not instrument seek counts,
storage queue depth, readahead decisions or head movement, and it did not establish that any
particular warm read avoided the disk, so the mechanism is not asserted as fact. The *open question*
is cold behaviour on SSD/NVMe, which remains **unmeasured**; the sign is therefore not generalised
beyond this HDD.

**Identity parity is exact**, which is the contract the worker knob is bound by: a single ordered
`sha256` over all 1815 positions across every worker-1 and worker-16 run, 0 `None` results,
0 exceptions, 0 manifest drift, 0 duplicate positions, identical frozen source manifest and identical
backend/config tokens throughout. `CACHE_CONTRACT_VERSION` and `ANALYSIS_VERSION` are untouched and no
cache was invalidated.

Getting a trustworthy cold state was itself the hard part, and the first attempt failed. A driver
purging with RAMMap `-Es` produced six "cold" slots that were all warm (each within ~1–2 % of its own
warm control) because `-Es` is **Empty System Working Set**, which *demotes* cached pages onto the
standby list instead of discarding them — standby *rose* 895 MB across the purge. The correct
operation is `-Et`, **Empty Standby List**, confirmed from the RAMMap 1.63 binary's own usage string
(`-E[wsmt0]`) and menu resources rather than from recollection. `-Et` drove standby from 7 559.7 MB to
0.5 MB and was accepted only after a two-cycle warm→cold→warm→cold validation, plus a per-slot
telemetry condition and a cold/warm ratio floor fixed before the run. The invalid attempt is retained
in task evidence with its reason rather than discarded; its warm scaling and identity parity remain
valid and are the 8.58x reconfirmation above.

This measurement ran entirely against a frozen out-of-repository source export: 0 Qwen jobs,
0 `analyze_video_sources` calls, 0 cache payload writes, 0 renders, and no writes to production
`input/` or `output/`. It is an identity-phase benchmark only — no full Stage-5 speed-up or slow-down
may be inferred from it.

**The historical ~69 s full-call result remains unreproduced, but H2 now strongly explains its
cold/warm shape** through controlled identity-I/O measurement
(`HISTORICAL_69S_STATUS = STRONGLY_EXPLAINED_BUT_NOT_REPRODUCED`). It is not reproduced because that
figure came from ~845 sources through a full `analyze_video_sources()` call, which H2 never made. It
is strongly explained because controlled first-touch identity repeatedly measures ~98–100 s serial
against ~6.6 s warm on the larger real library — the same order of magnitude and the same direction as
~69 s versus ~3.2–3.4 s, which supports identity I/O and OS file-cache state as the explanation for
that shape. Neither `RESOLVED` nor `REPRODUCED`; nothing here retcons the original number.

### Fixed — 2026-10-10 (installer tool idempotence)

Two defects made `scripts/install.ps1` re-download bootstrap tooling it already had. No application
runtime code is involved, and no model, Python or FFmpeg pin moved.

**A valid llama.cpp `b9842` is no longer replaced because its version arrives on stderr.**
`llama-cli.exe --version` writes to stderr and leaves stdout empty (measured: exit 0, stdout empty,
`version: 9842 (6f4f53f2b)` on stderr). The old probe was `& $CliExe --version 2>$null`, which
discarded exactly the text it needed — and under the Windows PowerShell 5.1 that `install.bat`
launches, with `$ErrorActionPreference = "Stop"`, redirecting a native command's stderr *throws* a
`RemoteException`. So the probe did not merely come back empty, it landed in the `catch` branch, and
a perfectly good pinned build was re-downloaded and replaced on **every** run. Version probing now
goes through an explicit `Invoke-NativeProbe` helper that redirects both streams to temp files
outside the repository, preserves the native exit code, and reports a failed launch as exit `-1` so
callers treat it exactly like a wrong version. The naive `2>&1` fix was measured too and throws as
well, with the version line itself as the exception message. The matched build number is now derived
from `$LlamaBuild` rather than restated in the probe; the one remaining `version:\s+9842` literal is
a tripwire that is compared against the derived pattern and throws if they disagree, so moving the
pin fails loudly instead of silently matching nothing.

Both pinned-version comparisons were also tightened from a trailing `\b`, which matches between `0`
and `-` and so accepted `uv 0.13.0-rc1` as satisfying a `0.13.0` pin. That was found by measuring
the predicate against near-miss strings, not by reading it.

**UV is pinned to `0.13.0`, archive-verified, and retained after a successful install.** It came
from a floating `/releases/latest/download/` URL, so each run could install a different, unaudited
build of the tool that resolves and installs every other dependency — and then cleanup deleted the
whole `bin\uv` directory on success, forcing another download next time. UV now comes from the
pinned release, its archive is checked for exact size (15,722,003 bytes) and SHA256 before it is
extracted, and `bin\uv\uv.exe` is kept. A retained executable is reused only if it reports exit 0
*and* the exact pinned version; anything missing, wrong or unprovable is replaced. The installer
re-proves UV **after** cleanup, so retention itself is what gets verified before it reports success.
Download caches stay transient — `bin\downloads\` is still removed wholesale, so idempotence never
comes to rest on a cached archive.

Measured on Windows against an isolated copy of the verified portable runtime: run 1 reused
llama.cpp with **zero** llama archive downloads and fetched UV exactly once; run 2 reused both, with
zero llama and zero UV archive downloads, and the llama executables and `uv.exe` were byte-identical
before and after. This is **tool-asset reuse, not offline installation** — the installer still
resolves and installs packages from the network on every run.

Adds `tests/test_installer_contract.py`, the repository's first dedicated installer test: 37 checks
read the real `install.ps1` as source and assert the pins, the stderr-safe probe, the UV integrity
constants, the reuse/replace decisions and the retention rule. It runs on a bare CPython with no
PowerShell, Windows, network, portable runtime or model assets. Against the unmodified installer 19
of them fail.

### Maintenance — 2026-10-10 (Freestyle V1 Windows runtime acceptance)

No code change. Closes the `FREESTYLE_WINDOWS_ACCEPTANCE` debt that v0.1.0 shipped with — the one
recorded under *Added — 2026-10-04 (Freestyle V1)* below, which states that the acceptance run "was
**not** re-run against the reconstructed module, and could not be". That entry is left exactly as
written; it was true when written, and this entry supersedes it rather than rewriting history.

Freestyle V1 was re-verified on Windows against the **published v0.1.0 source**
(`fe84ef3a2c1c72cc1758bf9afaffd440637f6fd5`, tree `7b9b2c46`), exported clean and imported with an
isolation and module-provenance guard, on the RC1-verified portable runtime. The **original fixture
was recovered** from retained task evidence — the same 72 s track and the same three sources, hash
verified — so the historical cut counts are directly comparable rather than re-baselined.

All of it reproduced exactly: OFF **47**, every section `Base` **47**, `drop=High Energy` +
`intro=Cinematic` **43**, and a repeat run **43** with the identical timeline and plan hash. The
per-section counts matched too (OFF `intro 9 / drop 17 / verse 7 / finale 14`; ruled
`8 / 14 / 7 / 14`). OFF and all-`Base` produced an array-equal timeline, changing only the `drop`
rule left every other section untouched, each of the four real FFmpeg renders came out at 72.000 s
and exactly 2160 frames, and every post-warm-up condition hit the Stage-5 cache 3/3 with zero Qwen
jobs — a Freestyle change never invalidates media truth. 48/48 acceptance checks passed.

The reconstructed `freestyle.py` therefore behaves as the original implementation did, and
`.claude/rules/freestyle.md` no longer carries its "not re-verified for the current `freestyle.py`"
caveat. The historical 0.1.0 entries are unchanged.

## 0.1.0 — 2026-10-09

First tagged release of the Digital Union fork. Everything below was previously recorded under
`Unreleased` and is carried over unchanged; no entry has been rewritten, reordered or summarised.

### Fixed — 2026-10-09 (v0.1.0 RC0 release blockers)

Two independent corrections found by the v0.1.0 release candidate review.

**1. AI Director V2: intent evidence basis, and a truthful read-out.**

Every present semantic axis now carries a required `basis` of `requested` or `associated`, and
deterministic product policy decides which may reach an execution control. The system prompt and
model schema become the exact RC0-P3 evidence bytes
(prompt `4e43d0cb…40e928e8`, schema `d841b142…95cb37d4`); the model, installer, llama.cpp build and
media adapter are unchanged, and it is still one model call.

RC0-P0…P2 measured five materially different prompt wordings trying to stop the 4B model inferring
`source_variety` from mood alone, and none worked: a style-only instruction such as *"Let it come
apart at the seams."* kept producing an unrequested source-breadth preference that changed the
render. Asking the model to suppress the thought failed; asking it the separate question *"was this
requested?"* did not.

`basis` is not a confidence value and not a seventh dimension. It answers whether the user expressed
the preference, while `strength` still answers how much they want it, and the two are independent —
a faintly-put real request is `requested` with a small strength. A strength threshold was measured
and **rejected**: explicit breadth requests span 20…100 and overlap style-inferred emissions, so the
only threshold that rejects every style-only emission also discards 12 of 32 genuine requests.

```
cut_pacing · scene_reading · motion_preference            both bases actionable
impact_accents · section_reactivity · source_variety      requested only; an associated
    reading resolves exactly as an omitted axis — the control stays at 50, at any strength
```

`resolve_semantic_intent()` owns the policy so the GUI, the media adapter, Apply and any future
non-GUI caller share it. The raw intent is never filtered in place — it is provenance. Because
`basis` resolves *before* the media step, a suppressed association arrives as BASE 50, the
adapter's `BASE > 50` gate cannot fire, and FINAL stays 50 with no adjustment.

`basis` also created a divergence the read-out could not previously have: the model's `explanation`
describes its **raw** reading while the recipe shows what was **applied**, and on a requested-only
axis those can legitimately disagree. The explanation is left completely alone — never parsed,
rewritten, truncated differently or withheld — and one deterministic line derived from the
structured intent states the difference:

```
Director: ...suggests using more of the available clips rather than reusing a small set...
Not applied (associated, not requested): Source variety - left neutral.
```

The wording is attributed on purpose: it reports a model classification, not a claim about what the
user objectively asked for.

**Accepted limitation.** RC0-P3 measured **2 of 24** very faintly phrased explicit source-breadth
requests as `associated` — direction correct, basis conservative — so those leave Source Diversity
neutral instead of nudging it, and the new line makes that visible rather than silent. A false
negative is a no-op, whereas a style-only false positive changes execution without a request. The
RC0-P4 wording that fixed those two cases was rejected because it also made style-only text read as
`requested`, produced the programme's only wrong direction, and dropped targeted basis accuracy to
98.8 %. There is no claim of 100 % natural-language breadth recall.

`src/gui.py` needed no change. Contract: `.claude/rules/director.md`.

**2. Headless CLI: duplicate Windows source enumeration.**

`video_processor.get_video_files()` ran four separate `Path.glob` passes (`*.mp4`, `*.MP4`, `*.mkv`,
`*.MKV`). Windows `Path.glob` matches case-insensitively, so each real file was returned by two
patterns — measured on this machine as **4 real files producing 8 entries**, which doubled Stage-5
analysis work in the headless path. The GUI folder mode was unaffected.

The passes are kept (they are what supports both extensions in either case on a case-sensitive
platform) and the first occurrence of each real file is retained, identified by
`os.path.normcase(os.path.abspath(...))` rather than by filename — so two directories holding the
same basename stay distinct, and on a case-sensitive platform genuinely distinct differently-cased
filenames also stay distinct. MP4/MKV support, mixed-case files, first-seen ordering and the
existing `ValueError` on an empty directory are all preserved. 4 → 8 before, 4 → 4 after.

### Maintenance — 2026-10-07 (post-C3 contract/documentation consistency)

**Prose only. No runtime behaviour, constant, signature, wiring, assertion, UI copy or cache version
changed.** C3-R1B-b and L2 V1 made a number of *current-state* statements false, and those statements
live in the path-scoped `.claude/rules/*.md` files that `CLAUDE.md` directs every future session to
read before modifying matching source. That made the drift compounding rather than cosmetic.

Corrected to current truth — rendering is **2–4** candidates, sequential, canonical ascending index,
one lifecycle spanning the whole selection, and only `CANDIDATE_LOCAL` continues:

- `.claude/rules/variant-lab.md` — the C2-section line claiming "batch rendering is still deferred
  and a split guard asserts none of that machinery exists" (batch rendering ships; the guard now
  keeps `variant_lab.py` / `creative_recipe.py` free of batch concepts, which is the half that was
  always load-bearing), and the C3-R1A lifecycle line "the whole two-candidate batch".
- `.claude/rules/fork-package.md` — the `render_batch.py` module row, which described "rendering
  exactly two compared candidates" and a selection contract of "exactly two". Now states MIN 2 /
  MAX 4, that over-long selections are refused rather than truncated, that `RENDER_SELECTION_SIZE`
  no longer exists, and that the batch-level cause domain and terminal-candidate restriction are
  R1B-b additions — while keeping the module's purity contract intact.
- `.claude/rules/gui-integration.md` — the wrapper bullet, the Freestyle-tuple cardinality, and the
  routing-table row "C3-R0 render-two-candidates seam".
- `.claude/rules/input-gate.md` — `render_selected_variants_guarded` described as the "two-candidate
  batch wrapper". The gate contract itself is unchanged: every selected candidate still reaches the
  same authoritative live-source gate.
- `.claude/rules/progress-events.md` — the prefix was documented as `Rendering candidate {n} / 2`;
  it is `Rendering candidate {position} / {request.count}`. No batch-owned `ProgressEvent` was
  introduced and no stage/phase/counter semantics changed.
- `.claude/rules/render-worker.md` — the lifecycle example "the WHOLE two-candidate C3-R0 batch ->
  spanning BOTH candidates".
- `.claude/rules/creative-presets.md` — "Still not implemented … L2 stage caching" was globally
  false. The passage now separates **implemented elsewhere but banned in this surface** (L2 Stage-3
  caching and Freestyle V1 both ship; a preset still acquires neither a cache concept nor a section
  mechanism) from **genuinely unimplemented** (source groups, per-section Micro Cuts, a per-section
  Variation Seed, a per-section-instance editor, a shortlisted second Qwen pass, a content-aware
  Director) — recorded so the bans have a stated reason, explicitly **not** as a roadmap.
- `src/gui.py` — six comment/docstring sites. **Comments and docstrings only**: the executable AST is
  proven equivalent to the base after stripping docstring expressions.
- `tests/test_creative_presets.py` — one comment. `_STILL_SPECULATIVE`,
  `_FREESTYLE_ACCEPTED_IN_GUI`, `_FREESTYLE_STILL_SPECULATIVE`, `_PRESETS_ONLY_SPECULATIVE` and
  `_DIRECTOR_ACCEPTED_IN_GUI` are untouched; the file's **full AST is byte-identical**.

**Correct "two" counts were deliberately retained** — they describe architecture, not candidate
cardinality: `gui.py` has exactly **two** `RenderLifecycle` construction sites, there are exactly
**two** mutex-owning render wrappers, and `variant_batch_state` has exactly **two** readers. No blind
`two → 2–4` replacement was performed; every edit was reviewed in context.

**Historical entries below are intentionally preserved.** Phase 2A saying live Qwen progress was not
yet implemented, and C3 V1 saying batch rendering was deferred, were both true when written. History
is not rewritten to look current; this entry records the cleanup instead.

### Added — 2026-10-08 (Content-aware AI Director V2 — semantic intent IR + narrow media adaptation)

**The model no longer speaks BeatSync's control vocabulary.** Director V1 asked the local model for
the six internal creative controls directly. That shape was measured three ways — dense six values,
sparse absolute values, and direction+strength on the internal names — and all three failed the same
ordinary sentence, *"Keep scene choice relatively even across sections."*, which a 2B, a 4B and an 8B
model all read as neutral. The problem was not model size: the language task included "which way
does the `energy_response` slider move?", which the user never said.

V2 replaces that with a **user-semantic intent IR**. The model classifies meaning on six ordinary
editing dimensions — `cut_pacing` (sparser/denser), `impact_accents` (fewer/more), `scene_reading`
(visual/semantic), `section_reactivity` (steadier/responsive), `motion_preference` (calmer/dynamic),
`source_variety` (reuse/diverse) — each with a `direction` and a `strength` of 1..100, and
deterministic code alone maps those onto the controls. None of the six execution control names may
appear in the model-facing prompt or schema; an import-time assertion and a permanent test both
enforce it, and both surfaces are hash-pinned to the exact bytes the evidence was produced against.

There is deliberately **no `0` strength and no `neutral` direction**: both are indistinguishable from
omitting the dimension, and the sparse experiment measured exactly that failure — a model given a
neutral option emitted no-op entries, and a model asked for absolute values collapsed every downward
request onto 50. Omission is the only way to say "leave this alone", and it maps to exactly 50.

**Selected intent model: `Qwen3-4B-Instruct-2507 Q8_0`, text-only.** On the frozen matrices it
reached 100 % strict-schema validity, 14/14 concepts, 10/10 media-control concepts, 0 wrong-direction
answers, 6/6 on the energy cluster that defeated every earlier contract, and **12/12 on an unseen
holdout**, deterministically, at a ~3.5 s median one-shot cost. It is a **third** model asset, not a
replacement: Stage 5 keeps `Qwen3VL-2B-Instruct-Q8_0.gguf` plus its `mmproj` for media semantics, and
there is **no fallback** from the Director to that 2B model — it was measured against this contract
and failed it (8/14 overall, 0/4 downward requests), so a missing Director model reports honestly and
points at the installer instead.

**One narrow media-aware adaptation, and only one.** A prototype proposed four; a value study put all
four through the real Stage-6 planner on real candidate pools across eight fixed Variation Seeds, and
three earned DROP despite being pure, bounded, deterministic and cheap:

- *Semantic Emphasis* is **execution-inert** without Qwen coverage — at 0 % coverage attenuation
  changed no render outcome at all (measured character effect exactly 0.00000);
- *Energy Response* **changed the sign** of its benefit with the direction of the request;
- *Motion Bias* discarded 71–78 % of the requested character for a sign-inconsistent ±0.1 % score
  change, i.e. noise.

Only **Source Diversity** survived, and only upward. On a prepared library with ~4 effective sources
a strong diversity request cannot buy a single extra source, so the extra reuse pressure is pure
score cost; relaxing it recovered **+1.2353 %** mean legacy score across 8/8 seeds with the
unique-source count identical every time. **It is a trade-off, not a free win** —
`adjacent_source_repeats` rose from 19.6 to 28.8 mean — and the proposal says both halves in one
breath. Reuse-direction requests are **never** attenuated: on the same library that was consistently
harmful (4/4 cases, mean −0.4352 %), while diverse-direction requests were consistently positive
(7/7, mean +0.8653 %). The support function measures leverage and is direction-agnostic; the value is
directional, so the direction gate lives in the adapter.

**The model never receives media.** It gets the instruction, the system prompt and the schema — no
frames, filenames, Stage-5 records, counts or summary — so there is no media prompt-injection
surface. The one media fact is read by deterministic local code *after* the model has answered. A
test inspects the real argv and asserts no summary field, no measured number and no `mmproj`/image
argument appears.

**Media adaptation requires a current, fully prepared scan, or it does not happen.** The gate is: a
recorded scan exists; the **live** preparation declaration still describes it (the same cheap check
Analyze uses, because a queued widget change can leave the stored scan behind the screen); the
library is fully prepared; and the summary is provable. Anything else produces the ordinary
semantic-IR proposal with a truthful note naming the reason — *not* a failure, and never described as
a fallback. A partial scan's aggregate describes a subset, and the value evidence was produced on
complete pools.

**Preparation gained one bounded aggregate, at no extra cost.** The scan already loads every reusable
record to decide PREPARED, so it now also counts that source's usable moments there — the one
authorized record-read point — and `build_scan_result` turns the result into the frozen four-scalar
`PreparedMediaSummary` (`candidate_moments`, `effective_sources`, `top_source_share`,
`median_moments_per_source`), with `effective_sources` as inverse-HHI over candidate shares. The
counting sits inside the already-decided PREPARED branch and is exception-guarded, so no shape of
stored candidate data can change a classification verdict; `_cache_entry_is_complete` remains the one
completion rule. No second cache read, no retained record, no write path, and a field count
independent of library size — the record rides in `gr.State`, which deep-copies.

**`DirectorProposal` now carries BASE and FINAL.** BASE is what the intent resolved to and is
provenance only; FINAL is what Apply writes and what the preset label derives from. Both share the
one minted Variation Seed, so the media step cannot look like it re-rolled the clip selection, and
the read-out visibly separates the Director's own reading from the deterministic adjustment —
the model is never credited with the media change.

Unchanged: Generate still writes **zero** execution widgets and Apply is still the one Director
writer of the Variation Seed, the six sliders and the preset label; Create Music Video remains the
only thing that renders; Apply is still not stale-gated, including across a later media change;
`CreativeRecipe.from_mapping` is reused unmodified as the trust boundary for BASE and FINAL alike;
the seed is still minted last, and an invalid answer consumes none. Stage 5 is untouched —
`CACHE_CONTRACT_VERSION` stays `stage5_cache_v3`, `ANALYSIS_VERSION` stays
`auto_av_analysis_v8_llama_vulkan_batched`, and the worker, prompt, schema and request format are
unmodified. llama.cpp stays at build `b9842`; the installer now also requires `llama-completion.exe`
by name, which shipped in the same archive but was never verified, so an otherwise "ready" install
could have had no Director runtime at all.

### Added — 2026-10-07 (C3-R1B-b — render 2–4 candidates, continue past a local failure)

**C3-R1B is complete.** C3-R1B-a made every failure cause truthfully typed and deliberately spent
none of it; R1B-b spends it on exactly two changes and nothing else.

```
selection      exactly 2            ->  a bounded range, MIN 2 .. MAX 4
on failure     every class stops    ->  CANDIDATE_LOCAL continues; everything else still stops
```

- **`RENDER_SELECTION_MIN = 2` / `RENDER_SELECTION_MAX = 4`**, and the exact-size
  `RENDER_SELECTION_SIZE` constant is **gone** with no alias (every consumer was internal to
  `render_batch.py`, verified across `src/` and `tests/`; an ambiguous alias beside a range is how a
  future caller silently reintroduces the two-candidate rule). **Four is a product contract, not a
  tunable:** past candidate 1 the cost is linear with no economy of scale — the only real shared
  saving, the ~15.7 s of Stage 1-3, is already fully banked at candidate 2 by the L2 process cache —
  and C3-R1B/P0 measured ≈67 s for the first candidate and ≈51 s for each subsequent one on the
  NVENC path at ~150 clips, materially more on the serial ProRes path. That puts four in the same
  order as the single render a user already accepts. Still unrelated to
  `CANDIDATE_COUNT_MAX = 12`, which is comparison legibility and costs a millisecond.
- **An over-long selection is refused, never truncated.** Five ticks answers `()`. Silently
  rendering the first four would deliver something the user did not ask for, after they committed to
  the wait. Canonical ascending index order is unchanged — `[3,1,0,2]` renders as `(0,1,2,3)`.
- **The continuation matrix, and the whole of it:**

  ```
  SUCCESS           -> render the next selected candidate
  CANDIDATE_LOCAL   -> record the failure, then CONTINUE
  SHARED_FATAL      -> STOP; remaining candidates NOT ATTEMPTED
  UNKNOWN_FATAL     -> STOP; remaining candidates NOT ATTEMPTED
  CANCELLED         -> STOP; remaining candidates NOT ATTEMPTED
  ```

  Three properties make it safe rather than merely implemented. The decision is read off
  `candidate_outcome.outcome_kind` — **never** the raw `candidate_kind` local — so the *model*
  decides what an unclassified `None` means (`SUCCESS` with a durable path, `UNKNOWN_FATAL`
  without); branching on the raw value would let an unclassified failure continue as "not
  CANDIDATE_LOCAL, therefore carry on". The **loop-head cancellation check still comes first in
  every iteration**, so a `continue` cannot outrun a Stop: a Cancel arriving in the gap after a local
  failure leaves the remaining candidates NOT ATTEMPTED. And nothing is retried or reclassified.
- **"A candidate failed" and "the batch stopped" became independent facts**, which reshaped the
  outcome model. `stopped_on_failure` is **removed** — a boolean meaning "something failed, therefore
  we stopped" cannot be true once a local failure is continued past. `_failed_candidate()` became
  `_terminal_candidate()`, which names only the **last attempted** candidate, only if it genuinely
  failed, and only when work was actually left unrun; a failure on the *final* selected candidate
  stopped nothing and now reads as a count. New single-source `failed` and `cancelled_count`
  properties exclude successes and (for `failed`) cancellations, so a user's Stop is never counted as
  their render breaking.
- **A completed batch has `outcome_kind is None`, even carrying local failures** — deliberately not
  batch-`CANDIDATE_LOCAL`, because that cause belongs to the candidate and the batch carried out its
  policy to the end. Only `CANCELLED`, `SHARED_FATAL` and `UNKNOWN_FATAL` are batch-terminal, and the
  fatal branch additionally requires `len(outcomes) < request.count`.
- **Truthful N-candidate summaries.** `4 / 4 succeeded` · `3 / 4 succeeded; 1 failed` ·
  `2 / 4 succeeded; 2 failed` · `1 / 4 succeeded; 1 failed; stopped on candidate 3` ·
  `1 / 4 succeeded; cancelled during candidate 2` ·
  `2 / 4 succeeded; batch cancelled before candidate 3`. A local failure the batch continued past is
  a **count**, never "stopped on candidate N". One block per **attempted** candidate, and no record
  is fabricated for one that was not attempted; a completed batch never claims any candidate went
  unattempted.
- **Earlier durable outputs are never rolled back** — whatever happens later, local or fatal or
  cancelled. No cleanup path deletes a promoted output, and a later local failure never blanks an
  earlier successful preview.
- **UI: range copy plus one widened textbox.** `INFO_RENDER_CANDIDATES`,
  `PLACEHOLDER_RENDER_BATCH_SUMMARY` and `INFO_RENDER_SELECTED` now say "2 to 4", state that renders
  run in list order, and explain the continuation policy in the user's own terms ("specific to that
  candidate's own settings" vs "affects every candidate equally") without exposing a single internal
  class name. The summary textbox went `lines=10, max_lines=20` → `12 / 28`, because a four-candidate
  summary measures 20–21 lines. **No gallery, no new component, no layout redesign**, and the
  selector is still empty by default — quadrupling the possible commitment makes that more
  load-bearing, not less.
- **The top-level lifecycle terminal state is read from selection exhaustion, not from the last
  candidate** (corrected post-review). The derivation is `CANCELLED` when a cancellation won,
  `FINISHED` when `len(outcomes) == request.count`, `FAILED` otherwise. A first draft kept R1A's
  `session_state[RENDER_OUTCOME_KEY]` read — whatever the final candidate happened to write — which
  was sufficient while every candidate failure stopped the batch and became order-dependent the
  moment `CANDIDATE_LOCAL` continued: `CANDIDATE_LOCAL, SUCCESS` gave `FINISHED` while
  `SUCCESS, CANDIDATE_LOCAL` gave `FAILED`, for two batches with identical counts, identical
  headline and identical batch cause. `RenderLifecycle` belongs to the render **event**, so its
  state answers "what happened to the event", not "did every candidate succeed" — a `SHARED_FATAL`
  on the *final* selected candidate therefore leaves the lifecycle `FINISHED` while the candidate
  keeps its own fatal cause and the summary still reports the failure. The mirrored pair is pinned
  as a regression against the **actual** shared lifecycle the wrapper installed, and the defensive
  `is_terminal()` backstop and abandonment handling are unchanged.
- **A continued-past local failure is never named as the stop cause** (corrected post-review).
  `_terminal_candidate()` still carried one pre-R1B-b assumption: it read *any* non-success,
  non-cancelled last candidate as the one that ended the run — i.e. it read *failure* as *terminal*,
  which since R1B-b are different things. The visible consequence was one false phrase:

  ```
  CANDIDATE_LOCAL, then Cancel before candidate 2
    "0 / 4 succeeded; stopped on candidate 1; batch cancelled"       <- candidate 1 stopped nothing
    "0 / 4 succeeded; 1 failed; batch cancelled before candidate 2"  <- true
  ```

  Terminality is now a **class** test against the new `_CANDIDATE_TERMINAL_CAUSES` —
  `_BATCH_TERMINAL_CAUSES` minus `CANCELLED`, so exactly `SHARED_FATAL` and `UNKNOWN_FATAL`, the two
  the continuation policy actually stops on. `CANDIDATE_LOCAL` is counted as a failure and never
  blamed; `CANCELLED` keeps its own wording; `SUCCESS` stopped nothing. The **dual-truth case is
  unchanged** — a genuine fatal plus a cancellation still reports both, because that fatal really
  was terminal — and the fix is a definition change rather than a formatter special case, so no
  candidate index is treated specially anywhere.
- **The batch-level cause domain is now enforced, not just documented.**
  `RenderBatchOutcome.__post_init__` rejects `SUCCESS` and `CANDIDATE_LOCAL` with `ValueError`:
  `SUCCESS` is a candidate outcome (a finished batch reports counts and has no terminal cause —
  that is what `None` means), and `CANDIDATE_LOCAL` belongs to the candidate the batch *continued
  past*, so it cannot have terminated the run. Allowed explicit values are `None`, `CANCELLED`,
  `SHARED_FATAL`, `UNKNOWN_FATAL`. The sound cancelled-candidate derivation is preserved and the
  model still derives no fatal cause from candidate records.
- **Cancellation and the taxonomy are untouched.** `render_worker.py` and `audio_mixdown.py` are
  byte-identical: one lifecycle already spanned the whole batch, however many candidates, which is
  the clearest evidence the C3-R1A design generalised. `CACHE_CONTRACT_VERSION`, `ANALYSIS_VERSION`
  and `L2_CACHE_VERSION` are unchanged — rendering four candidates is the same candidate render
  repeated sequentially.
- **Verification.** Controlled 4-candidate acceptance over the real handler body, all eight §35
  scenarios PASS with measured execution call order (no media, no portable runtime, nothing in
  `output/` or the production cache touched). Eight mutations demonstrated to fail the permanent
  guards and restored byte-exactly: MAX→5, exact-two cardinality restored, continuation removed,
  continue-after-SHARED_FATAL, continue-after-UNKNOWN_FATAL, continue-after-CANCELLED, loop-head
  cancellation check removed, and the summary blaming the first failure for stopping the batch.

### Changed — 2026-10-07 (C3-R1B-a — truthful failure classification)

**The render path now names why it failed, and that is *all* it does.** C3-R1A shipped the
five-member `RenderOutcomeKind` vocabulary with producers that were not truthful. R1B-a fixes the
foundation and changes **no** continuation policy:

```
before R1B-a    failure -> stop
after  R1B-a    failure -> record the truthful cause -> still stop
```

That zero-policy-change property is load-bearing. `RENDER_SELECTION_SIZE` is still **2**, there is no
3+ candidate rendering, and there is no continue-after-`CANDIDATE_LOCAL`. Those are **C3-R1B-b**,
separately authorized.

What R1A actually did, and why each part was wrong:

```
every AudioMixError   -> CANDIDATE_LOCAL   wrong for BOTH causes that reach that handler
eleven producers      -> key left None     -> silently derived UNKNOWN_FATAL downstream
the batch loop        -> CANCELLED or None -> every other proven class discarded
SHARED_FATAL          -> no producer at all
```

- **`src/audio_mixdown.py` gained four local cause types under the retained `AudioMixError` base** —
  `AudioProbeError`, `AudioMixInputError`, `AudioMixPlanError`, `AudioMixExecutionError`. Every
  pre-existing `except audio_mixdown.AudioMixError` still catches exactly what it caught before, and
  every message is unchanged character for character: `tests/test_audio_mixdown.py`'s 125 cases pass
  with **no assertion changed**. Each of the three narrow wraps forwards its cause's text with
  `str(exc)` rather than rewriting it, so the *type* changes and the reason the user reads does not
  — a test asserts that for all three, and asserts byte-equality between the generated-master
  wrapper and its `AudioProbeError` cause. (A first draft prefixed that one with "Could not verify
  the mixed master: ", which really was a user-facing change in a classification-only milestone.)
- **The cause types deliberately carry no `RenderOutcomeKind`.** The module cannot know whether it
  is running a single render, candidate 1 or candidate 4, so it cannot answer "would every remaining
  candidate fail the same way?". The measured reason this matters: `probe_duration` has four
  production call sites, and the *same four* internal failures resolve to **three different**
  classes depending on the caller. A test asserts the module's executable code never references
  `RenderOutcomeKind`, `RENDER_OUTCOME_KEY` or `session_state`.
- **`SHARED_FATAL` has five real producers**, each proven by showing nothing the candidate resolves
  is an input to the outcome: the live source-gate refusal, the six primary audio/video selection
  failures, the voice preflight, `AudioMixPlanError`, and an `errno.EXDEV` durable promotion.
- **Two R1A classifications were corrected, in opposite directions.** A voice `PlacementFailure` is
  **SHARED**, not candidate-local: `plan_voice_placements` reads only `avoid_drops`,
  `start_delay_seconds` and `min_gap_seconds`, all batch-frozen, while the one candidate-varied
  field reaches the duck floor *after* placement succeeded — and it is unreachable with an empty
  voice selection. Conversely the **SFX preflight is CANDIDATE_LOCAL** even though its root and roles
  are frozen, because *reachability* is candidate state: `smart_mix_active` requires
  `sfx_amount > 0`. Measured through the real resolvers — root master 92, spread 100, full range,
  four candidates — amounts resolve **87 / 87 / 0 / 79**, so with a broken SFX library candidate 3
  renders fine. `SmartMixStructureError` is CANDIDATE_LOCAL for the identical reason; shared
  `beat_info` data does not make a shared *failure* when a candidate can avoid the operation.
- **Every wrapping catch is narrow — `except AudioProbeError`, never `AudioMixError` or `Exception`.**
  A wide catch would swallow a `RenderCancelled` from inside `probe_duration` and report a user's
  Stop as a broken voice clip or a failed mix. `RenderCancelled` is still not an `AudioMixError`,
  `build_mixed_master` keeps both cleanup clauses, and the original probe cause is chained with
  `from exc` so nothing downstream has to read a message.
- **`_promote_output_no_replace()` returns `(message, outcome_kind)`.** Its three branches were
  already structurally separate, so this added no logic: `FileExistsError` → `CANDIDATE_LOCAL` (the
  destination name carries the candidate index and master), `errno.EXDEV` → `SHARED_FATAL`
  (`session_dir` and `output/` are process-global), any other `OSError` → `UNKNOWN_FATAL`. One
  atomic no-replace `os.rename`, no deletion, no copy fallback, no `exists()` pre-check — all
  unchanged — and **the SUCCESS commit point did not move.**
- **The batch loop preserves the full class** instead of only `CANCELLED`, taken solely from
  `RENDER_OUTCOME_KEY` and passed to `RenderCandidateOutcome.outcome_kind` **unchanged**, with no
  filter in between. `durable` remains the sole success authority, and an explicit
  `success`/`outcome_kind` contradiction **raises** — `RenderCandidateOutcome.__post_init__` owns
  that validation and the batch must not sanitize it. A first draft wrapped the hand-off in an
  agreement test and substituted `None` on disagreement; that defeated the invariant the model
  exists to enforce and then published a derived class the producer never named, which would have
  hidden a broken producer contract from C3-R1B-b. Conservative derivation applies only when the key
  is `None`. **The stop condition is unchanged and class-blind.**
- **The defensive original-music fallback probe is `UNKNOWN_FATAL`, unconditionally.** It is
  unreachable in current production — `analyze_beats_auto` guards `y.size == 0` and then sets
  `audio_duration = len(y) / sr`, strictly positive — so this is a frozen forward-safe decision
  rather than a measurement. It was hoisted out of the `build_mixed_master(...)` argument list only
  because an exception inside an argument expression cannot be caught separately from the call it
  feeds; the short-circuit is reproduced exactly and the call still takes no `lifecycle`.
- **No class is ever derived from prose.** Every assignment to `RENDER_OUTCOME_KEY` names an enum
  member explicitly, and a test asserts `gui.py` contains no status-text inspection.
- **`tests/test_render_failure_classification.py` is new** (70 cases) and pins the whole
  producer → class matrix, including the root-92 reachability fixture, the real `_process_video_impl`
  executed end to end for the collision / shared-input / success rows, and the real batch loop
  executed to prove each class survives into `RenderCandidateOutcome` **and** that every class still
  stops the batch. Six mutations were demonstrated to fail the permanent guards and restored
  byte-exactly (SHA-256 verified).
- **Not modified:** `render_worker.py` (five members were always enough; producers were what was
  missing), `smart_mix.py`, `audio_mix.py`, `video_processor.py`, `ffmpeg_processing.py`,
  `auto_mode/*`, `video_analysis.py`, `ui_content.py`, `stage_cache.py`, `variant_batch.py`.
  `render_batch.py` received a docstring correction only — no executable change.
  `CACHE_CONTRACT_VERSION`, `ANALYSIS_VERSION` and `L2_CACHE_VERSION` are untouched, and
  cancellation behaviour is byte-for-byte unchanged.

### Added — 2026-10-07 (C3-R1A — render lifecycle and cancellation)

**A render can be stopped.** One **Cancel Active Render** button stops whichever render is running —
an ordinary Create Music Video click or the whole two-candidate C3-R0 batch — at the next safe point.

```
BOUNDARY_ONLY_CANCEL
  FFmpeg-class subprocess   terminated, graced, killed if needed, REAPED -> then RenderCancelled
  in-flight Stage 5 / Qwen  never hard-killed; effective at the next boundary after it returns
```

- **`src/beatsync_fork/render_worker.py` is new and stdlib-only** (CLAUDE.md's hard rule):
  `RenderCancelled`, `RenderOutcomeKind`, `RenderLifecycleState` with a monotonic transition table,
  the frozen `RenderOutcome`, and `RenderLifecycle` — one cancellation `threading.Event`, one
  lock-protected state machine, one opaque invocation id. It owns no Gradio object, path, `Popen`,
  FFmpeg command, Qwen process, stage data, media identity or cache identity, and keeps no registry
  of lifecycles.
- **`RenderCancelled` is an ordinary `Exception`, deliberately — not `BaseException`.** So every
  broad `except Exception` on the render path names it explicitly *before* the generic handler:
  nine such sites across `ffmpeg_processing.py`, `audio_mixdown.py`, `video_processor.py` and
  `gui.py`, pinned by count and by handler order. Two of them re-raise with **no event at all**,
  because a cancellation must not be narrated as `Final assembly failed`.
- **`lifecycle=None` is byte-for-byte today's behaviour.** The parameter is appended **last with a
  default** at all fourteen seams, and both media runners open with
  `if lifecycle is None: return subprocess.run(..., timeout=timeout)` as their first statement — so
  the headless CLI, `video_processor.main` and every existing caller are unaffected, and no
  positional argument moved. Measured, not asserted: with no lifecycle, no `Popen` is created at all.
- **Quiescence is proven before cancellation propagates.** Each cancellable runner polls its own
  child and terminates → graces → kills → **reaps** it, raising only once the reap returned.
  `create_music_video`'s clip loop calls `executor.shutdown(wait=True, cancel_futures=True)`
  explicitly, stores the exception, `break`s, and re-raises only **after** the `with` block has
  exited. `cancel_futures=True` is independently load-bearing: without it every already-submitted
  future would still run, i.e. the whole extraction continuing after Stop.
- **Exactly ONE lifecycle per top-level render event**, constructed by a mutex-owning wrapper — the
  batch's single lifecycle spans **both** candidates, and the candidate boundary is checked first
  thing each iteration. Terminal-marking happens only in those two wrappers, never in
  `process_video.worker()`, which the batch calls once per candidate: `_transition` silently no-ops
  once terminal, so marking there would freeze the shared lifecycle on candidate 1's outcome.
- **Only a plain string crosses into Gradio.** `render_invocation_state` is a `gr.State('')` holding
  an opaque id; the live object stays in a server-side capacity-one slot holding
  `(invocation_id, lifecycle)` or `None`. `_clear_active_render` clears only if the slot still names
  that id, so a slow abandoned finalizer cannot unregister a newer render.
- **Cancel owns its own concurrency lane** (`CANCEL_CONCURRENCY_ID`), never `RENDER_CONCURRENCY_ID`
  and never Gradio's `cancels=`. The first would queue Cancel behind the render it must signal; the
  second kills the event while leaving the daemon worker alive — the hazard C3-R0 bounded itself to
  two renders to avoid. The handler never takes `_RENDER_LOCK` and touches nothing but the slot.
- **Abandonment is still not cancellation.** `process_video`'s finalizer joins its worker with no
  timeout and no kill, exactly as before; no `finally` anywhere requests a cancellation.
- **The durable `os.rename` promotion is the ONE success commit point**, and the ProRes preview is
  post-commit convenience work. Three explicit branches: `lifecycle=None` is today's blocking call;
  an already-pending cancellation never starts a preview child at all; and a cancellation arriving
  **while the preview child is running** terminates, graces, kills if needed and reaps it through
  `ffmpeg_processing.run_cancellable_media_command` — the one new public entry point to the existing
  reviewed runner, rather than a second copy of its process logic. Either way the partial preview is
  never selected, `preview_path` falls back to the durable `.mov`, and the outcome stays `SUCCESS`:
  the user owns that file. This is the only place a `RenderCancelled` may be swallowed, and the
  exemption is located structurally rather than by a token. A genuine `TimeoutExpired` is not caught
  on either path — a stuck encode is a different fact from a user pressing Stop.
- **A cancelled candidate is reported as cancelled, never as a failure — and so is a cancelled
  *batch*.** `RenderCandidateOutcome.outcome_kind` carries the per-candidate typed cause, validated
  against `success` in `__post_init__`, and the batch reads it from `session_state` rather than
  inferring it from `durable` or from status prose. `RenderBatchOutcome.outcome_kind` carries the
  **batch-level** cause, which exists because one shape is expressible nowhere else: a cancellation
  landing in the gap *between* candidates leaves candidate 1 genuinely SUCCESS and candidate 2 never
  attempted, so no candidate record is cancelled and none is fabricated. That now reads
  `1 / 2 succeeded; batch cancelled before candidate 2` plus `Batch CANCELLED.` / `1 candidate not
  attempted.` / `Earlier successful output was kept.` — rather than blaming a candidate that had just
  succeeded. `SHARED_FATAL` exists in the vocabulary with no producer: telling shared from
  candidate-local apart is what continue-after-failure needs, and that is **C3-R1B**.
- **`RENDER_SELECTION_SIZE` is still 2, and no cache, schema or version constant moved** —
  `CACHE_CONTRACT_VERSION`, `ANALYSIS_VERSION` and `L2_CACHE_VERSION` are untouched.
  `video_analysis.py`, `stage5_qwen_scene_worker.py` and `qwen_progress.py` are untouched **by
  contract**, which is what makes "an in-flight Qwen call is never hard-killed" structural.
- `tests/test_render_worker.py` and `tests/test_render_cancellation.py` are new, and
  `.claude/rules/render-worker.md` is the durable contract. **Eight** deliberate mutations were each
  confirmed to fail them: dropping `cancel_futures=True`, moving the re-raise inside the `with`,
  making the slot clear unconditional, letting the preview downgrade `SUCCESS`, moving the
  post-Stage-5 boundary inside that stage's broad `except`, removing the batch-level cancelled truth
  from the model, dropping it at the `gui.py` call site, and reverting the preview to a blocking
  `subprocess.run`.
- **Controlled Windows runtime acceptance** (task scratch only; no production media, no Stage-5 cache
  mutation, no user output): 4 simultaneously-live real children all reaped and gone from `tasklist`
  at a 0.027 s max cancel-to-quiescent latency; a stale invocation id cannot reach a newer render; the
  C3 boundary case shows a candidate-2 execution call count of 0 with a truthful summary; a
  Stage-5 stub blocked, was cancelled mid-call, ran to **natural completion**, and the boundary
  immediately after it fired with no fallback-sampling laundering and no Stage 6; and a real preview
  child was confirmed alive via `tasklist`, cancelled, reaped and gone in 0.096 s while the durable
  `.mov` survived and the outcome stayed `SUCCESS`.

### Performance — 2026-10-04 (L2 Stage Caching V1 — process-local post-Stage-3 reuse)

**A repeated render of the same track reuses the audio front end and Stages 1–3 instead of
recomputing them.** One entry, in this process only, holding the five facts the pipeline still needs
after Stage 3.

```
HIT   skip librosa.load, normalize, HPSS, detect_master_beat_grid,
      analyze_wave_features, analyze_sections  ->  continue into the existing Stage-4 code
MISS  run the pre-L2 body verbatim             ->  publish, only after Stage 3 succeeded
```

- **The boundary is measured, not chosen for tidiness.** Medians on the real Windows track
  (`Nero - Satisfy.mp3`): audio load 0.502 s, normalize 0.001 s, **HPSS 12.453 s**, Stage 1 0.487 s,
  Stage 2 0.993 s, Stage 3 1.299 s — **~15.735 s** of reusable work, serialising to ~344 KB.
  **Stage 4 measured 0.0076 s and is deliberately NOT cached**: that does not pay for the extra key,
  the extra correctness surface or the resolved-Freestyle key it would need. **Stage 6 measured
  2.930 s and is also uncached**, because every target scenario changes something it reads.
- **Cached: `audio_duration`, `beat_times`, `tempo`, `features`, `sections`.** The expensive raw
  front-end arrays (`y`, `y_harmonic`, `y_percussive`, `beat_frames`, `onset_env`) are deliberately
  *not* retained — nothing after Stage 3 reads them, so keeping them merely because they were
  expensive would hold megabytes of audio per entry for no reuse at all.
- **One entry, process-local, zero persistence.** No LRU, no size knob, no dictionary of historical
  keys, no cache directory, no cache JSON, no pickle artifact. `stage_cache.py` contains exactly one
  `open()` and it is `"rb"`, for the fingerprint; `os.makedirs`, `json.dump`, `pickle`, `np.save` and
  `tempfile` are banned by test. A process restart starts cold, and a hit is never described as a
  disk or persistent cache hit.
- **The key is `(L2_CACHE_VERSION, track identity, effective audio window, Stage 1–3 analysis
  config, use_gpu_requested)`** — frozen and structured, never a concatenated string. Track identity
  is absolute path + `st_size` + `st_mtime_ns` + a bounded BLAKE2b content fingerprint, the accepted
  D2 geometry re-expressed rather than imported (`stage_cache.py` must not import
  `video_analysis.py`). It is the same class of **accidental** stale-result prevention as Stage 5 —
  not adversarial, and no claim is made about bytes outside a large file's sampled windows.
  Unprovable identity means the cache is simply unavailable, never a weak key.
- **`L2_CACHE_VERSION = "l2_stage3_v1"` is a new, independent constant.**
  `CACHE_CONTRACT_VERSION` stays `stage5_cache_v3` and `ANALYSIS_VERSION` stays
  `auto_av_analysis_v8_llama_vulkan_batched`. **No cache migration, no invalidation, no payload
  change** anywhere.
- **No creative state may enter the Stage-3 key**, and that is the whole value: the Variation Seed,
  all six controls, every preset and every Freestyle declaration reach one identical key, so a
  creative change reuses the ~15.7 s and recomputes only from Stage 4 onward. The video source list,
  Stage-5 state, Qwen config, encoder, FPS, voice/SFX settings and output path are absent too — a
  source-library change cannot invalidate cached audio analysis, and an audio change cannot
  invalidate Stage-5 media records.
- **The Stage 1–3 config identity is derived from the real source and guarded against drift.** The
  seven participating fields (`sr`, `hop_length`, `n_fft`, `wave_smooth_beats`, `phrase_beats`,
  `bar_beats`, `section_min_seconds`) are exactly what the front end and Stages 1–3 read today; a
  permanent test re-derives that set from the live source on every run and fails if a field is read
  that the key does not cover. The reverse is asserted too: no Stage-4-only field participates.
- **`use_gpu` separation is conservative, not a parity claim.** Stage 2 has a CPU/CuPy branch and this
  repository has no byte-exact parity contract, so the two *requested* modes key separately. No claim
  is made that their outputs differ.
- **Defensive deep copying on both sides is load-bearing.** `put` stores a `copy.deepcopy` and `get`
  returns one, so the stored graph is never reachable from any caller and a downstream mutation of a
  cache-hit bundle cannot corrupt a later hit. This does not rely on downstream code being careful.
- **Fail open on an ordinary failure; propagate memory exhaustion.** Key creation, lookup, copying
  and an ordinary store failure each degrade to the existing uncached path — no cache, a miss and
  recompute, or reuse lost with the current render continuing. **`MemoryError` is explicitly
  re-raised ahead of that handler**, because turning a failed allocation into a cache miss would
  immediately start the ~15.7 s uncached audio-analysis path at the moment the process has least
  memory for it. `KeyboardInterrupt` and `SystemExit` are not caught at all, being `BaseException`
  subclasses; there is no `BaseException` catch and no bare `except`.

  *(Corrected in R2. R1's code and prose both claimed "`Exception` only, so a `MemoryError` still
  propagates", which is false in Python: `MemoryError` subclasses `Exception`, so the single
  `except Exception` swallowed it. The code now matches the stated intent and the prose matches the
  code; a permanent test asserts the subclass relationship mechanically, another pins the handler
  order, and three behavioural tests prove `MemoryError` propagates at each seam with no Stage 1–3
  recomputation.)*

  Nothing is published before Stage 3 succeeds, so a failed stage cannot poison the entry, and an
  entry stored before a later `MemoryError` stays reusable. Existing `librosa.load`, Stage 1/2/3 and
  empty-audio failures keep their current behaviour exactly.
- **The miss path is the pre-L2 body, proven rather than asserted.** A differential test extracts
  `analyze_beats_auto` from both the authorized base and this revision, runs them against identical
  deterministic stubs and requires array-exact equality of `beat_times`, `tempo`, `features`,
  `sections`, `selected_beats`, `selection_info` and `audio_visual_profile`. Separately, the 39
  statements of the miss branch are byte-identical to base apart from indentation.
- **Truthful progress, with no file touched.** `progress.py`, `progress_view.py` and `gui.py` are
  unmodified. A hit emits a START/END pair for each skipped stage ("Reusing cached beat grid" /
  "… energy and rhythm features" / "… musical sections"), every event carrying `cached=True` and
  **no `elapsed_seconds`** — there is no fresh Stage 1–3 timing and inventing one would be a
  fabricated measurement. The metadata is the cached facts themselves, and the legacy
  `progress_callback` still walks stages 1–3 so an old consumer does not jump to Stage 4.
- **C3 gains reuse with no C3 code change.** `variant_lab.py`, `variant_batch.py`,
  `render_batch.py` and the GUI's C3 orchestration are untouched. Candidate 1 populates the entry and
  candidate 2 hits it because the cache is process-local rather than call-local; there is deliberately
  no explicit "share with candidate 2" mechanism.
- **Windows performance acceptance has NOT been run.** The ~15.7 s figure is the pre-implementation
  measurement that justified the boundary, not a post-implementation claim for this candidate.

Changed: `src/beatsync_fork/stage_cache.py` (new), `src/auto_mode/__init__.py`,
`tests/test_stage_cache.py` (new), `tests/test_l2_stage3_cache_identity.py` (new),
`.claude/rules/l2-stage-cache.md` (new), `.claude/rules/creative-controls.md`,
`.claude/rules/freestyle.md`, `CHANGELOG-FORK.md`.

### Performance — 2026-10-04 (Stage-5 Bounded Cache Identity Parallelism R1)

**The per-source Stage-5 identity scan is now bounded-parallel. Cache identity itself is unchanged.**

Both production consumers of the per-source strong identity scan — `analyze_video_sources()` and
`classify_library_sources()` — computed `_cache_path()` one source at a time, then loaded the record.
The identity half is I/O bound (one `stat` plus the D2 bounded fingerprint, at most 3 MiB read per
source), so it parallelises; the record half was left exactly as it was.

```
before   for each source:  _cache_path()  then  _load_cache()
after    bounded parallel _cache_path phase
         -> results restored to original source order
         -> existing serial _load_cache / classification phase
```

- **Measured warm on the real 1672-source Windows library** (`J:\New folder\Cuts`, ~4.75 GiB of
  bounded fingerprint bytes), against the exact production identity operation: **6.545 s** at 1
  worker, 3.552 s at 2 (1.84x), 1.796 s at 4 (3.65x), 1.088 s at 8 (6.02x) and **0.746 s** at 16
  (**8.77x**). 16 workers is the selected default.
- **Exact identity parity**: **20,064 comparisons, 0 mismatches, 0 `None` results, 0 missing results,
  0 duplicate results.** No key changed, so `CACHE_CONTRACT_VERSION` stays `stage5_cache_v3` and
  `ANALYSIS_VERSION` stays `auto_av_analysis_v8_llama_vulkan_batched`. **No cache invalidation, no
  migration.** `_bounded_fingerprint`, `_video_signature`, `_cache_path`, `_qwen_config_token`,
  `_qwen_backend_signature_token`, `_load_cache`, `_cache_entry_is_complete`, `_checkpoint_cache` and
  `_save_cache` have **zero executable changes**.
- **A controlled cold parallel speed-up is NOT MEASURED, and is not claimed.** First-touch serial
  identity on that library measured **~103.8–110.5 s** (immediate warm serial: ~6.5–10.5 s), which is
  evidence of *potential* user value and nothing more. The historical ~69 s full-call discrepancy is
  **not** declared resolved: identity I/O now strongly explains its shape, but the current real
  library had 417 cache misses, so a full warm `analyze_video_sources()` was correctly not run and the
  exact historical run was not reproduced. Windows acceptance against this candidate is still
  outstanding.
- **Position is the authority, never the path.** `_compute_cache_paths_parallel` writes results into a
  pre-sized list by submission index, so `[A, B, A]` returns `[key A, key B, key A]`: duplicate paths
  stay distinct positions, nothing is deduplicated, and completion order cannot leak into
  `cache_paths`, `results_by_index`, `jobs`, progress numbering, `classifications` or Stage 6.
  Permanent tests force completion order to be the exact **reverse** of submission order rather than
  trusting the scheduler.
- **Backend and Qwen-config identity are still computed once per invocation, by the caller.** No
  worker may call `_qwen_backend_signature_token` or `_qwen_config_token` for itself — per source that
  is the shape measured at 61.7 minutes for 702 sources. The two callers also keep their own
  invocation state and their own `ai_cache_disabled` decision; only the per-source computation is
  shared, deliberately not extracted into a new orchestration abstraction.
- **Failure semantics are the serial ones.** An unprovable identity is still a per-source `None` and
  never fails the phase; an unexpected exception is surfaced through `future.result()` rather than
  laundered into `None`. No retries. When backend identity is unprovable the caller builds the ordered
  `None` results directly — no `_cache_path` call and no thread pool — so one invocation-level failure
  stays one failure rather than becoming 1 + N.
- **The worker cap is hard at 16 because nothing above 16 has been measured.**
  `_cache_identity_workers()` returns 0 / 1 / `min(n, 16)`; `BEATSYNC_CACHE_IDENTITY_WORKERS` is a
  benchmarking override clamped to `1 … min(n, 16)`, with a malformed value falling back to the
  measured default. It is execution policy only: it reaches no signature, no key, no record and no
  contract constant, and a test proves the name appears in none of the identity primitives while
  every worker setting reproduces byte-identical keys.
- **`cache_identity_seconds` changed meaning, deliberately.** It is now the **wall-clock latency of
  the whole bounded phase** rather than a serial accumulation; summing per-worker task durations would
  make the 8.77x speed-up report as a slow-down. `cache_lookup_seconds` keeps its original
  serial-accumulation meaning, because record lookup is still serial. Structural tests pin both
  definitions in both callers.
- **Nothing else was parallelised.** Record loading, hit/miss accounting, job construction,
  classification verdicts and progress remain serial and in source order; the analysis pass keeps its
  existing `_video_analysis_workers` pool and Qwen keeps its existing sequencing. The classifier
  remains read-only with respect to cache records, and its four-verdict vocabulary is unchanged and
  asserted identical at 1, 2, 4, 8 and 16 workers.

Changed: `src/video_analysis.py`, `tests/test_stage5_cache_identity.py`,
`tests/test_library_preparation.py`, `tests/test_scale_diagnostics.py`,
`.claude/rules/stage5-cache-identity.md`, `.claude/rules/library-preparation.md`,
`.claude/rules/scale-diagnostics.md`, `.claude/rules/stage5-reporting.md`.

### Fixed — 2026-10-04 (Legacy Micro Cuts Safety R1)

**The rare half-beat accent layer now keeps its own spacing floor between its own accents.**
`add_rare_micro_cuts` built its occupied set once, before the candidate loop, and never returned an
accepted extra to it. Each candidate was therefore judged against the main grid **only**, so two
accepted extras could each clear the floor against the grid while violating it against each other.

```
before   occupied = the main grid, fixed for the whole loop
after    occupied = the main grid + every extra accepted so far
```

- **Measured, freshly, on merged `main` before the edit.** Funded 200 BPM fixture, 50-cut grid: at
  Micro Cuts 75 a pair **0.3000 s** apart and at Micro Cuts 100 the same, against a **0.3400 s**
  floor, with the budget fully funded (2 and 4 accents). After the fix the closest pair is 2.4000 s
  at both settings.
- **`final_wave_cleanup` never closed it and was never going to.** It enforces
  `peak_energy_min_interval` — 0.30 s, and *divided* by the density factor, so 0.15 s at Cut Density
  100 — which is Cut Density policy. `micro_min_gap` is deliberately density-independent, so the two
  cannot coincide at any setting. The fix therefore belongs in the accent layer, which already owns
  the floor, and no density field was touched.
- **The floor and the budget are unchanged.** Still `max(cfg.micro_min_gap, median_beat * 0.45)`; no
  new floor, nothing density-derived. `enable_rare_micro_cuts`, `max_micro_cut_ratio`,
  `MICRO_CUT_RATIO_CAP`, `micro_percentile` and the four density fields are untouched. This is a
  safety correction, not a retune.
- **A rejected candidate does not consume budget, and that is load-bearing.** The scan continues, so
  a funded render still delivers `max_extra` *safe* accents. The rejected alternative — leaving the
  inserter alone and post-filtering its output with the existing `micro_extra_safety` — satisfies
  every spacing assertion and silently under-delivers the funded budget: measured **1 of 2** accents
  at Micro Cuts 75 and **2 of 4** at 100. A permanent test asserts `len(extras) == max_extra` so that
  shape of regression is loud, and a mutation reproducing it fails that test.
- **Nothing changed on realistic material.** A permanent 25-combination compatibility matrix
  (Cut Density × Micro Cuts, both 0/25/50/75/100) on the real 13-section 123 BPM fixture requires
  `np.array_equal` against a frozen pre-fix reference, and all 25 agree. The collision needs a fast
  tempo — roughly **176–273 BPM**, since it requires `period < 0.34 s` and the layer returns early
  below `median_beat 0.22` — which that fixture never reaches. The compatibility rule is explicit: an
  output may differ **only** where the old behaviour accepted a floor-violating extra.
- **The oracle does not regenerate expected values from the new code.**
  `_legacy_add_rare_micro_cuts_reference`, labelled `LEGACY_REFERENCE_FOR_COMPATIBILITY_ONLY`, is a
  frozen transcription of the pre-R1 body living in the test module; a calibration test asserts it
  still reproduces the 0.3000 s defect, and a guard asserts production never imports it.
- **Freestyle V1 is behaviourally untouched**, pinned byte-identical across 30 real heterogeneous
  combinations (plus 6 that resolve uniformly and are skipped by name). `micro_extra_safety` is now a
  measured no-op on tested inputs, and is **deliberately retained** in the heterogeneous composition
  as a preserved guard — the structural tripwire that keeps the two Stage-4 compositions distinct
  still holds. It was not removed, and the no-op measurement is recorded rather than acted on.
- **One historical test was converted, not deleted.**
  `test_the_legacy_micro_pass_really_can_place_two_extras_too_close` asserted the defect *existed* —
  its own docstring named this milestone as the one that should retire it. It is now
  `test_the_legacy_micro_pass_keeps_its_own_floor_between_extras`, asserting the positive invariant
  with the historical 0.3000 s / 0.3400 s measurement preserved in its docstring and a guard that the
  pre-fix value is no longer reachable.

Freestyle V1's own entry below is **not** rewritten: the defect was real when that milestone shipped
and was recorded there honestly. This later milestone corrected it; `.claude/rules/freestyle.md` now
carries both the history and the current invariant.

Scope: `src/auto_mode/stage4_select.py`, `tests/test_micro_cuts.py`,
`.claude/rules/pipeline-core.md`, `.claude/rules/freestyle.md`, `CHANGELOG-FORK.md`. No Stage 5, no
Stage 6, no GUI; `CACHE_CONTRACT_VERSION` stays `stage5_cache_v3` and `ANALYSIS_VERSION` stays
`auto_av_analysis_v8_llama_vulkan_batched`. Windows runtime acceptance has **not** been run against
this commit.

### Added — 2026-10-04 (Freestyle V1)

**One song, edited two ways.** Every creative control the app has ever had is global for the whole
track: one Cut Density, one Motion Bias, one of everything, first beat to last. Freestyle V1 is the
first feature that lets a `drop` be cut differently from the `verse` before it.

```
THE SIX SLIDERS   = the global base                      (unchanged execution truth)
A FREESTYLE RULE  = a per-SECTION delta on five of them  (a render request, never source identity)
STILL EXACTLY ONE EACH = the Variation Seed, and Micro Cuts
```

- **Five fields per section, derived not restated.** `FREESTYLE_CONTROL_FIELDS` is
  `presets.CREATIVE_CONTROL_FIELDS` minus `micro_cuts`: Cut Density, Semantic Emphasis, Energy
  Response, Motion Bias, Source Diversity. **Micro Cuts stays global** because it governs a rare
  accent layer whose whole contract is that it cannot become flicker, and **the Variation Seed stays
  global** so the one number a user writes down keeps describing the render. Neither has a field on
  `SectionOverride`, so a rule cannot touch them — structural, not careful.
- **Sparse, and keyed by section TYPE.** Unset fields inherit the live global value; a section with
  no rule, an unknown section type, an empty rule or a stale declaration all get the global base
  object back **by identity**. Every instance of a repeated type shares one rule.
- **Freestyle OFF is byte-identical to current `main`, and so are three more cases.** The
  short-circuit tests the resolved *values*, not the checkbox: off, on with no rule, on with a rule
  that sets no density, and on with every rule landing on the base density all take Stage 4's exact
  legacy composition. Rules are *retained* while the checkbox is off, so switching Freestyle on
  without setting anything also changes nothing.
- **Stage 4 gained a second composition, and `final_wave_cleanup` is deliberately absent from it.**
  Its density band is computed from the global beat count and its cap ranks cuts across the whole
  track, so running it after per-section selection let one section's rule delete cuts from unrelated
  sections — measured: changing only the `drop` rule mutated five non-target sections, three not even
  adjacent. The heterogeneous path is `section_density_cleanup` per section →
  `cross_section_safety` (boundary-straddling pairs only, `min(gapA, gapB)`, keep earlier) →
  **unchanged** `add_rare_micro_cuts` → `micro_extra_safety`. Measured on the 566-beat / 13-section
  fixture: moving only `drop` from 50 to 100 leaves all eleven non-drop sections byte-identical.
- **A known legacy defect is recorded and deliberately NOT fixed.** `add_rare_micro_cuts` computes
  `selected_sorted` before its loop and never adds an accepted extra back, so two extras can land
  closer together than the accent layer's own floor; the post-micro cleanup enforces only
  `peak_energy_min_interval` and does not close it either. Fixing it would change the output of every
  existing uniform render, so it is out of scope. Measured at 200 BPM on a funded 50-cut grid:
  4 extras, closest pair **0.3000 s** against a 0.3400 s floor. The Freestyle path does not inherit
  it — `micro_extra_safety` returns 2 extras, closest pair 2.4000 s — and a test asserts the legacy
  defect *exists*, so the fix cannot be mistaken for a no-op.
- **L1A survived the refactor it was designed for.** `ScoringControls` became a per-segment value, so
  the Stage-6 static table grew a key dimension — `(ScoringControls, target)`, built **lazily**, so
  the column count is bounded by `min(distinct controls × distinct targets, segments)` and can never
  reach the pre-L1A per-segment shape. `ScoringControls` is a frozen dataclass of three
  `float | None`, hence hashable and equality-deduping, so two sections resolving to the same values
  share one column and no new identity type was invented. **Source Diversity stays out of the table**
  and is threaded per segment, because it reads the running `usage` counter. `usage`, `recent_ids`
  and `recent_videos` are still created once for the whole plan, and the seed is still global.
- **Nothing re-analyses.** No Freestyle value reaches `_qwen_config_token`, `_video_signature`,
  `_cache_path`, a Qwen request, the prompt or a persisted record. `video_analysis.py`,
  `stage5_qwen_scene_worker.py`, `video_processor.py`, `ffmpeg_processing.py`, `creative.py`,
  `presets.py`, `creative_recipe.py`, `variant_lab.py`, `variant_batch.py`, `render_batch.py`,
  `director.py`, `audio_mix.py` and `smart_mix.py` were **not modified**; `CACHE_CONTRACT_VERSION`
  stays `stage5_cache_v3` and `ANALYSIS_VERSION` stays `auto_av_analysis_v8_llama_vulkan_batched`.
  Changing a rule re-plans; it never re-analyses.
- **GUI: one accordion, eleven widgets, one read-out.** A checkbox, ten section dropdowns
  (`Base` plus the four named presets — `Custom` excluded, since it is a state with no values to
  project) and a read-only summary. All eleven `.change()` registrations write **only** the summary.
  The summary marks every inherited field `Base` and never prints an inherited number, because the
  global controls have five legitimate writers and a number there could not be kept honest.
- **No CLI flag**, no new environment variable, no stage cache, no per-section Micro Cuts, no
  per-section seed, no section-instance editor and no visual timeline. Tests ban each by name.

**Runtime acceptance status — read this before citing the numbers below.** The three
Freestyle files (`src/beatsync_fork/freestyle.py`, `tests/test_freestyle.py`,
`.claude/rules/freestyle.md`) were **absent** from the working tree and from every reachable git
object when this feature was finished, while the Stage-4, Stage-6, GUI, `ui_content`, rule and test
changes that *call* them were already present. The module was therefore **reconstructed** against
that call surface: the eleven-widget GUI seam, `auto_mode._resolve_freestyle` /
`_freestyle_section_settings`, `stage6_av_planner.freestyle_declaration` and the assertions in
`test_cut_density.py`, `test_micro_cuts.py`, `test_stage6_score_precompute.py`, `test_variant_lab.py`,
`test_creative_presets.py` and `test_creative_controls_seam.py`. The whole suite passes
(3736 passed, 260 skipped; the 3 remaining failures are pre-existing Windows-only path-case
assertions that also fail on the parent commit). The paragraph below is the **original** run's
recorded evidence and is retained as such — it was **not** re-run against the reconstructed module,
and could not be: this is a Windows-only app and the reconstruction was done in a Linux session with
no portable runtime, no FFmpeg and no Qwen models. Treat the measured cut counts as unverified for
this code until the acceptance run is repeated on the Windows machine.

Runtime acceptance (original run, not re-verified): real Stages 1–6 through real FFmpeg on a
140 BPM / 72 s synthetic track with Stage-3 sections `intro`/`drop`/`verse`/`finale` and three sources, in an isolated scratch build.
Freestyle OFF gave 47 cuts; ON with every section `Base` gave a **byte-identical** 47; ON with
`drop=High Energy` + `intro=Cinematic` gave 43 and reproduced exactly on a repeat run. Both renders
came out at 72.000 s with video and audio streams. Holding a per-section baseline and moving only
the `drop` rule, the number of other sections that changed was **zero**.

One measured behaviour worth stating because it looks wrong and is not: ruling `drop` at density 65
or 100 *reduced* that section from 17 cuts to 14. The **global** Cut Density slider does exactly the
same on the same material (50 → 17; 65/80/100 → 14), so the per-section control faithfully
reproduces the global one, non-monotonicity included. That discreteness is pre-existing and is
recorded, not fixed.

New files: `src/beatsync_fork/freestyle.py` (stdlib-only; imports `creative` and `presets` and
nothing else) and `tests/test_freestyle.py`, which owns the record's own contract — the derived field
registry, the two unreachable controls, the `SECTION_TYPES` pin against the real
`stage3_sections.classify_section`, the preset projection, the identity-preserving composition and
the two read-outs. `ui_content` supplies the `Freestyle:` label for the success panel, exactly as it
does `Creative variation:`, so `describe()` stays a bare list of resolved numbers and reads correctly
inside the Stage-4 console line too. `tests/test_library_preparation.py`'s frozen render-request list
gained the eleven appended widgets, derived from `freestyle.SECTION_TYPES` rather than retyped; the
property it protects — no preparation state reaches the render request — is unchanged. Full contract:
`.claude/rules/freestyle.md`.

### Added — 2026-10-03 (AI Director V1)

**Describe the edit you want in a sentence; get a reviewable proposal for the seven creative values
that already decided every render.** AI Director V1 is a **second producer of `CreativeRecipe`, not
a new render pipeline** — which is exactly the role C2 wrote that class for when it refused to
carry a master seed, a spread or any other generator provenance. `creative_recipe.py` needed no
change at all.

```
natural-language intent -> local text-only Qwen -> validated proposal
-> the user presses Apply Proposal -> the existing Variation Seed + six Creative Controls
```

- **Visual only, and resource identity is untouchable.** The model emits exactly the six 0..100
  controls in `presets.CREATIVE_CONTROL_FIELDS` order. It generates nothing else: not the three
  audio levels, voice clips, voice timing, `avoid_drops`, the SFX folder or roles, the source
  folder or files, FPS, the encoder, the output filename, the source confirmation or the Media
  Library Preparation state.
- **The model never chooses the Variation Seed.** The schema has no `seed` property and
  `additionalProperties` is `false`, so the grammar cannot emit one — and the strict parser rejects
  one that arrives anyway rather than ignoring it, because a producer that thinks it owns the seed
  is a producer worth failing. The GUI mints it with the existing `variation.random_seed()`
  **after** six valid controls exist; a test counts the draws and requires **zero** for an invalid
  response, so a malformed answer cannot yield a plausible-looking half proposal.
- **The existing trust boundary is reused, unmodified.** `CreativeRecipe.from_mapping` decides, and
  its all-or-nothing contract is unweakened: missing field, extra field, wrong type, `bool`,
  `float`, out of range or seed 0 rejects the whole recipe. No coercion, no clamping, no partial
  application, no fallback to Balanced.
- **Strict execution, tolerant explanation.** A missing, non-string or overlong `explanation` still
  yields a valid proposal (blank or bounded); an invalid *control* rejects the proposal entirely.
  The explanation is display text and reaches no recipe, profile, bus, stage, planner, cache or
  Qwen request. Measured: llama.cpp does **not** compile the schema's `maxLength` into its grammar
  on this build (60/160/280 all produced identical ~460-character output), so the bound is a
  request in the schema and a guarantee only in `normalize_explanation`.
- **The whole of stdout is parsed strictly.** No regex fishes a `{...}` out of prose — that is how
  a truncated object or a chatty preamble gets half-accepted, and Stage 5's own documented
  truncation defect lived exactly there. Strip, remove the one fixed `[end of text]` marker
  llama.cpp appends to its own output, `json.loads` the remainder, require the exact key set.
  `--json-schema` is defence in depth; the parser is the authority.
- **Two measured deviations from the obvious invocation, both load-bearing.** On the installed
  build (`b9842-6f4f53f2b`) `llama-cli` is an interactive chat front end: it *rejects* `-no-cnv`
  ("please use llama-completion instead"), ignores `--no-display-prompt`, and prints its banner and
  timings **into stdout**. So the Director uses **`llama-completion.exe`** from the same `bin`
  layout, which emits the JSON object alone on stdout. And it uses **`-cnv -st`** rather than
  `-no-cnv`: `-cnv` applies the model's chat template and `-st` runs one turn and exits. Raw
  completion skips the template, and on an Instruct model that is not a small difference —
  measured over five intents, `-no-cnv` collapsed every control to 0 or 1 and rambled past the
  token budget, while `-cnv -st` produced coherent, well-separated recipes. The retained P0 probes
  could not tell the two apart, because both of them in fact measured template-applied output.
- **Model assets reused; the Stage-5 worker is not.** The same installed
  `Qwen3VL-2B-Instruct-Q8_0.gguf`, **text-only** — no `mmproj`, no image argument.
  `stage5_qwen_scene_worker.py` is not invoked, `qwen_progress` is not used, and neither is
  imported for its paths; `gui.py` derives both from the one general `ROOT_DIR` constant. One
  bounded `subprocess.run` per proposal with a **60 s** timeout and `CREATE_NO_WINDOW`: no
  `llama-server`, no port, no persistent process, no session, no chat history.
- **Media-blind, slider-blind, cacheless.** The invocation receives the instruction, the system
  prompt and the schema — no frames, filenames, Stage-5 records, `beat_info`, sections, tempo or
  source state. It does not read the current seed, sliders, preset or Variant Lab state either, so
  an instruction is an *absolute* editing intention rather than a transformation of the screen.
  There is no Stage-5 cache use, no proposal cache, no prompt history: every press is independent.
- **Propose, then apply.** Generate Proposal writes **zero** execution widgets — only the proposal
  state and the two read-outs — which is what makes generating-is-not-applying structural, exactly
  as it is for `generate_variants_btn`. Apply writes `variation_seed`, the six sliders,
  `creative_preset` and the Director status, and nothing else. Neither renders, and neither can
  reach a render entry point or the source gate (walked structurally from both buttons).
  **Unlike Variant Lab's Apply there is deliberately no stale gate**: a proposal is an absolute set
  of seven values, so it survives an apply and may be re-applied after manual experiments.
- **The Director emits no preset label.** Which named recipe six numbers match is a GUI read-out,
  so Apply recomputes `presets.matching_preset(...)` itself (programmatic slider writes do not fire
  `.input()`). `_variant_apply_outputs` is deliberately **not** reused — it also writes the lab's
  Master Seed, the three audio levels and the lab report, none of which the Director generates —
  but `matching_preset` is, so there is still exactly one preset-label path.
- **Writer matrices extended by exact list, never relaxed.** The six sliders, the Variation Seed and
  `creative_preset` each gained precisely `apply_director_btn.click` and nothing else;
  `generate_director_btn.click` is absent from all three. `director_proposal_state` has exactly one
  reader.
- **Isolation.** `CACHE_CONTRACT_VERSION` stays `stage5_cache_v3`, `ANALYSIS_VERSION` stays
  `auto_av_analysis_v8_llama_vulkan_batched`, and `video_analysis.py`,
  `stage5_qwen_scene_worker.py`, `src/auto_mode/*`, `video_processor.py`, `ffmpeg_processing.py`,
  `creative.py`, `presets.py`, `creative_recipe.py`, `variant_lab.py`, `variant_batch.py`,
  `render_batch.py`, `audio_mix.py` and `smart_mix.py` are **untouched**. Director widgets are
  absent from every source and preparation list, and the Director borrows no existing read-out
  panel. Variant Lab interoperability is through the live sliders only — Apply moves them, and the
  lab reads them as its base exactly as it always has. **No CLI flag**: the CLI already takes the
  seven resolved numbers, which are the reproducible contract.
- **Real-runtime acceptance** on the installed build, text-only, no mmproj: **2.54–2.57 s** per
  proposal end to end (cold model load every time, because the process exits), `rc=0`, strict
  payload valid, recipe `20/10/70/60/30/50` for a cinematic instruction, GUI-minted Variation Seed,
  `matching_preset -> Custom`, no orphan process, and the applied sliders accepted unchanged as a
  Variant Lab and `variant_batch` base. No render was performed.

### Fixed — 2026-10-03 (Universal GUI atomic no-overwrite — H1)

**No BeatSync GUI render can silently replace an existing durable output any more.** Ordinary
Create Music Video could: the promotion into `output/` was `shutil.move`, which on the supported
Windows environment replaces the destination without a word — measured, with the user's old bytes
simply gone. The name is distinct only per second per Variation Seed, so an earlier run, a manual
copy or a same-second retry was enough to lose a finished video.

- **One universal policy, no opt-in.** C3-R0 had protected only the batch, behind a keyword-only
  `refuse_existing_output` that defaulted to `False` — which is precisely how the single render
  kept the destructive path. That flag is **removed** from the whole GUI render chain and is not
  replaced by another boolean: with an atomic primitive, overwriting is *impossible* rather than
  *disabled*, and a flag defaulting to the unsafe value is a trap for the next caller.
- **The promotion is a single no-replace OS operation.** `gui._promote_output_no_replace()` calls
  `os.rename` once — not `shutil.move`, not `os.replace`, not `exists()`-then-move. The old
  double-`exists()` guard was a TOCTOU pair: another process could create the path in the window
  between the check and the move, and the move destroyed it anyway. Measured on Windows:
  destination free promotes; destination occupied raises `FileExistsError` (`WinError 183`) with
  the existing bytes unchanged and the render still on disk. **This rests on Windows-specific
  semantics** — POSIX `rename(2)` replaces silently — which is sound only because this app is
  Windows-only by construction, and is recorded as such in `.claude/rules/pipeline-core.md`.
- **An early check still runs before Stage 1**, purely so a doomed render costs no analysis. It is
  a courtesy; the rename is the authority, and there is deliberately no second `exists()` before
  it.
- **Every failure is fail-closed.** Nothing is ever deleted to make room. A collision or a
  promotion error preserves the existing file, **retains the new render** in `session_dir` and
  names both paths, leaves `LAST_OUTPUT_PATH_KEY` empty, and generates no ProRes preview — a
  promotion failure must never read as a finished render. A cross-volume destination
  (`errno.EXDEV`, measured as `WinError 17`) refuses rather than copying: a copy is not an atomic
  promotion, and an interrupted one would leave a partial video at the final path.
- **Nothing about naming changed.** Same timestamp, same `_seedNNNNNN` suffix, same `.mp4`/`.mov`
  choice, same ProRes `_preview.mp4`. No auto-rename, no `_2`, no counter, no UUID — the Phase A
  contract is explicit that today's names must not change, and a collision counter would invent a
  naming subsystem with a race of its own.
- **The CLI is untouched.** `video_processor.py` has no `shutil.move` at all: it hands the user's
  explicit `-o` path to FFmpeg, which writes it with `-y`. Overwriting a path the user named is
  the standard command-line contract, so H1 is GUI-only.
- **C3-R0 keeps its candidate stems**, and the reason is restated rather than retired. They were
  introduced because a same-name collision meant one candidate destroying the other's video; now
  it would make the second candidate legitimately *refuse*, and a batch asked for two videos would
  deliver one. Identity is what lets both succeed.

### Added — 2026-10-03 (Variant Lab Render Two Compared Candidates — C3-R0)

C3 V1 let the user generate N candidate settings, compare them and apply **one**. The payoff of a
comparison is watching the videos, though — and getting two meant two manual round-trips, with the
batch consumed by the first Apply and the base moved out from under the rest. C3-R0 closes that
loop: tick exactly two candidates, press Render Selected Variants, get two real videos.

- **Exactly two, sequential, and no cancellation — one decision rather than three.** There is no
  safe stop channel in this architecture today: a cancelled Gradio event can return its slot while
  the daemon render worker is still alive, and the next render would clear the live one's
  process-global processing directory. Rather than ship a Stop button that cannot actually stop
  FFmpeg, C3-R0 ships none and bounds the commitment to two renders. Three or more,
  continue-after-failure and real cancellation are **C3-R1**, behind an explicit worker lifecycle.
  The selection bound is deliberately unrelated to the comparison bound of 12: that one is
  legibility and costs a millisecond, this one is uninterruptible render minutes.
- **Renders are now mutually exclusive, and that was a latent hazard rather than a new one.**
  `create_music_video` clears `get_processing_dir()` at the start of every render, and
  `PROCESSING_DIR` is one module-level constant — not per session. Until now `process_btn.click`
  was the only render event, so nothing could overlap. Adding a second one created the hazard, so
  both wrappers take a process-global non-reentrant `threading.Lock` non-blockingly and refuse
  cleanly when it is held, and both events share one Gradio `concurrency_id` with
  `concurrency_limit=1`. The lock is the authority because it is provable without Gradio; the
  concurrency group is cooperative serialisation on top.
- **One gate core, two mutex-owning wrappers.** The live source gate, the config normalisation and
  the render delegation moved out of `process_video_guarded` into
  `_process_video_guarded_unlocked`, which both the single-render wrapper and the batch wrapper
  call — the batch once per candidate, so **every candidate is independently re-verified** and
  carries its own `verification_seconds`. The batch deliberately reaches the core and not the
  wrapper: re-entering a non-reentrant lock it already holds would make a batch refuse itself on
  its own first candidate. `process_video_guarded`'s signature and its `process_btn.click`
  registration are byte-identical, because they are half of a positional Gradio contract.
- **Candidate output identity cannot rest on the Variation Seed.** C3 deduplicates candidate
  *masters* deliberately; `CreativeRecipe.seed` is an independent draw and is deduplicated
  nowhere. Measured: root 5484 yields masters 945730 and 862920 that **both** resolve Variation
  Seed 536635. Since the render path names its file `_seed<VariationSeed>` and `shutil.move`
  overwrites silently (also measured), each candidate gets a stem carrying the request tag, the
  candidate index and the candidate master — `music_video_batch<tag>_c01_m609591` — and the
  existing suffix follows unchanged.
- **Batch-only no-overwrite.** `refuse_existing_output` is keyword-only so the positional widget
  list can never supply it, defaults to `False` so ordinary Create Music Video keeps its shipped
  behaviour exactly, and the batch passes `True`: the destination is checked before Stage 1 *and*
  again immediately before the move, preserving whatever is already on disk. The pre-existing
  single-render overwrite is a separate latent defect, reported rather than changed inside this
  feature. **Superseded by H1 below, which also corrects this entry's original wording**: it said
  "hard no-overwrite", which overstated two `os.path.exists` checks around a `shutil.move` — a
  TOCTOU pair, sound against this batch's own second candidate but only best-effort against
  another process.
- **Durable output is the success authority**, not the preview and not the status prose. A ProRes
  render moves the real `.mov` into `output/` and then returns a session-temp `_preview.mp4`, so a
  preview step failing afterwards must not retroactively fail a finished render. A new
  `LAST_OUTPUT_PATH_KEY` on `session_state` records it, with the same lifecycle as the two report
  keys: cleared before every attempt, set only after the move succeeds. Nothing parses a path out
  of status text.
- **Fail fast, preserve prior success.** A failed candidate stops the batch and deletes nothing.
  The render boundary exposes no typed failure classification, so a batch cannot tell a
  shared-input failure — which would simply repeat — from a candidate-local one.
- **The candidate values come from the stored recipes, never from the screen.** Two candidates are
  never simultaneously visible, so live widgets cannot be a batch's execution authority. The
  non-candidate intent (audio, voice, SFX, source, output, encoder, FPS) is frozen from the
  submitted event arguments, so edits made while the batch runs cannot reach it.
- **Rendering does not use Apply's stale-declaration gate, and does not consume the batch.** Apply
  has that gate because it writes a historical candidate into the *current* screen; rendering
  reads already-resolved artifacts and writes no widget. The comparison survives a render, so the
  pair can be rendered again or one of them applied. `variant_batch_state` now has exactly two
  readers, pinned as an exact list.
- **Report ownership is unchanged.** `audio_layers_report` and `smart_mix_report` keep
  `process_btn.click` as their only writer; the batch reads them from `session_state` and a
  dedicated summary owns multi-render diagnostics, so no panel can describe a candidate the user
  is not looking at. Progress is the existing stream with one ordinal line prefixed — no new
  `ProgressEvent`, stage, phase, counter or ETA, and nothing parsed back out of the text.
- **New pure module** `beatsync_fork/render_batch.py` (stdlib-only): the selection contract, the
  candidate output identity and the summary formatter. It decides; `gui.py` performs every side
  effect. `variant_batch.py` is untouched and keeps its own batch-render ban at full strength,
  which is what holds the generation/render split honest.
- **Nothing in the pipeline changed.** `video_processor.py`, `ffmpeg_processing.py`,
  `video_analysis.py`, `audio_mix.py`, `smart_mix.py` and `src/auto_mode/*` are untouched;
  `CACHE_CONTRACT_VERSION` stays `stage5_cache_v3` and `ANALYSIS_VERSION` stays
  `auto_av_analysis_v8_llama_vulkan_batched`. No stage cache was invented: Stages 1–3 and a warm
  Stage-5 cache scan are simply repeated per candidate, because Stage 4 and Stage 6 must re-run
  anyway once Cut Density and Micro Cuts vary.
- **Six seam suites were re-pointed, not weakened.** `test_audio_layers_seam.py`,
  `test_creative_controls_seam.py`, `test_creative_seed.py` and `test_scale_diagnostics.py`
  asserted gate/config/timing properties against `process_video_guarded`'s body; those properties
  moved into the shared core and now hold for *both* render paths. Every wrapper-level assertion —
  the positional signature, the `fn=` registration, the report writer matrices — stayed exactly
  where it was, and new structural guards assert that the wrapper owns the mutex and duplicates no
  gate logic.

### Added — 2026-10-03 (Variant Lab Multi-Variant Generation + Comparison — C3 V1)

Variant Lab could generate one recipe per click and wrote it straight back, which is a good way to
wander and a poor way to **choose**: comparing two directions meant generating one, reading it,
generating another and having already lost the first. C3 resolves N candidates at once from one
frozen starting point, shows them side by side, and applies exactly one.

```
GENERATE N  ->  COMPARE N  ->  APPLY ONE  ->  (the user presses Create Music Video)
```

- **C3 V1 renders nothing, and that is the scope decision rather than an omission.** A render is
  ~150 FFmpeg clip extractions through the one hardware encoder a *single* render already saturates
  (`_effective_clip_workers()` exists for exactly that contention); a candidate costs tens of
  microseconds. Batch rendering is deferred to a separate milestone (**C3-R**) along with its own
  failure policy, output naming, cancellation and per-variant report ownership — none of which
  exists today, and none of which was speculatively added.
- **A new pure module, `beatsync_fork/variant_batch.py`**, stdlib-only like the rest of the package.
  It **orchestrates the frozen resolvers and never re-implements them**: every candidate is
  `variant_lab.resolve(...)` + `variant_lab.resolve_audio(...)` unchanged, so no C2 or E2 golden
  vector can move. A test forbids `uniform(`, `_half_up`, `anchor_for` and `hashlib` inside it. The
  dependency is one-way — `variant_batch → variant_lab`, never the reverse — and `variant_lab.py`
  gained exactly one constant plus its `__all__` entry and docstring prose.
- **One candidate master per index, under the new `batch` RNG domain**:
  `variant_lab|1|<root>|batch|<i>` → SHA-1 → a six-digit master in 1..999999, the same range every
  other seed the user sees lives in. Index-keyed rather than drawn from one sequential stream, and
  that is the load-bearing choice: **asking for 8 candidates instead of 5 leaves the first 5
  identical.** The three existing domains are untouched, so adding C3 shifts no value any master
  seed already resolves to.
- **Candidate masters are unique as a contract, not a probability.** Twelve six-digit draws collide
  about once in 14,000 batches and two identical rows read as a bug, so a collision steps
  deterministically forward (wrapping at the top) against the masters already fixed at *lower*
  indices only — prefix stability survives, the scan is bounded, and it is never a redraw. Same
  reasoning as C2 R1-B's `_fresh_variant_master_seed`; the forced-collision test is monkeypatched
  rather than hoped for.
- **One click freezes the screen once.** All N candidates resolve from the *same* original visual
  and audio base — candidate 2 is never resolved from candidate 1. That is structural rather than
  careful: **generating writes no execution widget at all**, so no result can feed the next draw.
  Looping today's single Generate would chain, because *that* handler writes back.
- **`VariantBatchDeclaration` is a declaration record, not the cached base snapshot C2 rejected.**
  It is never read as a substitute for the live widgets at resolve time, only compared against
  them — the same family as `SourceSnapshot` and `PrepScanResult`. Canonical by construction, so
  staleness is plain structural equality rather than a digest with a serialisation contract to keep
  in step.
- **Apply is live-gated and fail-closed.** It re-reads the whole screen through the shared
  normalisation helper at click time and refuses unless it equals the declaration its batch was
  built from — the same reason `process_btn` validates the live source controls and
  `prep_analyze_btn` takes the live preparation controls. A refusal writes `gr.skip()` to every
  execution widget; a *stale* refusal also consumes the batch so it cannot be retried, while a
  missing selection does not, because that list is still valid. There are deliberately **no**
  `.change()` invalidation handlers: adding one per slider would put a second binding on widgets
  whose single `.input()` is itself a load-bearing contract.
- **Apply is terminal for one batch** — it moves the live base, so the remaining candidates now
  describe a starting point that no longer exists — and it writes the **candidate's own** master
  into the Master Seed box, because that field means provenance for the recipe now on the sliders.
  The batch root stays visible in the comparison text. Neither seed alone reproduces anything:
  R1-A's rule applies to both, and two tests pin it.
- **One projection helper, one preset path.** Apply calls the existing `_variant_apply_outputs`
  with temporarily rehydrated resolution objects, so it writes the identical thirteen-widget tuple
  an ordinary Generate writes and recomputes `matching_preset` explicitly. A test asserts Apply's
  output equals a single Generate from that candidate master.
- **The batch is deepcopy-safe, which is a real Gradio `State` requirement rather than a style
  note.** `VariantLabConfig` / `AudioVariantConfig` hold `MappingProxyType` and the resolutions hold
  those configs, so none of them may enter session state. `VariantBatch` stores plain ints, strings,
  tuples and the two frozen recipe dataclasses; `rehydrate()` builds temporary resolutions inside
  one handler and never returns them. Tests assert `copy.deepcopy(batch) == batch` and walk every
  reachable object for a forbidden type.
- **Count 2 / 12 / default 5.** The cap is comparison legibility and a typo guard, not a resource
  bound — twelve candidates cost about a millisecond — and it must not be reused as a future
  batch-render limit.
- **GUI: six components** inside the *existing* Variant Lab accordion — count, Generate Variants,
  a read-only comparison table, a `gr.Radio` selector whose `(label, value)` value *is* the
  candidate index, Apply Selected Variant, and a read-only status. No `gr.Dataframe` dependency.
  `VariantBatch.table_text()` is the one formatter; `gui.py` formats none of it. The selector
  registers no handler.
- **Shared normalisation.** The config/base construction `_on_generate_variant` used to inline was
  lifted into `_build_variant_resolution_context`, now used by all three Variant Lab handlers — the
  declaration Apply compares against is only trustworthy if it is built by the same code that built
  the batch. Single Generate is value-identical and `_on_new_variant → _on_generate_variant` is
  unchanged.
- **Writer matrices extended by exact list, never relaxed.** The six creative sliders now have
  exactly `creative_preset.input`, `generate_variant_btn.click`, `new_variant_btn.click` and
  `apply_variant_btn.click`; the three audio levels exactly the latter three. Absent from both:
  `generate_variants_btn.click`. The excluded audio controls keep **zero** writers and both report
  panels keep `process_btn.click` alone.
- **Two pre-C3 negative guards were split, not deleted** — in `test_variant_lab.py` and in
  `test_creative_presets.py`, which carried a second independent copy. `variant_lab.py`,
  `creative_recipe.py` and `presets.py` still know nothing about C3. The load-bearing replacement
  is **structural** rather than a token list: the call graph is walked from both C3 buttons and may
  not reach `process_video_guarded`, `process_video`, `analyze_beats_auto` or `create_music_video`,
  which a rename cannot evade. Freestyle, an AI Director, a rendered variant gallery, a stage cache
  and shortlist machinery all remain forbidden.
- **Isolation unchanged.** `CACHE_CONTRACT_VERSION` stays `stage5_cache_v3`, `ANALYSIS_VERSION`
  stays `auto_av_analysis_v8_llama_vulkan_batched`; `video_analysis.py`,
  `stage5_qwen_scene_worker.py`, `video_processor.py`, `ffmpeg_processing.py`, `library_prep.py`,
  `audio_mix.py`, `smart_mix.py` and `src/auto_mode/*` are untouched; the source confirmation gate
  and Media Library Preparation are unaffected. `variant_batch_state` reaches no planner, renderer,
  profile or cache — `apply_variant_btn.click` is its only reader. **No CLI flag.**

### Added — 2026-10-03 (Variant Lab Audio Integration — E2 V1)

Variant Lab can now vary audio, which the two entries below deliberately left to E2. It varies
**exactly three** values, all of them already plain `0..100` integers:

```
music_under_voice_percent    sfx_amount    sfx_level_percent
```

- **A parallel resolver, so C2 is preserved structurally.** `variant_lab.resolve_audio()` is a
  sibling of `resolve()`; `_resolve_v1` and `resolve` were **not modified**, so no visual golden
  vector can move. `_resolve_control` gained a `domain` parameter defaulting to `DOMAIN_CONTROLS`,
  which keeps the C2 call site and every C2 key byte-identical while letting E2 reuse the one spread
  formula rather than copying it. The reserved `"audio"` RNG domain is now **used**:
  `rng_for(master, "audio", <field name>)`, one named stream per control, so adding a fourth audio
  control later cannot shift these three.
- **One master seed and one Spread drive both halves.** No second audio seed, no second audio Spread.
- **The default ticked selection is EMPTY**, deliberately unlike the visual side's all-six: opening an
  existing Variant Lab and pressing Generate must leave the audio levels exactly where they were.
  Audio variation is opt-in, and **Spread 0 varies nothing** here because there is no audio analogue
  of the clip Variation Seed.
- **Each base is normalised by the module that owns the control.** `music_under_voice_percent` falls
  back to 35 (Audio Layers) while both Smart Mix controls fall back to 50, so a single shared 0..100
  normaliser would quietly raise the music floor on a malformed value. `variant_lab` delegates to
  `audio_mix.normalize_music_under_voice` and `smart_mix.normalize_control` instead of restating them.
- **Deliberately excluded, as product decisions rather than omissions.** Voice clips and the SFX
  folder are resource identity; `avoid_drops` is a *protective* rule with measured evidence behind it
  (a clip starting 0.44 s before a drop puts 96 % of its speech inside it); enabled SFX roles are
  structural intent whose toggling perturbs the frozen cross-role occupancy; and `voice_start_delay` /
  `voice_min_gap` are deferred fractional-seconds placement controls whose draws can legitimately make
  a render refuse. None of them needs a seconds-range model or boolean-randomization semantics, and
  none was added.
- **No audio-engine executable behaviour changed.** `smart_mix.py` is **completely unmodified**;
  `audio_mix.py` is unmodified **below its module docstring** — the `AudioMixConfig` definition, the
  placement rules and the duck model are byte-identical, and a later review-only R2 rewrote only that
  docstring, which had still described E2 as future work. `tests/test_audio_mix.py` /
  `tests/test_smart_mix.py` are unchanged — independent regression controls for voice placement, the
  duck model, the frozen Nero ladder and the occupancy policy.
  `process_video_guarded` still builds `AudioMixConfig`/`SmartMixConfig` from the live widgets at render
  click time, so the three visible sliders remain execution truth and no `AudioRecipe`,
  `AudioVariantConfig`, master seed or lab range reaches the planner, the renderer, `CreativeProfile`,
  `beat_info["creative"]`, `AudioMixPlan` or `SmartMixPlan`.
- **`creative_recipe.py` received the same current-truth correction in R2**, also module-docstring only:
  the seven-field `CreativeRecipe` implementation, its validation and the `CreativeRecipe` →
  `CreativeProfile` bridge are unchanged, and the prose now scopes "the exact execution configuration"
  to the *visual* creative contract rather than to the whole render. Proven docstring-only by comparing
  the complete module below the docstring: AST-equal, byte-identical, no import change — for both files.
- **GUI: seven new configuration components** inside the *existing* Variant Lab accordion — one
  `CheckboxGroup` with explicit `(label, value)` choices (the value *is* the frozen stream name) and
  three min/max `gr.Number` pairs. Variant Lab may write exactly `music_under_voice`, `sfx_amount` and
  `sfx_level`, from its own two buttons only; `gui.py` contains no `rng_for` and no `DOMAIN_AUDIO` and
  delegates every draw to the pure resolver. Generate and New Variant still render nothing.
- **The writer guards were split, never weakened.** The excluded audio controls keep **zero** writers
  and the report panels keep `process_btn.click` alone; two new tests pin the permitted three to their
  exact two-writer list. The split guards resolve list indirection (`expanded_names_in`) because
  `variant_lab_outputs` reaches its widgets through a named sub-list — without that, every
  "is this widget ever written?" assertion would have passed vacuously.
- **Isolation unchanged.** `CACHE_CONTRACT_VERSION` stays `stage5_cache_v3`, `ANALYSIS_VERSION` stays
  `auto_av_analysis_v8_llama_vulkan_batched`; `video_analysis.py`, `stage5_qwen_scene_worker.py`,
  `video_processor.py`, `ffmpeg_processing.py`, `library_prep.py` and `src/auto_mode/*` are untouched;
  the source confirmation gate and Media Library Preparation are unaffected. **No CLI flag.**
- Verification: **3430 passed, 2 skipped** (from 3359/2), +71 tests. Audio golden vectors were computed
  by an independent reimplementation that imports nothing from the repository. Load-bearing proof:
  reverting the three production files makes the E2 suite fail to collect; reverting only `gui.py`
  fails 31 tests; drawing from `controls` instead of `audio` fails all 12 golden recipes; defaulting
  the selection to all-three fails exactly the two backward-compatibility tests.

### Fixed — 2026-10-02 (Smart Mix V1 — numpy-safe structure projection)

**Smart Mix could not run at all.** The runtime acceptance render aborted after Stage 5, before
Stage 6, with `ValueError: The truth value of an array with more than one element is ambiguous.`

- **Root cause.** `smart_mix.project_structure` defaulted four `beat_info` fields with the
  `value or ()` idiom. At real runtime `times`, `rhythm_data["impact_strength"]`,
  `["is_bar_anchor"]` and `["is_phrase_anchor"]` are all numpy `ndarray` — 566 elements on the
  calibration track — and `bool(ndarray)` raises for any length above one. The exception escaped
  the `SmartMixStructureError` handler and aborted the whole render, so no video was produced
  either.
- **Why every test passed.** Every fixture in the suite, and the shipped `nero_structure.json`,
  feed lists and tuples, whose truth value is perfectly well defined. The projection boundary is
  the one place real arrays arrive, and nothing crossed it with them.
- **The fix is the boundary only.** `_missing_as_empty` makes "missing means empty" explicit —
  `None` becomes `()`, **anything else is returned untouched** — and the values are then consumed
  by iteration and `len` alone. No numpy import: `beatsync_fork` stays stdlib-only, which is what
  keeps the planner testable on a bare interpreter. It is not numpy-aware either, so any container
  whose `__bool__` is ambiguous or forbidden now passes through. Empty and `None` still produce the
  same clear `no usable beat times` / `misaligned` errors as before.
- **The regression needs no numpy.** A stdlib `AmbiguousArray` iterates normally but raises on any
  boolean coercion, exactly like `ndarray`. It covers each of the four fields **independently** —
  the original failure hit `times` first and would have masked the other three — plus all four at
  once, and the full 566-beat calibration fixture projected through ambiguous arrays with the
  frozen ladder re-verified from it. A structural guard forbids those four keys appearing inside
  any `BoolOp`, `bool(...)` or `not` within `project_structure`, narrowly rather than banning `or`
  across the module. Verified load-bearing: reverting the production change fails 12 of them,
  including all four per-field cases.
- **Confirmed against the real runtime**: `project_structure` now accepts the live ndarray
  `beat_info` (566 beats, 13 sections), and the accepted ladder reproduces exactly from that live
  structure — 25 → 15, **50 → 19** (3 riser / 5 impact / 6 transition / 3 vocal_shot /
  2 atmosphere), 75 → 24, 100 → 25, zero non-atmosphere overlaps, risers ending on
  53.267 / 88.143 / 204.266, and the 87.655 collision skip intact.
- **Malformed scalar input also had to be caught (R1b).** Removing `value or ()` had a second,
  quieter consequence: that idiom was absorbing a malformed *falsey scalar* (`0`, `0.0`, `False`)
  into the empty path, so without it a scalar reached `_finite_floats` — which iterates its
  argument immediately — and escaped `project_structure` as a raw
  `TypeError: 'int' object is not iterable` instead of `SmartMixStructureError`. Reproduced
  executably for both `times` and `impact_strength` before any further edit. `_finite_floats` now
  answers `()` for a non-iterable argument, the same answer it already gave for a non-numeric
  element, `NaN` or `inf`, so `times = 0` reports `no usable beat times` exactly as it did before
  the ndarray fix. The guard is `try: for …`, **not** `if values`, so the container is still never
  truth-tested — verified with the same `AmbiguousArray`, `bool_calls == 0`. It also covers the
  *pre-existing* truthy-scalar case (`times = 7`), which `or ()` never normalised either; that one
  is a long-standing defect of the same class rather than a regression. `_finite_floats` has
  exactly two callers, both of them these two fields inside `project_structure`, so no unrelated
  planner behaviour is reachable. The anchor fields were already covered by their own
  `try/except TypeError` and were deliberately **not** widened.
- Nothing else changed: the planner, percentile, Amount mapping, aliases, priority, occupancy,
  asset cursor, R1 library diagnostics, the single report formatter, the FFmpeg graph, D's voice
  behaviour and the Stage-5 constants are all untouched. `python -m pytest`: **3359 passed,
  2 skipped** (up from 3322).

### Fixed — 2026-10-02 (Smart Mix V1 — R1 correction)

One narrow reporting defect before merge. The accepted architecture is unchanged: the Amount
mapping, percentile population and formula, role vocabulary, alias matching, role priority,
occupancy, the candidate-attempt asset cursor, the calibration ladder, the preflight probing policy,
the SFX gain, the FFmpeg graph, the one-mix-engine design, `AudioMixPlan`'s single field and D's
voice behaviour are all value-identical.

- **Library scan diagnostics were collected and then silently dropped.** `prepare_sfx_inputs` has
  always counted unknown role folders, root-level files, unsupported files and files in disabled
  roles — but its return value was only ever read for `library_root`, so none of it reached the
  report, the status panel, the console or any other user-visible surface. That broke the frozen
  contract that these are *reported* and ignored: a library containing `Impats/` beside a valid
  `Risers/` still preflights successfully, so the user was told only that there "happened to be no
  impacts". The whole point of exact folder-role classification is that a typo is **visible**.
- **The fix is reporting, not validation tightening.** Unknown folders, root-level files,
  unsupported extensions and disabled-role assets all remain non-fatal and ignored, and the fatal
  rules — missing/non-directory root, zero usable enabled assets, a missing or unprobeable enabled
  asset, an invalid duration — are untouched.
- **One pure value, one formatter.** `prepare_sfx_inputs` now returns the immutable
  `SfxLibraryDiagnostics` instead of a loose dict, `plan_sfx` carries it on `SmartMixPlan` as a
  trailing defaulted field, and `SmartMixPlan.report_lines()` is the only place it is rendered.
  `gui.py` threads the value and formats nothing — a test asserts none of the four phrases appears
  in `gui.py` or `audio_mixdown.py`, so there is no second report formatter. `SfxPlacement` is
  unchanged, and the diagnostics reach no placement, no `AudioMixPlan`, no `CreativeProfile`, no
  `CreativeRecipe` and no cache.
- **Compact and deterministic.** A line appears only when its count or list is non-empty, so a clean
  library gains no `Ignored …: 0` noise. Unknown folder *names* are listed (the names are the useful
  diagnostic) sorted case-folded with the original name as tie-break, never in `os.walk` order;
  everything else is a count rather than a list of paths. Disabled-role files read
  `Files in disabled roles skipped: N` — deliberately neutral, since disabling a role is a choice.
- **The zero-placement report is unregressed**: library header, `No SFX placed`, role-empty and
  skip reasons, plus any diagnostics.
- **The regression test runs the real chain** — `prepare_sfx_inputs` → `plan_sfx` →
  `report_lines()` — on a real folder tree containing `Impats/typo.wav`, `Risers/valid.wav`,
  `loose.wav` and `Risers/notes.txt`. Asserting on the scanner's own return value would have passed
  throughout the bug, which is precisely why it was not caught.
- No Gradio event was added: no scan button, no change or upload handler, no preflight callback.
  `smart_mix_report` keeps exactly one writer, `process_btn.click`. `python -m pytest`: **3322
  passed, 2 skipped** (up from 3292).

### Added — 2026-10-01 (Smart Mix / SFX Pool V1 — E)

Deterministic sound-design accents — impacts, risers, atmospheres, transitions and vocal shots —
placed into the **same** final audio master Audio Layers already produces. Three controls: an SFX
library folder, which roles are enabled, SFX Amount and SFX Level.

- **No second mix engine.** E is a second producer into D's existing graph. `AudioMixPlan` gained
  exactly one trailing defaulted field (`sfx_placements`), the executor gained one stream per
  placement, and there is still one `amix`, one `alimiter` and one exact-duration master.
  `video_processor.py` and `ffmpeg_processing.py` are untouched.
- **The original music stays the only audio BeatSync analyses.** SFX are planned *from* the
  finished `beat_info`, after the analysis and never fed back into it, so the cuts, the shot choices
  and the whole video edit are unchanged by adding sound design.
- **Folder = role, by an exact case-folded table** (`Impacts/`, `Risers/`,
  `Atmosphere/`|`Ambience/`, `Transitions/`, `VocalShots/` and their plural / `vocal shot`
  variants). No `contains`, no `startswith`, no punctuation rewriting and no classifier: unknown
  folders and root-level files are reported and ignored rather than guessed, so a typo is visible
  instead of silently becoming a role. `.wav .mp3 .flac` only — `.m4a` stays out for D's reason.
- **Seedless and deterministic.** Pools are ordered with the project's existing
  `input_manager.order_key` and consumed round-robin; the same library, track and settings always
  reproduce exactly. The reserved `"audio"` RNG domain remains unused — that is E2.
- **The asset cursor advances on every candidate attempt, not every success**, so one asset too long
  to fit cannot be retried at every later anchor and permanently block the rest of its pool.
- **Cross-role collisions are resolved by priority, never by moving an anchor.** Roles plan
  riser → impact → transition → vocal_shot → atmosphere; every accepted non-atmosphere interval is
  pairwise disjoint under half-open `[start, end)`, so a riser ending exactly where a transition
  begins is legal. Atmospheres deliberately underlay everything and never enter occupancy.
- **The impact percentile is taken over the whole aligned beat array**, with the bar-anchor mask
  applied afterwards — what the accepted calibration measured. The stdlib implementation reproduces
  `numpy.percentile`'s default method with a measured maximum difference of **0.0** on the real
  566-beat array, keeping `beatsync_fork` numpy-free.
- **SFX Amount is total over 0..100**: 0 is a hard off-branch; above it, continuous quantities
  interpolate between measured knots and clamp below the lowest rather than extrapolating, and
  integer caps quantise half-up. Risers and atmospheres follow the song's structure and ignore it.
- **SFX Level is a linear gain** (50 % = 0.50, never −50 dB) applied as one `volume=` per stream. It
  is execution state rather than plan data, so it rides as a separate argument and the frozen
  `SfxPlacement` shape carries no gain. Level 0 is a valid mute and does not disable planning.
- **SFX are neither ducked nor ducking.** The voice envelope multiplies the music only. With no
  voice, no unity envelope is synthesised at all — the music routes straight through, which also
  removes a full-length generated stream D was multiplying by one.
- **The whole enabled library is probed before Stage 1**, so a corrupt asset in an enabled role
  fails before any analysis is spent. Disabled roles, unknown folders and root-level files are never
  probed. Zero usable assets is fatal; one empty enabled role beside a valid one is not, and no
  musical outcome — no drops, no anchors, a collision, an asset that does not fit — is ever fatal.
  Those report zero/skipped placements with reasons instead.
- **Measured on the calibration track** with the frozen occupancy policy: amount 25 → 15 SFX,
  **50 → 19** (3 risers, 5 impacts, 6 transitions, 3 vocal shots, 2 atmospheres), 75 → 24,
  100 → 25, with **zero non-atmosphere overlaps** throughout. The default impact count is 5 rather
  than the 6 an earlier approximate ladder showed: one high-impact bar anchor falls inside the riser
  into the following drop and is skipped. That is the accepted consequence of riser priority and is
  pinned by a test. `tests/fixtures/nero_structure.json` carries the derived structure — beat times,
  anchor masks, the impact curve and the section table, **no audio** — so the suite reproduces the
  calibration without depending on the production media file.
- **Isolation.** `CACHE_CONTRACT_VERSION` stays `stage5_cache_v3`, `ANALYSIS_VERSION` stays
  `auto_av_analysis_v8_llama_vulkan_batched`, and `video_analysis.py`,
  `stage5_qwen_scene_worker.py`, `library_prep.py`, `creative.py`, `creative_recipe.py`,
  `variant_lab.py`, `presets.py` and `variation.py` are untouched. The SFX root is a runtime path
  and belongs to neither `CreativeProfile` nor `CreativeRecipe`. **No CLI flag** — GUI only.
- **Five GUI components** in one collapsed `🔊 Smart Mix / SFX` accordion, using a single
  `CheckboxGroup` whose choices carry the exact internal role name rather than a label-derived
  heuristic. No Scan button: the library is validated by the Create Music Video preflight. The
  report mirrors Audio Layers' R1-B lifecycle and has exactly one writer.
- **Three existing guards amended honestly, never evaded.** The pinned render click-input list
  legitimately gained four config widgets (its real property — no preparation state in the render
  request — is unchanged); the voiceless-graph test now pins the *stronger* property that no
  envelope machinery is built at all; and the success-panel guard gained `and prepared_voices`,
  since an SFX-only render also produces an `audio_plan`. `python -m pytest`: **3292 passed,
  2 skipped** (up from 3063; the two skips are the pre-existing Windows symlink-privilege ones).

### Added — 2026-10-01 (Audio Layers V1 — D)

Spoken voice over the music, with deterministic ducking, **without changing the edit the music
produced**. Five controls: voice clips, start delay, minimum gap, avoid drops, music under voice.

- **The original music stays the only audio BeatSync analyses.** `analyze_beats_auto` always
  receives `local_audio_path`; the mixed master is produced *from* the finished analysis and is
  never fed back into it. Tempo, the beat grid, sections, energy, cut selection, Qwen and the visual
  targets are all decided before any voice exists, so adding a clip cannot move a single cut. This
  is the most important test in D and it is asserted directly against the real call.
- **No voice clips is the exact legacy path** — a structural branch, not an equivalent WAV. No
  ordering, no ffprobe, no planner, no FFmpeg, no temporary file; `create_music_video` receives the
  same `local_audio_path` object it always did.
- **Deterministic filename order, never the browser's.** The HTML File API returns whatever the OS
  dialog supplies, which is not the user's click order, so voice clips are sorted with the project's
  existing `input_manager.order_key` total order. The help text says so and recommends `01_`, `02_`.
- **Placement is deterministic and seedless** — no RNG, no Variation Seed, no Master Creative Seed.
  Start delay 2.0 s, minimum gap 1.0 s, and a **bounded 4 s lookahead** for a nicer section anchor.
  The bound is measured: preferring the best section start *anywhere* threw the first clip 27 s
  forward and the second 83 s forward on the real track, stranding the rest of it.
- **Avoid drops means the whole spoken interval**, not just its start. Measured on real material, a
  start-only rule let a 12 s clip begin 0.44 s before a drop and put **11.56 s — 96 % of its
  speech — inside that drop**. Avoided types are exactly `drop` and `finale`; `hook` and `chorus`
  are energetic but common and excluding them would fail chorus-heavy tracks.
- **A clip is never dropped, truncated, overlapped or pushed past the end.** If no legal placement
  exists the render fails with the offending clip, its duration and the cursor — before any video
  clip is extracted.
- **Music under voice is a linear gain**, documented as such: 35 % means gain 0.35, never −35 dB.
  Attack/release are fixed at 250/400 ms, so the music is already at the floor when the first
  syllable lands.
- **Overlapping duck windows take the minimum gain**, so a short gap leaves the music continuously
  ducked instead of bouncing back up — and no hidden `min_gap >= attack + release` constraint is
  imposed. The FFmpeg expression is `max()` of duck amounts, never a chain of `if()` where whichever
  event matched first would win.
- **The envelope is a per-sample generated stream, not `volume`.** The obvious
  `volume=eval=frame` measured as a staircase — about five steps across the 250 ms attack, the
  largest a 0.22 linear jump (~2.2 dB), an audible zipper on sustained music — and `volume` has no
  per-sample mode. `aevalsrc` + `amultiply` evaluates per sample instead: measured deviation from
  the pure reference fell from **0.2245 to 0.0101**, and a realistic 280 s track still mixes in
  2.3 s.
- **A safety ceiling, not loudness normalisation.** Full-scale music plus a full-scale voice clips
  **7.9 % of samples** without a limiter. `alimiter=limit=0.97:attack=1:release=50:level=0:latency=1`
  removes it entirely. `latency=1` is load-bearing and was verified on this portable build before
  the filter was frozen: without it the limiter delays the whole master by 47 samples (0.979 ms);
  with it, impulses land on exactly the planned sample and a non-clipping fixture comes out
  **byte-identical** to the unlimited mix. `amix` uses `normalize=0` because `normalize=1` moved the
  same mix from −21.28 to −27.09 dBFS, changing the music level with the voice count.
- **One 48 kHz / stereo / `pcm_s24le` master, exactly the music's duration** — the same format final
  assembly already encodes, so the mux has no new work. Measured delta **0.0000 ms** for one voice,
  three voices, a voice ending at the music's end, and a voice deliberately overrunning it.
  Verified at ≤ 1 ms, which matters because `create_music_video` derives the frame timeline from
  this file.
- **The master is temporary and lives in `session_dir`** — never `get_processing_dir()`, which
  `create_music_video` clears at startup and would delete it moments after it was written. Fresh
  uuid path per render, removed in a `finally` on success and on failure. Voice sources are never
  copied or deleted; there is no persistent audio cache.
- **Two new modules.** Stdlib-only `beatsync_fork/audio_mix.py` owns the config, normalisation,
  placement and duck model; `src/audio_mixdown.py` owns ffprobe, the filtergraph and execution. The
  dependency is one-way. Seconds controls deliberately do **not** reuse `creative.normalize_control`
  — `2.5` is a valid delay — but keep the same explicit type boundary, and NaN/inf fall back rather
  than clamping so an infinite delay cannot become an enormous `adelay`.
- **Nothing else changed.** `video_processor.py` and `ffmpeg_processing.py` are untouched: the
  renderer already accepts an arbitrary audio path and all four branches consume it.
  `CACHE_CONTRACT_VERSION` stays `stage5_cache_v3`, `ANALYSIS_VERSION` stays
  `auto_av_analysis_v8_llama_vulkan_batched`, and voice never reaches Stage 5, `CreativeProfile`,
  `CreativeRecipe`, `VariantLabConfig` or the preset recipes. Variant Lab audio integration is **E2**
  and is not pre-empted here. **No CLI flag** — ordered multi-file voice policy is not worth that
  surface in V1.
- Audio controls are live render-request inputs, absent from `source_outputs`, `prep_outputs`, every
  source and preparation handler and `live_declaration`, so changing one cannot clear a confirmation.
  One concise success-panel line when voice was used, and nothing at all when it was not.

### Fixed — 2026-10-01 (Audio Layers V1 — R1 correction)

Two narrow corrections before merge. The accepted architecture — the music-only analysis, the pure
planner, the duck model, the measured FFmpeg filtergraph, the `session_dir` master and the isolation
guarantees — is unchanged, and no measured expectation was retuned.

- **R1-A — a selected voice file could be silently dropped.** The preflight was handed
  `_as_existing_source_paths(voice_files) or voice_files`, and that helper *filters* to paths that
  still exist. Selecting `01`, `02`, `03` with `02` missing therefore rendered a plausible two-clip
  video instead of failing: exactly the silent-fallback outcome D exists to prevent, and worse than
  the music-only fallback because it still looked deliberate. `prepare_voice_inputs` now receives
  the raw selection and validates **all** of it — a usable path value, a supported extension, an
  existing readable file, a successful probe and a positive duration — raising `AudioMixError` on
  the first bad entry and **never** returning the valid subset. `_selected_voice_paths` normalises a
  scalar, `PathLike` or arbitrary iterable into a list without discarding anything, and the
  deterministic filename ordering is applied *after* validation with its length re-checked, so
  nothing can vanish in the sort either. Still raised before `analyze_beats_auto`, so a bad voice
  file costs no analysis. The helper's existing video-source use is unchanged — filtering is correct
  there, because the confirmation gate has already vouched for those paths.
- **R1-B — the placement report widget was dead.** `audio_layers_report` was declared with no
  writer and was not among the render event's outputs, so the advertised read-out could never
  display anything. A successful plan now populates it from the planner's own
  `audio_plan.report_lines()` — never recomputed in the GUI — through
  `session_state[AUDIO_LAYERS_REPORT_KEY]`, which `process_video_guarded` projects onto a fourth
  output. `process_video` keeps its three-value contract; only the outer handler became
  four-valued. The key is cleared at the start of every attempt and before the gate, so **no voice,
  a refused render, a preflight failure and a mixdown failure all leave it blank** rather than
  showing the previous render's placements. It remains pure diagnostics: nothing downstream reads
  it, and it stays absent from the render inputs, `source_outputs`, `prep_outputs`, every source and
  preparation handler and `live_declaration`.
- **One guard split, not weakened.** The invariant "no Audio Layers widget is written by any
  handler" became false for exactly one legitimate widget. The five *configuration* controls keep
  the full prohibition, and the report gained a named single-writer assertion (`process_btn.click`)
  plus an explicit check that no source, preparation, preset or Variant Lab handler touches it.
- The report lifecycle is proven by **executing the real extracted orchestration** from
  `_process_video_impl` against stubs, not by calling `report_lines()` in isolation — a hand-written
  mirror would keep passing after the production code stopped matching it. `python -m pytest`:
  **3063 passed, 2 skipped** (up from 3033; the two skips are the pre-existing Windows
  symlink-privilege ones). No cache contract, analysis version, planner, renderer or pure-module
  change: `src/beatsync_fork/audio_mix.py` was **not** modified.

### Fixed — 2026-10-01 (Variant Lab V1 — R1 correction)

Two narrow corrections to the Variant Lab PR before merge. The accepted core — `CreativeRecipe`,
named RNG sub-streams, golden vectors, the spread formula, range normalisation, the algorithm
version and the isolation guarantees — is unchanged, and **every golden vector is untouched**.

- **R1-A — the Master Seed help text was false.** It said "type a master seed you used before and
  Generate to get that exact recipe back", which is not true on its own: the base is the live
  sliders and Generate *writes the recipe back into them*, so an immediate second Generate resolves
  from the first recipe rather than the original preset. The resolver was always correct; only the
  wording over-promised. `INFO_MASTER_SEED` and `INFO_VARIANT_LAB` now state the real contract —
  a master repeats a draw only with the same starting values, ranges, ticked controls and spread,
  and the exact render settings are the Variation Seed plus the six sliders. **No cached base
  snapshot was added to hide the behaviour**: hidden state that disagrees with the visible sliders
  would be worse than the honest explanation. Pinned with exact values — Cinematic + master 582913
  + spread 50 → `55/15/60/63/22/62`, immediately again → `71/9/55/77/16/71`, restore Cinematic →
  `55/15/60/63/22/62`, with the clip seed `822019` throughout — plus a structural test that stops
  the help text reclaiming master-only reproducibility.
- **R1-B — `🎲 New Variant` now guarantees a different master.** `random_seed()` draws from
  1..999999 and can legitimately return the value already in the box, so "always mints a new
  master" was a probability rather than the product contract. `_fresh_variant_master_seed(previous)`
  draws once and, on a collision with a usable previous master, steps deterministically to an
  adjacent seed — one draw, never a retry loop waiting on `SystemRandom` to disagree. Randomness
  stays in the GUI; the pure resolver is unchanged. The old test relied on the draw simply not
  colliding; it is replaced by a monkeypatched forced-collision test, because no test here may
  carry a one-in-a-million failure mode.

### Added — 2026-10-01 (Variant Lab V1 — C2)

The seed is no longer the only exploration axis. Declare which of the six creative controls may
vary, within what bounds, and how far from your current settings — then generate **one**
reproducible recipe. It writes the Variation Seed and the six sliders, and nothing else.

- **One recipe at a time, and no render.** Multi-variant generation, batch rendering and variant
  comparison are C3 and are deliberately absent (a test asserts no such machinery exists). The user
  still presses Create Music Video.
- **Execution truth is unchanged.** A resolved recipe is written into the *existing* Variation Seed
  and six sliders; the pipeline keeps receiving only those seven values. No Variant Lab state
  reaches `CreativeProfile`, `beat_info["creative"]`, `process_video_guarded`, `render_info`, the
  filename or any stage — so there is no second planner interpretation path, and the resolved seven
  integers remain the durable artifact even if the generator is later retuned.
- **The base is always the live sliders.** No duplicate base controls and no cached snapshot: the
  six current values are read at click time, so Balanced explores around Balanced and a hand-tuned
  Custom explores around that. The preset *name* is never read. Ranges are explicit constraints and
  deliberately do **not** follow the base around; when the base sits outside one, the anchor clamps
  into it rather than raising.
- **Named RNG sub-streams — the load-bearing part.** Every control draws from its own stream keyed
  `"variant_lab|1|<master>|controls|<field>"` (SHA-1, first 12 hex digits, `hashlib` never `hash()`).
  A single sequential `Random` would have been simpler and is exactly what this must not be: adding
  one control later would shift every subsequent draw and silently invalidate every master seed a
  user had written down. Enabling another control, re-ranging another control, reordering the
  declarations, appending a future control and adding a whole future `audio` domain all leave a
  control's value — and the clip seed — untouched. Each property has its own test.
- **Golden vectors are pinned as literals** for the derived integers, clip seeds, per-control draws
  and whole recipes, and are recomputed independently rather than by calling the helper twice. A
  change to the namespace, separator, digest, hex slice or version position breaks a test instead of
  quietly producing different-but-plausible recipes.
- **Master Creative Seed is generator provenance**, distinct from the Variation Seed it resolves.
  `🎲 New Variant` always mints a fresh one; `✨ Generate Variant` reuses what is in the box, or
  mints one if it is unset. Either way the master is **returned as an output**, so it is on screen
  before it is used — `random_seed()` is the only non-deterministic call and it lives in the GUI,
  never in the pure resolver, which refuses to resolve without a positive master.
- **A master seed alone does not identify a recipe.** `MASTER SEED = generator provenance`;
  `CREATIVE RECIPE = the durable execution artifact`. A master repeats a draw only with the same
  base, ranges, randomize selection, spread and algorithm version. Since the base is the live
  sliders and Generate writes the recipe back into them, two Generates with one master
  intentionally differ — the second resolves from the first recipe. The seven resolved values
  remain the exact render settings.
- **Spread 0 is not a legacy render.** It freezes the six controls at their anchors but still
  resolves a *positive* clip seed, so clip selection still varies. The help text and a test both say
  so. A recipe can never carry seed 0 — that is the planner's legacy branch, and validation refuses
  it.
- **Spread is distance, not height.** `anchor + spread * u * (headroom in that direction)`, with
  explicit half-up quantisation (never `round()`, whose banker's rounding would collapse 2.5 and 3.5
  onto even values). The bias contract is stated precisely because the obvious phrasing is false:
  the anchor is the directional **median** and up/down is approximately a fair coin, but mean
  displacement is *not* zero when the anchor sits off-centre — base 30 in 0..100 has 70 points of
  headroom above and 30 below, so it drifts up, and a base on an endpoint can only move inward.
  Measured at spread 100 over 200 master seeds: 99% of recipes move controls in **mixed** directions
  and 2 in 200 move all six the same way.
- **Defaults: Spread 50, all six controls randomized, every range 0..100** — including Source
  Diversity, which is *not* quietly narrowed. Range-narrowing and spread are measurably redundant
  (`base ± 25 at spread 50` is numerically identical to `full range at spread 25`), so Spread is the
  single wildness dial and ranges express a genuine constraint. A test pins each default.
- **Two new stdlib-only modules.** `creative_recipe.py` is the seven-integer execution contract with
  **all-or-nothing** validation — one bad field rejects the whole recipe, because a half-applied
  mixture of a generator's output and silent 50s looks deliberate and is not. That is deliberately
  the opposite of `CreativeProfile.from_mapping`, which stays lenient because it reads a
  possibly-stale internal bus; both contracts are asserted side by side. `variant_lab.py` owns the
  named streams, the spread maths and every normalisation. Neither carries generator metadata into
  the recipe, so a future AI Director can emit one without inventing a master seed it never had.
- **No new slider handlers.** The PR3 preset event graph is untouched — one `.input()` per slider —
  and the lab's own thirteen config widgets register nothing at all; they are read at click time.
  Because programmatic writes do not fire `.input()`, the generate handler computes
  `matching_preset(resolved six)` explicitly, so the label never keeps claiming a stale preset. At
  spread 0 it correctly reads the base preset's own name.
- **`gr.RangeSlider` does not exist in Gradio 6.19.0** (verified against the installed package), so
  each control gets an explicit min/max `gr.Number` pair; a custom JS control was out of scope. One
  `gr.CheckboxGroup` carries the randomize selection, using `(label, value)` choices so the display
  stays human while the returned value is the exact field name — never derived from the label by a
  lowercase/replace heuristic.
- **Isolation.** Variant Lab widgets are absent from `source_outputs`, `prep_outputs`, every source
  and preparation handler, `live_declaration` and `process_btn.click`; the generate handlers write
  only the master seed, Variation Seed, six sliders, preset label and report, and start no render.
  `CACHE_CONTRACT_VERSION` stays `stage5_cache_v3`, `ANALYSIS_VERSION` stays
  `auto_av_analysis_v8_llama_vulkan_batched`, and `src/auto_mode/*`, `video_analysis.py`,
  `video_processor.py`, `creative.py`, `presets.py` and `variation.py` are byte-identical to main.
  **No CLI flag** — the CLI already exposes all seven resolved values, which are the reproducible
  execution contract.
- **The report says "Last generated recipe", never "Current".** The user may edit the seed or any
  slider afterwards; the sliders stay the execution truth and the read-out must not pretend
  otherwise.
- **Three existing guards were amended honestly, not evaded.** Two forbade `variant_lab` /
  `creative_recipe` vocabulary in `gui.py` as speculative — C2 implements them, so they left those
  lists while `presets.py` keeps the full prohibition (presets stay recipes-only with no generator
  concept). The third, which allow-listed the preset selector as the only writer of a creative
  slider, gained the lab's two buttons — and its *detection* was strengthened at the same time to
  resolve list variables transitively, so wrapping sliders in one more intermediate list can no
  longer hide a writer from it.

### Added — 2026-10-01 (Creative Controls Extra PR3: Creative Presets)

Four named recipes for the six 0–100 creative sliders, plus a `Custom` read-out. A **UI convenience
layer only**: no new planner behaviour, no new `CreativeProfile` field, no Stage-4/5/6 change, no
cache identity, no persistence.

| Preset | Cut Density | Micro Cuts | Semantic Emphasis | Energy Response | Motion Bias | Source Diversity |
|---|---|---|---|---|---|---|
| Balanced | 50 | 50 | 50 | 50 | 50 | 50 |
| Cinematic | 30 | 25 | **65** | 40 | 30 | 50 |
| Dynamic | 65 | 60 | 50 | 70 | 70 | 75 |
| High Energy | 100 | 85 | 50 | 85 | 80 | 80 |

- **The sliders remain the sole execution truth.** Selecting a preset writes those six values and
  then the name stops existing: it never reaches `CreativeProfile`, `beat_info["creative"]`,
  `process_video_guarded`, any stage, `render_info` or the filename, and the selector is deliberately
  **not** a `process_btn` input. The planner has no idea presets exist. A render is therefore still
  fully described — and still reproducible — by the six integers the user ended up with, which is
  also why the name is not persisted: if a recipe is ever retuned, an old render reproduces from *its
  recorded values* rather than from a historical label.
- **`Custom` is a state, not a recipe.** It means only "the six live values match no named recipe",
  so it has no entry in the table and selecting it writes nothing (`gr.skip()` per slider).
- **The selector is an honest read-out of the sliders, never remembered state.** Moving any slider
  recomputes the label from all six values via `matching_preset`, so a manual edit shows `Custom`
  *and* a manual edit back onto a recipe shows that recipe's name again. There is no "last selected
  preset" anywhere.
- **No event recursion, as a property of the event kind.** Both directions register on `.input()`,
  which Gradio 6.19 fires only for a *user* change (`.change()` also fires for programmatic
  updates). Writing the sliders from a preset therefore cannot re-trigger the slider handler, and
  vice versa. A test rejects any `.change()`/`.release()` binding on the seven widgets, because that
  is what an event loop would be built on.
- **Balanced is exactly current behaviour**, and resolves through the *existing* profile to `legacy`
  with no special branch anywhere in the pipeline. It is also the reset.
- **Seed independence.** The Variation Seed is in no recipe, is not an output of any preset handler,
  and the preset module has no seed concept at all. Randomize is unchanged (`inputs=[]`,
  `outputs=[variation_seed]`).
- **Not a diagonal through every slider.** Cinematic is the only preset that moves Semantic
  Emphasis — the only name that genuinely implies contextual reading — and the only one that leaves
  Source Diversity neutral, because at ~20 % fewer cuts the source-reuse pressure is already lower.
  Dynamic and High Energy leave Semantic Emphasis neutral: Stage 5 motion-gates semantic action, so
  on the action material a dense edit selects, moving it would be near-inert. High Energy is **not**
  "all sliders at 100" — exactly one control is at its limit.
- **Why High Energy's Cut Density is 100.** Cut Density has a pre-existing non-monotonic region
  around 72–82 on real material, so an intermediate value measured barely faster than Dynamic
  (density 90 → ~1.548 s average interval, only ~6 % shorter than Dynamic's ~1.650 s). 100 gives
  ~1.377 s, ~17 % shorter, which is what makes the strongest named pacing recipe actually distinct.
  Consuming that control's headroom is the accepted cost. **Cut Density itself was not modified.**
- **New stdlib-only `beatsync_fork/presets.py`**: an immutable table (`MappingProxyType` at both
  levels) and three total helpers. It imports no Gradio, no numpy, no planner, no filesystem — and
  deliberately not `creative.py` either: recipe values are plain literal integers, and the tests
  prove `normalize_control` returns each one **unchanged** rather than the module coercing them, so
  a typo is a test failure instead of a silently clamped slider.
- **`matching_preset` is total.** `None`, a string, a mapping, a wrong-length sequence, a `bool`
  element, a non-numeric element, `NaN`/`inf`, or an object whose `__iter__` raises — all answer
  `Custom`. It runs on live widget values during a UI interaction, so it may never raise. Floats are
  accepted because a Gradio slider reports `50.0`; `bool` is rejected first because it subclasses
  `int`. Preset names are matched **exactly and case-sensitively** (`"cinematic"` → `None`), so the
  displayed value and the applied recipe can never be two separately-decided things.
- **No CLI preset flag.** The CLI already exposes all six controls (`--cut-density`, `--micro-cuts`,
  `--semantic-emphasis`, `--energy-response`, `--motion-bias`, `--source-diversity`), and six
  explicit numbers are the reproducible contract. A `--preset` alias would add precedence ambiguity
  (`--preset X --motion-bias 70`) and recipe-name versioning ambiguity for no gain.
- **Source gate and preparation untouched.** `creative_preset` is absent from `source_outputs`,
  `prep_outputs`, every source and preparation handler, `live_declaration` and the render request, so
  preset interaction cannot clear a confirmation, disable Create Music Video, start a scan or disturb
  Media Library Preparation.
- **Nothing in the pipeline changed.** `src/auto_mode/*`, `src/video_analysis.py`,
  `src/video_processor.py`, `src/beatsync_fork/creative.py`, `variation.py`, `deterministic_view.py`
  and `library_prep.py` are byte-identical to main; `CACHE_CONTRACT_VERSION` stays
  `stage5_cache_v3` and `ANALYSIS_VERSION` stays `auto_av_analysis_v8_llama_vulkan_batched`.
- **Two existing seam tests were amended, not weakened.** They previously asserted that a creative
  slider registers *no* handler and that *nothing* writes one. Each slider now registers exactly one
  — the preset-label sync — so the assertions moved to the stronger properties the originals were
  protecting: a control may have exactly one handler, it must be `.input()`, its only output is
  `creative_preset`, and the only widget permitted to write a slider is `creative_preset.input`.

### Added — 2026-10-01 (Creative Controls Extra PR2: Semantic Emphasis)

A seventh creative control: how strongly Stage 6 weights the persisted media-neutral semantic reading
against deterministic visual evidence. 0–100, **50 = current behaviour**, Stage 6 only.

- **0 does not disable Qwen.** Stage 5 is untouched, its records are untouched, and on a cold cache
  Qwen still runs and still writes the same semantics. The control changes only how an
  *already-analysed* library is interpreted at plan time. The UI help text says this explicitly.
- **The deterministic view is reconstructed, not read.** `_merge_semantic` fuses Qwen's reading into
  `quality_score`, `action_score`, `beauty_score`, `tension_score`, `soft_score` and `tags` **in
  place** and keeps no pre-fusion copy — so "deterministic evidence only" cannot be looked up. It
  *can* be recomputed: the six raw CV primitives (`motion`, `brightness`, `contrast`, `saturation`,
  `sharpness`, `colorfulness`) are never overwritten, and Stage 5's deterministic scores are a pure
  function of exactly those. New stdlib-only `beatsync_fork/deterministic_view.py` recomputes the
  pre-Qwen candidate forward from them — no inversion, no clamp undone, nothing inferred from the
  semantic side, and the input candidate is never mutated.
- **Stage 5 was deliberately not refactored to share the formulas.** Editing production Stage-5 code
  to suit a Stage-6 creative feature would risk changing persisted floating-point values and drag the
  cache contract into a PR with no business touching it. The duplication is the lesser risk
  *provided drift is loud*, so two independent defences pin it against the real Stage-5 source rather
  than against copied literals: a **fixed-point** test that runs the actual `_build_candidate` over a
  threshold-crossing matrix and requires the view to return its output unchanged, and a
  **quality-formula** test that extracts the arithmetic out of the window-measuring code and
  evaluates it (also asserting the CPU and CuPy metric paths still agree). A third test fails if
  `_merge_semantic` ever starts overwriting one of the six primitives the reconstruction depends on.
- **Formula and ordering.** `factor = 1 + ((e - 50) / 50)` → 0.0 / 1.0 / 2.0; effective score is
  `det + factor * (full - det)`, both sides through the *same* `_static_base_score` — there is no
  second scorer. Static order is now: legacy score → **Semantic Emphasis** → Energy Response →
  Motion Bias → one clamp. Energy Response blends against the **semantic-adjusted** flow score, so
  both sides of that blend describe one candidate under one interpretation.
- **L1A preserved.** Deterministic views are built **once per candidate per planner call** and reused
  for every target, for the flow column and for the per-clip diagnostic score. The table stays
  `candidates × distinct targets`; each cell costs two evaluations when the control is on. Neutral
  builds **zero** views and leaves the evaluation count exactly as it was — asserted by counting, not
  by inspecting the factor.
- **It invents nothing.** On a candidate Qwen never touched the deterministic view *is* the
  candidate, so the control is exactly inert — proved at every setting and every target.
- **Honest limitation.** The effect is target-dependent by construction: Stage 5 motion-gates
  semantic action, so on the real 509-candidate TEST1 pool the semantic/deterministic score
  divergence is mean |Δ| ≈ 0.143 on `soft` and 0.142 on `build`, but only ≈ 0.023 on `drop` and 0.029
  on `rhythm`. The factor was **not** retuned to manufacture drama on action material.
- **Real-material evidence (read-only, no cache write).** Over all 509 prepared TEST1 candidates,
  reconstructing deterministic quality and re-applying Stage 5's documented fusion reproduces the
  persisted `quality_score` with max error **exactly 0.0** on 509/509.
- **Stage 5 unchanged.** `CACHE_CONTRACT_VERSION` stays `stage5_cache_v3`, `ANALYSIS_VERSION` stays
  `auto_av_analysis_v8_llama_vulkan_batched`, and `src/video_analysis.py`,
  `src/auto_mode/stage5_qwen_scene_worker.py` and `src/beatsync_fork/library_prep.py` are
  byte-identical to main. No schema change, no migration.
- **UI / CLI.** One more slider in Creative Direction (0–100, step 1, default 50) and
  `--semantic-emphasis`. Render-request creative state: no handler, absent from
  `source_outputs`/`prep_outputs`, live `process_btn` input with pinned positional alignment.
  Randomize stays seed-only. No filename suffix — seed remains the only one.
- **Presets remain deferred** to their own PR.
- Files: `src/beatsync_fork/deterministic_view.py` (new), `src/beatsync_fork/creative.py`,
  `src/auto_mode/stage6_av_planner.py`, `src/gui.py`, `src/ui_content.py`, `src/video_processor.py`,
  `tests/test_deterministic_view.py` (new), `tests/test_semantic_emphasis.py` (new),
  `tests/test_creative_profile.py`, `tests/test_creative_controls_seam.py`,
  `tests/test_library_preparation.py`, `tests/test_no_runtime_dependency.py`.

### Added — 2026-09-30 (Creative Controls Extra PR1: Source Diversity, Micro Cuts)

Two more controls on the Creative Controls Core seam. `CreativeProfile` grows to six fields; both
new controls are 0–100 with **50 = current behaviour**.

| Control | Range | Neutral | Owned by | What it changes |
|---|---|---|---|---|
| Source Diversity | 0–100 | 50 | Stage 6 (**dynamic** half) | how hard the plan spreads across source videos |
| Micro Cuts | 0–100 | 50 | Stage 4 | the rare half-beat accent layer, and only that |

- **Source Diversity scales exactly two penalties.** `factor = 3 ** ((v - 50) / 50)` multiplies the
  planner's `-0.10` recent-source penalty and its capped `usage[video_file] * 0.012` source-usage
  penalty. The two **candidate-level** protections (`-0.28` for a recently used candidate id, and the
  capped `usage[id] * 0.10`) are byte-identical at every setting — diversity decides whether the edit
  returns to the same *source*, never whether it may repeat a *moment*. Deque lengths are unchanged.
  Base 3 is measured: on the real 509-candidate / 41-source TEST1 pool over 148 real segments it moved
  unique sources 31 → 39 and halved top-source usage 20 → 10 for a ~4 % mean legacy-score cost, with
  zero adjacent source repeats even at the reuse end; base 2 was visibly weaker and base 4 started
  producing adjacent source repeats at 0.
- **Source Diversity is dynamic and stays out of L1A.** It reads `usage`/`recent_videos`, so it is
  deliberately *not* in `ScoringControls` and not a key of the static table. A test asserts the
  `_static_base_score` evaluation count is identical at diversity 0 / 50 / 100, and that moving it
  does not trigger Energy Response's flow column.
- **Micro Cuts owns one layer.** It derives only `max_micro_cut_ratio`
  (`0.025 * 3^d`, hard-capped at 0.08) and `micro_percentile` (`96.5 − 6·d`, clamped to 90 … 99.9);
  `micro_min_gap` is untouched because it is the anti-flicker floor, and the `wave >= 0.88` gate
  inside `add_rare_micro_cuts` is untouched because measurement showed it is not the binding
  constraint. At **0** the layer is switched off via `enable_rare_micro_cuts=False` rather than scaled
  down — scaling alone cannot reach zero. Measured on the real Nero track: 0 → 0 extras (143 cuts),
  50 → 4 (147, the exact production baseline), 75 → 6 (149), 100 → 11 (154), minimum gap constant at
  0.464 s throughout.
- **Cut Density and Micro Cuts compose, in that order, and neither rewrites the other's fields.**
  Density shapes the main grid; Micro Cuts rewrites only the accent policy. `micro_cuts=50`
  short-circuits before the micro config is derived, so Cut Density's Core behaviour is bit-identical
  — a test recomputes it without any Micro Cuts involvement at densities 0/50/100 and requires exact
  arrays. The absolute accent count still scales with grid size (`max_extra` is a ratio of the
  selected grid); that pre-existing proportionality is intended and deliberately not "corrected".
- **50 is still today, exactly.** Every neutral control takes an explicit branch: `micro_cuts=50`
  passes the `CONFIG` singleton itself through (asserted by identity, not equality), and
  `source_diversity=50` runs the untouched penalty expressions (asserted at the source, so equality of
  results cannot hide a `× 1.0`).
- **Stage 5 untouched.** `CACHE_CONTRACT_VERSION` stays `stage5_cache_v3`, `ANALYSIS_VERSION` stays
  `auto_av_analysis_v8_llama_vulkan_batched`, and `src/video_analysis.py`,
  `src/auto_mode/stage5_qwen_scene_worker.py` and `src/beatsync_fork/library_prep.py` are byte-identical
  to main.
- **UI / CLI.** Two more sliders in Creative Direction (0–100, step 1, default 50) and
  `--source-diversity` / `--micro-cuts`. Both are render-request creative state: no handler, absent
  from `source_outputs`/`prep_outputs`, live `process_btn` inputs with pinned positional alignment.
  Randomize stays seed-only. No filename suffix — seed remains the only one.
- **Deferred deliberately:** Semantic Emphasis is *not* here, not even as a dormant field. It needs a
  deterministic candidate view reconstructed from Stage-5 primitives and carries a different
  drift-risk class, so it is its own PR. Presets follow after both have runtime acceptance.
- Files: `src/beatsync_fork/creative.py`, `src/auto_mode/__init__.py`,
  `src/auto_mode/stage6_av_planner.py`, `src/gui.py`, `src/ui_content.py`, `src/video_processor.py`,
  `tests/test_source_diversity.py` (new), `tests/test_micro_cuts.py` (new),
  `tests/test_creative_profile.py`, `tests/test_creative_controls_interactions.py`,
  `tests/test_creative_controls_seam.py`, `tests/test_cut_density.py`,
  `tests/test_library_preparation.py`.

### Added — 2026-09-30 (B0 + Creative Controls Core: Cut Density, Energy Response, Motion Bias)

Phase A's single creative control — the variation seed — is generalised into one resolved **Creative
Profile** carrying four controls, and three new ones are implemented on top of the boundary P2
established.

| Control | Range | Neutral | Owned by |
|---|---|---|---|
| Variation Seed | 0 / positive | 0 | Stage 6 — which of the good candidates wins |
| Cut Density | 0–100 | 50 | Stage 4 — how many beats become cuts |
| Energy Response | 0–100 | 50 | Stage 6 — how hard scoring follows the music's target |
| Motion Bias | 0–100 | 50 | Stage 6 — calm vs. dynamic source material |

- **50 is today, exactly.** `seed=0, cut_density=50, energy_response=50, motion_bias=50` reproduces
  current main's selected cut times, segment targets, candidate choices, legacy seed-0 RNG stream,
  plan length and output filenames. Every neutral control takes an explicit branch that calls the
  pre-existing legacy path rather than running the new arithmetic with a neutral coefficient, because
  even an operation-order change would make "upgrade and change nothing" untrue. Stage 4's neutral
  result is pinned against an independent recomputation of the pre-Core algorithm.
- **Mappings.** Cut Density: `f = 2 ** ((d - 50) / 50)`, so 0.5 / 1.0 / 2.0 at 0 / 50 / 100; minimum
  intervals and maximum holds divide by `f`, the global cut-ratio band multiplies by it (capped at
  0.95 / 0.98), beat steps re-quantise half-up into `[1, 8]`, and the weak-score breathing threshold
  scales by `1/f`. Energy Response: `factor = 1 + ((r - 50) / 50) * 0.6` (0.40 … 1.60), blending each
  target score against the same candidate's generic `flow` score. Motion Bias:
  `centered * 0.15 * (2 * motion - 1)`. Ordering is fixed and documented: legacy score → energy blend
  → motion shift → one clamp.
- **Stage 5 is untouched, and that is the point.** No control reaches `_qwen_config_token`,
  `_video_signature`, `_cache_path`, a Qwen request, the Qwen prompt or a persisted semantic payload.
  `CACHE_CONTRACT_VERSION` stays `stage5_cache_v3` and `ANALYSIS_VERSION` stays
  `auto_av_analysis_v8_llama_vulkan_batched`; `video_analysis.py`, `stage5_qwen_scene_worker.py` and
  the preparation workflow were not modified. Cut Density *does* legitimately change
  `audio_visual_profile` (it changes `selected_beats`, hence `average_cut_interval`, `cut_count` and
  possibly `smart_preset`) — allowed, because since P2 that profile has zero executable effect inside
  Stage 5. A regression test proves two densities derive identical cache paths for the same sources.
- **L1A survives.** Energy Response and Motion Bias are render-scoped constants, so the static score
  table stays `candidates × distinct targets`; Energy Response adds one `candidates`-wide `flow`
  column and nothing else. Never `candidates × segments`.
- **UI / CLI.** Three sliders in Creative Direction (0–100, step 1, default 50) and three optional CLI
  flags (`--cut-density`, `--energy-response`, `--motion-bias`). All are render-request creative
  state: none registers a source-invalidating handler, so none can clear a source confirmation,
  disable Create Video, trigger a scan or touch Media Library Preparation. Randomize still writes the
  seed only. Filenames are unchanged — the existing `_seedNNN` suffix rule is the whole rule; the
  resolved profile is reported in the console, the success panel, `render_info["creative"]` and the
  plan summary instead.
- **Not implemented, deliberately:** Freestyle, an AI Director, Variant Lab, Creative Recipe
  persistence, per-section profiles, Micro Cuts, Source Diversity, Semantic Emphasis, L2 stage caching
  and a second Qwen pass. The future L2 invalidation boundaries are documented in `CLAUDE.md`, not
  built.
- Files: `src/beatsync_fork/creative.py` (new), `src/auto_mode/__init__.py`,
  `src/auto_mode/stage4_select.py`, `src/auto_mode/stage6_av_planner.py`, `src/gui.py`,
  `src/ui_content.py`, `src/video_processor.py`, `tests/test_creative_profile.py` (new),
  `tests/test_cut_density.py` (new), `tests/test_creative_scoring.py` (new),
  `tests/test_creative_controls_interactions.py` (new), `tests/test_creative_controls_seam.py` (new),
  `tests/test_creative_seed.py`, `tests/test_library_preparation.py`, `tests/test_scale_diagnostics.py`.

### Added — 2026-09-30 (Media Library Preparation: bounded analysis batches)

Preparation's Analyze click now submits one bounded batch of the outstanding sources instead of all
of them. Default **100**, exposed as an `Analyze batch size` control.

- **Why.** Stage 5 batches multiple videos into one shared Qwen worker, and that worker writes its
  response JSON only after its entire job loop finishes — so the parent can checkpoint completed
  semantic records only once the whole batch returns. A cold 1107-source library therefore exposed
  every source to a single all-or-nothing worker invocation. Bounding the submission bounds that
  interruption/retry exposure while still amortising one Qwen model load across each batch.
- **Not incremental worker checkpointing.** The Qwen worker was **not** modified and an interrupted
  in-flight batch does **not** resume internally — if its worker dies before producing a response,
  that batch may need repeating. The change limits how much work one failure costs, nothing more.
- **Not a library cap.** A 5000-source scan still reports 5000 needing analysis; `normalize_batch_size`
  has no upper bound and the number box carries no `maximum`. Scan still classifies the whole library
  in one pass (the P.1 rule, unchanged).
- **Batch size is execution policy, not classification identity.** It is absent from
  `LivePrepDeclaration`, `PrepScanResult` and `RuntimeIdentity`; `set_batch_size` keeps the recorded
  scan, so retuning the bound between Scan and Analyze needs no re-scan. Folder and recursive still
  invalidate. Analyze reads the **live** widget value; Scan does not receive it at all.
- **No cache or contract change.** `CACHE_CONTRACT_VERSION` stays `stage5_cache_v3` and
  `ANALYSIS_VERSION` stays `auto_av_analysis_v8_llama_vulkan_batched`. `src/video_analysis.py` was not
  modified by this change at all, no cache payload gained a field, and persistence remains entirely
  with the existing `analyze_video_sources` → `_checkpoint_cache` path. P2 media-neutral semantics are
  unchanged.
- **Reporting.** The post-run summary states what was submitted and what was analysed for that batch
  and then asks for a re-scan; it never presents `old outstanding − N` as an authoritative remaining
  count, because sources can change on disk between clicks. No UI text claims a batch has a known
  duration.
- Files: `src/beatsync_fork/library_prep.py`, `src/gui.py`, `src/ui_content.py`,
  `tests/test_library_preparation.py`.

### Changed — 2026-09-30 (P2: persisted Stage-5 semantics are media-neutral)

Stage 5's Qwen semantics now describe the **video itself** rather than the video as seen through one
edit style. This establishes a deliberate architectural boundary: Stage 5 records intrinsic media
truth (persistent), while Stage 6 and any future creative/director layer interpret it for the current
project (ephemeral, per render).

- **The Qwen prompt no longer carries music or edit context.**
  `stage5_qwen_scene_worker._build_prompt()` takes no arguments and instructs the model to assess the
  moment only from what is visually present, explicitly not adapting its tags to music, song energy,
  edit style or pacing. The previous `"The music edit style is {smart_preset}."` conditioning is gone.
  The semantic schema is **unchanged** — same eight numeric keys, same `emotion` and
  `recommended_use` enums, same description contract, same greedy sampling — because the validation
  experiment tested the existing schema under a media-neutral prompt.
- **No audio profile crosses the worker boundary.** Neither the single nor the batch request JSON
  carries `audio_profile`; `_build_prompt` was its only consumer. Every private seam that existed
  solely to forward it lost the parameter. `analyze_video_sources(..., audio_profile=None, ...)` is
  retained as an integration signature with **zero** effect — it reaches no cache key, no request, no
  prompt and no persisted record.
- **`smart_preset` is out of cache identity.** `_qwen_config_token()` now takes no arguments and keys
  only `BEATSYNC_QWEN_MAX_WINDOWS`, `_FRAME_WIDTH` and `_MAX_NEW_TOKENS` — all three still re-key.
  `_qwen_prompt_style_hint` is removed. A source therefore needs one semantic analysis per compatible
  source identity + Qwen backend identity + media-semantic Qwen configuration, not one per preset.
- **`CACHE_CONTRACT_VERSION` moves `stage5_cache_v2` → `stage5_cache_v3`**, because a v3 record means
  something different from a v2 one. `ANALYSIS_VERSION` stays `auto_av_analysis_v8_llama_vulkan_batched`
  (deterministic candidate scoring, window building and the candidate schema are untouched). There is
  **no migration**: v2 keys are never produced or looked up again, no v2 semantics are reused, and the
  old records are left on disk untouched — no compatibility loader, no rewriter, no automatic deletion.
  A one-off cold v3 rebuild is the intended cost.
- **Media Library Preparation is now trackless.** The audio-file control, the Stage 1–4 profile pass
  during a scan, `TrackIdentity`, the stored profile snapshot and the track staleness guard are all
  removed; preparation inputs are the folder and the recursive flag. One preparation serves every
  track, preset and creative seed, and the report states `Semantic mode: media-neutral`. The live
  stale-widget guard, the P.1 subset-only Analyze rule and the strict separation from the Create Video
  confirmation gate are unchanged. This removes the measured ~15–20 s track-profile component from
  every preparation scan.
- **Normal Create Video is unchanged.** Stages 1–4 still run and Stage 6 still receives `beat_info`,
  sections, energy, targets, the creative seed and the candidate tags/scores. Stage 6 scoring and
  planning logic were not modified.
- **Validated on real material before adoption** (23 analysed sources, 17 source groups, 10,913
  deterministic candidates, 115 identical A/B semantic moments): 115/115 decoded and tagged with zero
  failures on both sides; post-merge mean score differences ≤ ~0.023; planner seeds 0/101/202 with zero
  fallbacks and near-identical editorial scores; blind human review of 40 frames preferring the neutral
  side 10/16 decisive, with fewer editorial-leak and false-action flags. The conclusion is that
  media-neutral semantics are not materially worse on real content, remain equally usable by Stage 6,
  and stop music/edit intent leaking into persisted media semantics.
- No Freestyle, Director, Hybrid or Neutral/Music-aware mode is implemented here, and no speculative
  abstraction was added for them. `tests/test_media_neutral_semantics.py` covers the prompt, the
  request payloads, the identity invariant, the v2→v3 boundary and the creative-state boundary.

### Added — 2026-09-29 (Creative Phase A: user-controlled variation seed)

A **Variation Seed** in the UI (plus `--seed` on the CLI) that produces a different but reproducible
clip plan from the same analysed source library.

- **Seed 0 is legacy and is the default.** Stage 6 keeps its existing argmax, its existing penalties
  and its existing `_stable_rng(index, target, start)` jitter stream, unchanged. Upgrading and
  leaving the box alone cannot change anyone's edit merely because this feature now exists, so seed 0
  never reaches the new selection rule. Output filenames for seed 0 are also unchanged.
- **A positive seed changes the winner rule only.** Scoring and penalties are untouched; the planner
  takes the best 6 candidates, drops anything more than 0.12 below the best, and makes a seeded
  weighted draw favouring the near-best. The previous `rng.random() * 0.015` jitter was far too small
  to make a user-facing seed useful — that is what this replaces, for positive seeds only.
- **The seed is creative state, never analysis identity.** It rides on `beat_info["creative"]`, which
  Stage 6 already receives. `video_analysis.py` is unmodified; `CACHE_CONTRACT_VERSION` and
  `ANALYSIS_VERSION` are unchanged; the seed is absent from every cache-identity function and from
  `audio_visual_profile` (whose `smart_preset` *is* keyed into the Qwen config token). Changing the
  seed re-plans; it never re-analyses. It is likewise not wired into any source-confirmation handler,
  so it cannot clear a confirmed source set.
- New stdlib-only fork module `src/beatsync_fork/variation.py` owns seed normalisation and the
  selection rule; `tests/test_creative_seed.py` covers it, the planner wiring and both boundaries.

### Fixed — 2026-09-28 (R2: individually valid telemetry could still sum to Infinity)

Follow-up to the telemetry-boundary work below, from review of that change. R1 validated every
telemetry scalar individually — finite, non-negative, real `int`/`float` — and made the **final library
aggregate** overflow-safe via `_telemetry_total`, then claimed that newly written records carry no
non-finite optional telemetry. Two earlier sums were still using raw floating-point addition, so that
claim did not hold: `1e308 + 1e308` is `inf` from two values that each passed the R1 contract.

Reproduced against the R1 head with the real extracted production bodies:

1. **Per-job batch telemetry.** `qwen_seconds = prefetch_seconds + inference_seconds +
   amortized_model` produced `inf` from `prefetch_seconds = inference_seconds = 1e308`, and — because
   completion is correctly independent of telemetry — the job was still complete, so the record was
   checkpointed with **`"qwen_seconds": Infinity` on disk** and stayed reusable. That is precisely the
   value R1 set out to keep out of a newly written record.
2. **Current-run inference total.** `run_stats["qwen_inference_seconds"] += inference_seconds` reached
   `inf` from two jobs each reporting an individually valid `1e308`, in the shared-batch path and,
   across two successive calls, in the single/inline path. `qwen_inference_seconds_this_run` could
   therefore still be `Infinity`, contradicting the published "current-run floats stay finite" rule.

**Fixed** by routing those combinations through the **existing** `_telemetry_total` — no new helper,
and a test asserts it remains the only telemetry summer. The per-job sum becomes
`_telemetry_total((prefetch_seconds, inference_seconds, amortized_model))`; both current-run inference
accumulations become `_telemetry_total((running_total, contribution))`. The two parent-measured
`run_stats["qwen_seconds"]` accumulations were routed through it as well: they are `perf_counter`
deltas and were never at risk, so this is behaviour-preserving for every reachable value, but the
invariant is then structural instead of resting on an argument about how large a monotonic-clock delta
can be. Current-run wall time is still parent-measured and still counted once per worker invocation.

Healthy telemetry is untouched — `1.0 + 4.0 + 2.0` is still exactly `7.0`, multi-job totals still add
up (`4.0 + 6.0 = 10.0`), and a legitimate zero sum is still zero. Nothing about the R1 number contract
changed: no wall-time ceiling was reintroduced, numeric strings and bools are still rejected, and
`_is_real_number` / `_optional_telemetry_number` / `_telemetry_seconds` / `_bounded_count` /
`_is_nonnegative_count` / `_telemetry_text` / `_as_mapping` / `_record_telemetry` /
`_record_candidate_count` are unchanged. Completion, cache identity, checkpointing and semantic merge
are untouched; `CACHE_CONTRACT_VERSION` stays `stage5_cache_v2` and `ANALYSIS_VERSION` stays
`auto_av_analysis_v8_llama_vulkan_batched`; no re-key, no migration, no cache rewrite.

`tests/test_qwen_scalar_boundary.py` gains 14 tests. Six of them are red against the R1 head and green
after the fix (per-job stored sum, the on-disk `Infinity`, the amortized-model share, and the batch and
inline current-run totals); the rest are regression guards for healthy values, legitimate zero,
wall-time provenance, and record reusability. One is structural rather than behavioural: it walks both
orchestration bodies and fails on any augmented assignment to a float telemetry key, because a *new*
unsafe sum being added later is exactly the failure mode that survived R1's own review.
`tests/test_stage5_cache_completion.py` adds `_telemetry_total` to its AST extraction tuple — the
orchestration bodies now call it, so its previous "aggregation-only" note is corrected there.

### Fixed — 2026-09-28 (Qwen telemetry trust boundary: optional metadata can no longer crash or poison Stage 5)

**Scope note first, because it matters for how this reads.** This is boundary robustness, not a report
that the shipping worker misbehaves. `stage5_qwen_scene_worker.py` cannot emit any of the malformed
shapes below: it reports `time.perf_counter()` deltas, `max(1, min(32, int(slots)))` and a literal
`0.0` for VRAM. The exposure is the request/response and cache JSON that is **deliberately retained**
under `input/video_analysis_cache/` (and therefore visible and editable), plus any future worker change
or regression. The worker was not modified.

**The defect.** Optional Qwen telemetry — durations, VRAM, batch size, model id — was converted with
bare `int()`/`float()` at two independent boundaries, while the semantic-completion contract never
reads any of it.

1. **Worker-response ingestion.** `float(timing.get("inference_seconds") or 0.0)` in
   `_complete_deferred_qwen_batch` raised `ValueError` on a non-numeric string — the case originally
   reproduced while testing the Stage-5 reporting work, and deliberately left unfixed there. The same
   shape reached `model_load_seconds`, `prefetch_seconds`, `batch_size` and `peak_vram_gb`, in both the
   shared-batch and the single/inline path. The batch call site is unguarded, so a telemetry field
   could abort Stage 5 after real GPU minutes; the inline path *is* wrapped in `except Exception`,
   which was worse — a malformed `batch_size` turned a fully tagged source into `ai_enabled=False`,
   i.e. permanent re-analysis caused by a field no completion rule reads.

2. **Library aggregation.** The tail of `analyze_video_sources` reads the same kinds of field back out
   of every returned record, and on a warm run **every one of those records is a cache hit**. A record
   can satisfy `_cache_entry_is_complete` *and* `_stored_ai_cache_is_consistent` while carrying
   malformed optional telemetry, because neither rule looks at durations, VRAM, concurrency or the
   model id. Such a record stayed reusable — so nothing ever recomputed it — and crashed or poisoned
   the aggregation on every subsequent warm run. A poison pill.

**The NaN/Infinity half is the dangerous half, and it is real rather than theoretical.**
`json.loads`/`json.load` accept the bare `NaN`, `Infinity` and `-Infinity` tokens through Python's
default non-standard `parse_constant`, and `json.dump` emits them because `allow_nan` defaults to
`True`. A non-finite value therefore survives the worker response file *and* a full cache round trip,
`float()` will not reject it, and one of them makes every sum it enters non-finite **silently and
permanently**. Two tests demonstrate this end to end rather than asserting it.

Secondary findings, all reproduced: `_is_count` admits negatives (`_is_count(-5)` is `True`), so a
worker-reported `frame_count: -5` reached `qwen_frame_count_this_run`; `int(2.7)`/`int(True)` laundered
a float and a bool into a fabricated concurrency; `str(...)` turned `123` and `{"a": 1}` into invented
model ids `"123"` and `"{'a': 1}"`; `qwen_concurrency`'s `next(...)` converted only up to the first
truthy record, so whether Stage 5 crashed depended on where a malformed source happened to sort; a
truthy non-dict `timings` raised `AttributeError` before any scalar was read; and a truthy non-dict
`semantics_by_job` slipped past the empty-response branch and then raised on `.get`.

**Fixed.**

- **Counts and optional telemetry now have explicitly different trust contracts.** `_is_count`,
  `_coerce_count` and `_reported_count` are load-bearing for completion and are **unchanged** — a
  frozen D1 contract. A separate seam handles telemetry: `_is_real_number`,
  `_optional_telemetry_number`, `_telemetry_seconds`, `_telemetry_total`, `_is_nonnegative_count`,
  `_bounded_count`, `_telemetry_text`, `_as_mapping`, `_record_telemetry`, `_record_candidate_count`.
- **An accepted telemetry number must be a real `int`/`float`, not a `bool`, finite and `>= 0`.** A
  numeric string is *not* accepted: `float("2.5")` succeeding is not a reason to believe a string in a
  numeric field, and laundering it would hide a broken producer. Negatives are rejected because every
  field here is physically non-negative — and because `_fmt_seconds` already clamps display with
  `max(0.0, ...)`, so a negative stayed invisible on screen while still corrupting the total.
- **Semantic completion never depends on optional telemetry**, which is now pinned by test rather than
  by convention. 3 requested / 3 decoded / 3 returned for exactly the requested ids stays complete,
  checkpointable and cached even when `inference_seconds` is `"not-a-number"`, `NaN` or negative, and
  when `batch_size`, `peak_vram_gb`, `model_load_seconds` or `model_id` are malformed.
  `_qwen_job_completed`, `_stored_ai_cache_is_consistent`, `_cache_entry_is_complete` and
  `_checkpoint_cache` are untouched; a test asserts none of them reads a telemetry field or helper.
- **Unknown is kept distinct from a legitimate zero.** An unprovable `peak_vram_gb` is stored as
  `None`, not `0.0`, precisely because the worker reports a real `0.0` — coercing would make a corrupt
  record indistinguishable from every healthy one. A genuine `0` still reads as `0` everywhere.
- **No aggregate can be non-finite, including from individually finite parts.** Filtering NaN/Inf per
  value is not sufficient: enough finite values overflow a running total. `_telemetry_total` checks the
  accumulator and degrades to the neutral `0.0` rather than reporting `inf`. No plausible figure is
  ever fabricated to keep a number finite — unknown is preferable to false precision.
- **Every telemetry sum goes through that aggregator, not only the final library one.** Validating the
  individual scalars is necessary but *not* sufficient, and the first cut of this work got that wrong —
  see the R2 correction below.
- **Counts respect their natural bound.** Current-run decoded frames count only when the worker
  reported a real non-negative integer `<= ` the candidates that job actually submitted, so a claim
  larger than the request is not evidence. Library totals are bounded by the record's own candidate
  count, so a candidate-less record with hand-edited huge counts cannot inflate them.
- **Nested containers are normalised, the top-level one is not re-checked.**
  `beatsync_fork.qwen_progress` already proves the loaded response is an object and was not modified.
  A malformed `semantics_by_job` now degrades to the same outcome as no usable semantics: the job stays
  attempted, stays incomplete, nothing is invented, Stage 5 survives. Collapsing a non-dict to `{}` can
  only make a completion check *fail*, never pass.
- **Old cache files are tolerated on read, never rewritten.** There is no migration and no cache
  rewrite; a valid entry round-trips byte-identically. The fix for the poison pill is that the
  aggregation reads tolerantly, not that the loader rejects more.
- **New records are sanitised before they are written**, so nothing malformed reaches a cache payload —
  done at ingestion, not by making `_save_cache` reject a record and not by changing
  `json.dump(allow_nan=...)`. The writer is not the semantic-policy layer.

**Current-run reporting invariants are preserved.** `qwen_seconds_this_run` stays the parent's own
`perf_counter` measurement, counted once per worker invocation, and is untouched.
`qwen_jobs_this_run`, `qwen_requested_count_this_run`, `qwen_tag_count_this_run` and the
completed/incomplete tallies stay parent-derived. `qwen_frame_count_this_run` and
`qwen_inference_seconds_this_run` are hardened as above. The requested/decoded/tagged split and the
`tagged / requested` UI denominator are unchanged; `src/gui.py` needed no change.

**No wall-time ceiling on durations, and that is deliberate.** Bounding a worker-reported duration by
the parent's measurement of the call looks attractive, but it makes the value depend on how long the
surrounding call happened to take, so a stubbed or replayed worker — the only way this code is testable
without a GPU — has every legitimate duration silently rejected. Finiteness and sign are what make the
aggregate safe. Counts keep a bound because they have a real one in the same scope.

**No cache-contract bump and no analysis-version bump.** `CACHE_CONTRACT_VERSION` stays
`stage5_cache_v2` and `ANALYSIS_VERSION` stays `auto_av_analysis_v8_llama_vulkan_batched`. Semantic
output meaning, candidate scoring, the candidate schema, cache identity and the completion contract are
all unchanged; this is optional-telemetry sanitisation plus tolerant reading. Reading is strictly *more*
tolerant, so no record that current main accepts becomes unreadable, and no stored value is
contradicted.

`tests/test_qwen_scalar_boundary.py` is new and covers the malformed-shape matrix at both boundaries,
completion independence, the nested-container cases, the NaN/Infinity poison pill against a genuinely
reusable synthetic record, aggregate finiteness and order-independence, legitimate zero, the frozen D1
count semantics, and cache isolation. No model inference, no production run and no runtime-cache write
was involved in authoring or validating it.

### Fixed — 2026-09-28 (Stage 5 reports current-run work, not cached-library history)

**The defect, observed in production.** A fully warm run — 845/845 cache hits, **zero** sources
re-analysed, **zero** Qwen workers launched, zero model inference, zero Stage-5 cache writes, all of
it independently verified — printed a Stage-5 summary reading `Source videos: 845, visual workers: 1`,
`Qwen: enabled, model Qwen3VL-2B-Instruct-Q8_0 (llama.cpp Vulkan), batch 4`,
`Qwen performance: batch 4, 3.12 candidates/s` and `Qwen tags: 8704/8704 in 3031.9s`. Every one of
those figures was loaded from cached records and described historical work. The five-line CMD budget
was then exhausted, dropping the one line that actually described the run:
`Analysis time: …, cache 845/845`.

This was a reporting and observability defect only. The cache, the completion contract and the Qwen
runtime all behaved correctly; nothing about stored results was wrong.

**Root cause.** Three independent issues:

1. the top-level `qwen_*` aggregates sum or select over `videos`, which includes every cache hit, so
   on a warm run they are pure history — yet the UI rendered them as current performance;
2. `_video_analysis_workers(0)` returns `1` (its `video_count <= 1 → 1` contract), and `workers` was
   computed unconditionally even though the analysis block is guarded by `if jobs:`, so the summary
   claimed one analysis worker where none was used;
3. the five-line budget dropped `Analysis time …` because the historical Qwen lines came first.

A fourth, smaller issue found in the same audit: the Stage-5 START event fires *before* the cache
scan yet announced `Analyzing N source video(s)` — stronger than the system can know at that point.

**The change — additive, ephemeral, cache-neutral.** Stage 5 now returns explicit current-run
execution facts alongside the untouched library aggregates: `sources_analyzed_this_run`,
`analysis_workers_used`, `qwen_jobs_this_run`, `qwen_completed_jobs_this_run`,
`qwen_incomplete_jobs_this_run`, `qwen_frame_count_this_run`, `qwen_tag_count_this_run`,
`qwen_seconds_this_run`, `qwen_inference_seconds_this_run`. They come from an invocation-scoped
`_new_run_stats()` dict threaded only into the paths that analyse an uncached source, so a cache hit
cannot inflate them and a second call in the same process starts from zero. The existing aggregate
fields keep their values and meaning for compatibility; the UI simply stops presenting them as
current work.

**The accounting invariant, which is subtler than it looks.** `qwen_jobs_this_run` is deliberately
**not** `len(deferred_jobs)`. That would be wrong in both directions: the serial path
(`_analyze_single_video` with `defer_ai=False`) runs Qwen **inline** and never appears in
`deferred_jobs`, while a deferred source whose candidate list is empty passes through batch
orchestration without ever reaching the worker. Counting therefore happens at the two places that
genuinely submit work — immediately after `_run_qwen_worker` in the facade, and in the batch's
per-job merge loop, which only runs for sources that made it into `request_jobs`. A configured skip
(`BEATSYNC_QWEN_MAX_WINDOWS=0`) and a candidate-less source both correctly count as zero jobs. A job
that ran but did not complete is still counted, and separately tallied as incomplete, so a failure
can neither masquerade as success nor disappear.

Both recording sites are written inline rather than via a shared helper, because
`_annotate_candidates_with_qwen` and `_complete_deferred_qwen_batch` are AST-extracted and executed
by `tests/test_stage5_cache_completion.py` and must stay self-contained.

**Worker truth.** `_video_analysis_workers` is unchanged — its one-job contract is relied upon — and
the call site now reports the workers actually used (`… if jobs else 0`).

**START wording.** `Analyzing N source video(s)` → `Checking N source video(s)`. The post-scan metric
(`H cached, J to analyze, W worker(s)`) remains the authority on real work.

**Console summary.** `_stage5_summary` is reordered so current-run truth wins the five-line budget:
sources/cache/analysed → current-run Qwen status → `Analysis time …, cache H/N` → library summary →
optional cached metadata, explicitly labelled as cached. The budget itself is **not** raised; it was
never the bug. Warm runs now read
`Sources: 845, cache 845/845, analyzed this run 0` / `Qwen: enabled, no inference this run`;
mixed runs read `Qwen this run: 2 job(s), 20/20 tags, in 14.0s` rather than the library's 8704/8704.

**No cache impact.** `CACHE_CONTRACT_VERSION` stays `stage5_cache_v2` and `ANALYSIS_VERSION` stays
`auto_av_analysis_v8_llama_vulkan_batched`. The new fields are top-level return metadata on a dict
that is separate from `video_data`, so they cannot reach `_checkpoint_cache`; a test pins that. No
cache re-key, no source-cache payload change, no Qwen request-schema change, no semantic-output
change, no candidate-scoring change, and no completion/checkpoint change. The 845 existing records
remain reusable.

**Not fixed, and explicitly out of scope.** Production measured **~69 s** inside Stage 5 on that warm
run — `total_elapsed` brackets the whole `analyze_video_sources` body and flows to the END event's
`elapsed_seconds`, so it was a genuine Stage-5 measurement. Later profiling, run once the same
~2.52 GB of bounded fingerprint windows were already in the OS cache, measured **~3.2–3.4 s**. The
discrepancy is **unresolved**; this work changes reporting truth, not Stage-5 performance.

**R2 — failed Qwen attempts are still current-run work.** Review of the first cut found a real
defect in the new accounting: `_complete_deferred_qwen_batch` recorded only inside its per-job merge
loop, which sits *after* the early return taken when the shared worker produces no usable response.
A worker that timed out, exited non-zero or returned unreadable output therefore reported
`qwen_jobs_this_run = 0`, and the UI rendered `Qwen: enabled, no inference this run` — false, since a
real attempt had been made on real sources. Batch accounting is now two-phase: **submission truth**
(jobs, requested candidates, the one measured shared-worker wall time) is recorded the moment
`_run_qwen_worker_batch` returns, before the empty-response branch, with every submitted job starting
incomplete; **response truth** (completion, decoded frames, merged tags, inference seconds) is
applied per job afterwards and deliberately does not re-count the job, which would double-count every
success.

R2 also separates three facts that the first cut conflated. `qwen_requested_count_this_run` (new) is
what was submitted, `qwen_frame_count_this_run` is what the worker proved it decoded, and
`qwen_tag_count_this_run` is what was actually merged. The UI's `N/M tags` denominator is now the
**requested** count: previously a job that requested 10 candidates and decoded only 8 rendered as a
flawless `8/8`, hiding the two that never arrived, and on a worker-level failure there was no decoded
count at all. Current-run decoded frames are counted only when the worker reports a real integer —
the persisted `timings["qwen_frame_count"]` keeps its legacy fallback to the requested count for
source-record compatibility, and that fallback is now prevented from leaking into current-run truth.
Current-run wall time counts each worker invocation once (one `batch_seconds`, or one single-call
duration), never the amortized per-source figures, which scale with source count.

Changed: `src/video_analysis.py`, `src/gui.py`, `tests/test_stage5_reporting_truth.py` (34 tests),
`CLAUDE.md`, `CHANGELOG-FORK.md`. Suite 651 passed / 2 skipped (617 + 34 new; same two pre-existing
`WinError 1314` symlink skips). The R2 tests execute the real `_annotate_candidates_with_qwen` and
`_complete_deferred_qwen_batch` bodies with only the worker subprocess stubbed — the first cut
asserted on shape and so never exercised the failure path it got wrong.

### Fixed — 2026-09-27 (Qwen targeted semantic recovery: one persistent rejection no longer retires a source)

**The defect.** A candidate whose semantics `_normalize_semantic` rejected made its *entire source*
permanently uncacheable. `_qwen_job_completed` requires `returned_ids == requested_ids`, so one missing
tag means the job is incomplete, nothing checkpoints, and the source is re-analysed on every run
forever. Two sources in the real 845-file production library were in exactly that state — measured 10
requested, 10 decoded, **9** tagged — costing a ~51 s Stage 5 tax on every warm run.

**Measured root cause: truncation, not a field-level rejection.** The primary request budgets
`_max_new_tokens()` (default 128) and leaves `description` an unbounded schema string. llama-server
returns `finish_reason="length"` with `completion_tokens` exactly at the budget and non-empty but
truncated text; `_parse_json_object`'s `\{.*\}` finds no closing brace, `json.loads` fails, and
`_normalize_semantic` rejects at its not-a-dict guard. The raw text already contained all 8 numeric
keys, a valid `emotion` and `recommended_use`, and substantial description content; what was missing
was **JSON termination** — generation stopped mid-description, leaving both the description string's
closing quote and the object's closing brace unemitted (the captured output has an odd quote count).
The description value is therefore not syntactically complete, so this is not a case lenient
brace-matching could have rescued. Greedy decoding (`temperature 0`, `top_k 1`) makes it byte-for-byte
reproducible, so each retry re-issues the identical request: the candidate can never resolve. Verified
by reproducing the request out of process and capturing the raw output that production discards.

**A bigger token budget alone is not the fix — measured, not assumed.** One of the two cases is a
degenerate repetition loop (`lips moving, lips open, lips closed, …`) that consumes whatever budget it
is given: still truncated at 160, 192 **and 256** tokens, the description growing 350 → 470 → 614 → 880
characters and never closing. The grammar bound is the half that terminates the loop; the extra budget
is only needed so the bounded JSON can close (131 and 129 tokens observed). The bound alone also fails,
leaving the other case one token short of closing. Full matrix, 3/3 repetitions each:

| variant | case A (long description) | case B (repetition loop) |
|---|---|---|
| 128, current schema | invalid | invalid |
| 160 / 192 / 256, current schema | valid | **invalid at every budget** |
| 128 + `maxLength 96` | invalid | valid |
| **160 + `maxLength 96`** | **valid** | **valid** |
| 192 + `maxLength 96` | valid | valid |

Smallest variant recovering both: **160 tokens + `description.maxLength = 96`**. Bounds of 112 and 128
also pass but retain more of the repetition, which is why 96 was chosen.

**The change.** Recovery is last in the control flow, with every *applicable* pre-existing primary
retry/fallback path ahead of it. Those tiers are conditional rather than a fixed sequence every
candidate walks: the initial attempt always runs, the server retry applies while a server is still
available, the reduced-slot restart fires only on its existing `valid_ratio < 0.70` condition (and
returns recursively, so only the innermost wave reaches recovery), and the serial/CLI fallback applies
per the existing backend state. Recovery forces none of them to run. A candidate still unresolved after
whichever tiers applied gets **exactly one** targeted recovery generation with those two measured
parameters. Same image, same prompt, same model, same greedy sampling. If it succeeds the semantic is
added normally; if it fails, behaviour is unchanged: candidate absent, job incomplete, no checkpoint.

**Deliberately narrow:**

- **The primary path is unchanged.** `_max_new_tokens()` still governs the ordinary request and remains
  D2-keyed via `BEATSYNC_QWEN_MAX_NEW_TOKENS`; `SEMANTIC_SCHEMA` keeps `description = {"type":
  "string"}` with no bound; prompt and sampling untouched; `_recovery_semantic_schema()` deep-copies
  instead of mutating the global. Proven cross-branch against one shared llama-server instance: primary
  output is **byte-identical** to merged main on all four measured candidates (342 / 347 / 350 / 306
  chars), including both previously-successful controls.
- **Semantic rejection only.** `_is_semantic_rejection()` requires a falsy semantic *and* non-empty
  text. HTTP errors, a dead server, CLI timeouts, non-zero exits and empty generations are excluded —
  there is no truncated output to rescue, and re-asking would paper over a broken backend. Existing
  transport retry/fallback behaviour is preserved. The classification stays internal to the inference
  wave and never reaches a cached payload.
- **Recovery eligibility is recomputed from the collected semantics**, not from the stale `failed` list,
  because the serial fallback tier resolves candidates without rewriting it.
- **Hard-coded constants, not environment variables.** A tunable recovery knob would be result-affecting
  Qwen configuration absent from `_qwen_config_token()` — the exact defect D2 fixed for `MAX_WINDOWS`.
- **The override arguments default to `None`** on all three `generate()` primitives, so every existing
  caller behaves identically. The CLI client's ctx-fallback self-retry forwards them as well; without
  that, a recovery hitting a context error would silently retry as an ordinary 128-token unbounded
  request and truncate again while appearing to have run.
- **The completion contract is frozen.** `_qwen_job_completed`, `_stored_ai_cache_is_consistent`,
  `ai_enabled`/`ai_deferred` semantics and checkpoint eligibility are untouched. `src/video_analysis.py`
  is not modified at all.

**No cache re-key, no contract bump** for this first introduction, and the argument is structural rather
than empirical: a source current main caches had every requested candidate tagged on the primary path,
so recovery never runs and the persisted semantics are identical; a source that missed a candidate
failed `_qwen_job_completed` and therefore has **no complete record on disk at all** — recovery can only
turn an absence into a record, never contradict a stored one. `CACHE_CONTRACT_VERSION` stays
`stage5_cache_v2`, `ANALYSIS_VERSION` stays `auto_av_analysis_v8_llama_vulkan_batched`, and the 843
existing D2 production records remain reusable. A *future* change to the recovery constants does **not**
inherit this argument, because fallback-generated records will exist by then; default policy for such a
change is to bump the cache contract unless persisted-output compatibility is explicitly proven.

**Honest limit.** Recovery does not cure repetition. The recovered degenerate description is still
partially repetitive — it is merely valid JSON, schema-valid, normalization-valid and bounded to ≤ 96
characters. The point is that one runaway description no longer makes an entire source permanently
uncacheable; model prose quality is out of scope.

Measured recovery cost ~0.61–0.72 s per call (mean ~0.65 s), so ~1.3 s for the two known sources.
Prediction only, pending a production run: once both recover and checkpoint, a subsequent identical warm
run should show 845/845 cache hits and launch no Qwen worker.

Changed: `src/auto_mode/stage5_qwen_scene_worker.py`, `tests/test_qwen_semantic_recovery.py` (24 tests),
`CLAUDE.md`, `CHANGELOG-FORK.md`. Suite 617 passed / 2 skipped (593 + 24 new; same two pre-existing
`WinError 1314` symlink skips).

### Changed — 2026-09-27 (Stage 5 cache identity D2: one deliberate generation transition)

D1 made the cache *durable* and its completion state *honest*. What it deliberately left alone was
whether a cache key identifies the right inputs at all. Measured on current main before changing
anything:

- **Source identity collided.** `abspath + size + int(st_mtime)` gave the *same* signature to a file
  whose content was replaced inside the same second, and to one whose exact original mtime was
  restored — so a stale analysis was reused for different media, the worst error class in this cache.
- **Backend identity collided** for all four components. The token used the file *basename* plus size
  plus `int(mtime)`, so a same-name/same-size/same-second swap was invisible and an override pointing
  at another copy of a model did not re-key.
- **`BEATSYNC_QWEN_MAX_WINDOWS` was absent from identity.** Runs with 120, 60, 0 and unset all shared
  one cache file, so a 60-window result was silently reused by a run asking for 120. The same applied
  to `BEATSYNC_QWEN_FRAME_WIDTH` and `BEATSYNC_QWEN_MAX_NEW_TOKENS`, both of which change the persisted
  semantics.
- **There was no persisted completion contract**, so nothing distinguished a record written under one
  set of rules from another.

D2 fixes all of it in **one** generation transition rather than several.

`CACHE_CONTRACT_VERSION = "stage5_cache_v2"` is a single constant used both as the first signature
component and as the stored `cache_contract` field, so a key and its payload cannot disagree about
their generation. `ANALYSIS_VERSION` is untouched — its job is candidate scoring, window building and
the candidate schema, none of which changed.

Source identity is now `CACHE_CONTRACT_VERSION | ANALYSIS_VERSION | abspath | st_size | st_mtime_ns |
bounded content fingerprint | backend token | Qwen config token`. `st_mtime_ns` alone would not have
been enough: it closes the integer-second truncation but an exact-mtime restore still collides, so the
fingerprint is the part that actually catches it. The fingerprint is BLAKE2b/16 over the size plus
either the whole file (≤ 3 MiB) or three non-overlapping 1 MiB windows (head, a clamped middle, tail),
measured at **5.1 ms/source → ~3.6 s and ~2.1 GB for 700 sources**. No cryptographic claim is made —
bounded fingerprints are for practical accidental stale-cache prevention.

Backend identity now covers each component by absolute path, size, `st_mtime_ns` and content: a full
hash for the two tiny executables (9 KB, 83 KB) and the bounded fingerprint for the two GGUFs
(1.83 GB, 0.82 GB). The `llama --version` string remains as extra evidence rather than the only strong
signal, so a failed probe stays non-fatal.

**One measurement shaped the whole design.** `_qwen_backend_signature_token` was reached from
`_video_signature`, i.e. **once per source — 702 times**, and was not memoised. Adding content
fingerprints there without changing that would have cost **61.7 minutes** per run. The orchestrator now
computes the backend and config tokens once per `analyze_video_sources` invocation and threads them into
every signature: ~9–20 ms total. It is invocation-scoped rather than module-cached, so a second call in
the same process still sees a swapped model, and a test asserts exactly four component fingerprints for
N sources.

Qwen identity uses *effective* values mirroring the runtime's own clamps, so an unset variable and its
explicit default agree, and a malformed value agrees with the default the worker really falls back to.
It keys `MAX_WINDOWS`, `FRAME_WIDTH`, `MAX_NEW_TOKENS` and — added in R2 below —
`audio_profile["smart_preset"]`. Runtime-only knobs (slots, device, timeouts, batching) are deliberately
excluded, and the whole `audio_profile` is deliberately not hashed.

**R2 — two gaps the first pass left.** Both were reproduced through the real `analyze_video_sources`
before being fixed:

- **Prompt context was missing from identity.** The worker's `_build_prompt` reads
  `audio_profile.get("smart_preset", "rhythmic_gmv_amv")` and interpolates it straight into the Qwen
  prompt, and `analyze_video_sources` forwards the audio profile into the worker request — so two runs
  differing only in preset produce different semantics. Measured on the first D2 commit: presets
  `rhythmic_hype_gmv_amv` and `cinematic_soft_amv` produced the *same* cache file. The effective style
  hint is now part of the Qwen identity token (missing key still equals the explicit default, and a
  `no_ai` key is unaffected), with a seam test that reads the worker's own call so a worker-side change
  to the key or default fails the suite. The worker is untouched.
- **A failed backend identity recomputed per source, and could recover mid-run.** The orchestrator
  passed the failed `None` token onward, but `_video_signature` reads `None` as "not supplied, compute
  it now" — so the same value meant two different things at that boundary. Measured: 6 sources produced
  **7** backend-token calls (1 + N), and a token that failed once then succeeded re-enabled caching
  inside that run, writing 6 records contrary to the documented run-level fail-closed contract. An
  explicit `ai_cache_disabled` state now short-circuits before `_cache_path` is called at all: 1 call,
  0 writes, no mid-run recovery, and analysis still returns all 6 sources. The success path already
  behaved correctly and still does — 1 call per invocation, 2 across two invocations.

`CACHE_CONTRACT_VERSION` is deliberately **not** bumped for R2: the first D2 commit is unshipped and no
D2 cache generation exists yet, so this is remediation inside the same unshipped generation rather than
a new one.

**Unprovable identity now means no cache rather than a weak key.** A stat or fingerprint failure, source
or backend, makes the signature and cache path `None`: no lookup, no write, and the render continues.
The old `ai_missing` placeholder is gone, because a *stable* token for an unprovable input is precisely
what allows a stale entry to be reused.

The contract marker is stamped in `_analyze_single_video`, where records are built, so AI,
deterministic/`no_ai` and candidate-less records all carry it; `_save_cache` remains a pure transport
primitive.

**Cost and legacy.** Exactly one cold rebuild is accepted by design — ~0.86–1.27 h for the current
702-source library — after which warm runs pay only the ~3.6 s identity scan plus ~20 ms of backend
work. There is **no migration, no cleanup and no D1→D2 compatibility loader**: new inputs mean new
filenames, so the 2196 pre-D2 records are simply never looked up. They remain on disk as harmless
historical artifacts (~55 MB, alongside a similar new generation), and `input/video_analysis_cache/` is
preserved by policy. The two D1 records whose completeness could never be proven become unreachable and
rebuild naturally, so that open question closes without a judgement call. A cold D2 run was verified to
return a payload and stored records identical to base main, cache-only metadata aside.

### Fixed — 2026-09-27 (Stage 5 cache durability D1: checkpointing + AI completion truth)

**The measured reason.** Until now `analyze_video_sources` wrote the cache in a single terminal loop
at the very end of Stage 5, so an interruption before that loop discarded *everything* new. Measured
against the pre-D1 code with three uncached sources: interrupting during the deterministic pass left
**2 completed analyses and 0 durable cache entries**; interrupting after every deterministic analysis
*and* every Qwen tag had finished still left **3 completed sources and 0 durable entries**. A hard
`os._exit` mid-run left 0. On the real 702-source library (median 4.4 s, mean 6.5 s per source) a full
cold rebuild is 0.85–1.26 hours, all of which a single Ctrl-C could previously throw away.

- **Per-source checkpointing.** Every point at which a source could have become complete now *checks
  checkpoint eligibility* through the one completion rule, and writes only if the rule accepts:
  after each serial `_analyze_single_video`, after each parallel deterministic result, after
  `_complete_deferred_qwen`, and after **each per-job merge** in `_complete_deferred_qwen_batch`. The
  terminal loop remains only as a backstop and goes through the same guard, so it can no longer
  promote an incomplete record into an accepted cache entry.

  What that actually persists, per shape:

  - a **non-AI** parallel or serial result is complete on arrival and is written immediately;
  - an **AI-deferred** parallel result carries `ai_deferred=True`, so the rule *refuses* it at that
    point — it becomes durable only once its Qwen result genuinely completes;
  - a **candidate-less** result that finished its deterministic scoring pass is the explicit
    no-Qwen-work exception and is written (see the R2 note below for why the scoring evidence is
    required);
  - in the **shared Qwen batch**, each per-job merge is checkpointed independently *once the worker's
    final response has returned*, so a failing or missing sibling — and a parent interruption during
    the post-response merge loop — no longer discards jobs already written.

  The boundary this does **not** cross: while the shared worker is still in flight, its per-job
  results exist only inside that process and nothing about them is durable yet. Streamed worker
  progress is presentation only and carries no semantic result authority. See *Honest limits* below.
- **One completion rule.** New `_cache_entry_is_complete()` answers "is this payload reusable for this
  request?" in one place. It rejects non-dict payloads, wrong `analysis_version`, missing/non-string
  `video_file`, non-list `candidates`, and anything with `ai_deferred` truthy; under `require_ai` it
  also demands genuine AI completion. `_checkpoint_cache()` consults it before any write, which is
  what makes early saving safe.
- **`ai_enabled` stopped lying.** Previously `_complete_deferred_qwen` swallowed a Qwen exception and
  then set `ai_enabled=True` unconditionally, so a failed run was cached as AI-complete and Qwen
  never retried for that source. Completion now comes from an explicit signal the Qwen facade
  reports on every return path — *not* from "no exception was raised". (What that signal is allowed to
  mean was itself tightened twice afterwards; see R4 and R5 below.) Deterministic candidates and
  visual tags are untouched on failure.
- **Batch failure is judged per job.** A globally non-empty `semantics_by_job` was being treated as
  proof that every requested job completed; a job simply absent from the response became
  `ai_enabled=True` with 0 tags and was reused as AI-complete forever. Completion is now a per-job
  membership test, one missing job no longer fails its siblings, and the existing total-batch-failure
  behaviour is preserved.
- **Candidate-less sources are no longer re-analysed forever** — but only when the deterministic
  scoring pass genuinely completed, proven by the existing scoring evidence in `timings`. There is
  then no Qwen work to do, so the source is reusable, expressed through the completion rule with
  `ai_enabled` left honestly `False` rather than faked to satisfy the loader. An empty candidate list
  on its own is **not** proof of success: an OpenCV-open failure produces the same shape, and R2
  below records that the first pass wrongly accepted it.
- **Hardened writer.** `_save_cache` now publishes through a unique same-directory temp file
  (`tempfile.mkstemp`), `flush` + `os.fsync`, then `os.replace`, with best-effort cleanup in
  `finally`. The old shared `path + ".tmp"` was demonstrably unsafe across processes: under
  deterministic barriers one writer's `os.replace` published the *other* writer's payload while
  reporting success, and the loser failed with `FileNotFoundError` into a warning the GUI discards.
  After the fix, 160 concurrent writes from two processes produced 0 exceptions, no shared temp
  names, no mixed payloads and no orphan temps. `PROCESS_CRASH_ATOMICITY` is preserved (verified at
  all four boundaries); **power-loss durability is still not guaranteed** — the temp is fsynced, the
  containing directory is not.
- **Minimal load validation.** The loader now refuses version-correct but malformed or *foreign*
  payloads, and can be told which source it expected. Unexpected extra fields remain allowed for
  forward compatibility.

**R2 — three completion gaps the first pass left open.** Each was reproduced against the first D1
commit before being fixed:

- **The serial inline path ignored the completion signal entirely.** `_analyze_single_video` still
  returned `ai_enabled = enable_ai and not defer_ai`, so a `workers == 1` run reported AI-complete
  whatever Qwen did. Measured on the pre-R2 code: worker returning `{}` → `ai_enabled=True`; worker
  raising → `ai_enabled=True`; `BEATSYNC_QWEN_MAX_WINDOWS=0` → `ai_enabled=True`. It also let the
  private `_qwen_completed` flag reach `timings` — and therefore the cached payload — through
  `timings.update(qwen_info)`. The inline path now pops the flag before the update and derives
  `ai_enabled` from it, exactly like the deferred paths.
- **Zero semantic tags were conflated with a worker-process failure.** The first pass keyed on
  emptiness of `semantics`, so a worker that finished and a worker that never produced a response
  both reported not-completed. R2 replaced that with membership of the job's entry in the response
  envelope — which R4 below shows was still wrong, in the opposite direction.
- **An OpenCV-open failure was accepted as a candidate-less success.** `"Warning: OpenCV could not
  open …; candidate analysis skipped."` returns `candidates == []`, which the D1 completion rule
  treated as "nothing for Qwen to do, therefore complete" — so one transient decode failure would
  have cached an empty result and retired a readable source permanently. Measured on the pre-R2
  code: the open-failure record was accepted under both `require_ai` modes **and** checkpointed. The
  rule now requires `timings["candidate_scoring_seconds"]`, which is written only inside the
  `cap.isOpened()` branch; a genuine no-usable-moments result keeps it and stays reusable, the
  failure does not and is retried.

**R4 — per-job Qwen completion required actual per-frame results.** R2/R3 defined completion as
membership of the job's entry in the worker response (`timings_by_job["single"]`, or `job_id` in
`semantics_by_job`) and documented "valid completed response + zero tags = SUCCESS". Read against the
worker, that is too weak: `_run_semantics_for_video` always returns a timings dict and `main` always
records it under the job id, so the envelope only proves **the job loop returned**. Inside the loop,
`_normalize_semantic` yields `{}` for any candidate whose semantic content is invalid,
`_run_inference_wave` classifies `{}` as failed and retries it (server retry → reduced-slot restart →
serial fallback), and a candidate still failing is simply **absent** from the returned semantics.

Measured against the R3 commit, all of these were wrongly reported as complete and cached as
AI-complete: `frame_count=3 tag_count=0 semantics={}`; `frame_count=0 tag_count=0`;
`frame_count=4 tag_count=3` (partial); and the batch equivalents, which were also checkpointed.

New shared rule `_qwen_job_completed()` — used by **both** the single and batch paths so the
arithmetic exists once — requires the expected per-job envelope, a dict `timing`, `frame_count > 0`,
and `tag_count == frame_count`, plus basic count coherence (`tag_count` may not exceed the semantic
records actually returned). Tags that did arrive are still merged; only the verdict changes, so an
incomplete job is retried next run instead of inheriting a silent gap. A successful sibling in a
partially-failed batch remains independently complete and checkpointed, and total-batch-failure
behaviour is unchanged.

Two accompanying corrections: **tag count is not forbidden from completion truth** — it is meaningful
only together with the envelope and the real `frame_count`, and the earlier blanket claim to the
contrary is removed. And the claim that *every* `_run_qwen_worker` failure returns `{}` is narrowed:
that holds for process-level failures (launch error, non-zero exit, timeout, unreadable response),
but candidate-level inference failures are swallowed and retried **inside** the worker, so a
successful worker process can still return an incomplete per-job semantic result. Worker counts are
now read through `_coerce_count`, closing a latent `ValueError` crash on a malformed payload (present
in the batch path before R4). The candidate-less no-Qwen-work case is untouched and remains separate:
no job is submitted, so the per-frame rule does not apply to it.

**R5 — completion must cover the *requested* candidate set, not just the decoded one.** R4 required
`frame_count > 0` and `tag_count == frame_count`, which proves every *decoded* frame was tagged. But
`_prefetch_candidate_frames` returns only the frames it could actually read
(`ready = [p for p in plans if p["image"] is not None]`), so `frame_count` can be smaller than the
candidate set the parent submitted — the worker even logs `{len(ready)}/{len(candidates)}`. Measured
against the R4 commit: a job requesting 3 candidates that decoded and tagged only 2 was reported
complete and cached as AI-complete, leaving a requested candidate with no semantics at all.

Completion now requires the requested set to be covered end to end — `frame_count` must equal the
number of candidates `_select_ai_candidates` submitted, `tag_count` must equal `frame_count`, and the
**returned semantic ids must equal the requested ids exactly**. R4 passed only
`len(semantic_by_id)`, so a response whose counts looked perfect but whose ids were foreign counted as
completion; measured on R4, three foreign ids satisfied it. An extra id now also fails, because the
worker keys semantics by our own candidate ids and anything else means the response does not match the
request.

Two robustness corrections alongside it. A worker-reported `frame_count = 0` was being rewritten into
the requested candidate count in the stored timings by `timing.get(key) or default`; `_reported_count`
now decides on **presence**, so a genuine zero survives and the fallback applies only when the field is
absent. And `bool` subclasses `int`, so R4's `isinstance(..., int)` check accepted
`frame_count: true` and then compared it equal to 1; `_is_count` rejects bools.

The candidate-less no-Qwen-work case is untouched and deliberately does **not** go through these
requested-count rules: no job is submitted, so there is nothing to cover.

**R6 — legacy AI records must be self-consistent too.** R5 hardened how *new* records are created, but
`require_ai` reuse of an *existing* candidateful record still ultimately trusted
`bool(data["ai_enabled"])` — a flag written by the very code this branch has repeatedly proven could
set it wrongly. A read-only audit of the real 2196-entry runtime cache measured the consequence:

| | |
|---|---|
| source-cache entries | 2196 (plus 28 qwen debug/repro artifacts, excluded) |
| provably R5-complete | 2190 (`candidate_count == frame_count == tag_count == ai_analyzed`) |
| **definitely inconsistent** | **4** — `ai_enabled=True` with `qwen_frame_count=10`, `qwen_tag_count=9`, 9 `ai_analyzed` |
| unverifiable but internally coherent | 2 (398 candidates/114 tagged, 525/119) |

The 4 are exactly the false-complete shape D1 exists to prevent, and the pre-R6 loader accepted all
2196. New `_stored_ai_cache_is_consistent()` now runs whenever `require_ai` reuse depends on
`ai_enabled`, rejecting only contradictions provable from **already-persisted** fields: real integer
counts (not bools), `frame_count > 0`, `tag_count == frame_count`,
`frame_count <= len(candidates)`, usable candidate ids, and `ai_analyzed` ids that are unique, a subset
of the candidate ids, and number exactly `tag_count`.

It deliberately does **not** call `_qwen_job_completed`: that needs `requested_ids`, which legacy
payloads never stored (nor the `BEATSYNC_QWEN_MAX_WINDOWS` value in force), so replaying the live rule
against an old record would mean inventing evidence. For the same reason it does not require
`frame_count == len(candidates)` — a smaller value is the normal result of `_select_ai_candidates`
limiting the submitted set, so the two unverifiable records remained reusable under the D1 loader and
were left to the D2 completion-contract decision. *The D2 transition above has since settled that by
orphaning them.*

Measured against the real cache at the D1 merge boundary, read-only: **2192 accepted, 4 rejected**, the
rejected set exactly the four audited files. **No runtime cache file was created, edited, renamed or deleted** — a rejection is
an ordinary cache miss, and the source is recomputed and republished through the already-hardened
writer. No migration command is provided and none is needed. `require_ai=False` deterministic reuse is
unaffected (those candidates are real work), and the candidate-less path still answers to
`_deterministic_analysis_completed`.

`BEATSYNC_QWEN_MAX_WINDOWS=0` now reports not-completed rather than AI-complete, deliberately:
`QWEN_MAX_WINDOWS` is not part of cache identity, so a knowingly Qwen-less record must not be stored
under the AI model key. `BEATSYNC_DISABLE_QWEN=1` remains the supported deterministic-only path — it
is turned into `enable_ai=False` in `auto_mode/__init__.py` (verified), producing the separate
`no_ai` cache identity.

R2 changed no cache key, signature or `ANALYSIS_VERSION`, and preserved every first-pass fix
(per-source checkpointing, unique fsynced temps, atomic replace, batch per-job completion, loader
validation, terminal backstop). A successful uninterrupted run is payload-equivalent in **both**
execution shapes — parallel/deferred and serial/inline — with the only difference being the removal
of the leaked `_qwen_completed` key from the serial shape's stored timings.

**Cache compatibility — at the D1 merge boundary.** There was no cache-key, signature or
`ANALYSIS_VERSION` change: `_video_signature` still used `int(stat.st_mtime)`, so existing entries
remained addressable. Verified read-only against the real cache at that point: all entries addressable,
and 2192 of 2196 reusable (see R6 — 4 intentionally rejected as self-contradictory). A successful
uninterrupted run returned a payload identical to the pre-D1 result (candidates, per-video records and
summary compared field by field). *The later D2 generation transition documented above supersedes this
contract and naturally orphans every pre-D2 entry, so these figures describe the D1-era cache, not
current lookup behaviour.*

**Honest limits — as of D1.** D1 introduced no two-phase deterministic-partial cache contract, so if
the process died while a shared Qwen worker was still running *before its response returned*, that
batch's deterministic work had to be recomputed — still true today, since D2 changed identity, not that
contract. **D1 did not fix source-identity collisions**: `int(st_mtime)` gave the same signature to a
file rewritten in place with the same size inside the same second, and an exact-mtime restore collided
regardless of precision. Source and backend identity hardening was deferred to D2, because moving to
`st_mtime_ns` re-keys the entire cache and forces a cold rebuild; **the D2 section above now closes that
work** and accepts exactly one such rebuild.

### Changed — 2026-09-27 (Phase 3C: NVENC clips decode in software)

The NVENC extraction path no longer asks FFmpeg for CUDA input decoding. **`h264_nvenc` still does the
encoding** — only the input-side `-hwaccel cuda` request is gone, so the architecture is now software
decode → the existing CPU filter chain → NVENC encode. The CPU-encode branch keeps its `-hwaccel auto`
and is untouched.

A read-only decode-path study measured three real paths on RTX 3080 / driver 617.14 over 5 real sources
× 4 deterministic windows (2.0 s, 1280×720, 30 fps, 60 frames per clip), in balanced interleaved order:

- **`-hwaccel cuda` was not actually decoding on hardware for most sources.** It failed to initialise on
  48 of 60 clips (33 requested nvdec decode surfaces against a limit of 32) and FFmpeg fell back to
  software decode anyway — the warning was the only thing it reliably produced.
- **Where real NVDEC *did* engage, it was slower.** On the one sampled source whose surface count fits,
  hardware decode was positively confirmed from FFmpeg's own verbose decoder log and ran ~20 % slower
  than software decode (0.530 s vs 0.436 s per clip), because this CPU filter chain
  (`trim,setpts,scale,fps`) has to pull the frames back to system memory.
- **Genuine CUDA decode is achievable but still not worth it.** `-hwaccel cuda -threads 8` produced
  confirmed hardware decode on all 5 sources with zero failures, exact frame counts and byte-identical
  output — and was slower than plain software decode on 20 of 20 clips. (`-threads 16` and
  `-extra_hw_frames 0` did not resolve the surface count at all.) It is not adopted.
- **Output is unchanged, byte for byte.** All 20 A/B pairs produced identical output *files* — not
  merely equal frame counts or equivalent content — and each variant was deterministic across
  repetitions. The post-change smoke reproduces the study's Variant-B files exactly: 5/5 SHA-256 match.
- **Modest, consistent speedup.** Sequential median 0.434 s vs 0.449 s (faster on 18/20 clips, and in
  every balanced repetition); at the real 4-worker NVENC cap, 12.17 s vs 13.46 s wall for 40 clips
  (3.286 vs 2.972 clips/s), with 0 decode-init failures instead of 32 and ~500 MiB lower peak VRAM.

The FFmpeg argv delta is exactly the removal of the two tokens `-hwaccel cuda`, proven by diffing the
argv the production function really constructs, before and after, with every other token in the same
order. No filter graph, encoder, quality-argument, frame-lock, worker-policy, resolution or FPS change;
`get_nvenc_quality_args`, `get_cpu_h264_quality_args`, `seconds_to_frame_count`,
`frame_count_to_seconds`, `build_frame_aligned_cut_timeline` and `_effective_clip_workers` are all
AST-identical to the base commit, and `video_processor.py`, the Phase 3B diagnostic module,
`ANALYSIS_VERSION` and the analysis-cache identity are unmodified.

The Phase 3B regression fixture that carries the old `cuvidCreateDecoder` / decode-surface warning text
is **deliberately retained**. Phase 3C removes the production trigger, not the requirement that the
diagnostic selector keep telling a recovered warning apart from the fatal encoder cause.

### Fixed — 2026-09-27 (Phase 3B: Stage 6 FFmpeg failure diagnostics)

A Stage 6 render of 701 sources lost every clip and reported `283 clip(s) failed; refusing to
concatenate an incomplete timeline`. FFmpeg had already said exactly why —
`Driver does not support the required nvenc API version. Required: 13.1 Found: 13.0` — but
`extract_clip_segment_ffmpeg()` printed that to stdout and returned a bare `False`, `create_clip_parallel`
turned the `False` into the fixed string `"FFmpeg extraction failed"`, and the GUI redirects stdout into
`QuietConsole`. Identifying the cause took a dedicated forensic phase. This change makes the reason
travel with the failure. Diagnostics only: no encoder, command, timing or render behaviour changed.

- **New fork module `src/beatsync_fork/ffmpeg_diagnostics.py`** (stdlib-only). `summarize_ffmpeg_failure`
  ranks stderr lines and returns one bounded line; `describe_output_problem` and `describe_exception`
  cover the cases where there is no stderr worth quoting. Vendor-neutral by construction: the marker
  tuples contain no NVIDIA/NVENC/CUDA-specific tokens and no incident-specific values such as `13.1` or
  `610.00`, and a test asserts exactly that token set. Generic diagnostic terms stay intentionally
  allowed — `_SPECIFIC_MARKERS` does include `"driver"`, which matches any vendor — so the next failure
  family benefits too.
- **`extract_clip_segment_ffmpeg()` keeps its `-> bool` signature** and becomes a thin delegate to the
  new `extract_clip_segment_ffmpeg_detailed() -> Tuple[bool, str]`. The call graph shows exactly one
  in-repo caller, but the boolean function is a module-level API in an upstream file, so it was left
  compatible rather than converted. The FFmpeg command construction is **byte-identical** to the base
  commit (all 17 `cmd`/`filters`/frame-arithmetic statements compare equal by AST).
- **`create_clip_parallel` reports `f"FFmpeg extraction failed: {reason}"`**, keeping the historical
  wording as a prefix so existing expectations still match. Everything downstream already worked:
  `clip_failures` → Stage 6 warning → `first_failures[:3]` on the refusal → `ProgressView`. No GUI, no
  `progress.py` and no `ProgressView` change was required; `gui.py` is untouched.
- **A successful clip stays successful.** The summariser is only reached inside the
  `returncode != 0` branch, asserted by a seam test. This mattered concretely *at the time of Phase 3B*,
  when the NVENC path still requested `-hwaccel cuda`: successful NVENC clips on driver 617.14 were
  emitting `cuvidCreateDecoder … CUDA_ERROR_INVALID_VALUE` / `more than 32 (33) decode surfaces` while
  FFmpeg fell back to software decode, so the validated 150-clip render would otherwise have acquired a
  large crop of spurious "reasons". Phase 3B observed the behaviour without quantifying it; Phase 3C
  later measured it at **48 of 60** old-path clips failing CUDA decode initialisation, with one sampled
  source family engaging real NVDEC and emitting no such warning — so it was most successful clips, not
  all of them. (Phase 3C also removed the request, so current renders no longer emit it — the rule
  itself is unchanged and still load-bearing.)
- **Bounded**: 240 characters, one line, control characters stripped, heap addresses collapsed so the
  same failure yields a reproducible string. A 1 MB stderr produced a 61-character reason in test. The
  full text still reaches the console through the pre-existing print.
- **The complete-timeline refusal is untouched.** Measured against real `create_music_video` with two
  clips forced to fail out of nine: `RuntimeError: 2 clip(s) failed; refusing to concatenate an
  incomplete timeline.`, no output file written, `failed_clips=2 total_clips=9`, two warning events and
  two `first_failures` entries each carrying the decisive driver/API text within 215 characters.

One defect the fixture caught before commit: the first selector took the *earliest* diagnostic line,
which in the real capture is the recovered nvdec warning four lines above the fatal encoder error. The
selector now anchors on FFmpeg's consequence lines and picks the specific lines nearest that boundary.

Verified on the current environment (RTX 3080, driver 617.14): real NVENC extraction returns `True` with
2,964,751 bytes and exactly 60 frames, its detailed reason empty; real CPU H.264 extraction returns
`True` with 11,944,372 bytes and exactly 60 frames. `ANALYSIS_VERSION`, cache identity, the frame-lock
timeline builder, NVENC/CPU quality arguments, `_effective_clip_workers`, `-hwaccel cuda` and
`logger.check_nvenc()` are all unchanged; 21 protected files are blob-identical to the base commit.

### Added — 2026-09-26 (Phase 2B: live Qwen worker progress)

Closes the last observability hole in the pipeline: the parent → Python-worker subprocess boundary.
Observability only — no creative, inference, scoring, cache-identity or render behaviour changed.

- **New fork module `src/beatsync_fork/qwen_progress.py`** (stdlib-only, like the rest of the package).
  Three pieces: a namespaced one-line JSON wire protocol (`encode`/`decode`/`is_protocol_line`), a
  `QwenProgressTranslator` that folds payloads into Stage 5 `phase="qwen"` events, and
  `stream_worker_process()` / `run_qwen_worker()`, the `Popen`-based runner.
- **The worker emits machine-readable progress** (`src/auto_mode/stage5_qwen_scene_worker.py`).
  `BEATSYNC_QWEN_PROGRESS\t{…}` lines for `worker_state` (`loading_model`, `backend_ready`,
  `prefetch`), `job_start`, `job_progress` and `job_end`, **additive** to the existing human-readable
  lines, which are byte-for-byte unchanged. Emission goes through a guarded `_emit_progress()` that
  swallows every failure — including a missing fork package — because a status line must never cost a
  run that has already spent GPU minutes. The only other change to this file is an optional
  `job_context` parameter on `_run_semantics_for_video()` carrying
  `job_index`/`job_total`/`job_id`/`source_name` so emitted lines can be attributed. Prompt, schema,
  vocabularies, device/slot/context selection, frame prefetch, inference waves and the
  `LlamaServerClient`/`LlamaMtmdClient`/`QwenLlamaClient` classes are all AST-identical to the base
  commit.
- **The parent streams instead of capturing** (`src/video_analysis.py`).
  `_run_qwen_worker_batch()` and `_run_qwen_worker()` now call `fork_qwen.run_qwen_worker()` with the
  same argv, environment, UTF-8-with-replacement decoding, timeout and `{}`-on-failure contract they
  had with `subprocess.run(capture_output=True)`. `event_callback` is threaded through
  `analyze_video_sources` → `_analyze_single_video` / `_complete_deferred_qwen` /
  `_complete_deferred_qwen_batch` → `_annotate_candidates_with_qwen` → both worker launches, so live
  progress works in **both** execution modes rather than silently only in batched runs.
- **stdout and stderr are drained concurrently** on two threads while the main thread owns
  `wait(timeout=…)`. Required, not decorative: a failing llama.cpp run emits megabytes of Vulkan
  diagnostics, and draining stderr only after `wait()` deadlocks once the pipe buffer fills. stderr is
  retained as a bounded tail (2400 chars batch / 1800 single — the limits the old code already
  printed), so RAM stays flat however loudly the worker fails.
- **Reported truthfully.** Per-job progress is an *uncounted* `STATE` event: the only provable
  denominator is the current job's `len(frame_items)`, so the panel shows
  `Qwen job 17 / 300 · 64 / 120 candidates (53.3%) · 2.1 candidates/s · batch 8` and never invents a
  cross-job total. The rate is the worker's own measured `idx / elapsed`, labelled **`candidates/s`**.
  Staying uncounted also keeps `· 758 sources completed` visible and avoids fighting `ProgressView`'s
  per-`(stage, phase)` monotonicity, which would otherwise reject job 18's restart at `1 / 130` as a
  stale straggler.
- **The response JSON is still the only semantic authority.** Nothing is reconstructed from stdout; a
  test asserts the streaming path returns exactly what the old capture path returned for identical
  response JSON, and that results are identical with and without a progress callback. Request/response
  files remain retained per the project's PCBUS-HK-v1 override (the `finally:` blocks are still bare
  `pass`).
- **Scope of `Popen`.** `stage5_qwen_scene_worker.py` already used `subprocess.Popen` for its internal
  `llama-server` lifecycle long before Phase 2B, handing it dedicated log-file handles rather than the
  worker's pipes; that code is untouched and a test pins it to exactly one `Popen` inside
  `LlamaServerClient._start`. The short `llama-mtmd-cli --version` probe remains a plain
  `subprocess.run`. A repo-wide "no `Popen`" invariant would be both false and about the wrong
  boundary.
- **Measured, not assumed.** Red evidence first: under `capture_output=True` a worker emitting its
  first progress line at ~0s delivered **0 callbacks before exit**, first observed at 0.857s — the exit
  timestamp. After the change, the real worker with the real Qwen3VL-2B GGUF on Vulkan reported
  `loading model` at +0.17s and `backend ready` at +8.98s of a 10.38s run. Timeout process-tree
  boundary was measured both ways: the direct Python worker is killed and an already-started
  `llama-server` is **orphaned**, identically to the pre-Phase-2B path, because both kill only the
  direct child. That gap is pre-existing and was deliberately not "fixed" with `taskkill /T`.

Two defects found by the new tests and fixed before commit: a job's first `job_progress` was being
swallowed by the throttle window (the update that replaces "starting" with a real count), and closing a
pipe from the waiting thread blocked on the reader's buffer lock, turning a 2s timeout into a 120s
return whenever a grandchild held the write end — reader threads now own their own close and are joined
against one shared deadline.

`ANALYSIS_VERSION` is unchanged (`auto_av_analysis_v8_llama_vulkan_batched`): a progress-only change must
not invalidate a 758-video analysis cache. `tests/test_no_runtime_dependency.py` now discovers fork
modules from disk instead of a hardcoded list, so a future module cannot escape the stdlib-only guard.

### Fixed — 2026-09-26 (Phase 2A review remediation, round 3)

- **`ProgressEvent.data` is now immutable *recursively*** (`src/beatsync_fork/progress.py`). R2's
  `MappingProxyType` was shallow, and the pipeline genuinely emits nested mutable values —
  `section_types=[...]` from Stage 3, `first_failures=[...]` from the Stage 6 refusal — so
  `event.data["section_types"].append("evil")` still succeeded, and `as_dict()`'s shallow copy handed
  the *same* nested objects to every consumer. Small stdlib-only `_freeze`/`_thaw` pair: mappings
  become `MappingProxyType` over recursively frozen copies, lists and tuples become tuples, scalars
  (including `str`/`bytes`) are untouched. `as_dict()` recursively thaws back to plain
  `dict`/`list`, so the payload shares no mutable container with the event and stays JSON
  serialisable. Only the container types the pipeline actually emits are handled; no serialization
  framework was added.
- **Stage 5 no longer bills cache hits as analysis throughput** (`progress.py`,
  `src/video_analysis.py`). `StageCounter.rate` was `current / elapsed`, and the source counter
  advances for cache hits too, so 420 instant cache hits plus one slow real analysis reported
  **839.9 sources/s** in the reproduction. The rate basis is now tracked separately from the
  completion count: `advance(..., counts_toward_rate=False)` records a cache hit without billing it,
  and `begin_rate_window()` re-bases the clock once the cache scan finishes. The count still reads
  `421 / 758` with cache hits visible; the rate now reads `0.1 analyzed sources/s`, labelled via a
  `rate_unit` so a bare `sources/s` cannot be misread next to a count that includes cache hits.
  **Stage 6 clip throughput is unchanged** — it opens no rate window, so its basis is the whole
  counter exactly as before. No ETA was added.
- **A stale straggling progress event no longer wipes a good measurement** (`progress_view.py`).
  Monotonicity protected `current` but `rate`/`elapsed`/`message` were overwritten unconditionally, so
  an out-of-order Stage 6 event carrying no rate silently degraded
  `612 / 1216 · 4.8 clips/s · elapsed 2m 07s` to `612 / 1216`. An event ignored for the count is now
  ignored for those fields too, and a known measurement is never replaced by `None`. Found by the
  portable UI smoke, not by the unit tests.
- **28 new tests** (`tests/test_progress_truth.py`), 16 of which were confirmed failing against
  `95150de` first, including AST/source assertions that `video_analysis.py` really opts cache hits out
  of the rate, really re-bases the window, and really labels the rate unit.

### Fixed — 2026-09-26 (Phase 2A review remediation)

- **Progress counters are now subphase-aware** (`src/beatsync_fork/progress_view.py`,
  `src/video_analysis.py`). Monotonicity was enforced per *stage*, but Stage 6's ProRes path contains
  two counted subphases with different units and denominators — conversion counts sources, extraction
  counts clips — so the conversion count leaked into extraction. Reproduced before the fix:
  758 sources followed by 100 segments rendered **`758 / 100 (758.0%)`**; with 1216 segments,
  extraction appeared to begin **62.3% complete**. The monotonicity key is now `(stage, phase)`, taken
  from the `data["phase"]` marker the pipeline already emitted. Nothing carries across a phase
  boundary — not the count, total, unit, rate or elapsed time — while monotonicity *within* each phase
  is unchanged, so a straggling `4 / 10` after `7 / 10` still shows `7 / 10`.
- **No fake percentage for uncounted phases.** `Final assembly started` previously still displayed
  `1216 / 1216 (100.0%)` as though the assembly itself were complete; the Qwen phase likewise wore the
  deterministic pass's `758 / 758 (100.0%)`. An uncounted active phase now shows its own state plus a
  history line (`· 1216 clips completed`) instead of inheriting a counter. The Qwen state events carry
  `phase="qwen"` so the view can tell the two apart. **Qwen live N/T progress remains NOT implemented
  (Phase 2B); no `Popen` was introduced.**
- **`ProgressEvent.data` is genuinely read-only.** `frozen=True` only prevented field rebinding, so
  `event.data["x"] = ...` succeeded and an event handed to several consumers could be edited under the
  others. `data` is now a `MappingProxyType` over a private copy; `as_dict()` is built field by field
  because `dataclasses.asdict` deep-copies and cannot handle a mappingproxy. Stdlib only, no
  serialization framework.
- **23 new tests** (`tests/test_progress_phases.py` plus immutability regressions), including AST
  assertions that `video_processor.py` really emits `prores_convert` / `prores_extract` / `assembly`
  and `video_analysis.py` really emits `qwen`, so the suite cannot drift into testing an invented
  event shape.

### Added — 2026-09-26 (Phase 2A — structured progress / observability)

- **Structured progress core** (`src/beatsync_fork/progress.py`, `progress_view.py`): an immutable
  `ProgressEvent(stage, kind, message, current, total, elapsed_seconds, rate, data)` with a `Stage`
  enum, `EventKind` (start/progress/metric/state/warning/error/end), JSON-friendly `as_dict()`, and a
  `StageCounter` that is monotonic, bounded and throttled (~2 updates/sec, always emitting the final
  one). `emit()` swallows any callback exception — and a `None` event — so observability can never
  fail a render; `KeyboardInterrupt` still propagates. Stdlib-only, so the whole core is testable on a
  bare interpreter. `ProgressView` accumulates events into the status panel.
- **The GUI no longer parses prose for stage identity.** `gui.py` previously recovered the current
  stage with `re.search(r"Stage (\d+) is processing", message)`; that regex is gone. Stage identity is
  now the integer `event.stage`. The existing architecture is preserved — worker thread → `queue.Queue`
  → generator → widgets — and the `event_callback` only ever enqueues, so no Gradio component is
  touched from a worker thread (asserted by a test).
- **Stages 1-4** emit start/end boundaries with useful metrics (beats + tempo, features profiled,
  section count, cuts/beats/ratio/interval/preset). No ETAs: these stages take seconds, so a projection
  would be noise.
- **Stage 5 deterministic analysis** reports real source progress — `total` is the actual source count,
  **cache hits count as completed work** (a fully cached run shows completion rather than sitting at
  zero), and a video that fails in parallel and is retried serially advances the counter exactly once.
  Worker count and cache-hit count are reported as metrics.
- **Stage 6 rendering** reports `current / total` clips against the frame-locked segment count, with
  measured rate and elapsed. `current` advances only for clips actually created, individual failures
  surface as concise warnings (first three in detail, then a running count), and the
  incomplete-timeline refusal — unchanged in behaviour — is now visible in the UI instead of only on a
  discarded stdout.
- **ProRes** reports both of its serial loops: sources converted and segments extracted.
- **Final assembly** emits start/finish states and a concise error on failure. No fake percentage for a
  single FFmpeg call.
- **Backward compatible.** `progress_callback` and `console_callback` are untouched and
  `event_callback` is optional, so CLI/headless callers keep working. Legacy string statuses are still
  accepted on the same queue, but only shown before any structured event arrives, so they cannot
  overwrite richer output.
- **Qwen live progress is NOT implemented.** `video_analysis.py` still launches the worker with
  `subprocess.run(capture_output=True)`, so the worker's own `Qwen llama.cpp tagged N/T` lines remain
  invisible to the parent until it exits. Only honest high-level states are emitted
  (started / tags N/T / finished / failed). Live streaming is **Phase 2B**; no `Popen` was introduced.
- **100 new tests** (`test_progress_core.py`, `test_progress_sequence.py`, `test_gui_progress_seam.py`)
  plus the fork no-runtime-dependency guard extended to both new modules.

### Fixed — 2026-09-26 (Phase 1B review remediation)

- **The render gate now validates the LIVE source controls, not only the stored session state**
  (`src/beatsync_fork/input_confirmation.py`, `src/beatsync_fork/input_session.py`, `src/gui.py`).
  Gradio delivers widget changes as separate queued events, so at the moment Create is clicked the
  `gr.State` can lag behind the widgets. Reproduced before fixing: a browser confirmation of 2 files
  was **allowed** while the live `gr.File` value already held 3, because `current_snapshot_for_render`
  re-stat'ed `confirmed.paths` instead of the live list; likewise a confirmed folder was allowed while
  the folder textbox already pointed elsewhere. `process_video_guarded` now receives `source_mode`,
  `source_folder`, `source_recursive` and `video_input` as render-request inputs and builds a
  `LiveSourceDeclaration`; `check_declaration()` compares declared intent (mode / folder / recursive)
  before any filesystem work, so a folder the user has navigated away from is never even scanned. The
  event-driven invalidation is unchanged and still provides immediate UX feedback. Handler parameter
  names mirror the widget names because Gradio supplies them positionally, and a test asserts the two
  lists line up name-for-name.
- **Folder identity now covers the whole supported scope, not just the ready subset** (same modules).
  Reproduced before fixing: after confirming 1 ready `.mp4`, an external writer created a 0-byte
  `new.mp4`; the scanner rejected it as `empty_file`, the ready list was unchanged, and the gate
  **allowed** the render even though a new supported source entry had appeared. This is not
  hypothetical — the real `Cuts` library was observed gaining about one MP4 per minute. `SourceSnapshot`
  gained `excluded`, an ordered tuple of `ExcludedEntry(path, reason)` for supported-extension files the
  scan could not use, and it participates in the digest (`SNAPSHOT_VERSION` → v2). Only the stable
  reason code is recorded, never OS error text, which would make the digest unstable. Unsupported files
  (`.mp3`, `.txt`, `.jpg`) are deliberately excluded from identity, so adding one does not invalidate a
  confirmation. The render list remains the **ready** files only; no media is hashed.
- **35 new tests** (`tests/test_input_gate_live.py`, `tests/test_gui_guard_seam.py`): live browser list
  +1 / −1 / same-count replacement / reorder / empty / missing file, live folder / recursive / mode
  changes, "a folder outside the declaration is never scanned", new empty and new unreadable supported
  files, rejected↔ready transitions, unsupported additions ignored, and a dependency-injected seam test
  proving `process_video` is never reached after a denial.

### Added — 2026-09-26 (Phase 1B — GUI source modes + confirmation gate)

- **Local folder video-source mode** (`src/gui.py`, `src/ui_content.py`), the new default and the
  recommended mode for large libraries. It calls the existing `beatsync_fork.input_manager` — no
  duplicate enumeration logic in the UI — and shows exact
  `Discovered / Supported / Rejected / Ready / Duplicates / Total size`. Source files are referenced
  **in place**: no Gradio upload, no copies. Browser-files mode remains available and unchanged.
- **Authoritative confirmation gate.** `Create Music Video` now starts disabled and is enabled only by
  an explicit `Confirm N files` action.
- **`src/beatsync_fork/input_confirmation.py`**: `SourceSnapshot` — an ordered identity over
  (normalised path, size, mtime_ns) per file plus mode, scan root and recursive flag, digested with
  SHA-256. Confirmation is over the **set**, not the count, so two different lists of equal length are
  never interchangeable. File contents are not hashed: the head+tail fingerprint in `input_manager` is
  for duplicate candidacy and must not become a per-render cost. Also provides `describe_change()` for
  actionable abort messages and `evaluate_gate()`.
- **`src/beatsync_fork/input_session.py`**: the source state machine (`set_mode`, `set_folder_path`,
  `set_recursive`, `scan_folder_action`, `set_browser_files`, `confirm_action`) and
  `resolve_for_render()`. Pure, Gradio-free and stdlib-only, so the gate is fully testable without a
  web server.
- **Render-time re-verification.** `process_video_guarded()` in `gui.py` re-derives source identity
  from the filesystem on every click and refuses before Stage 1 if it no longer matches the
  confirmation. UI disablement alone is treated as a courtesy, not a guarantee.
- **Invalidation rules**: mode switch, folder path change, recursive toggle, re-scan, and any browser
  file-list change all clear the confirmation. FPS, encoder, output filename and audio deliberately do
  not — they are not source identity, and a test asserts the confirmation survives them.
- **Honest browser semantics.** Browser mode reports only `Backend ready: N`. The browser-side
  selected/pending count is never transmitted to Python, so it is never displayed; a test asserts no
  such number is printed.
- **64 new tests** (`tests/test_input_confirmation.py`, `tests/test_input_gate.py`) covering snapshot
  identity (added / removed / replaced-same-count / renamed / size / mtime / order / root / recursive /
  mode), empty-set refusal, and the full gate matrix. The fork no-runtime-dependency guard now covers
  the two new modules as well.

### Added — 2026-09-26

- **Repository workflow policy** (`CLAUDE.md`): `DU-REPO-WORKFLOW-v1` task-closeout rules.
- **Fork identity surface** (`src/beatsync_fork/__init__.py`): `FORK_NAME`, `FORK_VERSION`,
  `UPSTREAM_BASELINE_COMMIT`, `fork_identity()`.
- **Local input manager core** (`src/beatsync_fork/input_manager.py`,
  `src/beatsync_fork/input_report.py`): deterministic local-folder scanning with explicit
  discovered / supported / rejected / duplicate / ready accounting and cheap duplicate-candidate
  fingerprinting. **Not yet wired into the GUI** — see `CLAUDE.md`.
- **Test harness** (`pytest.ini`, `requirements-dev.txt`, `tests/`): first automated tests in the
  project, including a 1000-file regression test proving the input manager does not truncate large
  source lists.
- **`.gitignore`**: runtime/build artefacts (`bin/`, `input/`, `output/`, `__pycache__/`).

### Changed — 2026-09-26

- **`README.md`**: added a fork notice and a licence section. Upstream content is otherwise unmodified.

### Fixed — 2026-09-26

- **Input scan no longer silently skips an unscannable directory** (`src/beatsync_fork/input_manager.py`).
  `os.walk` ignores `scandir` failures unless an `onerror` callback is supplied, so an unreadable,
  vanished or disconnected nested directory was skipped in silence while `scan_folder()` still
  returned an `InputSet` that could report INPUT READY — the same silent-truncation failure the module
  exists to prevent, sourced from the filesystem instead of the browser. Traversal is now
  all-or-nothing: a complete walk returns an `InputSet`, and any directory that cannot be listed
  raises `InputScanError` naming the failing path and preserving the original `OSError` as `__cause__`.
  `followlinks=False` and all ordering, classification and accounting semantics are unchanged.
  Individual files that cannot be stat'ed remain `unreadable` rejections rather than scan failures,
  because a named rejection is not a silent loss.
- **Non-recursive scans no longer drop an entry whose metadata probe fails**
  (`src/beatsync_fork/input_manager.py`). The non-recursive iterator selected entries with
  `os.path.isfile()`, which *suppresses* stat/access errors and returns `False`. A locked, offline or
  vanished top-level source file therefore disappeared before the classifier saw it — absent from
  `ready`, absent from `rejected`, and missing from `discovered_count`, so even the
  `discovered == ready + rejected + path_collisions` invariant could not detect the loss. Reproduced:
  a three-file folder with one unreadable `.mp4` reported `discovered=2, ready=2, rejected=0` and
  INPUT READY. The iterator now decides only "directory or not" from the `scandir` entry and passes
  everything else to the classifier, which accounts for it as `unreadable`. This also removes a
  redundant `stat` per entry. Ordinary directories are still excluded; recursive behaviour,
  ordering, duplicate and collision semantics are unchanged. Side effect: a broken symlink at the top
  level is now reported as an `unreadable` rejection instead of vanishing.

### Removed — 2026-09-26

- Untracked the stale compiled artefact `src/auto_mode/__pycache__/stage5_qwen_scene_worker.cpython-313.pyc`
  from Git. The file was left on disk (it is regenerable, and removing files on disk is not this
  change's business).

### Unchanged

No change to generated video output. Auto Mode stages 1-6, `AutoWaveConfig` defaults, the analysis
cache format, seed/randomness behaviour, `gui.py` and the render path are untouched.
