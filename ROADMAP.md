# BeatSync Engine — Roadmap

What is built, what is next, and what is only an idea. This is the **product** roadmap; the
record of what actually changed, and when, is [`CHANGELOG-FORK.md`](CHANGELOG-FORK.md), which is
also the AGPL-3.0 §5(a) modification record. The two answer different questions and neither is a
substitute for the other.

**Nothing here is a scheduled release.** There are no dates, no committed deliveries and no
versions promised. `PLANNED` means *we know what we would build and roughly how* — not that anyone
has started, and not that it will be built at all.

---

## Raw Cutter — preparing usable source footage

Historically tracked as **R — Raw Pre-Cutter / Ingest Splitter**. The purpose has not changed: take
long, unedited source video and turn it into clean, individually usable shots **before** Media
Library Preparation and Stage-5 analysis ever see it. A library of good short shots produces better
music videos than a library of long takes, and it analyses faster.

That concept has since become a dedicated **✂️ Raw Cutter** tab in the GUI rather than a background
ingest step, because the decisions it makes — which shots are worth keeping — are the operator's,
not the pipeline's.

### The principle that governs all of it

> **Raw Cutter optimizes for clean, usable footage — NOT for preserving 100% of the source video.**

Discarding unsuitable intervals is correct behaviour. A clip that spans a scene change is worse
than no clip, so material that cannot form a clean continuous shot is skipped and the report says
so. Anything in this roadmap that appears to conflict with that principle is wrong.

---

### Current priority (product-owner decision)

Automatic dissolve detection is **no longer the next feature**. The R2-A research measured the
candidate signals on real labelled footage and neither was reliable enough to ship; the findings are
preserved under R2 below and must not be read as a detector that exists.

The priority is now **processing many source videos into usable clips with minimal operator
interaction** — R4's batch processing, promoted from "when feedback justifies it" to the active
piece of work. A missed gradual transition is an accepted limitation: the operator cleans up
afterwards if needed.

> **Detect what we can, cut what we can, skip short unusable shots, and keep going.**

A **Review Assistant Cutter** — any workflow requiring per-cut manual confirmation — was considered
and **rejected by the product owner**. Do not reintroduce one.

**R5's Clips Preview Selector is not that, and the distinction is load-bearing.** It reviews clips
**after** the Raw Cutter has already produced them, in its own tab, as a separate pass the operator
chooses to run. Cutting itself stays uninterrupted and uninteractive. A design that put clip
approval *inside* the cut loop would be the rejected idea wearing a new name.

With batch processing shipped and deployed (R4-A) and live progress now merged and deployed (R4-B),
and output naming merged and deployed (R4-C), the active work is
**triaging the result** (R5 — the read-only review phase is implemented; moving the reviewed
clips is not). The ordering is in the status summary at the
end of this document.

---

### R1 — Raw Cutter V1 · **DONE (merged in PR #68)**

Mechanical, deterministic, quality-first shot selection. No AI involved anywhere.

- Independent **fourth GUI tab**, beside Quick Render, Creative Studio and Advanced Tools.
- **One local video file** by absolute path, read in place — nothing is uploaded or copied.
- **User-selected output directory**; each run writes into its own fresh timestamped subfolder.
- **FFmpeg scene detection** with a configurable sensitivity slider (default 50, which is the same
  scene-score threshold the rest of BeatSync already uses).
- **Minimum and maximum exported clip length** (defaults 5 s and 300 s).
- **Quality-first shot selection**: a shot is the interval between two confirmed scene changes, and
  it is either exported or skipped as a whole.
- **Short shots are skipped, never merged** with an unrelated neighbour to reach the minimum.
- **Analyze / Preview before export** — it writes nothing, and reports kept shots, skipped shots,
  the reason for each skip, and the expected exported and skipped durations.
- **Remove Audio** (default on), which removes the audio *stream*, not just the signal.
- **NVENC or CPU H.264** export, preserving the source's resolution, aspect ratio and frame rate.
- **Safe staged publication**: clips are written to a task-owned staging file and published by an
  atomic no-replace rename, so an existing file is never overwritten and a failure never deletes a
  file the run does not own.
- **Cancellation between clips**, keeping everything already completed.

**Playtest coverage.** `D:\BeatSync-Playtest-dd059fb1\` was built from `dd059fb1`, which predates
this work, so the Raw Cutter is **not** in that package. `D:\BeatSync-Playtest-77b854a1\` was built
from `77b854a1` and **does** contain Raw Cutter V1 but not batch mode. Batch mode is in the later
packages, built from `dd2e08e4` (PR #69) and `894814aa` (scene guards and VFR-safe exports).
**No Playtest package contains R4-C**: it merged and deployed after the latest package was
built, and no Playtest has been built from `0aed35d6`.

---

### R2 — Transition Detection + Edge Cleaner · **DEFERRED, NOT IMPLEMENTED · non-blocking**

**Deferred by the product owner.** It was the next priority; the R2-A research then established
that the signals tested are not reliable enough on real footage, so nothing is built and nothing
is scheduled. This does **not** block R4 batch processing, which ships without it.

What the research established, kept because a negative result is the expensive part:

- A frozen **contrast-dip** rule found 3 of 5 gradual transitions on a freshly labelled real video
  — **60 % recall against an 80 % target** — at 0.48 false positives per minute. Ordinary footage in
  that same video produced *deeper* contrast dips than the two transitions it missed, so no
  threshold separates them. Not a calibration shortfall.
- A complementary **blend-linearity** signal scored 6/6 with zero false positives on synthetic
  fixtures and then produced **zero events** on both real videos. On real footage ordinary content
  fits the linear-blend model *better* than a true cross-dissolve does — the ordering is inverted,
  and the synthetic fixtures had encoded the model's own assumption.
- Both signals fail on the **same** class, dissolves between visually similar shots, for unrelated
  reasons. They are therefore not complementary where it matters.

**No transition detector exists anywhere in the product**, and no speculative scaffolding for one
was left in the code. Reviving R2 needs more independently labelled footage, with the candidate rule
frozen before it is measured.

The earlier edge-only measurement that started all this is still accurate and still worth reading.

Ordinary hard-cut detection misses **gradual** transitions. A cross-dissolve, a fade, or any blend
between two shots leaves *mixed frames* — frames containing part of the outgoing shot and part of
the incoming one — and those frames currently end up inside an exported clip.

**The measurement that defines this work is already done** and is recorded in
[`docs/claude/raw-cutter-edge-cleaner.md`](docs/claude/raw-cutter-edge-cleaner.md).

> That document records a **negative** result. FFmpeg's adjacent-frame `scene` score was measured
> against four synthetic fixtures and found **insufficient** to separate a slow dissolve from
> ordinary camera movement: a 2-second cross-dissolve peaked at `0.140` while continuous motion
> with no edit at all reached `0.045` and peaked at `0.061`. The ranges overlap, so no threshold
> divides them — and because `scene` compares *adjacent* frames, a longer and smoother dissolve
> scores *lower*, which is backwards for this purpose.
>
> **No transition detector was shipped.** No speculative scaffolding was left in the code for one.
> Do not read that document as implementation evidence; it is the reason R2 is still planned.

R2 has two distinct components, and they are worth keeping apart because the first is research and
the second is mostly plumbing.

#### R2-A — Detect gradual transitions across the source

A coarse pass over the **whole source**, not only clip edges. This is required rather than
preferred: an edge-only pass cannot find a dissolve in the middle of an interval the primary
detector never split, because it never looks there.

Research candidates, none of them proven:

- **Long-baseline frame differences** — compare frame *N* with frame *N+k* where `k ≈ 1 second`,
  rather than with *N+1*. A dissolve should show a large long-baseline change while adjacent-frame
  change stays small; a pan should show both.
- **Accumulated visual change** over roughly one second, compared against the direct endpoint
  difference.
- **Contrast, variance or histogram evidence** — a linear blend of two shots tends to have lower
  contrast than either source.
- **Low-resolution, modest-FPS sampling** throughout, to keep the pass affordable on long sources.
- **Conservative rejection** of camera pans, zooms and ordinary motion. A false positive trims real
  footage, so the default must be to leave material alone when the evidence is weak.

**No single heuristic may be treated as proven.** Whatever is chosen needs calibration against both
synthetic fixtures and representative real footage before it is enabled.

#### R2-B — Clean clip boundaries

Once transition regions are identified:

- Trim the **outgoing** shot to end before the mixed frames begin.
- Start the **incoming** shot after the mixed frames end.
- Allow the transition interval itself to be **discarded** — that is the intended outcome.
- If cleaning makes a clip shorter than the minimum, **skip that clip**. It is not rescued.
- **Never** force adjacent shots together to recover discarded seconds — the R1 principle holds.
- Inspect roughly **2–3 seconds** at each edge where appropriate.
- Apply the trim **before the final export**, so no clip is encoded twice to clean its edges.

Do not claim precise knowledge of blend opacity. A flattened video does not carry the alpha value
that produced it, and any report that implies it does is wrong.

#### R2 acceptance goals

- Detects representative cross-dissolves of **different lengths**, not just one calibrated case.
- Does **not routinely trim ordinary camera motion**.
- Source files remain untouched.
- Reports transition regions and removed durations **honestly**, including uncertainty.
- Stays within a measurable, reasonable processing-time budget on long sources.

**Qwen is not required for R2.** This is a mechanical detector.

---

### R3 — AI Director Cutter · **PLANNED for future consideration, NOT IMPLEMENTED**

A future **smart mode of the existing Raw Cutter tab** — not a separate top-level tool, and not a
replacement for the mechanical cutter.

```
Standard Cutter — Fast     deterministic, mechanical, no AI required   (this is R1/R2)
AI Director Cutter — Smart mechanical candidates, then Qwen-assisted selection
```

**Qwen is not integrated into the Raw Cutter today.** Nothing in R1 sends a frame to any model.

#### Proposed architecture

**Step 1 — Mechanical candidate detection.** FFmpeg and the existing video analysis establish the
real intervals and transition boundaries. Every timestamp the later steps use originates here.

**Step 2 — Qwen3-VL semantic evaluation.** Reuse the existing local Qwen3-VL capability, sampling
**representative frames from candidate shots** rather than pushing every frame of a long source
through the model. Candidate signals: visual and technical suitability; subject matter and action;
motion and visual interest; redundancy against other shots; obviously poor or contaminated footage;
relevance to the operator's instruction.

These are **fallible estimates, not facts**, and the UI must present them that way.

**Step 3 — AI Director selection.** An instruction field, for example:

> *"Select dynamic action scenes with clear subjects. Avoid blurry footage, subtitles, long dialogue
> shots and repetitive moments."*

With a strictness control: **Relaxed** (retain more), **Balanced** (default), **Strict** (fewer,
stronger clips). The model proposes keep/skip decisions, a ranking and a short explanation each.

**Step 4 — Structured timeline proposal.** The selection is converted into a deterministic,
validated export plan. **The model must never invent timestamps or produce approximate
string-based cuts.** All interval boundaries come from actual video analysis against the verified
source timeline, and the resulting plan must satisfy every existing Raw Cutter safety requirement:
source containment, clip-length limits, non-overlap, and no clip spanning a confirmed scene change.

**Step 5 — Human review and export.** Show the proposed kept intervals, the skipped intervals, the
reason for each decision, the expected output count and total duration, and anything the model was
uncertain about. **Export only after the operator explicitly approves.** Source footage is never
modified.

#### Reuse and caching

- Investigate reusing existing **Stage-5 analysis** where it is genuinely compatible, to avoid
  paying for the same Qwen work twice.
- If a cutter-specific AI cache turns out to be necessary, **design its identity and provenance
  before implementing it**.
- **Do not modify or weaken Stage-5 cache identity as a shortcut.** That contract exists for the
  music-video pipeline and is not a convenience to be borrowed.
- The **Standard Cutter must stay fully operational** when Qwen is disabled or unavailable.
- The text-only **AI Director model** and the **Qwen3-VL visual model** do different jobs. They are
  not interchangeable and must not be conflated.

#### R3 acceptance goals

- Better usable-shot selection than mechanical rules alone — demonstrated, not assumed.
- Evidence-based, **explainable** keep/skip decisions.
- Deterministic export from an approved plan.
- Reasonable analysis time on long source videos.
- Explicit operator control and review before anything is written.
- **No impact on the music-video rendering pipeline.**

---

### R4 — Raw Cutter usability and scale · **ACTIVE DEVELOPMENT PRIORITY**

Promoted from "worth doing when Playtest feedback justifies it" by the product-owner decision above.
Batch processing is the active piece; the rest of R4 stays unscheduled.

#### R4-A — Automatic folder batch mode · **DONE — merged in PR #69, deployed to production**

A second input mode inside the existing ✂️ Raw Cutter tab — not a fifth tab — that processes a whole
folder with one press and no per-file preview or confirmation.

- **Single Video** mode is unchanged: Analyze / Preview, then Cut Video, with the staleness gate.
- **Folder Batch** mode takes an input folder, an *Include subfolders* toggle (default on), and the
  **same** sensitivity, minimum, maximum, Remove Audio and output-folder controls — one value per
  execution setting, shared between the modes rather than duplicated.
- **Start Batch** enumerates the supported videos, freezes that list in a deterministic order, and
  processes them one at a time: probe → scene detection → quality-first plan → export → next.
- **The V1 planner and detector are reused unchanged.** No new detection of any kind.
- **One broken or empty source never ends the batch.** Each source is classified — completed, no
  usable shots, unreadable, detection failed, planning refused, partial, export failed, cancelled or
  not attempted — and the next one starts. A partially exported source is never reported as
  complete.
- **One batch output folder** (`RawCutter_Batch_<timestamp>`) containing a separate folder per
  source, mirroring the input structure, so identical filenames in different input subfolders can
  never collide. An output root inside the source tree is refused, resolved through junctions, so a
  batch cannot re-ingest its own clips.
- **A `batch_manifest.json`** with one record per discovered source, written even after a failure or
  a cancellation.
- **Cancel Batch** stops at the next safe boundary, starts no further source, and keeps every
  finished clip.
- **One mutex acquisition for the whole batch**, sharing the existing process-global render lock, so
  a batch and a music-video render can never run at once.

#### R4-B — Live progress and active controls · **DONE — merged in PR #71, deployed to production**

A truthful progress surface for both Raw Cutter modes. Reviewed, remediated, **merged in PR #71**
(`main` at `2044f360`) and **deployed to production at `2044f360`**.

- **Analyze** names each real phase — reading the source, detecting scene changes, planning — before
  the blocking call it describes, with an **indeterminate** bar. One FFmpeg scene pass reports
  nothing measurable, so no percentage is shown rather than one being invented.
- **Cut Video** shows a determinate bar that advances **only when a clip is actually published**,
  with `done / total` counts and the name of the clip currently encoding. A long clip holds the
  percentage still and says so.
- **There is no ETA, and none is derivable** — segment lengths vary and the encoder is not linear in
  wall-clock.
- **Cancel** is inactive at idle, red and live only while a job it can really stop is running, and
  reports *cancellation requested* rather than claiming completion.
- **Folder Batch** gets the equivalent surface: source *N of M*, the current phase, and a bar that
  counts sources whose outcome has been recorded.
- Button states are a courtesy only: `plan_signature` and the shared render mutex remain the sole
  authorities and still refuse a caller that never saw the UI.

Measured before the merge: full suite **6 953 passed, 8 skipped, 0 failed**; a real-browser run
observed the bar advancing 0 → 11 → 22 → 33 → 44 → 56 → 67 → 78 → 89 → 100 % with counters
0/9 → 9/9 and each clip named as it encoded. Two independent reviews (P19-R3, P19-R5) and the
remediation of both their MAJOR findings are recorded in the pull request.

#### R4-C — Synthetic output naming · **DONE — merged in PR #72, deployed at `0aed35d6`**

Implemented on `feat/raw-cutter-synthetic-output-naming`, independently reviewed twice, merged as
PR #72 and deployed to production at `0aed35d6`.

Both reviews returned **QUALIFIED**, not an unconditional pass, and the owner accepted three
MINOR findings as non-blocking when merging. They remain open and are recorded here rather than
quietly dropped: the historical P1 report diffstat was wrong (`+905/-83`; the real figure is
`+2051/-83`); the *private* GUI handlers `_on_cut_run` and `_on_cut_batch_run` gained a required
positional argument, so no compatibility is claimed for unsupported out-of-tree callers; and
`OutputNaming.source_total` defaults to 1 and is not validated, so a malformed out-of-tree
construction can mix widths — unreachable from the GUI, which freezes the true discovered count.

An **opt-in** checkbox, **Rename output clips**, default **OFF**, shared by both modes. With it off,
naming is exactly what it is today — this adds a mode, it does not change one.

With it on, exported clips get synthetic, source-independent names:

```
RawCutter_Single_20261018_153000\        RawCutter_Batch_20261018_153000\
  File001_18102026_001.mp4                 File001\File001_18102026_001.mp4
  File001_18102026_002.mp4                 File001\File001_18102026_002.mp4
  File001_18102026_003.mp4                 File002\File002_18102026_001.mp4
                                           batch_manifest.json
```

- `File<SSS>` is the source's position in the **frozen** input list (always `001` for Single
  Video), `DDMMYYYY` the job-start date, `<CCC>` the clip's index within that source.
- The date is the **local job-start date**, captured **once** per job from the same clock reading
  the output folder is named after, so a batch crossing midnight does not change naming halfway
  through. Neither pure module reads a clock at all, which is what makes that structural.
- Indexes are **never renumbered** when an earlier source is skipped, unreadable or fails.
- Counters are at least three digits and **widen** rather than wrap. Both are padded to the
  **total** they count towards: the clip counter to that source's real clip count, and the source
  counter to the job's **complete frozen source count**, decided once at submission. So a
  1 200-source batch is `File0001`…`File1200` throughout rather than three digits up to 999 and four
  after it, and an ordinary filename sort is the discovery order **at every scale**. A batch of 999
  or fewer sources is unaffected — still exactly `File001`…`File999`.
  <br>This corrects the one ordering limitation the independent review of PR #72 recorded, by
  product-owner decision. The superseded spelling padded the source field from each index on its
  own, so `File1000` sorted before `File101`; identity, uniqueness and index retention were never
  affected, only the browsing order. The width is held in the one frozen naming record the batch
  layout and the exporter both read, so the per-source folders and the clips inside them cannot be
  padded differently.
- **No exported name and no automatically created output subfolder leaks the original basename**
  while this mode is on — including the **staging** file, which would otherwise leak for the whole
  length of an encode. In Folder Batch the mirrored input structure is **dropped** rather than
  sanitised, because sanitising a folder name still reproduces it.
- The operator-selected **output root is never renamed**; nor is `RawCutter_Batch_<timestamp>`,
  which is the run's identity rather than the source's.
- **Provenance is retained but kept separate**: `batch_manifest.json` keeps the real
  source → `File<SSS>` mapping and the clips each source produced, and the exported filenames do
  not. The schema name is unchanged and the only addition is
  `settings.rename_output_clips`.
- Applies to **both** Single Video and Folder Batch.
- No-overwrite publication, atomic staging, source preservation, cancellation, the 0.20 s scene
  guard, the shared render mutex, CFR/VFR frame timing and manifest completeness are **unchanged**.
  Measured against the real binary: the mode changes the output path and nothing else about the
  FFmpeg command, and adds no transcode and no extra pass.

Measured locally at the merged commit: full suite **7 182 passed, 8 skipped, 0 failed** (PR #72
as first published was 7 094 / 8 / 0, and the pre-R4-C `main` baseline 6 953 / 8 / 0), including a
new `tests/test_raw_cutter_naming.py`. The 88 added tests cover the job-wide source width at totals of
1, 2, 9, 10, 99, 100, 999, 1 000, 1 001, 1 200 and 10 000 — including an end-to-end 1 000-source
batch through the real handler and an executable negative control in which the superseded
per-index rule fails the ordering requirement.

#### R4-D — Disk-full protection for Raw Cutter exports · **SOURCE COMPLETE AND TESTED · R2 REMEDIATION CLOSED · NOT OWNER PLAYTESTED**

> **Supersedes the documentation proposal in PR #106** (head `df115cba`), which added the accepted
> scope to this file and nothing else. That branch is **obsolete and is not to be merged
> separately**: the scope text it proposed is reproduced and extended here, in the same commit as
> the implementation, so the roadmap and the code cannot disagree about what was built.

**Owner incident, 2026-11-16.** A Folder Batch attempted 15 sources; 5 completed, 1 was partial and
9 failed. FFmpeg repeatedly returned `-28 (No space left on device)`; 580 of 1,137 planned clips
(8.2 GB) were reported written, then the final `batch_manifest.json` could not be saved with
`Errno 28`. The trace supports output storage exhaustion, **not a finding of corrupt source
video**. Private source names and local filesystem paths are deliberately omitted from this public
roadmap.

**Reproduced before anything was written**, on pristine `71403afa`, by injecting FFmpeg's own
disk-full stderr at clip 3 of a 6-clip plan and running the real exporter: **6 export attempts, 4
identical failures, no stop**. The tool had no way to say *the drive is full*, so it said *this
video failed* once per remaining clip.

**What was implemented.**

- **A capacity preflight on the REAL destination volume.** `realpath` first, so a junction or a
  symlinked output folder is measured where the bytes actually land; a folder that does not exist
  yet is measured at its nearest existing ancestor, so a doomed batch is refused **without first
  creating the folder it would have written into**. The folder batch is refused before admission —
  before the mutex, before any probe, before any scene detection, which is the "before spending
  minutes analysing it" the scope asks for. Single Video is refused before the encode but **after**
  its analysis, because `_on_cut_analyze` does not know the output folder; that limitation is
  recorded rather than worked around.
- **One floor, and estimates that can only ever warn.** Below `disk_guard.MIN_FREE_EXPORT_BYTES`
  (64 MiB) nothing is attempted. **Only a measurement can refuse** (R2 F1): both the total and the
  largest-clip estimates are advisory, because `estimate_bytes` derives its figure from the
  *source's* bitrate while the clips are re-encoded and may be downscaled — measured on real media
  at **3.1× overstatement** for a high-bitrate source, which is a refusal of jobs that would have
  finished. The two refusal causes are also distinguished in the operator's own words and published
  as a value: a volume reporting **zero** free is `REFUSAL_VOLUME_FULL` ("the drive is full"), while
  anything between zero and the floor is `REFUSAL_INSUFFICIENT_HEADROOM`, which says in so many
  words that the drive is *not* full. Every headroom figure carries the sentence that it was
  measured just now and is not a guarantee.
- **An immediate, classified stop — at every boundary that can meet the condition.** FFmpeg's own
  disk-full wording and a real `ENOSPC`/Windows disk-full `OSError` raise `StorageExhausted`; the
  exporter stops scheduling, and the batch stops scheduling further **sources**. R2 (F2) extended
  that from two boundaries to **six**: the between-clip gate, the clip failure, the item directory,
  and now the **in-progress checkpoint write**, the **batch directory** and the **run directory**.
  The checkpoint was the one that mattered — it previously returned an ordinary error string, so
  the batch switched checkpointing off and carried on scheduling onto a volume that had just failed
  to absorb a few kilobytes of JSON. Measured end-to-end with neither half stubbed: **8 sources
  exported before, 1 after.** The cause is read from the exception, never from rendered text, and
  an **ordinary** failure at any of those boundaries stays ordinary and does not stop the run —
  measured, as the negative control, against the real binary. The stderr markers are whole sentence
  fragments on purpose: FFmpeg quotes paths, so a short marker could misdiagnose a folder named
  `disk full` and stop a healthy run.
- **Its own outcome and its own terminal class.** `OUTCOME_STORAGE_FULL` and
  `TERMINAL_STORAGE_FULL`, deliberately distinct from `export_failed` and from "an unexpected
  error" — which is the conflation that made nine sources read as nine broken videos. The source
  it stopped on is **partial** if it published anything, later sources are **not attempted**, and
  the headline, the panel, the handoff record, the manifest and the one notification are five
  renderings of that single class. A storage stop can never be announced as a success.
- **The preserved-clip count is the WHOLE batch's** (R2 F3). It is folded from the recorded
  outcomes by the same `summarise` the table, the manifest totals, the progress bar, the handoff
  and the notification already read — not a second counter. Before, the stop sentence carried the
  *current source's* count, so a batch whose first source wrote 11 clips and whose second filled
  the drive told the operator **"No clips were finished before it stopped"** directly beneath a
  table reading "Clips exported 11 of 11". Two authorities, and the wrong one was the one that
  makes a run look lost.
- **Completed results are safe.** No clip, cache, output or source file is ever deleted to recover
  space — there is no automatic recovery in R4-D at all. Staging, atomic no-overwrite publication
  and post-encode validation are unchanged, **Review these clips** still offers the clips that
  really exist, and a later attempt still gets a fresh output folder.
- **Recoverable progress.** A bounded in-progress checkpoint (at most 50 writes per batch, however
  many sources) reuses the existing manifest payload builder with `in_progress=True` and lands on
  its **own** filename, so the authoritative record never holds an incomplete document and the
  final write's no-replace rename cannot collide with it. A checkpoint carries `complete: false`
  and a non-terminal status, so it cannot be mistaken for a finished run; it is discarded when the
  final write succeeds and **kept** when it fails. One checkpoint failure is final — no retry.
- **A lost record says so in plain words.** The final write's failure message now names a full
  drive instead of quoting `[Errno 28]`, which was the one sentence in the incident report nobody
  could act on.

**Verification.** `tests/test_raw_cutter_disk_full.py` (the pure policy, plus the real adapter
reached by AST extraction with its real `shutil.disk_usage`, real staging writes and real
no-replace rename) plus handler cases in `tests/test_raw_cutter_batch.py` and
`tests/test_cut_handoff.py`. **No drive is ever filled**: the condition is injected as FFmpeg's own
stderr, as a real `OSError(ENOSPC)`, or as a raised policy floor. Measured non-vacuity against
pristine `71403afa`: 45 of 68 and 20 of 29; and for the R2 pass, **21 cases fail against the R1
candidate `45957e7c`**, each on its own assertion. Every case that passes is a named scope
invariant or regression pin.

One R2 case deliberately stubs **neither** side of a seam: F2 was a *composition* defect — both the
adapter's error string and the handler's reaction to it were individually defensible — so the real
`write_batch_checkpoint` runs against a real directory and a real `OSError(ENOSPC)` with the real
handler reacting to it, and the assertion is simply how many sources reached FFmpeg.

Two real-FFmpeg smokes on synthetic media verify published clips by **FFprobe frame counting and a
full decode**, never by exit code; the R2 one measures the estimate against the bytes actually
written. A **real-browser** smoke (Chrome against an isolated instance, production untouched) drives
Analyze → Cut Video with one injected disk-full attempt *after* a real publication, and confirms the
terminal report, the controls, the retained clip by decode, and the Review handoff landing on the
right folder while scanning nothing. Real FFmpeg executions are logged separately from injected
failures, and notification *constructor* calls separately from OS delivery, which is suppressed.

**Status:** R2 findings F1, F2 and F3 closed. This commit is the candidate covered by the owner's
conditional merge-and-install authorization. **Not owner-playtested**, and no behaviour against a
genuinely full physical disk has ever been observed — that remains out of scope by STOP boundary.

#### Remaining R4 ideas · **PLANNED, NOT IMPLEMENTED**

- **Cancellation during an active FFmpeg segment**, rather than only between clips.
- **A native local file/folder picker**, without copying large videos into Gradio's upload folder.
- **Optional fast stream-copy mode**, with measured keyframe-drift reporting — only worth shipping
  if the report can honestly say which clips moved and by how much.

---

### R5 — Clips Preview Selector · **P1 IMPLEMENTED (read-only review) — transfer NOT implemented**

A **fifth top-level tab** for reviewing clips *after* the Raw Cutter has produced them. This is
post-cut media triage, deliberately **not** a per-cut confirmation step inside the Raw Cutter —
Folder Batch exists precisely so that cutting needs no interaction.

**What P1 does and does not do.** Discovery, authorized preview playback, poster frames,
server-authoritative classification, durable decisions and the gallery are implemented and
measured. **Moving the reviewed clips is not implemented at all** — not disabled, not
feature-flagged, not written. Confirm reports readiness and moves nothing. The transfer contract
below remains a design that needs its own authorization and its own review.

- A gallery of up to **100 clips per page**, 3–4 per desktop row, each starting **PENDING**.
- **Left click selects** (green ✓), **right click rejects** (red ✗), with an explicit way back to
  PENDING and a keyboard-accessible alternative for every action.
- **Hover plays muted inline**, leaving pauses, with optional bounded wheel scrubbing.
- **Confirm stays disabled until every clip in the batch is decided.** Selected clips move to a
  Media Library folder, rejected ones to a **quarantine** folder — rejection is *not* deletion, and
  V1 has no expiry and no permanent delete.
- Colour is never the decision record: server-side clip IDs and durable per-file outcomes are.
- Transfers are verified — atomic no-replace moves on one volume, staged verified copies across
  volumes — with per-file intent recorded so a partial failure is recoverable rather than silent.

Full specification: [`docs/claude/clips-preview-selector-v1.md`](docs/claude/clips-preview-selector-v1.md).

**The 100-clip page size has been benchmarked** at 25 / 50 / 100 items on the live tab in the
pinned Windows + Gradio 6.19.0 environment, cold and warm, with zero video elements mounted at
rest and at most one playing. The figures are in the R5-P1 task report; the specification carries
the method. If a page size ever fails to hold, the page size gives — not the safety rules.

#### R5-UX — Clips Preview usability and local sorting · **MERGED AND DEPLOYED**

> **Shipped.** Merged in **PR #76** and **deployed** to the owner's production installation at
> `25c4db3b` on 2026-10-27, after a hands-on owner test and a real-browser smoke of every
> feature below. It has still had **no independent review**, and PR #75 remains a separate,
> untouched branch.

Four increments, built and browser-verified in order:

| | What it does | Verified |
|---|---|---|
| **V1** | Confirm enables/disables itself the moment the page becomes fully decided, by asking the server to re-derive the state. Stale-response guard on rapid clicking. | Chrome: enable → disable → re-enable, all automatic |
| **V2** | Real clip length in every tile (`Clip 0001 (00:14)`) from the portable FFprobe, cached on clip identity; adaptive Shift+wheel seeking — 1 s under 20 s, 2 s to 90 s, 5 s beyond | Chrome: six clips at 10/19/20/45/90/120 s, correct step at both boundaries |
| **V3** | **Confirm actually sorts**: SELECTED → Media Library, REJECTED → Discarded, same-volume `os.rename` only. No overwrite, no collision renaming, no deletion; cross-volume refused in words rather than copied. Partial results preserved; next batch loads automatically | Chrome 12/12, 6 clips sorted across two batches, every checksum identical |
| **V4** | Native Windows folder picker on six folder fields, and saved default folders in `state/preferences.json` | Chrome: pick, cancel, save, restart, restore |

**What V3 deliberately does not do.** It is a **V1 sorter**, not the reviewed transfer engine. It
has no content fingerprint, no journal, no staging and no recovery report — it is `os.rename`
inside one volume, chosen precisely because that call refuses an existing destination and *raises*
across volumes instead of copying. The separately reviewed transfer engine
(`clips_review_transfer.py`) and the accepted Win32 primitive remain **unwired**, and the owner
decisions A/B/C/F that govern them remain **open**. Nothing in R5-UX closes any of them.

**Next for R5-UX:** independent review, then a decision about whether this simple sorter is the
shipping answer or whether the reviewed engine should replace it.

---

### R6 — Raw Cutter output video profiles · **MERGED AND DEPLOYED**

Today every exported clip inherits its source's dimensions and frame rate, so a folder of mixed
recordings produces a library that is mixed in exactly the same way. The next Raw Cutter feature
is one **Output Video Profile** selector, shared by Single Video and Folder Batch.

| Preset | Note |
|---|---|
| **Same as source** | **DEFAULT.** Byte-for-byte the current behaviour — the existing export path, unchanged |
| 1080p / 25 fps · 1080p / 30 fps | |
| 720p / 25 fps · 720p / 30 fps | |
| 1080p / 60 fps · 720p / 60 fps | later, once the first four are proven |

> **Built and measured** in the `R6-OUTPUT-PROFILES` playtest, on top of the R5-UX V4 candidate.
> Four profiles ship: **1080p/30, 1080p/25, 720p/30, 720p/25**, plus **Same as source** as the
> default. 60 fps is still deliberately absent.
>
> **Same as source is byte-identical to the pre-R6 command**, proven by extracting
> `build_segment_command` from both trees and comparing the argv for both encoder branches. The
> profile is applied as an explicit substitution over the reviewed list rather than by branching
> around it, so the P8 measurements still describe the code that runs.
>
> **`-enc_time_base:v demux` is NOT carried into the fixed branch**, and that is a measurement
> rather than a preference: with it, a 4-second 25 fps export came out as **61,440 frames at
> 15360/1**; with `-fps_mode:v cfr` alone it is **100 frames at 25/1**, uniformly spaced.
>
> Verified with FFprobe across 1080p30, 720p25, 4:3, portrait 9:16, anamorphic (SAR 16:15), VFR
> and an audio fixture, on **both** NVENC and libx264: exact dimensions, `r_frame_rate` equal to
> `avg_frame_rate`, exact frame counts, DAR preserved by padding (never stretching), audio
> duration matching video exactly at an unchanged sample rate, and no frames leaking past the
> planned boundary.

Requirements for whoever built it:

- Re-encode to consistent dimensions and frame rate.
- **Preserve aspect ratio by padding, never by stretching.**
- Scene-cut start/end positions stay conceptually unchanged.
- **Say plainly that fixed-fps conversion duplicates or drops frames.** A 24 fps source at 30 fps
  is not the same footage; the UI must not imply it is.
- NVENC when available, CPU fallback when not.
- No overwrite, and **Remove audio** keeps working exactly as it does now.
- One profile for an entire Folder Batch, recorded in `batch_manifest.json`.
- **Same as source must leave the current code path untouched**, so the default cannot regress.

### R7 — Raw Audio Cutter V1 · **LOCAL EXPERIMENTAL CANDIDATE, NOT MERGED, NOT DEPLOYED**

> **Read this status literally.** R7 exists as a **local experimental candidate** on branch
> `feat/fun-raw-audio-cutter-r7`, built and browser-verified in the `R7-RAW-AUDIO-CUTTER`
> playtest on port 7863. It is **not** on `main`, **not** in any PR, **not** running in the
> owner's production installation, and has had **no independent review**.

A sixth top-level **🎙️ Audio Cutter** tab, between Advanced Tools and Clips Preview, for building
a reusable library of dialogue, phrases, vocal expressions and miscellaneous sounds pulled out of
one recording at a time. Folder Batch is deliberately not in V1.

**V1 is mechanical. No AI, no transcription, no classifier.**

| | What shipped |
|---|---|
| **Input** | One file. WAV/MP3/FLAC/M4A and any video whose audio track survives (MP4, MKV, MOV…). Accepted on whether **FFprobe finds an audio stream**, not on the extension. Read in place — never uploaded or copied. Native Windows **Browse file…** dialog, and a folder dialog for the output. |
| **Detection** | FFmpeg `silencedetect`. Threshold **−35 dB**, minimum silence **0.5 s**, padding **0.10 s**, minimum clip **0.30 s** — all four exposed in the GUI. |
| **Analyze** | Source duration, silence count, planned-clip count, and a table of every planned clip with its source start/end. **Writes nothing.** |
| **Cut** | Re-analyzes, then writes each clip into a fresh timestamped run folder. **WAV 16-bit PCM @ 48 kHz** by default, **FLAC** optional. `audio_manifest.json` records source, settings, per-segment timings and output names. |
| **Review** | Pick a clip, hear it in the page, edit its name, then **Keep → voice library** or **Discard → quarantine**. One same-volume `os.rename`: no overwrite, no collision renaming, **no deletion**. |

**The two arithmetic properties worth stating.** Padding can never make two clips overlap — each
side takes at most *half the gap it reaches into*, so neighbours may meet but never cross. And
leading or trailing silence cannot produce an empty clip, because the clips are the *complement*
of the silences rather than a list built by splitting.

**What it must not claim, and does not.** It does not identify individual words, does not separate
speech from music, and cannot remove music from an already-mixed track — a pause detector finds
quiet, not vocals. A continuous passage stays one clip however long it is. The tab says so on
screen.

**Verified against Audio Layers:** an exported WAV was loaded into the Audio Layers voice input in
a real browser. Audio Layers itself is unchanged by R7; the tab carries a short usage tip only.

**Known limitations.** Single file per run (no Folder Batch); same-volume filing only; fixed
export rate of 48 kHz.

#### R7.1 — hover gallery and Comfort Mix · **MERGED AND DEPLOYED (PR #77, main `d98fb55a`)**

Two owner-requested improvements on top of R7, after a hands-on test that accepted the silence
cutting as-is. **The cutter itself is unchanged.**

**The review surface is now a gallery, not a dropdown.** Tiles carry the clip number, its length,
its source window, a Keep/Discard/Pending badge and an editable filename. **Hovering plays the
clip with sound and loops it; leaving stops and resets it; only one ever sounds at a time.**
Left-click keeps, right-click discards, middle-click or **P** returns a clip to undecided, **S/R/P**
and the arrow keys do the same from the keyboard, and **Shift+wheel** scrubs using the same
1 s / 2 s / 5 s convention the Clips Preview uses.

**Nothing moves until Confirm and Sort**, which refuses while any clip is still undecided. The
page releases every audio element on `pointerdown` of that button — on Windows a file a player
still holds open simply will not move, and the clip the operator just listened to is exactly the
one that would refuse.

Audio is embedded but **bounded** by a byte budget; past it a tile says so and remains playable
from the output folder. Widening Gradio's `allowed_paths` was refused again, for the reason it was
refused before. Chrome blocks audible autoplay before a gesture, so a blocked `play()` is caught
and an **Enable hover audio** button offers the one click that fixes it — deliberately *not*
falling back to muted playback, which would look like it worked while nothing was heard.

**Audio Layers gained an optional Comfort Mix**, described in R9's section below.

**Known R7.1 limitations.** Decisions live in the page until Confirm, so a reload loses them
(the Clips Preview's durable journal is deliberately not duplicated here); the gallery is one page
per cut; Comfort Mix measures the **longest** voice clip as the representative of the set rather
than every clip; and the Variant Lab batch render keeps the legacy mix, because Comfort Mix is
wired to the single-render click only.

> **Three of those limitations were closed by R7.2 below** — the byte budget, the one-page gallery
> and the Cutter-session-only review. The two Comfort Mix ones are still open.

#### R7.2 — lazy audio preview, a review tab, keep-only sorting, MP3 · **MERGED AND DEPLOYED (PR #77, main `d98fb55a`)**

Five owner-requested improvements after a hands-on R7.1 test on real footage and a rendered music
video. **The silence planner is unchanged, and so is every WAV/FLAC behaviour.** What the owner
confirmed good and R7.2 preserves: silence-based cuts (0.5–0.6 s ideal), no missing word endings,
hover playback and classification, Comfort Mix, and voice clips audible in the finished video.

**1 — Audio is no longer in the page, so clip size cannot make a clip unplayable.** R7.1 embedded
each clip as a base64 data URI under a cumulative ~40 MiB budget, and the budget failed exactly as
a budget must: a perfectly valid clip became unplayable because *earlier* clips had spent the
page's allowance, and the tile said "not loaded for preview on this page" — a sentence about a page
limit rather than about that clip. A tile now carries an **opaque URL** and no bytes, and one
`<audio>` element is created on hover and re-pointed as the pointer moves. Page weight is now
independent of clip size.

The bytes come from a **new authorized endpoint** that reuses the R5 Clips Preview's registry, its
six authorization gates and its descriptor-identity revalidation unmodified — the browser still
never receives a filesystem path, and `allowed_paths` was refused again for the reason it was
refused before. The route is byte-range capable, which is what makes Shift+wheel seeking work
without fetching a whole clip. **The loading limit is gone rather than raised**, so the only
remaining failures are genuine ones: a refused fetch and an undecodable clip are now reported
distinctly, and an unplayable clip stays classifiable.

**2 — A standalone 🎧 Audio Preview tab**, because the owner often cuts recordings and classifies
them later. It reads **any folder** of audio clips, needs no Audio Cutter run in the browser
session, and works after restarting BeatSync. WAV, FLAC and MP3 plus M4A/AAC/OGG/Opus; a native
Browse Folder button, optional subfolders, saved default paths, duration, filename, an editable
destination name and a Keep/Discard badge per tile. Large folders are **paged**, and decisions are
keyed by **file identity** rather than by page position, so paging loses none of them and a
re-recorded clip does not inherit an old decision. **Nothing scans as a side effect** — loading
saved preferences fills the folder box and reads no disk. A convenience **Open results in Audio
Preview** button on the Cutter fills that box and selects the tab, and still scans nothing.

The gallery, the sort policy and the destination rules are **one implementation** in
`beatsync_fork/audio_review.py`, used by both surfaces. The two surfaces hold **separate
registries**, because `ClipRegistry.new_session` revokes an owner's previous sessions and a shared
one would let an Audio Preview scan silently kill the Cutter's just-cut gallery.

**3 — Confirm needs one KEPT clip, not a fully decided page.** R7.1 refused Confirm while anything
was undecided, which made the operator click Reject on every clip they did not want. Marking the
good ones is now enough: explicit rejections still go to Discarded, and **unmarked clips are swept
there too — but only after an explicit confirmation showing the counts first**, e.g. *6 selected to
KEEP · 2 explicitly rejected · 12 unmarked will ALSO be moved to Discarded · nothing will be
permanently deleted*, with Proceed and Cancel. That confirmation is bound to **one batch** by a
signature over every decision and both destinations, so changing anything asks again. The report
afterwards keeps all four counts distinct — kept, explicitly discarded, automatically discarded,
failed — because "14 discarded" cannot tell an operator whether they rejected 14 clips or forgot 12.
Discarding is still a **move into quarantine**, never a deletion; nothing is ever overwritten; the
same-volume rule still holds; and a partial failure leaves the clips that did not move on screen
for another attempt.

**4 — Identical or nested destination folders are refused, visibly and immediately.** The owner
found this one in use: both destination fields were set to the same folder
(`…\VOICE OVER\Discart`) and sorting proceeded, so kept and discarded clips would have been mixed
together. Both audio surfaces now reuse the Clips Preview's **resolved-real-path** validation —
`commonpath` rather than string prefixes, plus the Windows `(st_dev, st_ino)` cross-check, so a
junction, a `subst` drive, a hard link, a trailing separator and a difference of letter case are
all recognised as the same folder. Refused: identical destinations, either nested in the other,
either inside the review folder, the review folder inside either, and the protected runtime
directories. It is checked **as the operator types** and **again at Confirm** — the folder that was
checked and the folder that is written must be the same one. The gallery stays fully usable while
the folders are being corrected; only sorting is withheld.

**5 — MP3 output** (libmp3lame, 192 kbps CBR), beside the unchanged WAV PCM-16/48 kHz default and
FLAC. `libmp3lame` is verified in the installed portable FFmpeg **before** anything is written, so
a missing encoder refuses in words instead of producing a folder of unplayable files. Correct
`.mp3` naming, mono/stereo preserved by omission, codec/format/bitrate recorded in the manifest,
and MP3 already accepted by Audio Layers' voice input. The UI is **blunt about the trade**: MP3 is
a lossy re-encode *including from an MP3 source*, because the silences are found by decoding the
audio and there is no stream-copy path across an arbitrary cut point. The advantage is smaller
files, not better audio.

*Measured on the portable build* (five clips from a 48 kHz mono source, all three input cases —
WAV in, MP3 in and a video file in — each writing 5 of 5 clips): `libmp3lame` present, output
`mp3 / 48000 Hz / 1ch / 192 kbps`, **mono preserved**, and per-clip duration drift of
**+0.000 s** at millisecond resolution against the planned segment. MP3 came to **26.2 %** of the
WAV size (653,148 → 171,297 bytes), FLAC to 18.8 %. The "about a quarter" figure in the UI is that
mono measurement; a stereo source is nearer an eighth, and an earlier draft of this note said
"an eighth" without qualifying it, which was wrong for the mono case the cutter is normally used
for.

**Known R7.2 limitations.** Decisions still live in the page until Confirm, so a reload loses them
— the Clips Preview's durable journal is still deliberately not duplicated for audio. Paging reuses
the file list captured at Scan, so a file added to the folder mid-review appears only after the
next Scan (a sort re-enumerates automatically). The sweep signature is a **change detector, not a
credential**: it prevents a stale confirmation from applying to a different batch, and the server
re-derives the whole plan and re-validates both folders before moving a byte regardless. MP3 clip
boundaries are frame-quantised to 1152 samples with the delay and padding recorded in the
Xing/LAME header — close, and **not** sample-exact, which is why WAV remains the default. The two
Comfort Mix limitations above are untouched.

### R7.3 — Voice clips that exceed the music duration · **MERGED AND DEPLOYED (PR #79, main `eb3839cb`)**

Branch `feat/fun-audio-overflow-r7-3`, cut from `main` at `d98fb55a`. **Modes 1–3 are merged and
deployed.** **Mode 4 — Repeat Music to Fit — is MERGED AND DEPLOYED as roadmap item 7a** (PR #119, merge
commit `0a8f832f`), on **evidence-based owner approval rather than an attended playtest.**
See §7a below and [`.claude/rules/auto-repeat.md`](.claude/rules/auto-repeat.md); the three modes
below are byte-for-byte unchanged by it, because `audio_mix.py` was not modified at all.

**The owner personally tested Strict / Skip / Trim and accepted them**, and it has since been
merged as PR #79 and deployed. It has had no independent review.

Raised while testing R7.2: Audio Layers **failed the whole render** when the voice clips it was
given could not all be placed before the music ended — the owner hit
`Voice 24 (17.9s) has no legal placement after 187.6s` on real material and lost an otherwise
finished music video to clip 24 of 30. That refusal is the safe default and remains available; it
is no longer the only answer.

The Audio Layers setting **"When voice clips do not fit"** (`gr.Radio`, Audio Mix → Audio Layers),
with four modes:

1. **Strict / Error** — the historical behaviour. Refuse the render and name the clip, its duration
   and the cursor position, exactly as today. **This stays available and stays the thing an
   operator can choose.**
2. **Skip clips that cannot fit** — place what fits, skip the rest, report which.
3. **Trim the final usable clip at the music end, then skip the rest** — the only mode that
   deliberately shortens a clip, so it must say so per clip rather than in aggregate.
4. **Repeat Music to Fit** — extend the music instead of dropping speech. **Merged and deployed as item
   7a** (`0a8f832f`): the smallest count in 1…30 that places every clip in full, chosen by the
   real planner. It is the one mode whose consequence is outside Audio Layers — the video gets
   longer — so it disables the manual repetition slider while it is selected, without destroying
   the operator's own value.

**The decision is a placement question, not an arithmetic one, and that is the part worth getting
right.** Whether a clip fits is not `sum(durations) <= music_duration`: placement already walks the
beat grid, honours **Minimum Gap**, respects **Avoid Drops** over the whole clip interval (not just
its start), and looks ahead at most `PLACEMENT_LOOKAHEAD_SECONDS` for a preferred section start. A
clip can therefore fail to fit with minutes of music left, and a naive duration sum would report
the opposite. The mode must be evaluated against the real planner, by the planner.

Acceptance goals, and what the implementation actually did about each:

- every mode **always reports clips used, trimmed and skipped**, by name — **met**.
  `AudioMixPlan.overflow_summary_line()` is unconditional (`N supplied, N used in full, N trimmed,
  N skipped. Music length: MM:SS.`) and `report_lines()` lists every skipped and trimmed **filename
  with its reason**. One formatter, in the pure module; `gui.py` reformats nothing, and a test
  asserts the GUI does not contain the phrases itself;
- **no silent truncation and no silent dropping**, in any mode — **met**. A trimmed row is marked
  `[TRIMMED: 23.0s of 25.0s played]`, and `VoicePlacement` carries `source_duration` beside the
  played `duration`;
- Strict remains selectable and remains the **default** — **met**. `DEFAULT_OVERFLOW_POLICY =
  "strict"`, appended last on `AudioMixConfig` so every pre-existing positional and keyword
  construction is unchanged, and any unrecognised value **resolves to strict** rather than to
  something permissive;
- the placement rules above are unchanged — **met structurally**, not merely by test: the
  whole-clip search and the bounded anchor preference are the untouched V1 code, so all three modes
  place an everything-fits selection identically, with identical duck envelopes;
- deterministic and seedless — **met**. No RNG was added and the planner still reads nothing but
  its config.

Three implementation facts worth recording, because each one is a place a future change goes wrong
quietly:

1. **A skip does not advance the cursor.** The cursor is the end of the last *placed* clip plus the
   gap; a clip that was never placed has no end. Advancing it would mean a 17.9 s clip that did not
   fit also pushed the 3 s clip behind it out of the song — the opposite of the point. This is why
   mode 2 can place a later, shorter clip at the exact instant the long one was refused.
2. **The planned number is only half of Trim.** `atrim=end=<played>` is emitted on the trimmed
   voice *input*, before its `volume`/`adelay`, and on no other voice input — so Strict still
   produces the byte-identical legacy filtergraph. Shortening only the plan would have left the
   duck envelope correct while the untrimmed file talked over it to the end of the song.
3. **A trim is only *observable* when `Avoid drops` bounds the room.** When the **music end** is the
   bound, the master's own `apad` + `atrim=end=<music>` already cut an overrunning voice, so a
   trimmed mix and an untrimmed one are acoustically equivalent. The decisive real-FFmpeg test
   therefore bounds the room with a `drop` span and asserts voice-level silence after the planned
   end, with a control proving the same file *would* have kept talking. A test bounded by the music
   end would have passed whether or not the `atrim` was ever emitted.

**One behaviour not in the original plan, added deliberately: zero placed clips stays fatal.**
"Some clips did not fit" is now survivable; "**none** of them fit" is not. A plan with no
placements out of a non-empty selection would mix a master byte-identical to the music and then
report "Audio Layers" as though something had happened, so `build_mixed_master` raises an
`AudioMixPlanError` naming the count, the music length and what the operator can change. The
classification is unchanged — `SHARED_FATAL` — and `voice_overflow` joins the exact set of
batch-frozen fields the placement-feasibility guard re-derives from source on every run.

#### R7.3.1 — voice clips now really do play in filename order

The R7.3 browser playtest surfaced a **pre-existing** defect in the feature's own input: a selection
named `01_a 02_b 03_long 04_c 05_long` actually played **`04_c 05_long 01_a 03_long 02_b`**.

`order_voice_paths` delegated to `input_manager.order_key`, which sorts the **whole** normalised
path. That is correct for a folder scan — every file shares a parent, so path order *is* filename
order — and wrong for the browser picker the help text is attached to, because Gradio stores each
uploaded file under its own randomly-named temporary directory and that random component dominated
the sort.

It mattered more once R7.3 existed than it had before: **the play order decides which clip
overflows**, and therefore which clip `skip` drops and which one `trim` shortens. An operator
numbering their files could neither predict nor control what they lost.

Voice now sorts with its own `audio_mix.voice_order_key` — `(filename case-folded, path case-folded,
path)`. `input_manager.order_key` is **unchanged**: it still orders video sources and the Smart Mix
SFX pools, where whole-path ordering is the documented and wanted behaviour. Two rules because the
two inputs genuinely differ, and a test asserts the two keys **disagree** on shuffled parents so the
fix cannot be proven by a vacuous assertion. Separators are normalised to `/` before the basename is
taken (Windows, forward-slash and mixed paths all split correctly on any host), the original string
is what gets returned, duplicate basenames keep both entries ordered by full path, and no selected
file can be lost in the sort — `prepare_voice_inputs` still re-checks the count.

**`voice_overflow` is threaded into the Variant Lab batch path as well as the single render**, which
R7.1's two Comfort Mix controls were not. It is placement configuration, so the batch freezes it
from its own submitted arguments exactly as it freezes `voice_avoid_drops`; no `AudioRecipe` field
resolves it and Variant Lab must never vary it (it is a sixth zero-writer Audio Layers widget).

### Stage-5 Cancel — Cancel actually stops video analysis · **MERGED AND DEPLOYED (PR #80, main `b90c265f`)**

Branch `feat/fun-stage5-cancel-shared-cache`, stacked on `feat/fun-audio-overflow-r7-3`. Both PRs
are in: **PR #79** (R7.3 voice overflow, main `eb3839cb`) and **PR #80** (this plus the Shared
Analysis Cache, main `b90c265f`), and `b90c265f` is the deployed production head.

Raised by a real owner incident, not by code review: an entire video library was selected by
accident in a fresh playtest with no warm cache, Stage 5 began, Cancel was pressed — and Stage 5
kept working for **about an hour**. That was the documented design. C3-R1A's `BOUNDARY_ONLY_CANCEL`
deliberately kept the cancellation token out of `video_analysis.py`, on the argument that one
Stage-5 call can hold GPU minutes and killing it mid-inference abandons a model process and
discards paid-for work. The incident showed that argument points at *stopping it properly*, not at
not stopping it.

Cancellation is now observed at every boundary that costs real time:

| where | what it costs to reach the next one |
|---|---|
| before the cache scan | nothing — an already-landed Stop never starts the work |
| the cache-identity phase | one source's bounded fingerprint read (H2/D0 measured ~100–116 s cold over 1,815 sources, so this is not free) |
| the record scan, and between sources | one record lookup / one source |
| the FFmpeg scene pass | it decodes the **whole** file, and is stopped mid-child |
| frame decode | 32 target frames |
| window scoring | 16 windows |
| the Qwen worker wait | one 0.2 s poll — and the worker's own `llama-server` grandchild goes with it |

**Measured on real media in an isolated playtest** (48 cold synthetic sources, one app root):
`0.0160 s` when the Stop landed inside frame decode, `0.0370 s` between sources on the serial path,
`0.4511 s` on the 7-worker parallel path (the time for the in-flight workers to reach their next
boundary and the pool to drain), and `0.2040 s` during a deliberately slow stand-in Qwen worker.

Three properties make it safe rather than merely responsive, and all three are tested:

- **Completed work survives and is reused.** A cancelled cold run kept 16 of 48 records; the next
  run reported exactly 16 cache hits, analysed the other 32, and the survivors were byte-identical.
  Cancellation deletes nothing — there is no delete path in it at all.
- **Nothing incomplete becomes durable.** `_cache_entry_is_complete` is unchanged and is still the
  only completion rule; a source interrupted mid-analysis is simply never written.
- **No render begins.** `RenderCancelled` is an ordinary `Exception`, so Stage 5's own broad
  handler would have caught it, reported "video analysis failed" and continued into Stage 6 on
  **fallback sampling** — a video built from random clips for someone who had just pressed Cancel.
  A typed clause ahead of every such handler stops that; a pipeline-level test asserts Stage 6 is
  never entered and that no fallback warning is emitted.

The Qwen worker **process** is still completely cancellation-free, and that is the surviving half
of `BOUNDARY_ONLY_CANCEL`: it writes persisted semantic records, so nothing session-scoped may
enter it, and it needs no token because the parent owns and stops the child.

**Honest limits.** A native decoder call cannot be interrupted once entered, so the claim is
"cancellation takes effect at the next frame, window or source boundary" — never "immediately".
Stages 1–3 stay uncancellable mid-stage on purpose (~15.7 s measured, process-locally cached).
Timeout behaviour is unchanged, orphan included.

### Shared Analysis Cache — one Stage-5 cache for every BeatSync version · **MERGED AND DEPLOYED (PR #80, main `b90c265f`)**

Same branch, same owner session. The cache directory was derived from the checkout's own root, so
every playtest tree started cold while production held thousands of records.

**It was never a migration problem.** Stage-5 identity is
`contract | version | abspath | size | mtime_ns | fingerprint | backend | qwen-config`, and the
directory is not one of those components — so a record written by one installation was always
lookupable by another under the identical filename. Only its *location* was installation-specific.
`CACHE_CONTRACT_VERSION` and `ANALYSIS_VERSION` are untouched and **no record was invalidated**.

Settings → **Video analysis cache**: a folder with the existing native Browse, a switch, a Check
button reporting the resolved location and what is in it, Save, the reuse limitations stated
plainly, and a one-time **Import existing cache**.

The setting lives at `%LOCALAPPDATA%\BeatSync\shared-config.json` — **outside every checkout**,
which is the whole feature. A path in `state/preferences.json` would leave the next playtest blind,
which is the problem rather than the fix.

**Measured across two app roots sharing one folder:** the first analysed 8 sources cold in
`3.243 s` and wrote 8 records to the shared folder; a *different* app root, in a fresh process that
discovered the setting on its own, reported **8/8 cache hits and 0 sources analysed in `0.053 s`**.
Flipping the AI identity correctly produced 8 misses. With sharing off, each root used its own local
cache exactly as before. Clearing the three unrelated cache categories left the Stage-5 records
untouched.

**Import**, run against the real production cache: 2,086 current-generation records copied
(27.8 MB), 3,985 older-generation records correctly **not** copied (their filenames could never be
looked up again), 920 retained Qwen worker files skipped, 0 failures — and production came out
**byte-identical**, verified by a directory digest taken before and after. A second import copied 0
and reported 2,086 already present, byte-for-byte unchanged. A fresh app root then classified 41
real sources against the imported records as **41 prepared, 0 needing analysis**.

**Honest limits.** A moved or renamed video re-keys and is analysed again — path is part of
identity, by the existing contract. Most of the production cache's records point at source folders
that no longer exist on disk, so importing it helps only for material still at its original paths.
A configured-but-unreachable folder (an offline drive) falls back to the local cache and **says
so**, loudly, rather than starting a silent cold re-analysis. Clearing a shared cache costs every
installation on the machine, and the Cache Management panel now says that before it is done.

### R10 — Repeat Music 1×–30× · **MERGED AND DEPLOYED (PR #81, main `5cdbd8cc`)**

Branch `feat/fun-repeat-music-r10`, cut from `main` at `b90c265f`, head `4fe07315`, merged as
**PR #81** into `main` at **`5cdbd8ccd7c385ad8bafbaf657f048779a574df7`** (tree `a62a0aaf…`) and
deployed to the production checkout on the same revision. Every bullet this section planned is
implemented, and **the owner personally rendered 2× and 3× against a real 2,476-video library,
watched the results and accepted the visual and musical outcome.** The go-live smoke test passed
on the served Gradio config plus a short 2× NVENC render that planned 200 frames and published
200. **Still not independently reviewed.**

**🔁 Repeat Music** is a `gr.Slider` (1–30, step 1, default 1) directly below the Audio File
control, with a live read-out beneath it — `00:20 × 5 = 01:40 of finished video.` — that warns
about the length and the temporary disk space once the output passes fifteen minutes.

What was planned, and what it actually does:

- **1× is the legacy render, structurally.** Every statement the feature adds to
  `_process_video_impl` sits behind a repeat guard, so at 1× neither new module is even resolved —
  a test walks the real AST and asserts it. Verified against a pristine `b90c265f` clone running the
  identical command: **identical decoded video (600 frames, one `framemd5` digest) and identical
  decoded audio (2.88 MB of PCM), and an empty `diff` over 83 normalised pipeline-fact lines.** The
  *container* hash differs, and a same-code control proves why: Matroska writes a random SegmentUID,
  so two runs of pristine `main` differ from each other too.
- **2×–30× repeats the song sequentially and the video extends with it.** Measured: 2× / 3× / 5×
  produce exactly 1200 / 1800 / 3000 frames and 40.000000 / 60.000000 / 100.000000 s at 30 fps;
  30× of a 4 s fixture produces 3600 frames and 120.000000 s. Exactly `repeat ×` the 1× figures.
- **The repetitions are sample-identical, with no boundary gap.** The 3× output's audio split at the
  cycle boundaries gives three byte-identical PCM runs (`892a2370…`), so each repetition is the
  complete song at its original speed and pitch — the master is one decode to `pcm_s24le`/48 kHz
  stream-copied `N` times, never a `-stream_loop` of a compressed input, and the produced duration
  is verified against `N × cycle` before the render continues.
- **Later cycles get newly planned shots.** Measured on the real planner over a 3× timeline: cycle 1
  differs from cycle 0 in 10 of 11 cuts, cycle 2 in 11 of 11, 21 distinct candidate moments across
  34 cuts. The musical cut positions repeat; the edit does not. With a one-candidate library the
  cycles *are* identical, and a test pins that too — the variety comes from the library, not from
  randomness.
- **Frame-lock is unchanged and holds across cycles.** The repeat is part of one timeline:
  `build_frame_aligned_cut_timeline` quantises the extended absolute positions once, exactly as
  before, and there is no concatenation of separately locked renders.
- **Stages 1–5 run once at every repeat count.** The analysis is extended arithmetically — each
  cycle's beats, sections and beat-synchronous series re-stamped at `k × cycle` — so a 30× render
  costs one beat grid, one feature pass, one section pass, one cut selection and one Stage-5
  library. Peak working set measured at **482.3 MB at 30× against 475.3 MB at 1×**.
- **The repeat count cannot reach Stage-5 identity**, and not merely by policy: it does not exist as
  a value in the render body until *after* Stage 5 has returned. `CACHE_CONTRACT_VERSION` and
  `ANALYSIS_VERSION` are untouched and no cache payload gained a field.
- **Audio Layers and Smart Mix are planned against the extended timeline.** Measured at 5×: five
  6 s voice clips placed at 1.3 / 10.7 / 20.0 / 30.7 / 40.0 s — three of them past the first
  repetition — none skipped, none trimmed, with Comfort Mix and five SFX spread over all 100 s.
- **Progress and cancellation use the existing mechanisms.** Two `stage 6 / music_repeat` STATE
  events report the preparation, and Stage 6 then counts against the whole timeline
  (`Rendering 331 frame-locked cuts` at 30×). Cancel works during the audio preparation (verified:
  the partial master, the decoded cycle and the list file are all discarded) and during clip
  extraction (verified in the browser at 29 / 331 — nothing published).
- **The Variant Lab batch honours it**, frozen once from the click like the audio file and the
  encoder, never from a recipe: both candidates of a 2× batch rendered 1200 frames / 40.000000 s
  with different visual content.
- **`--repeat-music` gives the headless CLI parity**, with the same no-`type=` discipline the six
  creative flags use. It refuses to combine with `-s`/`-e`, because trimming the analysis window and
  repeating it have two incompatible readings and neither was asked for.

**Two pre-existing defects were found while measuring this, and both are now fixed on this branch —
in the extractor and frame-lock contract they belong to, not in R10's feature code.** Neither was
caused by Repeat Music; a longer timeline simply meets both conditions more often.

- **A clip flush against the end of its source lost its last frame.** `start=28.84s`, `dur=1.16s`
  on a 30.00 s source yielded 28 frames instead of 29 at 25 fps, and 34 instead of 35 at 30 fps —
  **identically on pristine `main`** — which is how a 3× 720p25 render came out 1499 frames instead
  of 1500. The cause was accurate `-ss` snapping the window start *forward* by up to one source
  frame: invisible mid-file, unrecoverable at EOF. Fixed at `c0d64cbe`. A segment that asks for N
  output frames now produces N or fails clearly: the extractor reads FFmpeg's own written-frame
  count and takes at most **one** corrected re-seek anchored on the source's end. No frame is ever
  repeated or padded where a real one can be decoded.
- **The timeline could end one frame PAST the audio, and `-shortest` discarded the overhang.**
  `end_frame` rounds, so music that is not a whole number of output frames planned up to half a
  frame beyond its own audio — and final assembly's `-shortest` threw that away: **one** frame on a
  stream without B-frames, **two** on an NVENC stream, which is the UI default. That is exactly why
  the owner's accepted 3× render planned **20,852** frames and published **20,850**, ending 63.7 ms
  before its own music. Extraction was *not* at fault — the same NVENC render on frame-aligned music
  published 500 of 500. Fixed at `005951c8` in two parts: the builder steps the end back one frame
  only when it would overrun, and the plan's own length reaches the mux as an output-side `-t`.
  `-shortest` is deliberately **kept**, because it still covers an audio file shorter than the plan.
  1× stays frame-checksum for frame-checksum identical to the accepted baseline, with the audio PCM
  digest unchanged.

**Known observation, not a feature project: a ~36 ms audio/video end gap at 720p30.** The frame
count is exact there (1801 of 1801) and 25 fps is exact end-to-end. At 30 fps the assembled
segments' MP4 timestamp deltas are not uniformly 512 ticks, so the concatenation's container
duration lands ~8 ms below `frames / fps`, `-t` stops governing and the `-shortest` audio undercut
reappears. Dropping `-shortest` measures −8.3 ms and is **an owner decision, deliberately not
taken** — and nudging `-t` below the plan is specifically wrong, because it discards the last frame
whenever the concatenation *is* exact, which is the original defect. The contract for both fixes is
in [`.claude/rules/pipeline-core.md`](.claude/rules/pipeline-core.md).

**That resolver now exists and is deployed: Auto Repeat to Fit Voice Layers (item 7a below),
merged as `0a8f832f`.** It
chooses the smallest repeat count up to 30 that makes the voice selection placeable, decided by
**actual placement feasibility** rather than by summing durations — the correction R7.3 records
above. R7.3's mode 4 is therefore offered, and R10's own two modules were **not** changed by it
beyond `music_repeater.py` being split into `prepare_cycle` / `repeat_prepared_cycle`, which
automatic mode needs because it has to measure one cycle *before* it can choose how many to make.
`build_repeated_music` is unchanged in every observable respect. Full contract:
[`.claude/rules/auto-repeat.md`](.claude/rules/auto-repeat.md).

### R11 — Raw Cutter → "Review these clips" · **MERGED AND DEPLOYED**

**Shipped 2026-11-01** — PR #85, merge commit `5e8a60138eae1372990af256851022d4eaa15745`, parents
`d5bc160f` + candidate head `198e6e9e`. The merge commit's tree equals the approved candidate tree
`2cd2d1a0` exactly, which is what proves the merge admitted nothing beyond what was reviewed.
Deployed to the production install fast-forward-only, and **accepted in a production GUI smoke test**:
7 normal-workflow properties and 10 F-1 regression properties all passed, with zero JS errors against
a console oracle proven by an injected canary first.

The decisive acceptance measurement was taken by *defeating* the client-side guard on purpose: the
`disabled` attribute was stripped off Confirm in the DOM and the button fired anyway. The server
answered *"Nothing has been scanned on this page."*, the retired folder stayed byte-identical and
both destinations stayed empty. A greyed-out button proves nothing; only a forced request proves the
server is the boundary. Its counterpart was measured too — retiring the *page* did not destroy the
*decisions*, and re-scanning the retired folder returned its kept mark intact.

The two subsections below are kept as the historical record: first the plan as it was written, then
what implementation actually changed about it, then the finding independent review caught. All of it
has shipped.

#### The plan, as written before implementation

The workflow the owner wants is one line: **cut video → finish → review the exported clips → keep or
discard.** At the time this was written, the last arrow was the operator's own navigation.

**A related feature already exists, and this is not a second one.** `cut_open_library_btn` →
`_on_cut_open_in_library` (label `LABEL_CUT_OPEN_LIBRARY`) already selects Media Library → Video
Review, fills in the Video Review folder box, turns **Include subfolders** on, and deliberately
scans nothing — the operator presses Scan Folder when they are ready. **Do not plan a duplicate
feature, a second review engine, a new top-level tab or another folder selector.** What is missing
is the handoff *from a finished job*, and it is four small things:

1. **Offer it when a job finishes.** After Single Video or Folder Batch completes with exported
   clips, **"Review these clips"** should be clearly offered as the next step. The button exists
   today but sits beside the cutter controls, equally available before the first cut and after the
   tenth — honest, and silent about the job that just ran.
2. **Hand over the job's exact output directory, not the parent folder.** The button reads the
   `cut_output` widget, which is the parent folder, because the Raw Cutter keeps no run-directory
   state the way the Audio Cutter's `audio_run_dir_state` does. The directories themselves already
   exist inside the handlers: a single-video run has `run_directory` from
   `cutter_export.prepare_run_directory`, and a batch has `batch_directory` plus one
   `cutter_export.prepare_item_directory` per source. The work is carrying one of them *out* of the
   handler, which means touching the Cut handler's return signature — several suites pin it
   positionally. That is the real cost of this item, and the reason it is small rather than free.
3. **Recursion follows the shape of the job.** A batch writes one subfolder per source, so Include
   subfolders stays on; a single-video run writes its clips directly into one folder and does not
   need it.
4. **Clear the handoff when a new cut begins**, so a newer failed or cancelled job can never present
   the previous run's directory as its own result.

Unchanged, and deliberately so:

- **Scan Folder stays the operator's action.** Nothing expensive starts by itself. Walking a clip
  library is exactly the cost `_on_cut_open_in_library` already refuses to pay unasked, and this
  item must not start paying it.
- **Nothing is moved, deleted, sorted or overwritten.** The handoff fills in a folder box. Keep /
  discard remains R5's read-only review plus the separately reviewed transfer work, and nothing here
  grants that any new authority.
- **A partial or cancelled job may offer the button only if clips actually reached disk**, with
  wording that says what really happened. On those paths `written` is the truth, not the plan.

Reuse the existing handler, the existing button and the existing Video Review widgets. The change is
*which* directory arrives and *when* it is offered — not a new review surface.

#### What shipped, and the three things implementation changed about the plan above

All four items are implemented, on the existing button and the existing handler. The record is a
pure fork module, `beatsync_fork/cut_handoff.py`, holding a plain dict of primitives in a new
session-scoped `cut_handoff_state`:

```
{'directory': str, 'recursive': bool, 'clips': int, 'mode': 'single'|'batch', 'outcome': str}
```

**1. The published-clip gate is a property of the record, not a check each terminal path makes.**
`cut_handoff.build()` answers `None` unless the job both named a directory *and* published at
least one clip, so "never offer an empty folder" cannot be forgotten by one of the eight emitting
paths — and `read()` re-applies the same gate to a record coming back out of session state, which
is untrusted input on the way in. Measured on the real handler: a run whose every clip failed
creates its run directory and still offers nothing.

**2. The clip count had to come from two different places, and neither is the plan.** A single run
counts its own validated `on_complete` results (`done`, or `written` on a cancellation, where the
exception discards `export_segments`' return value). A batch could not count anything locally —
the wrapper never sees per-source results — so `publish()` now carries `clips` from the fold it
already computes, `summarise(items, total).clips_written`. Both are published clips by
construction; `plan.count` is reachable from neither, and a test asserts it stays that way.

**3. The button also had to become *unavailable*, which the plan did not say.** Item 1 asks for the
action to be "clearly offered"; a button that is equally clickable before the first cut cannot do
that, so `cut_open_library_btn` ships `interactive=False` and is written by both handlers together
with the state. That is why each handler gained **two** outputs rather than one, inserted between
the payload and the three button states — the button set is the tail of every emitted expression,
so anything appended after it would misalign all three updates on every frame. `_on_cut_run` went
5 → 7 outputs and `_on_cut_batch_run_ui` 6 → 8; `_on_cut_batch_run`, the reviewed batch core,
keeps its signature, its body and its 2-tuple arity.

Two smaller decisions worth recording because they are trades rather than details:

- **A crash does not discard clips already on disk.** `completed` and `run_directory` are bound
  *before* `_on_cut_run`'s `try`, so the failure path can honestly offer what was written — which
  is also why the R12 note there names `done`/`failed`/`encoder` as the unsafe names and not these
  two.
- **A lost manifest does not withhold review.** The clips exist either way, and refusing to show
  an operator their own footage because a record write failed is the wrong direction. The panel
  and the summary still report the lost record.

The handoff is **frozen when the job ends**: `cut_output` is no longer an input to the button at
all, so editing the output-folder box afterwards cannot redirect a finished job's review. Pressing
it performs exactly one filesystem call — `os.path.isdir`, a single `stat` — and a folder that has
since been moved or deleted is **reported**, never repaired and never silently replaced by its
parent.

#### F-1, found by independent review and fixed: handing over a new folder retires the old page

The plan above is about *which folder arrives*. It was silent about what happens to the review the
operator already had open, and the first implementation wrote only the folder box, the recursion
flag, the two tab selections and the report. Everything that makes a review page **actionable** is
derived from the server's per-owner page rather than from those widgets, so the grid, the counters,
Confirm and a sweep the operator had already armed all went on describing folder A after the button
had navigated to folder B. Measured on the candidate with real media: pressing Confirm sorted **A**
into the Media Library while every visible label said B, and pressing Proceed on a sweep armed on A
sent two of A's clips to Discarded.

**Clearing the gallery would not have been enough**, which is the part worth remembering.
`_on_clips_confirm` takes no folder and no page from the browser — it refuses only when
`_clips_view(owner)` is empty — so a greyed-out button is presentation, not a boundary; Refresh
repaints from that same view and would have republished A and re-enabled Confirm one click later;
and a scan of A still in flight could have published A as current *after* the handoff.

So the page itself is retired, through a new `ScanCoordinator.invalidate(owner)` — `begin()` plus
`discard()` collapsed into one locked step, so there is no interval in which a stale page is still
the newest. Confirm, Proceed and the decision endpoint then refuse because the page is gone, and
the seven appended outputs (5 → 12 on this one handler, all five original positions unchanged)
exist so the screen stops asserting something the server no longer holds. The empty state they
carry is the one Refresh already renders, so there is one notion of "no current page" rather than
two kept in step by hand.

Durable decisions are untouched — the coordinator holds pages, not decisions, so A's kept marks are
still there when A is scanned again — retirement is per-owner, so a second browser session keeps
its own page, and a **refused** handoff retires nothing: both refusal paths leave every review
output exactly as it was, because a mis-press must not cost an operator the page they were working
on. Scan Folder is still the operator's own deliberate action, and the handoff still performs
exactly one `os.path.isdir`.

### R12 — Raw Cutter Live Activity & Performance Panel · **MERGED AND DEPLOYED**

The complaint this answers is one sentence: when BeatSync spends several minutes analyzing or
cutting a video, the operator could see *that* something was happening, but not **how long** it had
been happening. R4-B already gave the Raw Cutter a truthful progress bar, named phases and per-clip
and per-source counts; what was missing was a continuously visible timing read-out, and it was
missing worst exactly where it mattered — inside one long blocking FFmpeg call that reports nothing
and therefore produces no new progress event for minutes at a time.

**A compact secondary panel sits directly below the existing progress bar, in both modes.** It is
rendered *inside* the same panel container, which is why it needed no new component, no new
`outputs` entry and no change to any handler's emitted arity — the three Raw Cutter handlers'
widths are pinned by `tests/test_raw_cutter_seam.py`, and a second component would have widened all
of them.

```
ACTIVITY & PERFORMANCE
Current phase   Detecting scenes
Status          ● Working
Elapsed         02:34
Phase elapsed   01:48
File            recording_001.mp4
Clip            8 / 24          (only when the handler knows it)
FFmpeg          ● Active
Encoder         NVENC H.264 (GPU)
Qwen            Not used in Raw Cutter
GPU usage       Unavailable
```

- **Both modes.** Single Video renders it from `_on_cut_analyze` and `_on_cut_run`; Folder Batch
  renders it from `_on_cut_batch_run_ui`, driven entirely by the sink `_on_cut_batch_run` already
  publishes. `_on_cut_batch_run` keeps its name, signature, body and every reviewed terminal path;
  the only line added inside it publishes the phase name for the record write, at the one point
  that already knows it is writing one.
- **Real phases, no invented ones.** Single Video: *Preparing / probing · Detecting scenes ·
  Planning clips · Cutting / encoding*, then *Completed · Partially completed · Cancelled ·
  Failed*. There is deliberately **no single-video Finalizing phase**: it was built, measured in
  the browser at **1 ms** — `eof` is queued from the export worker's own `finally`, so the thread
  is already leaving by then — and removed, because announcing it displaced the terminal panel's
  only useful phase figure (a finished job reported `Phase elapsed 00:00` for that millisecond
  instead of how long the cutting had taken). A phase label that replaces a measured figure with
  an unmeasurable one is the same defect as a percentage for an opaque phase. The batch's
  equivalent step **is** published, because the batch already emits a frame while it runs. Folder
  Batch: *Discovering files · Analyzing current source · Cutting
  current source · Writing manifest*, with *Source N / Total* as its own line, then the same
  terminal set plus *Did not run* — which is deliberately **not** spelled as a cancellation,
  because a refused batch stopped nothing. Each phase is announced *before* its blocking call, so
  the label on screen is the step actually running.
- **No percentage was added.** The bar above still owns the only honest fraction the cutter can
  produce (published clips over planned clips), and the panel adds no number that was not measured:
  no rate, no percentage for an opaque phase, and no prediction of when anything will finish.
- **Two timers, and the browser ticks them.** Total job elapsed and current-phase elapsed, updated
  about once a second by **one `setInterval` per page** (`CUT_ACTIVITY_JS`, installed with
  `fn=None`, so it registers no server call). It is **anchored, not incremented**: on the first
  panel carrying a token it records `Date.now() - elapsed` and then renders the difference, which
  is what stops a Gradio re-render restarting the count — a Gradio update replaces the element and
  loses any per-element state, so the anchor is keyed by token rather than by element. Both figures
  are also written as text server-side, so a panel is correct as of the moment it was emitted even
  with the script blocked. There is **no backend poll, no new endpoint and no background service**:
  `tests/test_raw_cutter_activity.py` pins that the script contains no `fetch`, `XMLHttpRequest`,
  `WebSocket`, `EventSource` or beacon of any kind.
- **The phase timer resets only on a real phase change**, and in the batch only when the *source*
  or the phase changes — probe, detection and planning collapse into one *Analyzing current source*
  phase, because they are one operation from the operator's side and three resets per file would
  make the figure useless on exactly the slow ones.
- **Terminal panels are frozen by the server**, not left to the browser to decide:
  `data-running="0"`, and the figures are written verbatim and never advanced. The phase timer is
  deliberately not restarted on the terminal label — what an operator wants from a finished job is
  how long its last real phase took.
- **An idle job shows no timer at all.** The idle panel is still empty, and a refusal — stale plan,
  no plan, nothing to export, a busy mutex — carries no activity panel: it performed no work, so
  there is nothing to time.
- **FFmpeg status is stated, never guessed.** It is reported from what each step really runs:
  FFprobe during the probe, FFmpeg during detection and export, idle during planning and the record
  write, and *unknown* before anything has started. A naive "a job is running" reading would have
  claimed Active for work that is entirely in Python.
- **Qwen is reported as `Not used in Raw Cutter`.** It is genuinely not part of this workflow, and a
  red *Offline* indicator would report a component the tool never asks for as a fault.
- **GPU utilisation and VRAM are reported as `Unavailable`, and the encoder is reported
  separately.** Nothing lightweight and already supported in this process can read them, and
  `gui.py` holds exactly **two** audited `subprocess.run` call sites, pinned by test — a repeated
  `nvidia-smi` poll would be a third, plus sampling cost, for a cosmetic percentage. So the panel
  says what is true. The encoder *is* known and is named (`NVENC H.264 (GPU)` / `libx264 (CPU)`,
  with any other FFmpeg encoder passed through under its own name).
- **Observational only.** Scene-detection thresholds, cut planning, FFmpeg encoding arguments,
  output filenames and directories, batch manifests, both cancellation behaviours, job admission
  and the render mutex are all untouched. **Analyze still never arms Cancel** — it installs no
  `CutterJob` and holds no mutex, so presenting Cancel as able to stop it would be a lie, and that
  asymmetry with Cut Video is preserved exactly.

The policy lives in `src/beatsync_fork/raw_cutter_activity.py`, which is pure and **clock-injected**
— it reads no clock, starts no child and touches no disk, so every timer rule is executed directly
on a bare interpreter rather than asserted about structurally. `gui.py` supplies the readings
(`time.perf_counter()`, monotonic, so a system clock change cannot make an elapsed figure jump) and
the facts.

**Measured in a real Chrome session** against the candidate on port 7895, driving the shipped UI:

| What | Measurement |
|---|---|
| **Scene detection, 24 min / 1080p / 4.47 GB source** | The server emitted **one** frame and then went silent for the whole 9.95 s pass: `data-job-ms` stayed at **28** throughout, while the displayed `Elapsed` advanced **00:00 → 00:08**. That gap is the entire reason the browser tick exists |
| Bar during that phase | `data-determinate="0"`, `data-pct="-1"` — indeterminate, no number invented |
| Cutting, 19 clips at 720p | timers **00:00 → 00:10**, `Clip 1 / 19 → 19 / 19`, FFmpeg `Active`, `Encoder NVENC H.264 (GPU)`, Cancel armed throughout and disarmed at the end |
| Terminal freeze | `data-running="0"` and the figure **unchanged across 11 further seconds** of sampling |
| Cancel during cutting (150-clip plan) | amber `stopping`, phase `Cancelled`, frozen at **00:06**, 4 of 150 clips kept, Cancel disarmed, FFmpeg `Idle` |
| Terminal failure (a file that is not a video) | phase `Failed`, `data-status="failed"`, frozen at 00:00, **Cut Video stays unavailable** |
| Folder Batch, 3 sources | `Source 1 / 3 → 2 / 3 → 3 / 3`, bar 0 → 33 → 67 → 100 %, phase timer reset per source (`data-phase-ms` back to 0 at each), terminal `Completed` frozen at **00:07** |
| Folder Batch, 2 slower sources | both `Analyzing current source` and `Cutting current source` observed per source, phase sequence incrementing 3 → 5 → 7 → 9; 29 of 29 clips exported, terminal frozen at **00:37** |
| Consecutive jobs | the second Analyze minted a new job identity and restarted from zero while the first stayed frozen at its own 00:09 |
| Refusals / idle | the "plan needs refreshing" panel carried **0** activity panels |

Two readings that look odd and are correct: a terminal panel can show `Phase elapsed 00:00`, because
the last real phase genuinely was instantaneous — *Planning clips* measured 6 ms after a 10 s
detection — and the total elapsed beside it is the number that matters. And the detection phase
shows `FFmpeg Active` while planning shows `Idle`, because planning is pure arithmetic.

### R13 — Video Review Transfer Working Overlay · **MERGED AND DEPLOYED — PR #86, main `c07d043a`, production GUI ACCEPTED on 2026-11-02**

Branch `feat/fun-video-review-working-overlay-r13` off `8a1c2ec4`, approved head `a9b0e5fc`. **Merged
with a normal two-parent merge commit (`8a1c2ec4` + `a9b0e5fc`), and the new main tree `151d0792`
equals the approved candidate tree exactly** — `git diff main candidate` empty, so no unreviewed
source entered `main`. The whole suite measured **9,416 passed / 9 skipped** on that approved
candidate. Production `runtime/digitalunion-main` fast-forwarded `5e8a6013 → c07d043a` from the
`digitalunion` remote, HEAD *and* tree verified equal to remote main, `install.ps1` not run, and the
installation returned to **STOPPED** after acceptance. Reviewed independently three times; **F-1 and
F-2 found and remediated, and F-6 — a vacuous test-evidence finding — corrected with four mutant
controls verified**. Three MINORs (M-1, M-2, M-3) remain accepted and documented.

**Accepted in a bounded production GUI smoke test** on the unmodified deployed build, against
isolated synthetic media only — the operator's real folders were never scanned or sorted. What was
observed: the Working overlay appearing before any file moved, with truthful counted progress and a
terminal **moved / skipped / failed / of total** report; a **duplicate Confirm refused server-side**
(four presses in one tick produced one sort plus a real refusal naming the batch's own progress);
the **existing two-step Proceed gate preserved**, moving nothing and writing no durable decision
before approval; **collision `SKIP` leaving the occupant byte-identical** and reporting a skip
distinct from a failure, with the operator's saved policy left untouched; and **R11 handoff
compatibility** — the finished job's own directory, no automatic scan, the previous page retired.
Most significantly, **F-2's cross-root conflict was reproduced live and refused with HTTP 409**: two
browser sessions over an ancestor and a descendant sharing eight durable identities, where a burst
of real decision requests during the parent's sort was refused rather than accepted-then-ignored.
Zero of the session's real endpoint calls returned 5xx, and the browser console oracle was
canary-proven at both the start and the end of the session.

Open and recorded, unchanged by the release: **no Cancel for a transfer**; the progress figure is
server-side text with **no independent browser tick**, so it is stale by up to one stride between
frames; and a clip reachable under two *different* durable identities is deliberately not detected
— **two hard links are two identities** — while path aliases do collapse to one key. The rare F-1
`DecisionInFlight` refusal **was not observed in a browser and is not claimed as such**; its window
is one journal append long and it remains covered by the deterministic tests.

**Independent review found one blocking MAJOR, F-1, and it has been corrected.** Criterion 2 —
"while working, duplicate sort submissions and classification changes are blocked for the active
batch" — was implemented by reading the guard's own *advisory* `busy()` and then committing, which
is check-then-act. A classification that passed the read before a transfer was admitted still
committed after it, was answered `ok: True`, was durable, and was ignored by the batch, with both
halves reporting success. The review's suggested fix — re-reading the decision snapshot after
admission — was tested against a probe carrying only that re-read and **did not close it**: a
commit suspended inside itself re-reads as unchanged. The correction is therefore two halves, a
decision claim (`TransferGuard.begin_decision`, sharing `begin`'s lock) *and* the post-admission
re-read, which together make the pair mutually exclusive rather than merely narrower.

**A second independent review of that correction confirmed the F-1 mechanism and found a further
MAJOR, F-2, now also corrected.** The mutual exclusion was decided on `(owner, root_key)`, and
neither asks which *clips*: two sessions that scanned an **ancestor and a descendant** of one tree
have two owner keys and two different root keys, and the same clip in both batches under the same
durable identity. Reproduced on the F-1 tree as `accepted=True durable=REJECTED landed=library`
under `✅ Sorted all 4 clip(s).` — a classification accepted and then ignored, by a route neither
rule could see. The fix adds **one more rule inside the same atomic decision**: the reservation
carries the page's bounded, frozen identity set, the decision claim carries the one identity it may
change, and `_conflicting_transfer` applies owner, then folder, then **identity overlap** — one
lock, one critical section, no second mutex and no second engine. It also closes two things the
owner/folder pair never excluded: two *transfers* over an overlapping batch, and a root `realpath`
cannot resolve. The same review found the 32-thread race test **vacuous** (its classifying workers
died on an uncaught `AttributeError`, so it passed against an implementation with no decision claim
at all) and two inaccurate test-evidence claims; all four findings are fixed. Details in
`CHANGELOG-FORK.md` and `.claude/rules/video-review-transfer.md`; three review MINORs (M-1, M-2,
M-3) remain accepted, documented and deliberately unchanged.

**A third independent review QUALIFIED both production mechanisms and found one further blocking
finding, F-6, in the F-3 remediation's own test evidence — now corrected.** No source defect was
established, and the F-6 fix changes no file under `src/`. The problem was that
`test_no_conflicting_claims_ever_overlap_in_time`, added to cover the invariant's *"none can start
until it is released"* half and documented as the proof of it, **established nothing**: it ticked
its two interval boundaries back to back, so every recorded span was a pair of adjacent integers
and the overlap predicate could not fire. Measured catch rate **0 of 40 against each of four
defective guards** — including one with no exclusion whatsoever, and the pre-F-1 shape whose twelve
classifying workers all died on an uncaught `AttributeError` while the test still passed, which is
F-3 recurring inside F-3's own fix. The replacement holds each claim open for a genuine interval
and places the conflicting attempt **inside** it by Event handshake rather than by sleeping, stamps
refusals into the same logical clock so a holder's span provably *encloses* the moment its conflict
was refused, captures every worker's exception, and asserts the worker census, the enclosure and
the release. It is backed by **four** standing not-vacuous proofs, one per defect direction, two of
which deliberately use different owners **and** different root keys so that rules 1 and 2 cannot
mask the identity and pending-decision rules they test. Measured after: **40 of 40 on all four
mutants**, each for its intended reason, **0 of 40 false positives** on the shipped guard, and
**0 failures in 40 consecutive runs** with unhandled-thread-exception warnings escalated to errors.

Pressing **Confirm** in Video Review started moving and sorting the selected clips with no
immediate visible acknowledgement, which had two bad consequences: a long transfer looked like a
dead button, and an impatient second click was a second submission.

**Collision handling is NOT part of this work, because it already ships.** `beatsync_fork/collision.py`
carries two policies — `SKIP` (`DEFAULT_POLICY`, the historical behaviour: report the collision and
move nothing) and `SUFFIX` (`clip.wav` → `clip_01.wav` → `clip_02.wav` …) — exposed at **Settings →
📄 When a destination filename already exists → *Rename automatically (clip_01, clip_02, …)***, and
**both Video Review and Audio Review already use it**. The owner does not care about exact
filenames, so automatically taking the next free suffix is an accepted answer. **Do not add a second
naming engine, a date-stamp scheme, or whole-file hashing to solve a filename collision.**

Acceptance criteria:

1. **Confirm and Proceed enter a visible Working state the moment a real sorting operation
   begins** — before the first file moves, not after the first response returns.
2. **While working, duplicate sort submissions and classification changes are blocked for the
   active batch.**
3. **The server enforces single-flight, and it is the authority.** Disabling HTML buttons is a
   courtesy that does not survive a second browser tab, a replayed event, or any caller that never
   saw the UI — exactly the reasoning `_RENDER_LOCK` already embodies for renders.
4. **Progress is shown, and the final counts are truthful** — *Moving 12 / 84 clips* derived from
   clips actually moved, never from a timer, then explicit **moved / skipped / failed** totals.
5. **The existing keep-only confirmation is preserved**, including the separate explicit approval
   before unmarked clips are moved to Discarded.
6. **The existing collision policy is retained and reused.** Under `SUFFIX`, a collision in either
   Kept or Discarded takes the next free filename. **Nothing is ever overwritten, deleted or
   silently lost** — `collision.py` already treats the no-replace rename itself as the authority
   rather than an `exists()` pre-check, and that property must not be weakened for convenience.
7. **Failure or partial success releases the UI and shows the clips that actually remain.** A
   failure must never leave the surface permanently disabled, and a retry must be safe.

**No new review engine and no new tab.** Reuse the Video Review surface that exists.

Consider the same pattern for Audio Review afterwards; the two surfaces already share the collision
policy, so the overlay is the natural next thing to share.

**Not implemented in the R12 pull request**, deliberately. It is a different surface with a
different risk profile — R12 only observes, while R13 touches the control states of a workflow that
moves files.

#### What shipped, and the three things implementation decided that the plan left open

All seven criteria are implemented, on the existing Confirm and Proceed buttons, the existing
review surface and the existing transfer. The operative contract is
`.claude/rules/video-review-transfer.md`.

**1. The handler had to become a generator, because a function cannot say "working" and then
work.** `_clips_confirm_frames` is what both buttons are wired to, and the frame shape is the
contract rather than an implementation choice: **every refusal and the sweep gate emit exactly
one frame**, byte-for-byte what the pre-R13 function returned, and a press that really sorts emits
`1 + N + 1`. Criterion 1 says the Working state must appear "before the first file moves, not after
the first response returns" — a single-return function can only do the second. `_on_clips_confirm`
is kept as the collected form that drains to the last frame, so a caller that does not need
progress is unaffected and seventeen existing assertions hold unchanged.

**2. The lock scope is a design decision, and the plan did not name one.** The authority is
`beatsync_fork/transfer_guard.py` — pure policy, one `threading.Lock`, no filesystem, no thread —
and the operation identity is written out: `(owner, generation, signature, root_key)`, of which
**`owner` and `root_key` are exclusive** and the other two are recorded. The owner rule is the
duplicate-press rule; the folder rule exists because two browser tabs have two owner keys and would
otherwise sort one folder at once, and it answers a separate code (`folder_in_progress`) because an
operator told "this page is already being sorted" about somebody else's session would go looking for
a press they never made. Admission is one locked **test-and-set**: `if not busy: start()` passes a
single-threaded test and fails the 24-thread one. `concurrency_limit=None` is unchanged and
load-bearing — a lane of 1 would leave the duplicate **queued** rather than refused, which is the
measured S2-A R3 trap and strictly worse.

**3. R13 had to decide what a finished transfer may publish, which the plan did not anticipate at
all.** A page can stop being current *while the sort runs* — a newer scan, or R11's
`ScanCoordinator.invalidate` from the Raw Cutter's "Review these clips". The moves are **not**
abandoned (the operator pressed Confirm on that page, and aborting mid-batch for an unrelated
navigation action would leave a partial sort for no reason), but re-enumerating the retired root
would hand the browser a page the server no longer holds — reinstating the exact defect R11 closed.
So the generation recorded at admission is read again at the end, and the two branches are the two
`_on_clips_scan` already has: still newest, publish the next batch; superseded, repaint the
**authoritative** page instead. That is the R5-P3 / F1 rule applied to a transfer, and it is why no
second notion of "the current page" was introduced.

Four smaller decisions worth recording because they are trades:

- **Progress is counted, never predicted.** `iter_sorted_clips` yields each `MoveOutcome` *after*
  its move has happened or been refused, so the numerator is recorded fact. `moved` and `done` are
  both shown rather than one standing in for the other — a skipped clip is done and was not moved —
  and the report closes on **moved / skipped / failed / of total**, with a deliberate refusal
  (`occupied`, `in_use`, `missing`, `changed`, `cross_volume`) kept apart from an unclassified
  failure. No rate, no percentage, no estimate, no time remaining, and `should_emit` **reads no
  clock**: a throttle driven by elapsed seconds would make the frame sequence depend on how fast
  the disk is, which is the unverifiable progress this feature replaces. `PROGRESS_FRAME_BUDGET`
  caps the frames at 50 and always emits the last outcome, so the closing figure is a measurement
  rather than a rounded stride.
- **Classification is refused on the server, not in the browser.** A transfer captures its snapshot
  before it moves anything, so a decision accepted afterwards would be honoured by the screen and
  ignored by the batch — the operator would watch a clip they just marked Keep land in Discarded.
  `_clips_decide` refuses `transfer_in_progress` through the existing `refuse(...)` helper, so
  nothing is appended and no revision moves, and it checks **both** reasons because the second tab
  never saw a greyed-out tile. It is a window, not a latch.
- **The Working frame leaves the grid and the counts alone.** The operator is watching the batch
  being sorted; blanking the page they pressed Confirm on would hide it mid-flight. The grid stays
  clickable, and that is safe precisely *because* the server refuses the classification — a disabled
  tile is presentation, and presentation is never the boundary here. `_clips_working_frame` is the
  fifth **disable-only** mover of the Confirm button and the enabler set is unchanged.
- **One transfer engine.** `sort_decided_clips` is now `list(iter_sorted_clips(...))` with its
  signature and return type untouched; `move_decided_clip` and `collision.py` are not modified at
  all. Single-flight is also what makes the named collision hazard unreachable — a second
  concurrent run of one batch could otherwise take the next free suffix and leave `clip0000_01.mp4`
  beside `clip0000.mp4`.

**64 new tests** — 21 executing the admission rule on a bare interpreter (including 24 real threads
at a barrier, proving exactly one press is admitted) and 43 driving the real `ast`-extracted handler
frame by frame against a real filesystem: Working-before-the-first-move checked against the disk,
every intermediate numerator checked against how many files had actually gone, a duplicate press
started from inside the first press's progress loop, two browser sessions on one folder, a replayed
event, a classification refused mid-sort with the durable record proven untouched, an exception
injected into the second of three moves, an abandoned generator, and the R11 retirement and
newer-scan cases. Full suite **9349 passed, 9 skipped**.

**Measured in a real Chrome session** against the candidate on port 7899, driving the shipped UI
with a `MutationObserver` recording every frame as it arrived. The console error monitor was proven
with an injected canary *before* any zero-error claim:

| What | Measurement |
|---|---|
| 8 clips, all kept | **11 frames**: the Working frame first (`Nothing has moved yet`, Confirm disabled) then `Moving 1/8 … 8/8`, then `✅ Sorted all 8 clip(s).` / `Moved 8 · skipped 0 · failed 0 · of 8.` Whole sort **111 ms** |
| Working before the first move | asserted *in the browser*, from the frame text, and on disk — nothing had left the source folder when it arrived |
| **Three Confirm presses in one tick**, the `disabled` attribute stripped between each | **four** server refusals — *"Nothing was started: this page is already being sorted (0 of 300 clip(s) done)"* — and **one** sort. Gradio delivered every press; `concurrency_limit=None` is why they reached the handler instead of queueing |
| What reached the disk from those three presses | exactly **300** of 300, **0** in Discarded, **0** suffixed duplicates, 2,700 still in the source |
| Progress budget, 300 clips | **49** progress frames at a stride of **6** — `ceil(300/50)` — ending on `Moving 300 / 300`, i.e. the last outcome, not a rounded stride |
| JS errors | **zero**, against a canary-proven monitor |
| Server exceptions | **none** across the whole session, apart from Gradio correctly refusing an out-of-range page size the test itself typed |

One honest limitation of that session: a same-volume `os.rename` of small files is **fast** — 300
clips in **956 ms**, and the page maximum is 500 — so a browser cannot hold a sort open for long on
an SSD, and the duplicate presses had to be fired in the same tick rather than mid-sort. The
mid-sort cases (a classification refused while a batch runs, the R11 retirement, an injected
exception, an abandoned generator) are therefore measured in the suite, which drives the generator
frame by frame and schedules them deterministically rather than racing a 3 ms-per-clip loop.

**Two things recorded as open rather than claimed closed.** There is **no Cancel for a transfer**:
abandoning the Gradio event does stop the loop and release the slot, but that is a dropped frame and
not a cancel anybody pressed, and it must not be described as one. And the progress figure is
server-side text with no browser tick, so between two emitted frames the number on screen is stale
by up to one stride — never wrong, but not advancing either.

### R14 — Media Library Refresh & Maintenance · **PLANNED**

The goal is that the owner can maintain large collections of reviewed clips without repeatedly
repairing names and cache problems by hand.

**As with R13's collisions, the mechanism largely exists and must be extended rather than
duplicated.** `beatsync_fork/cache_admin.py` already inspects and clears this application's caches,
and it already has the hard-won safety properties this item needs: it **discovers nothing** (every
root is handed in by `gui._cache_categories()`), it proves every path inside its root with
`realpath` + `commonpath` rather than a string prefix, it prunes reparse points from `os.walk`
(which otherwise descends an NTFS junction), it **reports and keeps** a file an active job holds
open, it prunes only *empty* directories with `os.rmdir` and contains no `shutil.rmtree`, and its
`expensive` flag already separates the Stage-5 analysis cache from a poster that costs one frame
grab.

#### R14-A — Refresh & Inspect · **READ-ONLY**

A maintenance action under Media Library that inspects the configured library folder, and
optionally the Discarded folder, and reports: total media files; duplicate filenames and likely
destination collisions; cache records whose source is present; records referencing missing paths;
records on inaccessible or disconnected drives; the current Stage-5 cache location and its reusable
record count; and the estimated reclaimable space.

Three constraints decide whether that report is honest:

- **`os.path.exists() == False` is not proof that a file was deleted.** A disconnected network or
  removable drive answers identically. *Missing file* and *unreachable root* must be **separate
  verdicts**, decided by testing the root's reachability first, with an explicit **unknown** when
  neither can be established. An unresolved verdict is a reason to keep, never to clean.
- **The cheap direction is the record's own payload.** A record stores
  `"video_file": os.path.abspath(video_file)` and the reader already validates it against the
  expected path, so classifying records by source state needs no re-derivation. Record *filenames*
  are hashes (`{8 hex}_{24 hex}.json`) and carry no path at all.
- **Scope to verified library roots.** Never sweep the whole shared Stage-5 cache or unrelated
  source libraries: that folder is read by several installations, so a judgement formed from one
  library's point of view is wrong for every other — including the production install nobody is
  currently looking at.

#### R14-B — Optional Cleanup · **only after an explicit confirmation**

> **S1 delivered (2026-11-11): the read-only preview, and nothing that acts on it.** The Media
> Library inventory gained a second default-off tick that gathers source-state evidence for
> `SCOPE_IN` records only and hands it to A5, which already knew how to join it. So the first
> bullet below is now **partly** satisfied and partly, deliberately, not: the operator gets a
> truthful per-record source state and A5's own confirmed-missing figure, but **no byte total** —
> A5 withholds one at that exactness and S1 invents nothing to replace it. Everything that would
> *act* on the preview remains unbuilt, which is the intended order. See `CHANGELOG-FORK.md`
> (2026-11-11) for the four safety properties and for what S1 explicitly does not claim.

> **S2 delivered (2026-11-11): the figure is now checkable.** The owner's first real run — 5,741
> media files, 122,334,222,752 bytes, the record pass stopping on its 2,000-record ceiling —
> reported *"at least 50 records with confirmed-missing source paths"*, which is believable and
> impossible to verify. S2 prints up to **twenty** of those paths in the same read-out:
> deduplicated into distinct paths, ordered by path so a repeat run shows the same ones, labelled
> a bounded sample, and admitted only by A1's own `confirmed_missing` — so nothing out of scope,
> unknown, provisional, access-denied, unreachable or unresolved can appear. It is **display
> only**: no new classification, no new filesystem call, no second record read, no new widget, no
> raised ceiling, and A5's report block is byte-identical with the sample removed. It counts
> **paths** where A5 counts **records**, and says so. The first bullet below is therefore still
> only partly satisfied — there is still **no byte total**, by A5's own exactness rule — and
> everything that would *act* on the preview is still unbuilt.

> **S3 delivered (2026-11-30): the byte total exists, and it is a measurement.** Both notes above
> end on the same gap — *"still no byte total"* — and S3 closes it. A **candidate** is a RECORD
> whose source A1 confirmed missing, and the preview reports how many and how many bytes, each as
> an A5 `Figure` carrying its own exactness. Nothing was weakened to get there: the admission test
> is axis D's own, handed out at its single `_finalised_confirmed` site, so the preview cannot
> contain a record D did not count.
>
> One requirement was genuinely new. A record may be measured and then replaced, so a candidate
> must still be **byte-for-byte the record that was measured** — and rung 4, which answers exactly
> that, re-opens every file to do it. S3 therefore carries A3's already-computed
> `(size, inode, device)` gate identity out on `CacheRecord`, and the panel re-observes it with
> **one `lstat` per record and no second payload read**. A record that changed, or that could not
> be re-observed, is set aside with its reason and makes both figures a floor.
>
> **No scan ceiling was raised.** `max_reported_names = 100` was measured to be the binding
> constraint on exactness and was deliberately left alone: `test_d2` pins every panel bound at or
> below A3's own default of 200, and widening the detail list would also silently widen what the
> source pass probes. Large caches are served instead by a bounded **continuation** inside the
> existing reader — `read_records(resume_after=...)` with `RecordInventory.last_examined`, which
> re-lists but re-reads nothing. The continuation primitive and its tests ship here; **driving it
> from the panel across passes does not**, so on a library past the detail cap the preview is an
> explicitly labelled FLOOR rather than a total. That is the honest state, not an oversight.
>
> Also recorded: because the detail list is capped at 100, S1's own `F3_SOURCE_MAX_RECORDS = 2 000`
> has never been reachable from this panel. Still display-only — no delete, clean, quarantine or
> rename control exists, and none was added.

> **S4 delivered (2026-11-30): it works on a library too large for one pass, and the result has a
> summary.** S3 ended on two admissions — the panel did not drive its own continuation, so past
> the detail cap the preview was a labelled floor; and a pass read up to 2 000 records while
> keeping 100 details, so 1 900 records were read and then discarded before their source state
> could be assessed. S4 closes both, and found that the continuation it was going to drive was
> **broken**.
>
> **The cursor lost records.** `last_examined` was assigned when an entry was *seen*, before the
> `max_records` and `max_total_bytes` breaks, so a window that stopped on either advanced its
> cursor past an entry it had never consumed — and the next window began after it, so the record
> appeared in no window at all. Measured before any edit, by joining windows and comparing their
> union against the folder: 6 records at `max_records=2` lost records 3 and 6. The cursor now
> commits **on completion, never on sight**, and an entry too large for a whole fresh budget is
> classified and passed so the continuation cannot stall on it either.
>
> **The window IS the detail list**, which is what makes coverage honest rather than wider: every
> record a window reads is retained exactly long enough to be assessed, then released. Memory is
> bounded by the window, coverage by the window ceiling, and neither by the display cap — which
> was **again not raised**. `F3_CACHE_MAX_REPORTED_NAMES` is still 100.
>
> Measured on a synthetic **15 000-record** cache with candidates planted on the window
> boundaries: **75 windows, 15 000 records assessed, 303 of 303 candidates found, 15 000 payload
> opens — exactly 1.000 per record and none opened twice — in 12.6 s**, inside its own 180 s
> ceiling. A real 12.6 s inspection must not look frozen, so progress now reaches the box
> **window by window** (75 frames), with elapsed time, through generator frames. A worker thread
> was tried first and `test_i4` refused it — `threading` is banned from this call graph because
> the guard's whole claim is that this read-out is not a render. The ban was right.
>
> **A name cursor is not a filesystem snapshot**, and three things follow. The listing size is
> compared between the first and last window; the cache folder's own `(size, inode, device)` is
> re-observed between windows, so a repointed junction stops the inspection rather than resuming a
> name into a different directory; and a joined figure is `EXACT` only when every window was
> exact, the last exhausted its listing, the listing was stable and the folder identity held.
>
> **A correction to the S3 note above.** S3 said a candidate must still be *"byte-for-byte the
> record that was measured"*. It never was: the comparison is `(size, inode, device)` against one
> fresh `lstat` — **stat identity, not a content hash**. It catches a replaced record, because
> `os.replace` moves the inode, but an in-place rewrite of identical length is invisible to it.
> The panel's own wording said the same thing and has been corrected; the S3 paragraph is left as
> written, because it is the record of what S3 claimed.
>
> **And a measured conservatism, kept deliberately.** All 15 000 records are assessed exactly
> once, so the candidate count is in fact complete — yet the published figure is still a labelled
> **floor**, because a window that stops on its record ceiling *recognises* the entry it could not
> consume and A5 demotes any figure whose population contains a recognised-but-unparsed record.
> Per window that is correct; across the join it is pessimistic. Undoing it would mean inferring
> *which* record was reconciled between two windows from counts alone, so it stays: a floor with
> its reason printed, never a total derived from a guess. For the same reason the summed
> `records_recognised` is never published — it reads 15 074 on a 15 000-record folder, which is an
> impossible count — and `records_assessed` is the stated population.
>
> The compact summary sits above the detailed report and is rendered by A5, which owns every
> number here; the panel supplies labels and computes nothing. A percentage appears **only** while
> its denominator describes the same population it is counting, and disappears the moment the
> listing changes size. An overlapping inspection publishes nothing, through the existing
> newest-wins token rather than a second coordinator. Still display-only: no delete, clean,
> quarantine or rename control exists, and none was added.

> **RELEASED 2026-11-30 — S3 + S4 + S4 final acceptance merged as `e506763f` and installed.** What
> shipped is the **read-only preview and nothing that acts on it**. There is still no delete,
> clean, quarantine, rename or migration control anywhere in this surface, so every bullet below
> remains unbuilt and R14-B is **not** complete — only its measurement half is.
>
> The integration review of the committed S4 candidate found four more defects, each reproduced on
> that exact tree before being corrected. They are worth recording because three of them were
> *reporting* faults, which is the category this surface exists to avoid:
>
> * **the second default-off tick gated the DISPLAY, not the WORK.** The windowed inspection never
>   received `inspect_sources`, so it probed source state and re-observed record identity on every
>   window regardless. Measured with records ticked and sources **not** ticked: one source-verdict
>   pass, one identity pass, one real directory listing of the operator's library folder, and a
>   summary publishing `confirmed-missing candidate: 3 records (exact)` from evidence nobody asked
>   for. Now zero of each; the candidate axis reports **NOT ASSESSED**, never a zero;
> * **the progress line divided one population and printed another** — `records_assessed` as the
>   numerator of a percentage computed from `entries_examined / entries_listed`, measured as
>   `7 of 14 entries (93%)` where 7/14 is 50%. And `entries_examined` cannot be summed across a
>   continuation, because the commit-on-completion cursor correctly re-examines the entry a ceiling
>   interrupted: 17 for a 14-entry folder. A3 now reports `entries_consumed`, a strict prefix of
>   the sorted listing — measured exact at three different ceilings on an 18-entry folder (18 each
>   time, against 23, 18 and 29 examined);
> * **enumeration completeness and figure exactness were one sentence and are now two.** A pass
>   that walked the folder to its very end was labelled `INCOMPLETE` whenever a figure was merely a
>   floor — and a multi-window join is a floor by construction;
> * **the summary and the candidate block derived one total two ways**, so a withheld summary
>   figure could sit directly above `candidate records: 2` presented as a whole-inspection total.
>   Both now read the same A5 `Figure`, computed once. A withheld figure withholds the names, and a
>   cache folder that lost its identity withdraws them;
> * and the newest-inspection latch was **process-global**, so a press in one browser session left
>   an unrelated session's page on a progress frame that never resolved — its result silently
>   stranded rather than overwritten, which is worse than the overwrite the latch exists to
>   prevent. It is keyed per session now.
>
> **Accepted limitations, by explicit owner authorisation, not to be reopened in this release:**
> multi-window candidate figures remain **lower bounds**; **same-cardinality listing changes are
> not comprehensively detected** (no snapshot engine was introduced — every multi-window join is
> already a floor, which is what covers it); **stat identity is not a content hash**; the bounded
> session latch **can fail open after eviction** above 64 tracked sessions, deliberately, because
> stranding a waiting operator is the worse failure; **active shared-cache record inspection
> remains outside this release**; the **last-completed-analysis cache-location fact remains
> undelivered**; the browser progress-frame count is **78**, not the 79 the acceptance report
> states — all 78 printed fractions agree with their rounded percentages; the partial screenshot
> depicts an **in-progress** inspection, with terminal incomplete-result behaviour covered by
> regression tests instead; and **no attended owner playtest was performed**.
>
> Owner approval was **evidence-based**. See `CHANGELOG-FORK.md` (2026-11-30, Released) for the
> merge identities and the full accepted-evidence list.

> **R14 SHARED-CACHE INSPECTION — FINAL BOUNDED CORRECTIONS, RELEASED 2026-12-01** (merged as
> `c34b361f`, installed, owner approval EVIDENCE-BASED with no attended playtest). Two narrow edge cases
> in R2's correction, both reproduced on the committed R2 tree before anything was edited. A
> measured zero now requires that **someone asked**: the predicate read A3's inspection roots and
> scope counts, neither of which is a statement that the source box was ticked, so a pass
> forbidden to look still published `0 records (exact)` beside its own "not inspected — tick BOTH
> boxes" sentence. The probe itself never ran, so the breach was in the figure rather than the
> filesystem. And a **classified subset is not proof about the whole consumed population**: A3
> counts scope only for parsed payloads, so malformed, non-object, unreadable, oversized and
> not-read records were invisible to every scope condition — the population must now account for
> itself from A3's parse ledger. The first attempt at that check used `records_recognised` and
> **rebuilt the R2 defect**, because a window recognises the record past its ceiling to detect the
> ceiling; `test_v4` is the permanent guard. Both R2 results re-verified unchanged (39 candidates /
> 8 152 bytes, and the 120-record foreign control's truthful exact zero). Panel copy that promised
> a local-only record pass is now scope-neutral, wording only, with the widget set and both
> default-off values pinned from `create_ui`'s AST. Still read-only, still no maintenance action,
> so every bullet below remains unbuilt.
>
> **R14 SHARED-CACHE INSPECTION R2 — RELEASED 2026-12-01 as part of `c34b361f`.** V1's scope
> selection worked; reporting a shared cache did not. A window holding only records from another
> library was treated as an unresolved in-scope assessment, so one such window withheld the whole
> joined figure — measured as `not assessed` over a folder where 39 candidates and 8 152 bytes
> were in fact established. R2 corrects the distinction **in A5**, where it belongs: a positively
> established EMPTY eligible population is a measured zero, proven from A3's own scope counts and
> never from an explanatory string, while every other reason for an absent verdict still
> withholds. The summary now reports the whole inspection's scope population rather than the last
> window's; a configured shared folder that is a junction onto the local cache is refused; and
> the read-out no longer states a resolved location and then calls the same fact NOT INSPECTED.
> Still read-only, still no maintenance action, so every bullet below remains unbuilt.
>
> **R14 SHARED-CACHE INSPECTION V1 — RELEASED 2026-12-01 as part of `c34b361f`.** The previous preview
> inspected one folder: this installation's own `input/video_analysis_cache`. The owner actively
> uses shared analysis storage, so that read-out described a folder their normal workflow barely
> writes to. This increment adds an **explicitly selected** second scope and nothing else — still
> read-only, still no delete/clean/quarantine/rename/migrate control anywhere, so every bullet
> below remains unbuilt.
>
> **It does not sweep anything.** The prohibition above on sweeping unrelated shared-cache
> libraries is unchanged and is honoured by construction: one inspection reads one explicitly
> named folder, bounded by the same S4 windowed continuation, scoped to the one library root the
> operator typed. A record belonging to another library is OUT OF SCOPE — never "obsolete" — and
> its source is never listed or stat'ed, because A3 decides scope against the roots A1 positively
> observed and the source pass only ever probes in-scope records.
>
> **The hard part was refusing to fall back.** `resolve_cache_location` is deliberately total: it
> always returns a usable path, falling back to the local folder on every failure. That is right
> for an analysis and wrong for a report — the fallback is a real directory full of real records
> that are simply not the shared cache. Six distinct failures (sharing off, unconfigured,
> unavailable, a fallback, a configured folder that is the local one, a resolved folder that is
> not the configured one) each refuse with their own reason and read nothing. Selecting a scope is
> also **not** enumerating it: with the shared cache selected and both opt-ins unticked, zero
> directories are listed and zero records opened, measured at the filesystem.
>
> **Still not claimed:** where the last completed or running analysis actually wrote. The new
> scope block answers the neighbouring question — the folder a NEW analysis would select right
> now — and only on the shared scope; the local scope still reports that fact NOT INSPECTED and
> still opens no settings file at all.
>
> See `CHANGELOG-FORK.md` (2026-11-30, Unreleased) and
> `.claude/rules/library-maintenance-preview.md`.

- **Dry-run preview first**, stating the exact file count and the bytes that would be reclaimed.
- **Preserve unrelated Qwen model and cache variants.** A record keyed by a different backend or
  config token is not obsolete; it belongs to another configuration.
- **Never delete cache for a temporarily offline drive**, and never delete original media.
- **Prefer reversible quarantine for the first implementation** — which is also what this
  repository's housekeeping policy already requires wherever deletion safety is not established.
- **Respect active analysis and render jobs**: `cache_admin` already reports and keeps a file that
  is held open, and the render mutex already exists to be asked.

#### R14-C — Optional Rename / Canonicalize · **only if the owner asks for it**

Prefer a lightweight unique naming convention; the existing `clip_01` / `clip_02` suffix is
sufficient for ordinary collisions. **Do not rename thousands of valid files to make their names
prettier.**

**The cache cost of a rename is real, and it is measured against the code rather than assumed:**

```
_video_signature  = CACHE_CONTRACT_VERSION + ANALYSIS_VERSION + ABSOLUTE PATH
                    + st_size + st_mtime_ns + bounded fingerprint
                    + backend token + Qwen config token
candidate id      = f"{_hash_text(os.path.abspath(video_file), 10)}_{index:05d}_{start_ms:08d}"
record payload    = {"video_file": os.path.abspath(video_file), ...}   # validated by the reader
```

So a filesystem rename invalidates the lookup **three times over**: the signature, every candidate
id inside the payload, and the payload's own stored `video_file`. The absolute path is in identity
**on purpose** — identity is *location + content*, so a moved file re-keys — and that contract must
not be changed for cosmetic naming.

A safe re-key is nevertheless conceivable, and cheaply, because the content evidence already
exists: `_bounded_fingerprint` is BLAKE2b-128 over the size plus at most **3 MiB** (head, middle and
tail windows), **not** a whole-file hash. An exact, verified old-path → new-path move could be
proven by requiring `st_size`, `st_mtime_ns` and that fingerprint to match, then rewriting the
payload's `video_file` and **every** candidate id and each reference that points at one.

If that migration is ever built: **only migrate when content identity and every required piece of
metadata can be proven correct — never fabricate a cache entry**; **if safe migration cannot be
demonstrated, preserve the old entry** and report plainly that the renamed file needs re-analysis,
because a stale hit is far worse than a cache miss; and **do not change the global Stage-5 identity
contract** — `CACHE_CONTRACT_VERSION` and `ANALYSIS_VERSION` stay untouched, since this is a record
migration and not a contract change.

**Known limitation, stated rather than designed around:** that payload rewrite is the real cost of
R14-C and it has not been prototyped. Until it is, the honest shape of R14-C is *rename the files
and report that their cached analysis no longer applies* — correct, but expensive on a large
library, and a reason to keep using `SUFFIX` on new collisions rather than normalising names that
already work.

### R15 — Audio Cutter V2: Folder Batch and one Audio Review · **ACCEPTED ROADMAP SCOPE · R15-C MERGED AND INSTALLED (owner acceptance pending), R15-B MERGED AND INSTALLED as `16241b68` (evidence-based owner approval, no attended playtest), R15-A CANCELLED BY OWNER**

Owner-requested additions (2026-11-03), **accepted into the roadmap by the owner on 2026-11-12**.
Accepting the scope settles *what the product is meant to become*; it is **not** an authorisation to
implement it. **No implementation, merge, deployment or priority promotion is authorised by this
entry** — each stage below is implemented only under its own separately scoped, separately approved
task. **R15-C has since been implemented under such tasks, merged (PRs #103, #104, #105) and
installed into the production checkout; owner acceptance is still pending. R15-B has since been
implemented under its own approved task (2026-11-29), hardened across two further rounds — **R2**
closed two reproduced job-ownership and admission defects, **R3** closed one more that R2 itself
introduced — and **merged as `16241b68` and installed**, on **evidence-based owner approval with no
attended playtest** (see the R15-B entry).** The preferred sequence R15-C → R15-B was followed.

**R15-A is CANCELLED BY OWNER (2026-11-27) and removed from the active roadmap** — see the short
historical record below. Processing multiple audio streams independently from a single video is no
longer a planned requirement. **This is a scope reduction, not a removal of existing functionality:
nothing in the shipped Audio Cutter changed.**

The current Audio Cutter (R7.2) already accepts *a single video file* when FFprobe finds audio, as
well as standalone audio files. It analyses and exports only the **first** audio stream:
`audio_cutter.build_probe_command` uses `-select_streams a:0`, while `build_extract_command` uses
`-map 0:a:0`. That single-stream behaviour is now the **intended, final** behaviour rather than an
interim limitation, and it is what R15-B composes over.

#### R15-C — One place to review exported audio · **MERGED AND INSTALLED — NOT YET OWNER-TESTED**

> **Status, 2026-11-13.** Merged as PR #103, then PR #104 (F-3/F-4) and PR #105 (F-5), and
> **installed** into the production checkout. The header above previously read
> "IN REVIEW — NOT MERGED, NOT DEPLOYED", which was true when it was written and was left behind by
> the merge; it is corrected here rather than quietly dropped. **Owner acceptance is still
> outstanding** — nothing below claims the operator has used the new workflow.
>
> **A third lifecycle hole, F-5, was found in F-3's own fence and is closed (2026-11-13).** The
> page turn was fenced on the owner epoch, and the epoch cannot fence a turn: a turn reads it
> *after* the handoff that retired its page, so the comparison matched and the stale page came back
> live. Measured on merged main `cd2449ed` in four orderings, **two with no threading at all** —
> `Next` and `Previous` each republished the folder the operator had left as a live page with
> servable tiles while the box named the new one, and a Confirm on it moved 1 and 2 real files
> respectively. A fifth ordering, suspended between the fence and the mint, was already safe via the
> epoch, which is exactly why the hole survived review. Closed by `new_session(expected_page=…)`,
> compared in the same locked step that mints: a publication that *replaces* a page is admitted only
> while the page it replaces is still live. Scan and the post-sort re-scan stay epoch-only — the
> re-scan's source page is claimed by design a moment earlier. 26 new tests, **19 failing against
> `cd2449ed`**, with all six positive controls byte-identical across both trees.
>
> **Earlier status, 2026-11-12, preserved for the record.** Written on branch
> `feat/r15c-one-audio-review-surface` and published as a
> **draft** pull request. What existed at that point: the duplicated
> surface is removed, the handoff carries the existing `cut_handoff` record so a cut that wrote
> nothing offers nothing, and a successful handoff retires Audio Review's stale page. 65 assertions,
> of which **43 fail or error against the pristine parent** `892b9607`; the 14 that pass there are
> the preservation controls, which is what makes them controls. The whole suite is green.
>
> **Independently reviewed, and two MAJOR findings were reproduced and fixed.** The first
> retirement was a `gr.State` repaint rather than a revocation, so a Confirm or Proceed already in
> flight still sorted the folder the operator had navigated away from — three clips measured
> leaving a retired folder under a terminal frame reading `✅ Sorted all 3 clip(s).` (F-1) — and the
> retired page stayed fetchable over the media route (F-2). Both are closed by revoking the owner's
> registry session through the existing `revoke_owner` and gating the shared confirm core on a
> registry liveness read, with a positive control proving an ordinary Confirm still sorts.
>
> **Two further lifecycle races were then reproduced and closed (2026-11-13).** A liveness *read*
> could not gate the sort, so a handoff landing between the read and the first rename still moved
> the clips (F-4); and a *scan* that finished after a handoff republished the old folder as a
> **live page with tiles**, and a Confirm on it moved all three files (F-3) — the earlier note
> calling that "presentation only" was **wrong** and is corrected in `CHANGELOG-FORK.md`. Closed by
> **claiming** the page (`ClipRegistry.claim_page`, one locked test-and-set) instead of reading it,
> and by a per-owner **page epoch** compared inside the same lock that mints a session. No new
> coordinator, lock or thread; a served-page smoke confirmed the retired page's media route going
> `206 → 403`, a normal scan afterwards still working, and cross-owner isolation across two real
> browser sessions.
> Verified by offline seam tests, by executing the real handoff chain, and by **building the whole
> Blocks tree against the real pinned Gradio 6.19.0** — 513 components against the pristine parent's
> 546, with every removed `elem_id` absent and every kept one present. That is a construction test,
> **not** a served-page smoke test: no served GUI smoke test had been performed *at that date*, and
> the limitation was recorded rather than papered over. **It has since been performed** — see the
> F-3/F-4 paragraph above, which supersedes this sentence. See `CHANGELOG-FORK.md` for what is and is
> not claimed, including the one capability deliberately given up (the tile label showing where in
> the recording a clip came from, which the folder-based surface cannot know and which the plan table
> and manifest still record).

Remove the duplicated **Exported clips** review/Keep/Discard gallery from Audio Cutter. Keep the
cut plan, output report, manifest and exact finished run directory. Move the existing **Open results
in Media Library** action beside the cut result, and route to **Media Library → Audio Review** with
that specific run folder filled in. The handoff already exists (`gui._on_audio_open_in_library`);
**reuse it** rather than building another review surface. Navigating does **not** scan, classify,
move or delete anything: the operator still presses **Scan Folder** and confirms any sorting there.
Retire stale review-page authority when changing folders, as in R11's handoff safety lesson. Keep
Audio Review independently usable after a restart; its Keep/Discard/quarantine, no-overwrite,
two-step unmarked sweep and destination validation remain the one canonical workflow. Remove
only the redundant Cutter UI and related bindings after proving no orphaned session, component,
gallery or classification callbacks remain.

#### R15-A — All audio tracks from an audio-bearing video · **CANCELLED BY OWNER — REMOVED FROM ACTIVE ROADMAP**

> **Cancelled by the owner on 2026-11-27.** Processing multiple audio streams independently from a
> single video is **no longer a planned requirement**. R15-A is not an active target and not a
> deferred one: it has no place in any priority list, implementation sequence or dependency chain,
> and nothing may cite it as a prerequisite.
>
> **Nothing was removed from the product.** R15-A was never implemented, so cancelling it changes
> no behaviour, no file and no test. The Audio Cutter keeps every capability it has today,
> including accepting a single audio-bearing video file and cutting its **first** audio stream.
>
> **The cancelled scope is recorded here, once, so it is not reintroduced by accident:** enumerate
> every audio stream of a video through FFprobe, keep each stream's identity/index and
> language/name metadata, then analyse silence and cut **each track independently** with the R7
> settings and output formats; per-track collision-safe names and manifests; no whole-video
> re-encode; no mixing, transcription or overwriting of originals; and the silence-detection stream
> and the cut-output stream always the same explicitly selected stream.
>
> Reviving it would be a **new owner decision and a new roadmap entry**, not a resumption of this
> one. Do not implement any part of the paragraph above under another item's authorisation — in
> particular not under R15-B, which is now explicitly independent of it.
>
> **One historical reference is deliberately left alone.** `CHANGELOG-FORK.md`'s dated
> **2026-11-12** R15-C entry says *"R15-A … and R15-B … are not started"*. That was true on the day
> it was written and it is a record of a past state, so it is **not** rewritten here; this entry is
> the later decision that supersedes it. Do not "correct" dated changelog entries to match a
> current roadmap.

#### R15-B — Audio Cutter Folder Batch (audio **and** video) · **MERGED AND INSTALLED as `16241b68` · owner approval is EVIDENCE-BASED, not an attended playtest · INDEPENDENT OF R15-A**

> **Release, 2026-11-29.** PR #118 (head `65e0c138`) merged into `main` as the two-parent merge
> commit **`16241b68`** and installed into the production checkout. The merged tree is `b76b7906`,
> **byte-for-byte the tree the acceptance run tested**. Authoritative record:
> `CHANGELOG-FORK.md`, *Released — 2026-11-29*.
>
> **The owner did NOT personally perform an attended playtest.** Approval
> (`OWNER_EVIDENCE_REVIEW_APPROVED_MERGE_INSTALL`) rests on a delegated GUI acceptance run — 22
> PASS, 0 FAIL, 4 NOT VERIFIED (all human-only), 1627 tests green, 897 clips decoded across 11 real
> batches, a real cancellation that kept its published clips, a refused competing request, and the
> recursive Audio Review handoff. Do not record this as manual owner testing.
>
> **Accepted limitations, carried rather than closed**, with a further development cycle for them
> explicitly declined: the native Windows toast was never observed (Chrome permission deliberately
> not granted, so zero `Notification` objects were constructed — one truthful envelope per batch was
> measured instead); the native Browse… dialogs were not exercised; subjective listening quality was
> not assessed; no manual owner playtest was performed; the transient panel delivery-order residual
> remains; and **Count Files may retain an earlier scan result after the input folder changes** —
> presentation only, not a batch-execution defect.
>
> **Status as written, 2026-11-29.** Written on branch `feat/r15b-audio-cutter-folder-batch-v1` and
> published as a **draft** pull request. The lines below were true on the day they were written and
> are preserved as the dated record; the status they assert has been superseded by the release note
> above.
>
> **R2 hardening, 2026-11-29, on the same draft PR.** Two findings against the V1 candidate
> `36b6ae4c`, both **reproduced as observable behaviour before anything was changed**:
>
> * **F1 — the Cancel did not know which job it belonged to.** The handler took **no arguments** and
>   reached the process-global token, so a delayed press from a **finished** batch cancelled the
>   *next* one; a **second browser session** cancelled the owner's batch **and received the owner's
>   panel** — their source filename and counts — in its own page; and a **refused** competing Start
>   overwrote the running batch's panel facts with a zeroed clock and then **cleared them**, leaving
>   the owner's Cancel unable to render `Cancelling` at all. Closed with the invocation-identity
>   pattern this application already uses for renders: `_AUDIO_BATCH_JOB` holds
>   `(invocation_id, job)`, the id lives in that page's own `gr.State`, and every slot accessor is
>   identity-scoped. **A page that never ran a batch holds `''` and matches nothing, so cross-session
>   refusal is structural rather than a check.**
> * **F2 — slow preflight ran ahead of admission.** Both entry points validated *before* taking the
>   mutex, and that preflight holds an `-encoders` child, an FFprobe of the operator's file and a
>   **full recursive folder scan**. A competing press whose scan began during an active job and
>   finished after it released the lock was measured **acquiring it** — admitted as a delayed second
>   job that created a directory and published three clips. The non-blocking `acquire` is now first
>   in both modes; only pure widget resolution precedes it. Every refusal message and the validation
>   order are unchanged, and the batch body was not re-indented or re-ordered.
>
> A latent third went with them: `validated` now flips after `_audio_tools()`, where V1 could raise
> between installing the token and entering its `try` and **strand the mutex**, locking the operator
> out of both Audio Cutter modes until a restart.
>
> `tests/test_audio_batch_admission.py` is new (23 tests) and **19 were proved to fail on pristine
> `36b6ae4c`** before being relied on; the remaining four are preservation guards that correctly pass
> on both trees. Two positive controls come first — the owning session's Cancel still lands, reuses
> its token and renders its real elapsed figure, and an admitted batch still runs. **Still not
> merged, not installed and not owner-tested.** One residual is recorded rather than swept: a Cancel
> and the terminal frame are separate HTTP events, so their delivery order is not the server's to
> decide, and the render panel carries the same residual.
>
> **R3, 2026-11-29, on the same draft PR — one defect R2 itself introduced.** Found during the
> delegated GUI acceptance run. R2's refused press published `''` into the per-session invocation
> id, on the assumption that a refusal belongs to some other page. It does not: **a refusal is
> delivered to a session that may have its own batch running**, and a rapid double-press on Start
> was measured in a browser delivering the refusal's status line *and* its `not_run` panel into the
> session whose batch was live — **disarming that session's Cancel for a batch still running**,
> until the next running frame rewrote the id. One frame is ~1 s across many small sources, but the
> whole `detecting silence` pass on one large recording. Fixed with the correction
> `UX-RENDER-ACTIVITY R2/F1` had already made for `render_invocation_state`: a press holding no id
> yields `gr.skip()`, and only an admitted batch may clear the slot. Eight lines, two new pinned
> tests both proved to fail beforehand, no change to admission, cancellation or cutting.
>
> **What exists.** An explicit **Mode** radio on the existing Audio Cutter tab — Single File
> (default) or Folder Batch — with its own input folder, Include subfolders, Count Files, Start
> Folder Batch, Cancel Batch, a live activity panel and a batch result. **No new top-level tab**,
> and **no second set of cutting settings**: the threshold, minimum silence, padding, minimum clip
> length, format and soft-edges controls are the *same widgets* both modes read, and
> `BatchSettings.as_settings()` returns the exact dict shape `gui._audio_settings` produces for a
> single cut — pinned against that resolver's own `Return` node by test, so the two provably cannot
> be tuned differently. Switching modes writes **visibility only** and so can discard nothing.
>
> **It composes rather than duplicates.** The cut itself is `audio_cutter`, called unchanged per
> source. The cancellation token and stop exception are `raw_cutter_export.CutterJob` /
> `CutterCancelled`, imported. The storage classification and the one free-space measurement are
> `disk_guard` and `raw_cutter_export.measure_free_space`, imported. Discovery is
> `input_manager.scan_folder` (so the NTFS-junction safety this entry depended on — PR #88,
> `e6a7c0cd` — is used rather than re-derived). The checkpoint cadence and the Windows-safe path
> component come from `raw_cutter_batch`. The review handoff is **R15-C's, entirely**:
> `audio_handoff_state`, `audio_open_preview_btn` and `_on_audio_open_in_library` are untouched, and
> the batch simply writes a `MODE_BATCH` record — so there is no second review surface, no second
> button and no second source-discovery engine, exactly as this entry required.
>
> **R15-A stayed cancelled.** Each source contributes exactly one result from its **first** audio
> stream. There is no stream enumeration and no per-track naming or manifest dimension anywhere, and
> the claim is **measured** rather than asserted: an MKV whose first track is mono and whose second
> is stereo publishes a **1ch** clip into **one** folder with **one** manifest row, because channel
> layout is preserved by omission and the published channel count therefore *is* the answer to which
> stream was decoded.
>
> **A real stop, which is the one thing this entry demanded before calling a control Cancel.**
> `raw_cutter_export.detect_scenes` checks its token *before* a blocking `subprocess.run` and not
> during it; `audio_batch_export._run_cancellable` polls the token **while the child is alive** and
> terminates, escalates and **reaps** it. Measured on a real FFmpeg child: cancellation fired the
> instant the real detection child existed → `poll()` not `None` (reaped) and not `0` (terminated,
> not completed), nothing written, and the run over in well under the source's own decode time. Its
> stderr is drained by a thread, because `silencedetect` emits two lines per silence and a poll loop
> that left tens of kilobytes in the pipe would deadlock the child at the buffer limit — the hang
> that looks like a frozen application.
>
> **One real defect was found by the real-FFmpeg tier and could not have been found without it.**
> Clips are staged and validated before publication, and the first end-to-end run failed on **all
> five sources at once** with *"Error opening output files: Invalid argument"*: FFmpeg infers its
> muxer from the output extension, and a staging name ending in `.part` is not a format. The marker
> now sits *before* the extension (`.clip_part_001.a1b2c3.part.wav`) — which is the rule
> `raw_cutter.staging_filename` already records for video clips, for the identical reason. Reaching
> for an `-f` override instead was rejected: `build_extract_command` is shared with Single File and
> its argv must stay byte-identical there.
>
> **Admission is a new, NARROW mutex and deliberately not `_RENDER_LOCK`.** It serialises exactly
> what this scope asked for — Single File against Folder Batch — and nothing else. The Audio Cutter
> touches neither `input/processing` nor `output/` nor a render's sources, so joining the render
> mutex would have been the "globally serializing unrelated operations unnecessarily" the scope
> forbids, and would have forced a seventh holder onto a count pinned at six. All four registrations
> carry `concurrency_limit=None`: on the pinned `gradio==6.19.0` a shared lane of 1 holds a competing
> click **undelivered** and then runs it in full, so the mutex can only refuse an event the queue
> actually delivers.
>
> **Honest counts, including one the Raw Cutter batch had no need for.** A video with **no audio
> stream** is `skipped` with a stated reason — never `failed` — and "FFprobe failed" is told apart
> from "there is no audio stream" from the raw probe output, because `parse_probe().has_audio`
> answers `False` for both. `skipped` also joins `completed` / `no_clips` / `partial` on the
> "this went right" side of the one notification, so a folder of silent screen recordings is not
> announced as a failure of a batch that did exactly what it should.
>
> **Verified in three deliberately separate tiers** — 75 imported-code tests, 100 tests executing the
> real shipped `gui.py` and `audio_batch_export.py` bodies against a synthesised namespace (real
> staging, real no-replace rename, real `shutil.disk_usage`, real `scan_folder`, real manifest
> writes; only the FFmpeg children replaced), and 16 opt-in real-FFmpeg tests. The real tier
> measured **17 of 17 published clips fully decoding with clean stderr**, `pcm_s16le`/`s16` at
> 48 000 Hz throughout, stereo preserved from a stereo source, and a **0.0 ms** planned-versus-
> published segment duration. **No drive was filled**: the storage condition is injected at the
> module-level floor the between-clip gate resolves at call time.
>
> See `CHANGELOG-FORK.md` for what is and is not claimed, and `.claude/rules/audio-batch.md` for the
> operative contract.

Add an explicit Folder Batch mode analogous in operator workflow to Raw Cutter: choose an input
folder, optional recursive inclusion, output location and shared cutting settings.

**It reuses the existing Audio Cutter behaviour exactly, and adds no per-stream handling
(simplified 2026-11-27, when R15-A was cancelled).** Discover the **supported audio files and the
supported audio-bearing video files**, and for each one analyse and cut **the first audio stream**,
which is what the shipped Audio Cutter already does (`-select_streams a:0` / `-map 0:a:0`). **One
input, one result** — there is no per-track fan-out, no stream enumeration and no per-track naming
or manifest dimension. A video with no audio is reported and skipped; an unreadable or failing
input is reported without substituting another. **R15-B has no dependency on R15-A and must not
acquire one.**

Use deterministic, collision-safe per-file output folders or names, a batch manifest and honest
completed/skipped/failed counts. No silent overwrite, no automatic Keep/Discard or implicit review
scan. Respect progress, active-job/refusal and bounded-resource rules; do not create a second
review or source-discovery engine. This stage depends on the shared input scanner's **NTFS junction
safety fix, which has since been delivered** — PR #88 merged on 2026-11-03 (merge commit
`e6a7c0cd`), so the dependency is satisfied rather than outstanding, and this entry no longer gates
on a pending draft. Still required of R15-B itself: explicit safe roots and truthful
unreachable/incomplete cases. A real stop action is required before describing a control as Cancel.

**Preferred implementation sequence, not a change to the owner's current priority order:**
R15-C (simpler UI) → R15-B (batch composition). Two stages, since R15-A is cancelled. Implement,
review and release separately — one approved task per stage. Neither is part of R14-A media/cache
maintenance.

### R16 — Music Playlist Mode for Video Render · **V1 MERGED, INSTALLED, GUI SMOKE PASS AND OWNER ACCEPTED (PR #116, production release `ff3a5ba9`)**

> **Release status, 2026-11-28 — authoritative for R16.** V1, including its R2 final hardening
> pass, is **MERGED** (PR #116, head `271f6b43`, merged into `main` as the ordinary two-parent
> merge commit **`ff3a5ba9`**), **INSTALLED** as the current verified production release,
> **GUI SMOKE PASS**, and **OWNER ACCEPTED**.
>
> The owner completed the attended playtest on build `271f6b43` with **7 / 7 checks passing** —
> the native Windows **Add tracks** dialog, the playlist editing controls, Single Track mode,
> Playlist 1× rendering, Repeat Playlist 2× rendering, Source Input Gate preservation, and the
> empty-playlist refusal. Check 1 is the path no automation could exercise (an OS modal cannot be
> clicked by browser automation); every pre-release record named it as untested, and the owner's
> playtest closed it.
>
> The merged tree is **`961b6486`**, byte-for-byte the tree the owner tested. The production
> checkout `I:\GITHUB\BeatSync-Engine` was fast-forwarded on `runtime/digitalunion-main` from
> `13cdfa48` to `ff3a5ba9`, and the served build reports `ff3a5ba9` with no `(modified)` suffix.
> Preferences, saved folders, the collision policy, rendered outputs, the portable runtime and
> **both** analysis caches (14 151 local records, 11 798 shared) were verified unchanged across
> the install.
>
> The dated status blocks below are preserved as the historical record of what was true on their
> own dates, including the pre-merge "not merged, not installed" wording.

> **Status, 2026-11-28 — authoritative for R16.** V1 is **implemented** on
> `feat/r16-music-playlist-v1` over `13cdfa48`, with the whole suite green (11,845+ passing, 28
> skipped, 0 failing), 36/36 real-FFmpeg builder checks, four real renders including an NVENC one
> driven from a browser, and an isolated Gradio GUI smoke. It is **not merged, not installed and
> not owner-accepted** — a playtest is the next step. The scope block below is preserved as the
> accepted scope; what follows here records what was actually built and what was decided.
>
> **R2 final hardening, 2026-11-28.** A focused pass over the V1 candidate `f8d6aa0a` closed three
> preparation and resource-boundary gaps, each **reproduced against that candidate first** (13 of
> 13 reproduce there; 0 of 15 on the fixed tree): **F1** a failed, timed-out, cancelled or
> unexpectedly-faulted preparation left scratch — a partial WAV per path, and the master itself on
> the unexpected path; **F2** an unmeasurable WAV header silently downgraded verified geometry to
> an estimate, the render-admission freeze silently dropped malformed rows and truncated past the
> 200-track limit, and the identity validated by the preflight was not re-checked when the bytes
> were finally read; **F3** Repeat Playlist accounted for neither the repeated master's format
> ceiling nor the overlapping peak, so a 20-minute playlist at 30× wrote 10.4 GB past a 3.9 GB
> ceiling and failed only afterwards. No feature scope was added. `music_repeater.py` is untouched
> and Single Track and Repeat Music are unchanged.
>
> **The deferred question is settled: Repeat Playlist repeats the WHOLE ordered playlist, not each
> song.** The owner's recorded preference is now the implementation, and it is settled
> *structurally* rather than by a branch: the queued tracks become one soundtrack master **before**
> the analysis, so R10's "repeat whatever audio file you were handed" contract makes the complete
> playlist the cycle. Neither R10 module carries a playlist parameter, import or branch. Both
> readings are therefore **not** offered — per-song repeat is explicitly out of V1.
>
> **What V1 delivers:** a Music Source radio (Single Track is the default and is structurally the
> pre-R16 render); a read-only queue table with names, per-track lengths, a count and a truthful
> total; Add tracks via the native multi-select dialog (no uploads, no copies), Remove, Move Up,
> Move Down, Shuffle, Sort by Name and Clear; the repetition control renamed *Repeat Playlist* by
> a heading, with the resulting total shown; measured track boundaries in the render report; and
> validation of the **whole** selection before Stage 1, which fails loudly rather than ever
> rendering a shorter soundtrack.
>
> **Measured:** single-track output is frame-checksum **identical** to pristine `13cdfa48`
> (`cd9f9bad…`, 150 frames; audio PCM `b79826cc…`); a 3-track playlist published 450 frames
> against a frame-locked contract of 450 with A/V 0.0 ms apart; voice landed past the first track;
> 2× produced **A B C A B C**; a browser NVENC render published 551 of 551; and two Variant Lab
> candidates rendered byte-identical audio with different video. Full contract and every figure:
> `.claude/rules/music-playlist.md`.
>
> **Known limitations, measured and left open:** the L2 process-local post-Stage-3 cache always
> misses in playlist mode, because the soundtrack master is a fresh path per render — correct (it
> really is a new track) but a playlist re-render pays for Stages 1–3 again. And a 30×
> **single-track** render of a song longer than about 8¼ minutes still exceeds the one-WAV format
> ceiling unguarded: that is pre-existing R10 behaviour, R2 deliberately did not change
> `music_repeater.py`, and fixing it belongs in a task permitted to.
>
> **Still out of V1, deliberately:** crossfades, DJ mixing, automatic loudness mastering, per-song
> repeat, and a CLI flag.

Owner-requested (2026-11-03), **accepted into the roadmap by the owner on 2026-11-12**; accepting
the scope is not an authorisation to build it, and **no implementation is authorised by this
entry**. Allow multiple music files as **one ordered main soundtrack** for Create Music Video, instead of
only the existing single-file `audio_input`. The current single-file render and R10 **Repeat
Music 1×–30×** remain unchanged when playlist mode is off (default). Offer an editable visible
queue with **Add/Remove**, **Move Up**, **Move Down**, **Shuffle** and **Sort by Name** (stable,
case-insensitive ordering). Shuffle is an explicit one-time reorder, never a hidden randomisation
at render time; the order shown and confirmed is the order rendered, and may be reproduced from
recorded order/seed. Show track names, individual durations and a truthful total estimate.

Treat the list as a continuous soundtrack in that order: normalise compatible formats/sample
rates without editing the original songs, concatenate without silent gaps by default, then have
beat/shot planning and final render operate on the complete audio timeline. Retain individual
track boundaries and offsets in the plan/report; changing the playlist invalidates any stale
render/analysis approval. Preserve Voice & SFX/Audio Layers placement against that timeline,
existing render concurrency, cancellation, source identity and resource bounds. Do not loop
finished video footage or silently reshuffle it. No crossfade, DJ mixing or automatic loudness
mastering is required for V1.

**Deliberately left open for the R16 design, not decided here.** The interaction between a playlist
and R10's **Repeat Music 1×–30×** is an *unresolved* choice and is explicitly deferred: the
preference recorded by the owner is to repeat the **whole ordered playlist** rather than each song,
but that is a preference, not a decision, and nothing in the current code implements either reading.
R16 must settle it — including what the control reads and whether both are offered — before any
playlist/repeat behaviour is built. No assumption that this is already implemented.

**Dependencies:** keep the shared scanner hotfix / R14-A safety work separate. R16 is optional
product work, not an excuse to change the current single-song render default, which stays the
default.

---

### R17 — Chrome / Windows Desktop Notifications for Long Jobs · **R17-A MERGED, INSTALLED, GUI SMOKE PASS AND OWNER ACCEPTED (PR #112, production release `2194325e`); R17-B STILL RESEARCH ONLY**

> **Release status, 2026-11-27 — authoritative for R17-A.** R17-A, including its R2 review
> remediation, R3 diagnostics fix and R4 Variant-Lab producer fix, is **MERGED** (PR #112, head
> `b8bc3895`, merged 2026-11-26 into `main` as the ordinary two-parent merge commit
> **`2194325e`**), **INSTALLED** as the current verified production release, **GUI SMOKE PASS**, and
> **OWNER ACCEPTED**. The dated `R4` / `R3` / `R2` / `Status, 2026-11-26` blocks below are preserved
> as the historical record of what was measured and what was true on their own dates — including
> their then-correct statements that nothing was yet merged or installed — and are **superseded by
> this entry** for the question of R17-A's current status.
>
> **R17-B is unchanged by this release and remains research only.** No service worker, Push server,
> daemon, background poller or browser extension was added, and R17-A having shipped authorises
> none.

> **R4 — the attended JOB playtest, 2026-11-26.** The owner accepted all six R3 diagnostic checks,
> including three real Windows notifications, and the job families were then measured for real. Six
> jobs, four notifications: the Raw Cutter folder batch (twice), a successful music video render and
> a failed one each announced exactly once and truthfully — and **two Variant Lab batches, both
> *2 / 2 succeeded*, announced nothing at all.**
>
> **One name used for two things.** `render_selected_variants_guarded` assigned
> `fork_render_batch.build_request(...)`'s `RenderBatchRequest` to `request`, **shadowing the
> injected `gr.Request`**. The terminal `_notify_render_batch(request, outcome)` therefore handed
> the publisher an object with no `session_hash`, `_notify_session_key` answered `''`, and
> `_notify_publish` returned at its `if not key` guard — no exception, no record, no toast, because
> an unattributable record is refused by design. The batch's own record is now `batch_request`.
> Selection, lifecycle, mutex, concurrency, cancellation, continuation and every output are
> unchanged, and the session-identity guard was not weakened.
>
> **Why 11 463 passing tests missed it.** The translator was tested directly with a correct fake
> request; the only suite that executed this handler's real body *stubbed* `_notify_render_batch` to
> a no-op; and the producer-call assertion pins an AST **call count** — the call was there, exactly
> once, and nothing checked the argument. Sixteen new tests now run the shipped wrapper against the
> real translator, publisher, ledger and drain (success, partial, cancellation, total failure, a
> refused batch, session isolation, consume-once, the toggle), plus a structural rule that **none of
> the seven producers may rebind its injected `request`**. Nine fail against pre-fix `bdb342fd`, the
> headline one with *"expected one batch notification, got 0"*.
>
> **An operator trap worth knowing, found the same session:** pointing Settings → *Render output* at
> a folder on another volume makes every render fail at publication (`errno.EXDEV` — the promotion
> is a single same-volume atomic rename, failing closed by design). It is documented behaviour, not
> a defect, and it is how the failed-render notification above came to be measured.

> **R3 — the owner's first playtest, 2026-11-26.** The permission was granted and the **first**
> "Send test notification" produced a **real Windows notification**. Every click after it produced
> nothing visible, and "Re-check browser status" never acknowledged a press. Both are diagnostics,
> both are fixed, and neither touched a job:
>
> * **The test notification's tag was the fixed `beatsync-test`.** Two notifications sharing a tag
>   are one notification to the API: the second **replaces** the first in place, silently. The
>   constructor had returned normally every time, so nothing in the app could tell. Each deliberate
>   click now mints `beatsync-test-<clock>-<counter>`. **A job's tag is untouched** — still the
>   stable `beatsync-<id>`, so the browser-level duplicate collapse is unchanged. `renotify` was
>   considered and rejected (service-worker-only, and a unique tag leaves nothing to re-alert).
> * **Neither diagnostic acknowledged a click.** `paint()` early-returns when the permission state
>   is unchanged — correct for the MutationObserver that calls it constantly, and the reason
>   Re-check looked dead. All three buttons now write a **timestamped** line, and the timestamp is
>   the point: a repeated identical answer is only visibly a new answer if something moves.
>
> The success wording describes the **request** — *"Test notification requested successfully"* plus
> what can still suppress it — and never the delivery. The four refusals name four different
> obstacles, because an unasked permission, a denied one, a missing API and a constructor that threw
> need four different things from the operator; an unrecognised result reads as *unknown*, never as
> a success. No component, endpoint, `inputs` or `outputs` list was added: the acknowledgement is a
> second `div` inside the one component with no server-side writer, and it ships empty.
>
> **R3's runtime evidence**, same isolation recipe but on **port 7860** — deliberately, because
> Chrome's permission is per-origin and 7861 can only ever read `default`; nothing was listening and
> no BeatSync process existed, so nothing was displaced. With the **real** API: the correct refusal
> line and **no prompt**; two Re-check clicks four seconds apart giving the same sentence with two
> different timestamps; a fresh load giving zero notifications, zero permission requests and an
> empty line. With a recording stub through the real buttons: **3 clicks → 3 calls → 3 distinct
> tags**, where the pre-R3 code replayed in the same tab gave **3 calls → 1 tag**; the permission
> button calling `requestPermission` exactly once; denied / unsupported / threw each answering
> distinctly; and a job envelope still delivering 2 of 3, 0 on replay, with `beatsync-<id>` tags and
> without overwriting the operator's line.
>
> **Still unverified:** an OS-visible Windows toast. The Chrome profile holding the grant for
> `http://127.0.0.1:7860` is not the one the automation drives, and granting a permission is a human
> action on browser UI — so the constructor call is verified and the toast is an **attended owner
> step**. Full detail: `.claude/rules/desktop-notifications.md` (*R3*).

> **R2 review and remediation, 2026-11-26.** A focused review of PR #112 found and closed **three
> outcome-accuracy defects**, all of them in the translation layer — no job's result, progress,
> cancellation or concurrency behaviour changed, and no event source, component or `outputs` list
> was added:
>
> * **F1 — a Raw Cutter folder batch whose every source failed announced `finished with
>   problems`.** `terminal_status` answers `completed_with_failures` for *any* failed source, which
>   is right for the headline and wrong for an outcome. The four classes now split: cancellation
>   and a fatal error stay translated, the two "ran to the end" classes are folded from the
>   measured counts. `no_clips` and `partial` ride out of the same `summarise` fold so a run that
>   merely had nothing worth exporting is not reported as a failure either, and a clean batch whose
>   **manifest never reached disk** is no longer the one reading of five still calling it
>   `finished`.
> * **F2 — Reset defaults left the Settings panel lying about what the app would do.**
>   `empty_options()` returns the toggle to `off` in the file *and* in the dictionary the delivery
>   gate reads, while writing neither the checkbox nor the sentence. It now writes both, from
>   `_notify_settings_on_load()`, which also makes the failed-save path report the setting still in
>   force. And because Gradio's `.change` fires for a function update as well as a gesture, opening
>   a tab was **rewriting `preferences.json` and raising an "ON" toast** for a page just loaded; the
>   handler now returns early when nothing changed.
> * **F3 — a library analysis pass whose Qwen worker died announced `Library analysis finished`.**
>   `is_failure_report` recognises only the marker `record_failure` writes, and a dead worker writes
>   none. `library_prep.analysis_run_outcome` reads the analyzer's own `*_this_run` counts;
>   incomplete and unreadable both report `finished with problems`, and **an absent or unknown
>   verdict is never a success.**
>
> Plus one client-side correction (two items sharing an id inside one envelope each called the
> `Notification` constructor) and one latent crash removed (`_notify_cut`'s crashed branch did
> `(written or 0) > 0`, outside the publisher's guard).
>
> **R2's runtime evidence, on real media through the shipped app**, against an isolated instance on
> 7861 with preferences and the Stage-5 record store redirected into the task workspace — the
> owner's `state/preferences.json`, both analysis caches, `input/processing`, `input/gradio_uploads`
> and `output/` all verified unchanged: a real failed batch announcing **failed**; a real successful
> batch and a real **cancelled** batch (the case R17-A could not produce) announcing truthfully; a
> real **incomplete** analysis announcing `finished with problems`; the duplicate-envelope fix
> measured both ways (pre-fix 3 constructor calls, shipped 2); Reset and page-load both leaving the
> file byte-identical. Separately and headless, one short render: **200 planned frames published as
> 200 counted frames**, 8.000000 s against 8.000000 s of audio, decodes clean. Whole suite green —
> **11 398 passed, 25 skipped**.
>
> **Still unverified, unchanged from R17-A:** an OS-visible Windows toast (Chrome's permission for
> the origin is `default` and granting it needs a human click the automation cannot reach), a
> genuinely backgrounded tab, and a successful render or Variant Lab batch *through the GUI*.
> Full detail: `.claude/rules/desktop-notifications.md` (*R2*).

> **Status, 2026-11-26.** **R17-A is built** on `feat/r17a-desktop-notifications` and is awaiting
> owner review; nothing is merged and nothing is installed. Everything below describing R17-A is
> now a description of shipped source rather than of a plan, with these differences from the text
> as written — each a decision made during implementation and recorded in
> `.claude/rules/desktop-notifications.md`:
>
> * **Seven event sources, not the "candidate" list**: the music video render, the Variant Lab
>   batch, the Raw Cutter single and folder batch, the Audio Cutter, and Library **scan** and
>   **analysis** as two separately named jobs. Verify Sources and Sample Decode are deliberately
>   excluded — both are bounded read-only diagnostics that report in seconds.
> * **A gate-refused render announces nothing**, and neither does a refused cut, a batch that never
>   started or a declined preparation pass. A Variant Lab batch that stops on its first candidate
>   *does* announce, with counts; the asymmetry is deliberate and is explained in the rule.
> * **Clicking a notification focuses the page and does nothing else.** "…and relevant result if
>   safe" was not implemented: selecting a tab for the operator would move the view they left.
> * **The panel has four controls, not three** — the toggle, Allow, Send test, and a fourth
>   *Re-check browser status*, because Chrome's per-origin permission is changed in Chrome Site
>   Settings, which BeatSync neither sees nor controls.
>
> **What the live smoke verified, and what it did not.** On Windows with Chrome, against an
> isolated instance on port 7861 and synthetic media: genuine completed Raw Cutter, Audio Cutter
> and Library scan jobs each produced exactly one notification with truthful counts and no path in
> the text; a genuine Audio Cutter failure produced a failure notification with no invented counts;
> a gate-refused render produced none; the saved toggle gated delivery; duplicates, empty and
> malformed envelopes were all suppressed; and a second browser tab received nothing from the
> first tab's job. **Chrome's permission was never granted** — that needs a human click on browser
> UI — so what is verified is the notification API **invocation**, not an OS-visible Windows toast.
> A genuinely backgrounded tab could not be produced by the automation, and no successful full
> render or Variant Lab batch was run, because `create_music_video` clears a process-global
> directory the owner's live instance shares. Those three, plus a cancelled job, remain **unverified
> at runtime** and are listed in the task's smoke log.
>
> **R17-B is untouched and remains research only.** No service worker, Push server, daemon,
> background poller or browser extension was added, and none is authorised.

**The accepted scope, as written before implementation:**

Owner-requested UX improvement (2026-11-04), **accepted into the roadmap by the owner on
2026-11-12**: after a lengthy operation finishes, **Google Chrome should offer an optional Windows
desktop notification**, so the operator can work elsewhere rather than continuously watch BeatSync's
tab. This is independent of the scanner safety hotfix, R14-A inventory, R15 Audio Cutter V2 and R16
Music Playlist Mode. Accepting the scope is not an authorisation to build it: **no implementation is
authorised by this roadmap entry**, and in particular **no service worker, Push server, background
daemon, background poller or browser extension is authorised** in any stage of R17 — R17-B below is
research into whether such a thing could ever be justified, not permission to add one.

**First release (R17-A) — open-page notifications.** With BeatSync open in Chrome (the tab may be
in the background), display one notification when an authoritative long-running job reaches its
terminal state. Candidate event sources include Raw Cutter single / Folder Batch, full video render
and Variant Lab batch, Stage-5 analysis/preparation, Audio Cutter single / eventual Folder Batch,
and other genuinely long operations where the server already has a reliable terminal result.
Scope by real job lifecycle, not a timer, guessed duration or "FFmpeg process disappeared". Distinguish
**success**, **partial success (completed / skipped / failed)**, **failed**, and **cancelled**. Do
not announce success while a final file is still being written or while the result is unknown.
A brief example: `BeatSync — Raw Cutter batch finished · 27 completed, 1 failed`; clicking a
notification should focus the corresponding open BeatSync tab and relevant result if safe. No
automatic click, move, render, cleanup, restart or retry.

**Settings → Notifications (R17-A).** Include a saved **Enable desktop notifications** toggle
(**OFF by default**), an explicit **Allow notifications in Chrome** action and **Send test
notification**. Show distinct app-setting and browser-permission states:
`not requested` / `granted` / `denied` / `unsupported` and a plain explanation for each.
A user gesture must initiate `Notification.requestPermission()`; never ask on page load, during
a render, or because the saved toggle changed indirectly. The BeatSync toggle disables delivery
even if Chrome permission remains granted; changing Chrome's per-origin permission belongs to
Chrome Site Settings and is never falsely claimed to be revoked by BeatSync. A denied or
unsupported browser capability must not block the job or affect its terminal report. Optional
later refinements: per-job-type switches and quiet notifications, only if the simplest UX proves
insufficient.

**Security and reliability contract.** Desktop notification support requires a secure browsing
context and permission. The local production origin `http://127.0.0.1:7860` is generally a
potentially trustworthy loopback origin, unlike an ordinary insecure remote HTTP origin; verify
actual `isSecureContext`, API presence and `Notification.permission` in the target Chrome
version. Browser/Windows notification settings, Focus Assist / Do Not Disturb and OS policy can
suppress display, so do not promise a guaranteed alert or replace in-app completion reporting.
A notification must be associated with the **correct owner/session, job id and terminal event**;
do not broadcast one operator's jobs to all tabs or issue duplicates from multiple Gradio updates,
reconnections or tabs. Default notification content is minimal, with job type, terminal outcome
and safe counts, **not full local file paths, media names or sensitive logs** on the Windows
lock screen. Retain no new media metadata; do not duplicate progress engines or add a timer,
daemon, background poller, new external cloud service or browser extension.

**Browser lifecycle boundary — explicit.** V1 works while an authorised BeatSync page is actually
open and receives the job's terminal result, even if another application is in the foreground.
A normal page `Notification()` is not a promise that an alert will fire after the page is
closed, Chrome has shut down or the session has disconnected. **R17-B (optional, separate future
decision)** can investigate service-worker / Push-based persistent delivery after page closure,
its security and lifecycle implications, and whether local-only BeatSync architecture can support
it safely. Do not silently ship a background process or add push infrastructure in R17-A.

**Acceptance to plan before coding:** manual permission granted/denied/reset tests in Chrome;
toggle OFF/ON persistence; test notification; a real completed and a failed synthetic Raw Cutter
batch; completed/failed/cancelled render and Stage-5 terminal cases; partial batch counts;
no duplicate across repeat progress frames and two open browser tabs; no toast on page load;
no source-path leakage; correct page focus on click; truthful non-delivery when Chrome blocks it;
no change to existing job result, Cancel or concurrency behavior. Test on Windows with Chrome,
using synthetic data, and separately document what happens with page open in background,
page closed, browser closed and OS notifications disabled. Only authorise implementation after
the scanner deployment and other active work are separately resolved.

---

### R8 — Smart Audio Cut · **EXPERIMENTAL, NOT PLANNED FOR IMPLEMENTATION**

Only once R7 has proven useful in practice:

- Transcribe spoken material where suitable ASR is available.
- Classify segments as Voice, Dialogue, Impact, Mechanical, Nature, Ambience, Other.
- Suggest descriptive names and tags, with the operator free to confirm or change every one.
- Reuse the existing Qwen **text** model for classifying transcripts where that is enough.
- **Do not assume Qwen3-VL can understand raw audio.** Audio-capable models get investigated only
  after the mechanical cutter has earned it.

No new model, dependency or inference pipeline is to be added for this now.

### R9 — Audio Layers usability · **PARTLY IMPLEMENTED (R7.1 Comfort Mix), REST STILL PLANNED**

#### Comfort Mix — optional, OFF by default · **MERGED AND DEPLOYED (PR #77, main `d98fb55a`)**

The owner made a music video with voice layers and reported a real problem: the music is far
louder than the speech, so heavy ducking is the only way to hear the voice — and then the music
comes back abruptly. Two optional controls address the cause rather than the symptom.

* **Auto Balance Voice & Music** (checkbox, **OFF by default**). On, BeatSync measures the
  integrated loudness of the music and of the voice with FFmpeg's own EBU R128 `loudnorm` analysis
  and applies two **bounded** gains *before* mixing, towards −18 LUFS for music and −16 LUFS for
  voice. Corrections are capped at ±12 dB, a positive gain is reduced so it cannot push the
  measured true peak above −1 dBTP, and a clip measuring below −60 LUFS is **left alone rather
  than amplified** — lifting something that is mostly room tone is the worst thing an automatic
  balancer can do. If either side cannot be measured, **nothing is applied and the report says
  so**; it never claims a normalisation that did not happen.
* **Music return / fade back** (seconds). This is the duck *release*. It stays at the historical
  **0.4 s** with Comfort Mix off; with it on the suggested starting value is **2.0 s**, adjustable
  0.5–5 s. The duck *attack* is deliberately unchanged — the complaint was about the music coming
  back, and a longer attack would simply bury the lead-in.

**With Auto Balance off the FFmpeg command is byte-identical to what it was**, which is asserted
against the committed historical builder rather than merely claimed. No measurement pass runs at
all, so an ordinary render costs exactly what it cost before.

Measured A/B on a loud compressed bed and a deliberately quiet voice, with identical placements in
both: music −2.1 dB, voice +12.0 dB (bounded, and reported as bounded). Played back through the
browser's own audio pipeline, the music's recovery after a voice clip went from **+8.6 dB in
0.4 s** to **+2.1 dB in 0.4 s** — roughly 21 dB/s down to 5 dB/s. Neither mix clipped
(−10.0 and −12.1 dBTP).

This is **not** a compressor or a mastering suite, and it does not normalise the finished master:
the limiter settings and the duck depth are untouched.

#### Still planned

The documentation half of R9 is unchanged and unstarted. This is explanation, **not a redesign**:

- What each input actually does.
- How voices are positioned relative to the music.
- What **Music under Voice** means in practice.
- How to use a library built by the Raw Audio Cutter.
- One simple reproducible example, start to finish.

---

### Housekeeping note — `input/gradio_uploads` loses newer files on restart · **MERGED AND DEPLOYED (UX Refresh Phase 8, PR #78, main `d98fb55a`)**

Observed during the 2026-10-27 production deploy: starting the app ran `cleanup_on_startup()`,
which deleted three files from `input/gradio_uploads` that existed nowhere else. The function was
behaving as designed — it protects `audio`, `video` and `video_analysis_cache` and clears
everything else under `input/` — and it did this on **every** launch, so the loss was not specific
to deployment.

**The smallest change that would prevent silent loss was: move rather than delete.** That is now
built, as described, with one difference worth recording: the dated folder is
`input/retired_uploads/<YYYY-MM-DD_HHMMSS>/` rather than the `input/_cleared/…` this note
originally proposed, because the folder is also a **first-class Cache Management category** in the
new Settings tab and needed a name an operator would recognise in that list.

What shipped (local candidate, not deployed):

- one `os.rename` of `input/gradio_uploads` into the dated folder, no-replace, so two starts in
  the same second cannot merge or overwrite;
- `retired_uploads` added to the protected set, so the **next** start does not delete it and
  reproduce the old behaviour one run later;
- an empty uploads folder is skipped, so no empty directories accumulate;
- a failure leaves the old folder exactly where it is — nothing on this path deletes;
- the folder's size and file count are visible in **Settings → Cache Management**, which is how
  it is bounded: the operator clears it deliberately, having first seen what is in it.

It remains deliberately **one change to one function**. It is still **not** a backup or retention
project: there is no index, no manifest and no restore command — the files are simply still there.

R7 **avoids depending on the directory at all**: the Audio Cutter reads its source in place by
absolute path and writes to a folder the operator chooses, so nothing it produces or consumes ever
lives in `input/gradio_uploads`.

---

### UX Refresh — one coherent application rather than a pile of tools · **MERGED AND DEPLOYED (PR #78, main `d98fb55a`)**

> **Naming, stated plainly to prevent a real confusion.** The branch and task identifier for this
> work are `feat/fun-ux-refresh-r8` and `R8-UX-REFRESH`, and its source comments say "R8 UX
> Refresh". That is **not** roadmap item **R8 — Smart Audio Cut**, which is unrelated, still
> experimental and still unimplemented. The two identifiers collided by accident. Nothing in this
> section starts, closes or reinterprets Smart Audio Cut.

The owner's complaint was not about any one feature — audio cutting quality and Comfort Mix were
explicitly accepted — but that BeatSync read as *a collection of independently added tools*. Seven
top-level tabs had grown one at a time, each justified on its own, and the result was a drawer
called "Advanced Tools" holding three unrelated tenants, two separate review tabs, and a settings
panel buried at the foot of a third.

Built on top of the R7.2 candidate, in five separately testable commits:

- **Navigation.** Seven workflow-named tabs in the operator's own order: Render · Creative
  Settings · Raw Cutter · Audio Cutter · Audio Mix · **Media Library** · **Settings**. Clips
  Preview, Audio Preview and Library Preparation became the three sections of Media Library;
  preferences got a tab of their own. Proved to be a pure re-parenting by comparing the complete
  set of widget assignments before and after.
- **Central paths and a Settings tab.** A configurable **Render output** folder (the one
  destination that used to be fixed), every destination in one place, and full backward
  compatibility with existing `state/preferences.json`.
- **Filename collisions.** Opt-in automatic `_01`, `_02` suffixing for both review workflows.
  Default unchanged, and an existing file is never overwritten under either setting.
- **Cache management.** Inspect and clear four recognised application caches, with the expensive
  Stage-5 analysis cache separated and labelled; nothing else is reachable.
- **One truthful Creative Profile.** The preset selector could read `Balanced` while Freestyle, a
  Variation Seed and SFX were armed. It now reads e.g. `Balanced + Freestyle (1 section rule)`.
- **Use Media Library** as a render video source, reusing the existing scan and confirmation gate.
- **Output Video Profiles** (Auto / 1080p / 720p at 25 or 30 fps), which also fix a real defect:
  the render took its resolution from the first source and **stretched** every mismatched clip.
  Fixed profiles pad instead. Auto is the untouched historical path.
- **Audio Cutter soft edges**, bounded by each clip's actual padding so a fade can never reach
  into speech. Off by default.

Full record, including the measurements and the two deliberate deviations from the brief:
[`docs/claude/r8-ux-refresh.md`](docs/claude/r8-ux-refresh.md).

**One thing the brief asked for that is deliberately NOT built**, because an existing contract
forbids it and the contract is right:

- **`Custom — based on Balanced`** as a profile label. It needs a remembered "last selected
  preset", which `.claude/rules/creative-presets.md` forbids and a test pins — six integers
  describe a render completely, and a remembered base would be a second source of truth able to
  disagree with the sliders. A base is named only when the live values prove it.

**A correction to an earlier entry here.** This section previously also listed a reset action as
not-built, on the grounds that "selecting the `Balanced` preset already does it". **That was
false.** A preset writes the six base sliders and nothing else — it does not clear the Variation
Seed, does not disable Freestyle and does not touch Audio Mix. The standing prohibition is also
narrower than that entry implied: it forbids a reset *for the six global controls*, which an
action that deliberately leaves the sliders alone is not.

R8 Final Polish therefore **builds it**, as `🧹 Clear creative variations`. The two actions are
disjoint by construction — `Balanced` → the six sliders only; Clear → the seed and Freestyle only
— so neither is "reset everything" and neither becomes a second source of truth.

#### Final Polish — the finishing pass after the owner reviewed the screenshots

A sixth commit on the same branch, scoped to practical issues rather than another audit:

- **Video Review keep-only classification**, matching Audio Review. Confirm enables at **one clip
  kept**; anything still unmarked gets a second step with exact counts, both destinations and
  Proceed / Cancel. Proceed files the unmarked clips as Discarded **for this batch only** and
  writes nothing to the durable record; Cancel changes nothing. No second transfer engine was
  written — Audio Review's `SortPlan` / `plan_sort` / `plan_preview_lines` moved into the shared
  `clips_review` core and are re-exported, so the two tabs now run the *same objects*.
- **Creative Settings 3516 px → 1375 px**, by ordering rather than deletion: preset, seed and the
  six sliders first; AI Director, Freestyle and Variant Lab collapsed below them.
- **Settings laid out by purpose** — one path per row with its own Browse beside it (all nine
  verified on-page), grouped into render/video, audio/voice and review destinations, with Cache
  Management as the single collapsed block. Preference keys, values and handlers unchanged;
  defaults verified to survive a restart. **Cache deletion logic untouched** — no defect found.
- **Render input compacted** — drop zone bounded to 113 px, two headings that named the single
  control beneath them removed, profile help cut to one line. `Create Music Video` moved from
  y=903 to **y=826** at 1440 CSS px, i.e. from below a 900 px fold to above it.

**One brief item measured and deliberately NOT shipped:** a native Browse button for the music
track. It was built and reverted — a `gr.File` raises `InvalidPathError` for any path outside
Gradio's allowed roots, and the three workarounds each cost more than the button is worth
(widening `allowed_paths` exposes a tree to the browser; copying the file is the duplication the
brief ruled out; a path textbox rewrites the render source pipeline and loses drag-and-drop).
The measurement and the exact exception are pinned in `tests/test_render_music_input.py`.

End to end after all four: 720p · 30 fps chosen in the UI over four 320×240 sources rendered
`width=1280 height=720 r_frame_rate=30/1`.

#### Owner playtest fixes — what real use found

A seventh commit, from the owner's own hands-on session rather than from a review:

- **P0, Video Review Confirm died after the first batch.** The highest-priority defect, and it
  stopped work entirely: batch one sorted 100/100, batch two showed a correct `Kept 18 ·
  Discarded 82 · Undecided 0` and the button stayed greyed out. **Root cause was a client-side
  readiness cache with no notion of which page it described** — `syncConfirm` returns early when
  the answer equals the last one it saw, and the `true` left over from batch one swallowed batch
  two's first genuine transition, so the server was never asked. Pressing Re-read by hand enabled
  it instantly, which is what proved the record was right. Readiness is now keyed to
  `session/page`, every reply is tagged with the page it was requested for, and the repaint
  observer also watches the nonce attribute. **Verified across three real page transitions with
  205 clips: 31 kept + 174 discarded = 205, all original names, nothing lost or duplicated.**
- **Freestyle states its mode** and shows the ten section rules only when on — *hidden, never
  cleared*, so a rule set survives being switched off and back on.
- **Randomize and Clear are two equal buttons on one row**, still behaviourally disjoint, and the
  Creative Profile reads `Base preset: …` / `Active variations: …` from the same computation as
  before.
- **The four audio destinations stay four settings**, but Audio Review now falls back to the
  Voice pair when its own override is blank. The fallback is read-side only and a set override
  always wins, so nothing is ever consolidated or overwritten. A work folder that is also a
  finished library is now reported — and only reported.
- **Stale text corrected**: "where KEPT clips would go" (files move), "sort the decided clips"
  (keep-only also files the unmarked ones), and the Render tab's permanent "stays disabled until
  you confirm" that printed while confirmed and rendering.
- **Variant Lab**: long guidance behind a help panel, result boxes small when empty. Presentation
  only.

Encoding and the output profiles were not touched; 1080p · 25 fps still renders
`1920×1080 @ 25/1`.

### UX follow-ups — owner playtest, 2026-11-18 · **SOURCE AND COMBINED TESTS PASS; ISOLATED GUI AND 500PX LAYOUT VERIFIED; NOT RELEASED**

Three separate improvements observed by the owner on the installed GUI, with screenshots
of Settings → Default folders and Media Library → Video Review. These are specific
follow-ups to the **already deployed** UX Refresh, not retroactive claims that the
previous work was never implemented. No dates, merge, installation or reprioritisation
are authorised by this entry. Implement as bounded changes, not one all-or-nothing
redesign. The independent Raw Cutter disk-full task R4-D remains separate.

#### UX-ZERO-KEEP — Video Review can discard an entire loaded batch · **SOURCE IMPLEMENTED, NOT MERGED OR INSTALLED**

**Implementation status (2026-11-18).** Source code is committed and pushed in **draft PR #108** (`feat/ux-zero-keep-video-review` at `3de9ea7de5f1e5f9d912d65a4ab6cdc6372aa37a`), with an independent source review and reported full suite of **10,992 passed / 25 skipped**. The review corrected an overly strong documentation claim about the bulk action always opening a new gate: a pre-existing valid agreement for the same exact sort signature may satisfy that gate. The transfer implementation was not changed by that correction. **No merge, installation or owner runtime acceptance** is claimed. A later isolated combined-candidate GUI smoke demonstrated a four-clip zero-Keep batch moving exclusively to Discarded, without touching production. The still-installed baseline retains the previous behaviour until an explicitly authorised release.

**Problem (deployed baseline).** The deployed keep-only workflow is ideal when at least one clip is worth
keeping: mark only those clips as Keep, then Confirm and explicitly approve sweeping
the unmarked clips to Discarded. But the shared `SortPlan.can_sort` currently requires
**at least one Keep**. With zero good clips the operator cannot continue, even after
marking one clip Discard.

**Desired behaviour.** Permit Confirm when the active loaded review page has at least
one explicit Discard and zero Keeps; unmarked clips are swept into Discarded only
after the existing exact-count Proceed/Cancel confirmation. Also offer a clear
**Discard all loaded clips** action for a page with zero Keeps, so the operator need
not manually reject a token clip. The action means **only the currently loaded,
server-authoritative page/batch**, not the whole source directory, later pages,
another browser session or an unscanned set. When any Keep is present, do not
silently override it: use the existing keep-only Confirm path instead.

Both paths must reuse the existing server-derived sort plan, the batch-specific
two-step sweep signature, destination revalidation, same-volume no-overwrite
`os.rename`, transfer reservation and actual move outcome reporting. Unmarked
items are not pre-written as durable decisions merely to enable the bulk action.
A refusal, stale page, changed destination or duplicate press moves nothing.
A successful all-discard batch advances normally; a partial move retains the
remaining items for retry. **Discard is a move to quarantine, never a deletion.**
Focused tests cover zero-Keep/one-Discard, zero decisions/bulk action, stale
page/snapshot, mixed Keep/Discard, failed moves, double-clicks and subsequent pages.

#### UX-BROWSE-LAYOUT — Folder pickers visually belong to their inputs · **SOURCE IMPLEMENTED, NOT MERGED OR INSTALLED**

**Implementation status (2026-11-19).** Source implementation is committed and pushed in **draft PR #110** (`feat/ux-browse-layout-r1` at `dda8bd4342f89ebcb5b57e0c8098dfee87c6663d`). The implementer reports **10,996 passed / 25 skipped** and 32 added focused assertions. Video Review's Browse buttons are now structurally paired with the correct folder input in the same Gradio row. Settings retains its field/button pairing and uses scoped responsive flex CSS. **Visual verification now includes a real 500 CSS px viewport**, supplied by a same-origin iframe with `matchMedia('(max-width: 640px)') == true`. In an isolated real-Gradio session, **10 of 12** `bs-browse-row` rows were directly measured (Settings 7, Video Review 3): all stacked field above full-width Browse button, no clipping in two inspected helper-text blocks and no horizontal overflow. The other **2 of 12** Audio Review override rows were inaccessible in that 500px browser pass; their expected behavior is inferred from identical shared-class scope and AST-verified 1-field/1-picker structure, **not visually measured**. The CSS still aligns to the bottom of the field block on desktop for `info=` fields rather than necessarily the input line. The implementer reports a focused independent source review PASS, but there is no owner-installed-build visual acceptance. No merge or installation is claimed.

**Problem (deployed baseline).** The previous UX Refresh documented a Browse button beside each
Settings folder input, but the latest owner screenshots show awkwardly detached
right-edge buttons in Settings and a separate button row far below the corresponding
Media Library → Video Review folder fields.

**Desired behaviour.** In Settings → Default folders and Media Library → Video
Review, render each path textbox and its own **Browse...** in one visibly associated,
compact, responsive row; keep its label and helper text with that exact input.
Use consistent horizontal spacing/alignment on desktop and an intentional stacked
layout on narrower viewports. Avoid oversized empty gaps, button/input mispairing,
horizontal overflow and dense unreadable helper text. Preserve all existing
preference values, browse handlers, path validation, scan behaviour, no-overwrite
and guarded move rules. Loading Settings must still never scan or create folders.
Validate real Gradio 6.19.0 layout at common desktop and narrow viewport widths,
rather than claiming a CSS change is visually accepted from offline seam tests.

#### UX-PREP-ACTIVITY — Prepare & Verify shows trustworthy in-flight state · **SOURCE IMPLEMENTED, NOT MERGED OR INSTALLED**

**Implementation status (2026-11-19).** Source code is committed and pushed as **draft PR #109** (`feat/ux-prep-activity-r1` at corrected `e396e4d16ab1da2313c1e7f2fa5d0f4790e4314e`). The implementer reports **11,009 passed / 25 skipped** on bare CPython, including 39 new focused activity tests and a tested generator-close/join-before-mutex-release invariant. Scan/Analyze use the existing structured progress path with bounded activity pulses during otherwise silent phases; Verify Sources and Sample Decode now stream text-based activity inside their already-existing report boxes, while keeping collected-form compatibility for direct callers. The source-review finding on cross-operation phase attribution was **reproduced and remediated** in `e396e4d`: Scan/Analyze's activity notice now always says its own generic `Working`, without reading Verify/Sample's phase slot. Six new focused regressions were added; five failed against the old line in the implementer's mutation control. A combined integration of the exact PR #108/#109/#110 candidates passed in an isolated unpublished tree `ee92521dfb5dc3b7c82bf5b5667cb9abefc52865` with 11,066 passed / 28 skipped, plus a served isolated GUI smoke using synthetic media (reported and evidenced in the 2026-11-19 integration report). **No merge, installation or owner acceptance** is claimed. Focused independent review was subsequently reported **PASS without a blocking defect** on the exact combined tree `ee92521d`; the phase-slot writer/reader sets and join-before-mutex-release behavior were checked again, with a combined focused subset of **865 passed / 1 skipped**. No owner acceptance or installation is implied. **Verify Sources remains honestly indeterminate:** its bounded media-health sweep exposes no per-source progress callback, so a percentage or completed count would be invented. The installed baseline still has its prior behaviour.

**Problem (deployed baseline).** Prepare & Verify can run expensive source work with little feedback.
Scan/Analyze already stream some structured progress, but long phases without an
event may appear frozen. The separate **Verify Sources** handler currently returns
one final string, and its button explicitly sets `show_progress='hidden'` — there
is no reliable persistent in-page running signal for that operation.

**Desired behaviour.** Immediately show a visible active indicator and the real
phase for Scan Library, Analyze, Verify Sources and the bounded Sample Decode
diagnostic where it can run long. Use real completed/total units only when
instrumentation actually measures them; otherwise show an **indeterminate active**
state and elapsed time if measured, not a fabricated percentage, throughput or ETA.
Identify successful, refused/busy, failed and stale/superseded results distinctly.
Preserve each operation's source identity, staleness/invalidation fences,
non-blocking server-side shared mutex, actual non-cancellable boundaries,
child-process ownership and current Gradio queue semantics; a second click must
not silently queue behind active Verify. Do not mutate widgets from workers,
create a second progress coordinator, or make Verify write cache/media.
A status must not be claimed terminal while its worker still runs. Check real
Gradio UI activity during a deliberately slow synthetic operation, plus focused
stale-input, duplicate-click, no-event interval and exception regressions.

**Status (2026-11-19):** **UX-ZERO-KEEP = SOURCE IMPLEMENTED / DRAFT PR #108**, **UX-PREP-ACTIVITY = SOURCE IMPLEMENTED / DRAFT PR #109** (review correction `e396e4d`), **UX-BROWSE-LAYOUT = SOURCE IMPLEMENTED / DRAFT PR #110**. **Combined source tests PASS (11,066 passed / 28 skipped), focused independent review PASS (865 passed / 1 skipped), isolated GUI smoke PASS**, with synthetic media and verified sandbox isolation on unpublished tree `ee92521d`. A real **500 CSS px viewport** verified 10/12 Browse rows; 2/12 have only AST/shared-class evidence. **NOT MERGED / NOT INSTALLED / NOT OWNER ACCEPTED**. This roadmap-only update does not authorise a merge, deployment or production-media changes.

---

#### UX-RENDER-ACTIVITY — a long render looks active, and the render controls interlock · **V1 + R2 MERGED, INSTALLED, GUI SMOKE PASS AND OWNER ACCEPTED (PR #117, production release `eecce21e`)**

> **Release status, 2026-11-29 — authoritative for UX-RENDER-ACTIVITY.** V1, including its R2
> final hardening pass, is **MERGED** (PR #117, head `fd49eb99`, merged into `main` as the ordinary
> two-parent merge commit **`eecce21e`**), **INSTALLED** as the current verified production
> release, **GUI SMOKE PASS**, and **OWNER ACCEPTED**.
>
> The owner completed the attended playtest on build `fd49eb99` with **8 / 8 checks passing** —
> activity panel appearance, live elapsed timers and animation, render control interlocks, the
> competing-render refusal from another browser tab, the `Cancelling` presentation, safe
> termination and control restoration, Variant Lab batch activity, and a successful and playable
> rendered video. Checks 4 and 5 are precisely what R2 added: the first is the disposition the
> owner **rejected** in V1, and the second is the state V1 could not show at all without resetting
> the clock.
>
> The merged tree is **`94701224`**, byte-for-byte the tree the owner tested, so no unreviewed
> source entered `main`. The whole suite measured **11 994 passed / 28 skipped** on that tree. The
> production checkout `I:\GITHUB\BeatSync-Engine` was fast-forwarded on `runtime/digitalunion-main`
> from `4f247fb7` to `eecce21e`, and the served build reports `eecce21e` with no `(modified)`
> suffix. Preferences and all nine saved folders, the `suffix` collision policy, the Video Review
> journal and snapshot, 10 rendered outputs, the portable runtime and **both** analysis caches
> (14 235 local records, 11 798 shared) were verified unchanged across the install, by hash where
> hashing was meaningful. No render was started in production.
>
> **The playtest's two injected delays are launcher-only and cannot reach production.** The
> candidate instance ran with `UXRA_SLOW_STAGE5=8` and `UXRA_CANCEL_LINGER=4` so a silent Stage-5
> interval and a sub-second stop were observable at all. This is structural, not configuration:
> the string `UXRA_` occurs **nowhere** in the released tree, so the shipped code cannot read
> either name — and both were separately verified absent from the process, user and machine
> environments.
>
> The dated status blocks below are preserved as the historical record of what was true on their
> own dates, including the pre-merge "not merged, not installed" wording.

> **R2 (2026-11-28), and it overturned one of V1's own measurements.** The owner rejected V1's
> disposition of the cross-session case — *"a cross-session render request can wait in the Gradio
> concurrency lane and start automatically after the active render releases its mutex. This is
> unacceptable for the owner's requested accidental-render prevention, even though simultaneous
> execution is prevented."* Re-measured in the real application over HTTP (V1 had measured a
> standalone probe), the defect was **general and worse**: across seven overlap cases there were
> **14 admissions and zero refusals**, every second click became a second render admitted 69 ms to
> 9.2 s after the first released, and a duplicate click in the SAME session behaved identically —
> so V1's "a same-session duplicate is discarded" was a browser-side `trigger_mode: "once"` effect,
> never an admission property. The shared render concurrency group is **removed** (the same S2-A R3
> correction, applied to the two events that caused it): both render registrations now deliver the
> competing event to `_RENDER_LOCK`, which refuses it in 2.6 ms. Afterwards: 1 admitted, N refused,
> 1 render, in all seven cases. `RENDER_CONCURRENCY_ID` and the now-unreachable `Queued` state are
> both deleted rather than left in place.
>
> R2 also closed the two presentation gaps V1 had recorded as open. **`Cancelling` is now prompt** —
> 84 ms after the press, measured in a browser during a silent interval, with `data-job-token` and
> `data-phase-token` **unchanged** and the real elapsed readings carried across, because the active
> render's reporter is reachable from the slot the Cancel handler already reads. And the **Variant
> Lab batch terminal states its own recorded counts** (`1 / 2 succeeded; 1 failed`) instead of a bare
> `Completed` chip, after a real two-candidate browser batch showed how thin that was. Two interlock
> defects F1 exposed were fixed with it: a refused page is no longer greyed (so it can never be left
> dead), and a refusal no longer blanks `render_invocation_state` (which would have disarmed Cancel
> for a render still in flight).

**Problem (deployed baseline, owner report 2026-11-28).** During a long render — above all Stage 5
against thousands of source videos — the Render tab's only sign of life is the four-line `Status`
textbox, and **a textbox that has not changed for twenty minutes is indistinguishable from a frozen
application.** Scan and Analyze already had this answered (UX-PREP-VISUAL-PROGRESS) and the Raw
Cutter before them (R12); the render did not.

**Desired behaviour.** A compact, permanently visible activity panel immediately above the Status
box, carrying the lifecycle state, total elapsed, current stage/phase elapsed, the current activity
description, a progress bar, measured current/total where they exist, completed and pending stage
indicators, and `Candidate X / Y` during a Variant Lab batch. Truthful progress only: determinate
when and only when the pipeline measured it, indeterminate otherwise, nothing inherited across a
phase transition, and **no invented overall percentage, weighted stage completion, processing speed
or ETA**. The panel must become active as soon as a render is admitted and stay visibly alive
through long silent periods. Render controls that genuinely conflict with an active render must be
disabled while it runs and restored from real readiness afterwards, without UI disabling ever being
treated as an authorization or concurrency boundary.

**V1 as implemented.** The same split both sibling surfaces use — *"is this running?"* answered by a
chip, a CSS keyframe and a **browser-anchored** clock, all costing no measurement; *"how far has it
got?"* answered **only** from `ProgressView.active_measurement()`. One new pure module
(`beatsync_fork/render_activity.py`), one new read-only `ProgressView.completed_stages()`
projection, one `gr.HTML` panel, one reporter per top-level render event reusing the Raw Cutter's
`ActivityClock`, and the interlock as a disable-click plus a chained restore. `process_video`'s
3-value contract, its unbounded `status_queue.get()` and the whole inner pipeline are **unchanged**:
the clocks are advanced by `CUT_ACTIVITY_JS`, which gained one selector token and one uniform field,
so **no poll, timer, coordinator, worker or endpoint was added anywhere.**

**Four pinned-Gradio measurements shaped the design** rather than assumptions about
`concurrency_*` semantics (the trap this repository has already paid for once, S2-A R3). A
same-session duplicate click in the render lane is **discarded**, so no server-side duplicate gate
was built. A separate instant `.click` runs ~60 ms before the slow handler. A `.then()` link runs
**after** the generator's `finally`, which is what makes "stay disabled until the worker actually
stopped" structural. And a **cross-session** render click is **queued, not refused**, and admitted
33 ms after the first render releases — the mutex held throughout and the two renders never
overlapped, so it is a visibility gap rather than a safety one, and it is reported honestly as
`Queued` instead of being closed with a new cross-session subsystem.

**The interlock set is derived from the six non-blocking `_RENDER_LOCK.acquire()` callers**, not
from sweeping the UI. Create Music Video, Render Selected Variants, Verify Sources and Sample Decode
are disabled; the two Raw Cutter buttons are **deliberately not**, because they already have their
own server-managed interactive state and a render event writing them would be a second authority
over one widget — they keep their own accurate refusal instead. The Audio Cutter holds no mutex at
all, and source confirmation cannot reach a render in flight.

**One real hole was found and closed on the way:** Scan and Confirm take no mutex, so
re-confirming sources mid-render re-enabled Create Music Video from a completely unrelated handler.
`_source_ui_updates` — the one authority over that button — now also asks whether a render is
active.

**Deliberately NOT done in V1, and recorded rather than claimed:** the `Cancelling` chip lags the
status line by one pipeline frame (Cancel's `outputs` stay exactly `[status_output]`; widening them
would have reset the elapsed clock, which is the one thing the brief forbids); an abandoned render
leaves its panel reading `Running` in that browser page until it is replaced; the cross-session
queued render is reported, not refused; and reduced motion was verified by stylesheet inspection
rather than by emulation.

**Status (2026-11-28, superseded — preserved as the historical record of what was true on its own
date):** **SOURCE IMPLEMENTED AND TESTED. NOT MERGED, NOT INSTALLED, NOT OWNER ACCEPTED.** This
roadmap entry does not authorise a merge, a deployment or any production change.

**Status (2026-11-29, current):** **MERGED (PR #117, `eecce21e`), INSTALLED, GUI SMOKE PASS, OWNER
ACCEPTED 8 / 8.** See the release-status block at the head of this section, which is authoritative.
The V1 "deliberately NOT done" list above is **partly superseded by R2**: the `Cancelling` chip is
no longer one pipeline frame behind (measured 84 ms), and the cross-session render is **refused**
rather than queued. What remains open from it is unchanged and accepted: an abandoned render leaves
its panel reading `Running` in that browser page until it is replaced, and reduced motion was
verified by stylesheet inspection rather than by emulation.

---

## Status summary

Four different things are distinguished deliberately below, because conflating them is how a
roadmap starts lying: **deployed** (running in production), **merged** (on `main`, not necessarily
deployed), **local candidate** (exists on a branch or a playtest copy, validated, but neither
merged nor shipped), and **planned** (agreed, not written).

| Item | Status |
|---|---|
| **R1** — Raw Cutter V1, mechanical quality-first selection | **DONE** — merged in PR #68, **deployed** |
| **R4-A** — Automatic folder batch mode | **DONE** — merged in PR #69, **deployed** |
| **Scene guards + VFR-safe exports** — conservative 0.20 s guard at detected cuts, `-fps_mode:v passthrough -enc_time_base:v demux` | **DONE** — merged in PR #70, **deployed** |
| **R4-B** — Live progress and active controls | **DONE** — merged in PR #71, **deployed** at `2044f360` |
| **R4-C** — Synthetic output naming (opt-in, default off) | **DONE** — merged in PR #72, **deployed** at `0aed35d6`. Two QUALIFIED independent reviews; three MINOR findings accepted as non-blocking and still open (see the section above) |
| **R5** — Clips Preview Selector (post-cut triage tab) | **P1 IMPLEMENTED** — the fifth tab reviews and classifies clips, read-only and measured; **moving files is NOT implemented**. Specification: `docs/claude/clips-preview-selector-v1.md`; contract: `.claude/rules/clips-preview.md` |
| **R5-UX** — Clips Preview usability V1–V4 (auto-Confirm, durations, adaptive seek, same-volume sorting, native folder picker, saved defaults) | **DONE** — merged in PR #76, **deployed** at `25c4db3b`. Owner-accepted after a hands-on test; whole suite 7,912 passed / 9 skipped at the merge. Not independently reviewed |
| **R6** — Raw Cutter output video profiles | **DONE** — merged in PR #76, **deployed** at `25c4db3b`. Four profiles + Same as source; Same as source proven byte-identical; FFprobe-verified on both encoders in production |
| **R7** — Raw Audio Cutter V1 (mechanical, no AI) | **MERGED AND DEPLOYED** (PR #77, main `d98fb55a`) — silence-based cutting with the four controls exposed, WAV/FLAC export, a manifest, and in-page review. Owner-tested on real audio and **accepted**: cuts good, 0.5–0.6 s silence ideal, no truncated words. **Not independently reviewed** |
| **R7.1** — hover audio gallery + Audio Layers Comfort Mix | **MERGED AND DEPLOYED** (PR #77, main `d98fb55a`) — Clips-Preview-style gallery with hover playback and Confirm-and-Sort; optional Auto Balance (EBU R128) and an adjustable music return. Legacy mix proven byte-identical with Auto Balance off. Browser-verified on port 7864. Owner-tested and **accepted** |
| **R7.2** — lazy audio preview, 🎧 Audio Preview tab, keep-only sorting, folder validation, MP3 | **MERGED AND DEPLOYED** (PR #77, main `d98fb55a`) — the base64 page budget is **removed** (not raised) in favour of an authorized range-capable endpoint reusing R5's registry; a standalone review tab that works after a restart; Confirm admitted by one kept clip with a counted, batch-bound confirmation before unmarked clips are swept; identical/nested destinations refused as typed and again at Confirm; MP3 at 192 kbps with the lossy trade stated plainly. Owner-tested and **accepted**. **Not independently reviewed** |
| **R7.3** — "When voice clips do not fit" modes | **MERGED AND DEPLOYED** (PR #79, main `eb3839cb`) — branch `feat/fun-audio-overflow-r7-3` off `d98fb55a`. Modes 1–3 shipped: Strict (default, the historical refusal, byte-identical filtergraph) / Skip (cursor deliberately not advanced, so a later shorter clip still lands) / Trim-then-skip (a real `atrim` on the voice input, not only a shortened plan). Mode 4 (**Repeat Music to Fit**) is now **merged and deployed as item 7a** (PR #119, main `0a8f832f`; evidence-based owner approval, no attended playtest) — and modes 1–3 are byte-for-byte unchanged by it, because `audio_mix.py` was not modified at all. Decided by the real planner, never by summing durations; zero placed clips stays fatal. **The owner has personally tested Strict / Skip / Trim and accepted them**, and it is now merged and deployed. **Not independently reviewed** |
| **Stage-5 Cancel** — Cancel actually interrupts video analysis | **MERGED AND DEPLOYED** (PR #80, main `b90c265f`) — branch `feat/fun-stage5-cancel-shared-cache` stacked on `feat/fun-audio-overflow-r7-3`. Retires C3-R1A's `BOUNDARY_ONLY_CANCEL` for Stage 5 after a real owner incident (a whole library selected against a cold cache; Cancel pressed; Stage 5 ran on for about an hour). Cancellable during the cache-identity phase, the record scan, between sources, inside the FFmpeg scene pass, every 32 decoded frames, every 16 scored windows, and during the Qwen worker wait — which also terminates the worker's own `llama-server` grandchild. Measured latencies on real media: **0.016–0.45 s** deterministic, **0.20 s** Qwen. Completed records survive and are reused; nothing incomplete is written; Stage 6 never starts. The Qwen worker **process** is still cancellation-free by contract. **Not independently reviewed** |
| **Shared Analysis Cache** — one Stage-5 cache across BeatSync versions | **MERGED AND DEPLOYED** (PR #80, main `b90c265f`) — same branch. A per-user setting at `%LOCALAPPDATA%\BeatSync\shared-config.json`, deliberately **outside every checkout**, so a new playtest tree finds the same cache with no setup. A location change, never a migration: the directory was never part of Stage-5 identity, so `CACHE_CONTRACT_VERSION` and `ANALYSIS_VERSION` are untouched and **no record was invalidated**. Measured across two app roots: 8 sources analysed cold in 3.24 s by the first, **8/8 cache hits in 0.053 s** by the second. Includes an additive, never-overwriting **Import existing cache** (2,086 current-generation records copied out of the real production cache, which came out byte-identical) and a shared-folder warning on the Cache Management panel. It is **operational**: the configured folder on this machine holds 4,580 records. **Not independently reviewed** |
| **R10** — **Repeat Music 1×–30×** | **MERGED AND DEPLOYED** (PR #81, main `5cdbd8cc`) — branch `feat/fun-repeat-music-r10` off `b90c265f`, head `4fe07315`. **The owner rendered 2× and 3× against a real 2,476-video library and accepted the visual and musical result.** 1× is the legacy path *structurally* (every added statement sits behind a repeat guard) and is verified content-identical to a pristine `b90c265f` clone: one `framemd5` digest, one audio PCM hash, an empty diff over 83 pipeline-fact lines. 2×/3×/5× measured at exactly 1200/1800/3000 frames and 40/60/100 s; 30× of a 4 s fixture at 3600 frames / 120.000000 s with peak memory **482 MB against 475 MB at 1×**. The three cycles of a 3× master are byte-identical PCM, so each repetition is the whole song with no boundary gap. Later cycles are newly planned: 10/11 and 11/11 cuts differ from cycle 0, deterministically. Voice and SFX place across the full timeline (three of five clips past the first repetition at 5×); Cancel works during the audio preparation and during extraction; the Variant Lab batch freezes one repeat for every candidate; `--repeat-music` gives CLI parity. Two **pre-existing** defects surfaced by the longer timeline are fixed on the same branch: the EOF last-frame loss (`c0d64cbe`) and a timeline that rounded one frame past the audio, whose overhang `-shortest` then discarded — 1 frame without B-frames, **2** on NVENC, which is why the accepted 3× render planned 20,852 and published 20,850 (`005951c8`). A ~36 ms end gap at **720p30** remains as a known observation, frame count still exact, pending an owner decision on `-shortest`. **Merged and deployed; not independently reviewed** |
| **R11** — Raw Cutter → **"Review these clips"** output handoff | **MERGED AND DEPLOYED** (PR #85, main `5e8a6013`) — branch `feat/fun-raw-cutter-review-these-clips-r11` off `d5bc160f`, head `198e6e9e`; the merge tree equals the approved candidate tree `2cd2d1a0`. Independently reviewed **QUALIFIED**, its one finding (F-1) fixed, and **accepted in a production GUI smoke test** (7 normal-workflow + 10 F-1 properties, zero JS errors against a canary-proven oracle). The existing button and the existing handler now hand over the finished job's **own** directory — `run_directory` for a single video, `batch_directory` for a batch — read from a new session-scoped `cut_handoff_state` instead of the `cut_output` parent widget, which is no longer an input to the button at all. Recursion follows the job's shape (off for single, on for batch) rather than being hardcoded on, and the button ships `interactive=False` until a job has published clips. The gate is a property of the pure record, not of each terminal path: `cut_handoff.build()` answers `None` unless a directory was named *and* at least one clip reached disk, and `read()` re-applies it to anything coming back out of session state. Counts are **published** clips on both sides — validated `on_complete` results for a single run, `summarise(...).clips_written` for a batch — so `plan.count` is reachable from neither. Every non-terminal and every refused frame clears the record, so a new, failed or refused cut cannot present the previous job's folder as its own result; a partial, cancelled or crashed job offers review only if clips exist, with wording that says which. Pressing it performs exactly one `os.path.isdir` and a vanished folder is reported, never replaced by its parent. `_on_cut_run` 5 → 7 outputs and `_on_cut_batch_run_ui` 6 → 8; `_on_cut_batch_run` keeps its signature, body and 2-tuple arity. **No new tab, no second review engine, no duplicate folder selector, no automatic scan, and no file movement.** 49 new tests, including the first executable harness for `_on_cut_run`. **Independent review returned QUALIFIED with one finding, F-1: the handoff navigated to the new folder while the gallery, the counters, Confirm and an armed sweep still described the previous one, so Confirm sorted the PREVIOUS folder's clips.** Fixed by retiring the server's per-owner review page through a new `ScanCoordinator.invalidate(owner)` — one locked step — before repainting, so Confirm, Proceed, Refresh and the decision endpoint all refuse because the page is gone rather than because a button went grey; this handler went 5 → 12 outputs with all five original positions unchanged, a refused handoff retires nothing, durable decisions and other browser sessions are untouched, and 17 further tests were added. The F-1 fix was then **proven on the deployed production build** by stripping `disabled` off Confirm and firing it anyway: the server refused with *"Nothing has been scanned on this page."*, the retired folder stayed byte-identical and both destinations stayed empty, while re-scanning it returned its kept mark intact |
| **R12** — Raw Cutter **Live Activity & Performance panel** | **MERGED AND DEPLOYED** (PR #82, main `e0bc9393`) — branch `feat/fun-raw-cutter-activity-r12` off `5cdbd8cc`. A compact read-out below the existing bar in both modes: real phase, status indicator, total and per-phase elapsed, file, `Source N / Total`, `Clip X / Y`, FFmpeg activity and encoder. Measured in Chrome: during a **9.95 s** blocking scene-detection pass the server emitted one frame and went silent (`data-job-ms` fixed at 28) while the display advanced **00:00 → 00:08**; cutting 19 clips ran 00:00 → 00:10 with `Clip 1/19 → 19/19`; Cancel froze at 00:06 with 4 of 150 clips kept; a batch showed per-source phase resets and 29 of 29 clips. **No new component, no new progress system, no backend poll, no new endpoint, no percentage invented.** GPU usage reports *Unavailable* and Qwen *Not used in Raw Cutter* rather than guessing. Observational only — no cutter algorithm, output path, manifest or cancellation behaviour changed. Deployed and GUI-smoke-verified; two follow-up hotfixes shipped on top of it for a defect family it exposed rather than caused (PR #83 `ffb828a1`, PR #84 `d5bc160f`: an unnamed Folder Batch / review folder became the application's own install directory via `os.path.abspath('')`). **Not independently reviewed** |
| **R13** — Video Review **transfer Working overlay** | **MERGED AND DEPLOYED** (PR #86, main `c07d043a`) — **production GUI ACCEPTED on 2026-11-02.** Branch `feat/fun-video-review-working-overlay-r13` off `8a1c2ec4`, approved head `a9b0e5fc`; the merge is an ordinary two-parent commit (`8a1c2ec4` + `a9b0e5fc`) whose tree `151d0792` **equals the approved candidate tree exactly**, so no unreviewed source entered `main`, and the whole suite measured **9,416 passed / 9 skipped** on that candidate. Production fast-forwarded `5e8a6013 → c07d043a` from the `digitalunion` remote with HEAD *and* tree verified against remote main, `install.ps1` not run, and the installation returned to **STOPPED** afterwards. **Independently reviewed three times: F-1 and F-2 found and remediated, and F-6 — the F-3 remediation's own vacuous interval test — corrected with its four mutant controls verified.** The Confirm/Proceed handler is now a **generator**, `_clips_confirm_frames`, so the Working state reaches the browser *before* the first file moves; `_on_clips_confirm` is kept as the collected form and is byte-equivalent to the pre-R13 return value. Every refusal and the sweep gate emit **exactly one frame and claim no slot** — a spinner for an operation that moves nothing is the dead-button complaint inverted. Single-flight is a server-side **test-and-set** in the new pure `beatsync_fork/transfer_guard.py`, with the operation identity written out as `(owner, generation, signature, root_key)`: `owner` and `root_key` are exclusive (two browser tabs have two owner keys and would otherwise sort one folder at once, answered by its own `folder_in_progress` code), while `generation` is recorded rather than required because re-scanning must not entitle a second concurrent transfer. `concurrency_limit=None` is unchanged and load-bearing — a lane of 1 would leave the duplicate **queued** rather than refused (the measured S2-A R3 trap). Progress is counted from recorded `MoveOutcome`s, never a timer: `iter_sorted_clips` yields each one after its move happened or was refused, `moved` and `done` are both shown because a skipped clip is done and was not moved, the report closes on **moved / skipped / failed / of total** with a deliberate refusal kept apart from an unclassified failure, and `should_emit` reads **no clock** while capping the frames at 50 and always emitting the last outcome. **A classification and a sort are mutually exclusive, after independent review found the first attempt was not (F-1).** That attempt read the guard's *advisory* `busy()` in `_clips_decide` and then committed — check-then-act — so a classification that passed the read before admission still committed after it, was answered `ok: True`, was durable, and was ignored by the batch with both halves reporting success; reproduced in both directions on the shipped handler. The review's suggested post-admission snapshot re-read was measured against a probe carrying only that re-read and **did not close it**, because a commit suspended inside itself re-reads as unchanged. The correction is two halves: a **decision claim** (`begin_decision` / `end_decision`, deciding under `begin`'s own lock and by its own two rules, with `begin` raising the new `DecisionInFlight` while a conflicting decision is still being written) **and** the post-admission re-read, which together yield the invariant that once `begin` returns a reservation no conflicting durable decision can be in flight or start until it is released. Neither call waits; both raise, and the caller turns that into an explicit retry. `_clips_decide` still answers `transfer_in_progress` for this owner *and* for another session on the same folder, because the second tab never saw a greyed-out tile, still through the existing `refuse(...)` helper, so nothing is appended and no revision moves; the slot is released in a `finally` covering refusal, `StaleWrite`, a durability failure and a defect, and the transfer's reservation likewise on success, a partial batch, an injected exception and an **abandoned generator**; nothing is yielded from the `finally`, and no coordinator lock is held across the moves. **The R11 interaction is decided and tested**: a transfer whose page was retired or superseded mid-sort still completes its moves and reports them truthfully, but repaints the **authoritative** page rather than re-enumerating the root it was sorting — the R5-P3 / F1 rule applied to a transfer, so no second notion of "the current page" exists. **The two-step sweep confirmation, the no-overwrite `os.rename`, path containment, destination re-validation and `collision.py`'s two policies are all untouched**; `sort_decided_clips` keeps its signature and is now a list of what `iter_sorted_clips` yields, so there is one engine. **No new tab, no new button, no second review surface, no second naming engine, no new subprocess and no background service.** 64 new tests for the overlay plus **28 more for F-1** (15 bare-interpreter, including 32 threads at a barrier racing a transfer against a decision; 13 driving the real `ast`-extracted handler, with the interleaving placed by hooking admission and suspending the one durable commit rather than by racing a clock). Measured against the pristine candidate rather than asserted: **25 of the 28 F-1 tests fail there**; the other three legitimately pass, because two are scope tests with nothing to break pre-F-1 (a decision on a different folder, and alias spellings collapsing to one key) and one is the race test that review finding F-3 showed to be vacuous. The two that isolate the straddle fail against the recheck-only probe as well. **A second independent review confirmed the F-1 mechanism and found a further MAJOR, F-2, now corrected.** Exclusion was decided on `(owner, root_key)`, and neither component asks which *clips*: two sessions that scanned an ancestor and a descendant of one tree have two owner keys and two different root keys, and the same clip in both batches under the same durable identity -- reproduced on the F-1 tree as `accepted=True durable=REJECTED landed=library` under a terminal frame reading `✅ Sorted all 4 clip(s).` The correction is **one more rule in the same atomic decision**: the reservation carries the page's bounded, frozen identity set, the decision claim carries the one identity it may change, and `_conflicting_transfer` applies owner, then folder, then **identity overlap**, all under the one existing lock with `isdisjoint` so nothing is allocated inside it -- no second mutex, no second engine, and `begin` additionally compares the pending-decision map against its own page because a decision in flight holds no active record to scan. It closes two further things the owner/folder pair never excluded: two *transfers* over an overlapping batch (both would `os.rename` one path), and a root `realpath` cannot resolve. The rule is identity overlap and **not** a path-prefix test, so two nested folders whose pages share no clip stay independent; what is deliberately **not** claimed is a clip reachable under two *different* identities -- two hard links are two identities and are not detected, while path aliases (junctions, `..`, case, trailing separators) do collapse to one key and one identity, measured against a real NTFS junction. The same review found the 32-thread race test **vacuous** -- its classifying workers died on an uncaught `AttributeError`, so it passed against an implementation with no decision claim at all -- and it now records every worker outcome, treats an unexpected exception as a failure, and is backed by two standing not-vacuous proofs. **The separate interval test added alongside them for the "none can start until it is released" half was itself vacuous, which a third independent review found as F-6 and which is now corrected** — it ticked its two boundaries back to back, so every span was zero width, the overlap predicate could not fire, and it caught **0 of 40** against each of four defective guards including one with no exclusion at all. The replacement holds a real interval, places the conflicting attempt inside it by Event handshake rather than by sleeping, stamps refusals into the same logical clock so a holder's span provably encloses the refusal of its conflict, captures every worker exception, and ships **four** standing not-vacuous proofs — two of them cross-owner *and* cross-root so rules 1 and 2 cannot mask the identity and pending-decision rules. Measured after: **40 of 40 on all four mutants** for their intended reasons, **0 of 40** false positives on the shipped guard, **0 failures in 40 runs** with thread-exception warnings escalated to errors, and no change to any file under `src/`. A pre-existing flake was also found and fixed while re-running it: `test_many_concurrent_presses_admit_exactly_one_sort` only hoped the eight presses would overlap, and failed 4 times in 30 on the pristine candidate; the winner is now held at its first `note_progress` until every press has been through admission, measured 0 in 40 after. Open and recorded: **no Cancel for a transfer** (abandoning the event is a dropped frame, not a cancel anybody pressed), the progress figure is server-side text with no browser tick, so it is stale by up to one stride between frames, and a clip reachable under two *different* durable identities is deliberately not detected — two hard links are two identities. **Accepted in a bounded production GUI smoke test** on the unmodified deployed build, against isolated synthetic media only and never the operator's real folders: the Working overlay appeared before any file moved and said so, progress counted truthfully to a **moved / skipped / failed / of total** report, a **duplicate Confirm was refused server-side** (four presses in one tick → one sort plus a real refusal naming that batch's own progress), the **existing two-step Proceed gate was preserved** and moved nothing and wrote no durable decision before approval, **collision `SKIP` left the occupant byte-identical** and reported a skip distinct from a failure with the operator's saved policy untouched, and the **R11 handoff** still opened the finished job's own directory without scanning. Most significantly, **F-2's cross-root conflict was reproduced live and refused with HTTP 409** — two browser sessions over an ancestor and a descendant sharing eight durable identities, a burst of real decision requests during the parent's sort refused rather than accepted-then-ignored, which is exactly the route that answered `ok: True` before the fix; all eight clips moved exactly once and matched the terminal frame. Zero of the session's real endpoint calls returned 5xx, and the browser console oracle was canary-proven at both the start **and** the end of the session. The rare F-1 `DecisionInFlight` refusal **was not observed in a browser and is not claimed as such** — its window is one journal append long, and it remains covered by the deterministic tests. **Merged, deployed and GUI-accepted** |
| **R14** — Media Library **Refresh & Maintenance** | **PLANNED.** A read-only inventory first (media count, duplicate filenames, cache records present / missing / on unreachable drives, cache location and reusable record count, reclaimable space), then optional confirmed cleanup with a dry-run preview and **reversible quarantine** preferred, then optional filename normalisation. Extends the existing `cache_admin.py` rather than adding a second engine. Two hard rules: **a missing file and an unreachable drive are different verdicts**, and the Stage-5 cache is keyed by **absolute path** with **path-derived candidate ids**, so a rename invalidates the signature, every candidate id and the payload's stored `video_file` — mass renaming or cache migration is not to be implemented until every identity reference can be proven safely updatable. Never clear the shared cache because a source is temporarily unavailable |
| **R15** — Audio Cutter V2: Folder Batch and one Audio Review | **ACCEPTED ROADMAP SCOPE · R15-C MERGED AND INSTALLED (owner acceptance pending), R15-B MERGED AND INSTALLED as `16241b68` on EVIDENCE-BASED owner approval with NO attended playtest (2026-11-29), R15-A CANCELLED BY OWNER 2026-11-27** (owner ideas 2026-11-03, scope accepted 2026-11-12). **R15-A — processing every audio stream of a video independently — is cancelled and removed from the active roadmap; it was never implemented, so nothing was removed from the product, and the cancelled scope is recorded once in the R15-A entry above purely to prevent accidental reintroduction.** R7.2 accepts single video files with audio and cuts only `a:0`, which is now the intended final behaviour; **R15-B adds a mixed audio/video Folder Batch over exactly that behaviour — one input, one result, no per-track fan-out — and carries no R15-A dependency.** **R15-C — removing the duplicate Cutter review surface in favour of the existing Media Library → Audio Review handoff — is MERGED (PRs #103, #104, #105) and INSTALLED, with owner acceptance still pending.** It was verified by offline seam tests, the real handoff chain, a real-Gradio build of the whole Blocks tree (513 components against the parent's 546) and, after the F-3/F-4 cycle, a served-page GUI smoke on an isolated sandbox. **Three independent reviews found five findings: F-1 and F-2 (a `gr.State` repaint is not a retirement; the retired page stayed servable), F-3 and F-4 (a generation beside the mint, and a read that cannot gate a mutation — both moved real files), and F-5 (the page turn was fenced on the owner epoch, which a turn reads *after* the retirement it should see, so a stale `Next`/`Previous` republished the folder just left as a live page and a Confirm on it moved files).** All five are closed inside the existing `ClipRegistry` — `revoke_owner`, `claim_page`, a per-owner page epoch and `new_session(expected_page=…)` — with no new coordinator, lock or thread. Preferred bounded sequence **C → B**, one approved task per stage, and it was followed. The batch stage's shared-scanner NTFS junction dependency is **satisfied** — PR #88 merged 2026-11-03 (`e6a7c0cd`) — and R15-B uses `input_manager.scan_folder` rather than re-deriving it. **R15-B is now MERGED as `16241b68` and INSTALLED (2026-11-29), on evidence-based owner approval with no attended playtest.** It reuses R15-C's handoff entirely (`audio_handoff_state`, `audio_open_preview_btn` and `_on_audio_open_in_library` are untouched) and adds a narrow audio-only admission mutex rather than joining `_RENDER_LOCK`. **R15-A is still cancelled, and R15-B acquired no dependency on it** — one result per source from `a:0`, measured by publishing a 1ch clip from an MKV whose second track is stereo. **R15-B R2 (2026-11-29) closed two reproduced defects on the same draft:** the Cancel handler took no arguments and so stopped whichever job was installed when the click landed — a stale press cancelled the *next* batch, and a second browser session both stopped and **read the panel of** a batch it did not own — and the admission mutex was taken *after* a preflight containing a full recursive folder scan, so a competing press whose scan spanned the active job's release was admitted as a delayed second job. Closed with the render's own invocation-identity pattern and by taking the mutex first. **R15-B R3 (2026-11-29) then closed one defect R2 itself introduced:** a *refused* Start wrote `''` into the per-session invocation id, and because a refusal is DELIVERED to a session that may have its own batch running — reproduced in a browser by a rapid multi-press — that blanking disarmed the owning session's Cancel for a batch still running. Fixed with `gr.skip()`, the correction `UX-RENDER-ACTIVITY R2/F1` had already made for `render_invocation_state`. **Released as `16241b68` on evidence-based owner approval (22 PASS / 0 FAIL / 4 NOT VERIFIED, 1627 tests green, 897 clips decoded); the owner performed NO attended playtest, and the accepted limitations — no observed Windows toast, no Browse… dialogs, no listening assessment, the transient panel delivery-order residual, and a Count Files read-out that may go stale after the input folder changes — are carried rather than closed.** Accepting the scope authorised no further source work; each stage still needs its own approved task |
| **R16** — Music Playlist Mode for Video Render | **V1 MERGED, INSTALLED, GUI SMOKE PASS AND OWNER ACCEPTED** — PR #116 (head `271f6b43`) merged into `main` as `ff3a5ba9` and installed as the production release on 2026-11-28; owner playtest 7/7 (owner ideas 2026-11-03, scope accepted 2026-11-12, built 2026-11-28). Ordered multiple songs with Add/Remove, Move Up/Down, Shuffle and Sort by Name; one continuous soundtrack for beat/shot planning and rendering; the visible order is frozen at render admission and there is no randomisation on the render path. Single Track stays the default and its output is frame-checksum identical to the baseline. **The deferred playlist/repeat question is settled: Repeat Playlist repeats the WHOLE ordered playlist**, structurally — the tracks become one master before the analysis, so R10's cycle *is* the playlist and neither R10 module changed. No crossfade, DJ mixing, loudness mastering, per-song repeat or CLI flag in V1 |
| **R17** — Chrome / Windows notifications on long-job completion | **R17-A MERGED, INSTALLED, GUI SMOKE PASS AND OWNER ACCEPTED · R17-B STILL RESEARCH ONLY** (owner idea 2026-11-04, scope accepted 2026-11-12). **R17-A shipped in PR #112** (head `b8bc3895`, merged 2026-11-26 as **`2194325e`**, the current verified production release), carrying the R2 review remediation, the R3 diagnostics fix and the R4 Variant-Lab producer fix. Opt-in Settings toggle OFF by default plus explicit Chrome permission and a test notification. One truthful success/partial/failure/cancelled desktop alert per terminal Raw Cutter, render, Stage-5 or other long job when an authorised BeatSync page remains open; background tab supported, no duplicate alerts, no paths in notification text. Closed-page delivery is separate optional **R17-B research** (service worker / Push), still NOT promised and still unstarted — **no service worker, Push server, daemon, background poller or extension is authorised**, and R17-A having shipped authorises none. What remains unverified at runtime is listed in the R17 section above: an OS-visible Windows toast (granting Chrome's per-origin permission is a human action the automation cannot reach) and a genuinely backgrounded tab |
| **UX Refresh** — seven workflow-named tabs, Media Library, Settings, truthful Creative Profile, Output Video Profiles, soft audio edges | **MERGED AND DEPLOYED** (PR #78, main `d98fb55a`) — branch `feat/fun-ux-refresh-r8`. Whole suite green at every commit; FFprobe-verified across 4 profiles × 5 source shapes; cache clearing, collision suffixing, preference persistence and the Media Library source all exercised in the running GUI. Owner-tested and **accepted**. **Not independently reviewed.** Its `R8-UX-REFRESH` identifier is unrelated to roadmap item R8 below |
| **UX follow-ups** — zero-Keep all-Discard, Browse alignment, Prepare & Verify activity | **ALL THREE SOURCE IMPLEMENTED** in draft PRs **#108** (`3de9ea7d`), **#109** (`e396e4d`, review finding corrected), **#110** (`dda8bd43`). **COMBINED SOURCE PASS** (11,066 passed / 28 skipped), **FOCUSED REVIEW PASS** (865 passed / 1 skipped), **ISOLATED GUI SMOKE PASS** (synthetic media; unpublished `ee92521d`), **500PX VIEWPORT VERIFIED** on 10/12 rows (2 inferred). **NOT MERGED / INSTALLED / OWNER-ACCEPTED**. Product priority order unchanged |
| **UX-RENDER-ACTIVITY** — a long render looks active, and the render controls interlock | **V1 + R2 MERGED, INSTALLED, GUI SMOKE PASS AND OWNER ACCEPTED** — PR #117 (head `fd49eb99`) merged into `main` as the ordinary two-parent merge commit `eecce21e` and installed as the production release on 2026-11-29. The merged tree `94701224` **equals the tested candidate tree exactly**, and the whole suite measured **11 994 passed / 28 skipped** on it. Owner's attended playtest **8 / 8**: panel appearance, live elapsed timers and animation, control interlocks, the competing-render refusal from a second browser tab, the `Cancelling` presentation, safe termination and control restoration, Variant Lab batch activity, and a playable rendered video. **R2 overturned one of V1's own measurements** — re-measured in the real app over HTTP rather than in a standalone probe, a competing render was **14 admitted / 0 refused** across seven overlap cases, including a duplicate click in the *same* session (V1's "same-session duplicate is discarded" was a browser-side `trigger_mode: "once"` effect, never an admission property); the shared render concurrency group is removed so both registrations reach `_RENDER_LOCK`, which refuses in 2.6 ms, and `RENDER_CONCURRENCY_ID` plus the now-unreachable `Queued` state are deleted rather than left behind. R2 also made `Cancelling` prompt (84 ms, tokens and elapsed readings preserved) and gave the Variant Lab batch terminal its own recorded counts. **No poll, timer, coordinator, worker or endpoint was added anywhere**, and `process_video`'s 3-value contract and inner pipeline are untouched. Production install verified non-destructive by hash: preferences and nine saved folders, the `suffix` collision policy, the Video Review journal and snapshot, 10 rendered outputs, the portable runtime and **both** analysis caches (14 235 local, 11 798 shared) unchanged; served build reports `eecce21e` with no `(modified)` suffix; no production render started. The playtest's two injected delays (`UXRA_SLOW_STAGE5`, `UXRA_CANCEL_LINGER`) are **launcher-only and structurally unreachable** — `UXRA_` occurs nowhere in the released tree. Open and accepted: **no ETA, no whole-render percentage, no processing speed** (the stage figure is a count, labelled as one); a greyed-out control is a courtesy, **not** a security or concurrency boundary; a page reload mid-render does not cancel it; an abandoned render leaves its panel reading `Running` in that page until replaced; reduced motion verified by stylesheet inspection, not emulation; and the desktop notification was **not** observed in a browser (permission not granted in that profile, deliberately unchanged) and rests on the suite instead |
| **R8** — Smart Audio Cut (ASR + classification) | **EXPERIMENTAL, DEFERRED** — still not planned for implementation. R7 adds no transcription and no classifier, so nothing here has started. **Unrelated to the `R8-UX-REFRESH` task identifier** used by the UX Refresh row above; the two collided by accident |
| **R9** — Audio Layers usability and tutorial | **PARTLY IMPLEMENTED** — R7.1's optional Comfort Mix (Auto Balance + music return) and R7.3's overflow policy are both merged and deployed, and R7.3's fourth mode (**Auto Repeat to Fit**, item 7a) is now merged and deployed (`0a8f832f`); the documentation half is unstarted |
| **R2** — Transition Detection + Edge Cleaner | **DEFERRED** — measured as unreliable on real footage; no detector exists, and it does not block R4 |
| **R3** — Smart Passages / AI Director Cutter (Qwen-guided) | **PLANNED** for future consideration — **opt-in by design**; no Qwen in the Raw Cutter today |
| **R4** — remaining usability and scale ideas | **PLANNED** |
| **R4-D** — Raw Cutter disk-full protection and partial-run manifest | **SOURCE COMPLETE AND TESTED · R2 REMEDIATION CLOSED · NOT OWNER PLAYTESTED** (owner incident 2026-11-16; scope accepted 2026-11-17; implemented 2026-11-27; R2 remediation 2026-11-28). Capacity preflight on the resolved output volume, fail-fast on FFmpeg's disk-full wording and on `ENOSPC` at **six** boundaries, its own `OUTCOME_STORAGE_FULL` / `TERMINAL_STORAGE_FULL` rather than `export_failed`, already-published clips preserved with **no** automatic recovery, bounded per-source checkpoints on their own filename, truthful missing-manifest reporting, and real-FFmpeg plus real-browser smokes verified by decode. R2 closed three findings: estimates can no longer refuse a job (only a measurement can), a confirmed `ENOSPC` at the checkpoint stops scheduling instead of being read as an ordinary write failure, and the preserved-clip count is the whole batch's. **Supersedes PR #106**, whose documentation-only branch is obsolete and must not be merged separately. No other priority changes |

### Current priority order (product-owner decision)

Re-set by the owner after the V3 playtest: **practical usability first, one feature at a time.**

1. ~~**Finish R4-B** live progress and get it reviewed.~~ **Done** — merged in PR #71 and deployed.
2. ~~**R4-C** synthetic output naming.~~ **Done** — merged in PR #72 and deployed at `0aed35d6`,
   with three accepted MINOR findings still open.
3. **R5 / R5-UX — Clips Preview, finish the usability work.** The gallery (P1) is merged and
   deployed; the usability and sorting work is a **local candidate only**. Next: owner playtest,
   then a decision on whether the simple same-volume sorter ships as-is or is replaced by the
   separately reviewed transfer engine. The A/B/C/F owner decisions stay open either way.
4. **R6 — Raw Cutter output video profiles.** The recommended next build: it is bounded, it has a
   default that cannot regress anything (*Same as source*), and it makes the clip library usable
   as a whole rather than as a pile of mismatched formats.
5. **R7 — Raw Audio Cutter V1**, mechanical only, no AI. **DONE** — R7 / R7.1 / R7.2 are
   **merged (PR #77) and deployed at main `d98fb55a`**, owner-tested and accepted.
5a. **UX Refresh** — **DONE**, merged as PR #78 and deployed at the same `d98fb55a`, owner-tested
   and accepted. It changed no R7 engine: the Audio Cutter, the review galleries and Comfort Mix
   are the same code in different containers, plus one opt-in fade.
6. ~~**R7.3 — "When voice clips do not fit"**.~~ **Done** — merged as PR #79 and deployed at main
   `eb3839cb`. Modes 1–3 ship (Strict / Skip / Trim-then-skip); mode 4 is still not offered.
6a. ~~**Stage-5 Cancel + Shared Analysis Cache**.~~ **Done** — merged as PR #80 and deployed at main
   `b90c265f`, which is the current production head. Cancel really interrupts video analysis
   (measured 0.016–0.45 s, against an incident where it took about an hour), and one shared cache
   folder now serves every BeatSync version under the same Windows user — it is operational, with
   4,580 records in the configured folder on this machine.
7. ~~**R10 — Repeat Music 1×–30×**.~~ **Done** — merged as PR #81 and deployed at main
   `5cdbd8cc`, which is the current production head. 1× is verified content-identical to pristine
   `b90c265f`; 2×–30× are FFprobe-verified to the frame; later cycles get newly planned shots.
   **The owner rendered 2× and 3× on a real 2,476-video library and accepted the result.** Still
   **not independently reviewed**, and one owner decision remains open on the 720p30 `-shortest`
   gap recorded in the section above.
7a. ~~**Auto Repeat to Fit Voice Layers.**~~ **MERGED AND DEPLOYED** — PR #119, merge commit
   `0a8f832f`, installed tree `dd325e13`, which is byte-for-byte the tree the acceptance gate
   tested. Four commits landed: V1 `f75b6ffa`, R2 `d3ab35a5`, R3 `7dd714d8`, R4 `7e39dda5`.
   **Owner approval is EVIDENCE-BASED: the owner accepted the delegated V1/R2/R3 GUI and technical
   evidence and authorised the merge and install. No attended owner playtest was performed, and
   nothing here should be read as claiming one.** Full repository suite at release: **12 390 passed,
   25 skipped, 0 failed.** The smallest repeat
   count in 1…30 that places **every** voice clip in full, decided by **actual placement
   feasibility** — the shipped planner under `strict`, called unmodified — and never by summing
   durations. Measured: a 20 s clip against a 30 s cycle whose drop-free stretches are at most 17 s
   is refused at **all thirty** counts, while every duration sum would admit it at 1×. Ascending
   and exhaustive, because feasibility is not known to be monotonic for this planner; 30 counts cost
   19 ms. Stages 1–5 still run **once**, one decode serves the whole search, and only the chosen
   count is concatenated. Real-FFmpeg end to end: **3× / 2× / 1× / 3× (playlist)** chosen and each
   independently re-derived as minimal; 900 / 600 / 300 / 1350 frames exact; voice measurably in the
   final **mix** at ×2.7–×2.9 the music-only loudness; the repeated playlist's order
   **A→B→C→A→B→C→A→B→C**; a 361 s clip refused with nothing rendered. **12/12 mutation
   controls caught.** Deliberately **not** part of R10 or R16, and `audio_mix.py` was not modified
   at all.
   **R2 (same branch, released together with V1) closed the capacity and integration gaps V1 left.** V1's
   verdict ran *after* the first full-length PCM write; the **manual** Single Track repeat had no
   capacity or format check at all (R16 left it open on purpose); and the **mixed master** had none
   on any path, including a plain 1× Audio Layers render. There is now one gate at each of the four
   write boundaries, all delegating to a single calculator that moved to
   `beatsync_fork/audio_master.py` — renamed because R10 must not know a playlist exists. The
   figure changed from **occupancy** to **requirement** (free space already excludes what is on
   disk), which corrected R16's gate in *both* directions: it had double-counted the playlist
   master by a cycle and omitted the mixed master entirely. A truncated or non-canonical cycle is
   refused rather than measured, the repeated master is verified by exact sample count, cleanup
   runs on every exception, and the decoded cycle is released as soon as the master exists. Also
   verified with a real **browser playlist** auto-repeat render (1350 frames, 54.000000 s video and
   audio, clean decode) and a real **two-candidate Variant Lab** batch (3× per candidate, one
   terminal notification envelope, a manual slider at 7 ignored, a shared impossible placement
   stopping the batch with one candidate not attempted). The native *Add tracks* dialog remains
   unverified.
   **R3 (same branch, released together) bounded the first write and gave a geometry two
   instruments.** R2's gate predicts a *length*, and the first PCM write is the one boundary with no
   trustworthy length yet — so an **unusable** estimate made it vacuous (`master_bytes(0.0)` is 0, a
   zero requirement skips the space comparison, and `gui.py` passes exactly that whenever
   `audio_duration` is missing) and an **underestimate** wrote 11.83× its own admitted budget. Both
   reproduced on the R2 tree before anything changed. The decode now also carries
   `decode_write_bound` as FFmpeg's own `-fs`, and **reaching that bound is a refusal**, because
   `-fs` exits **0** and FFmpeg rewrites the WAV header to match what it wrote: a 12.0 s source under
   a 1 MB limit produced a self-consistent 3.669333 s file that R2's format, truncation *and*
   header-versus-probe checks all accepted as complete. An unmeasured volume still bounds nothing
   beyond the format ceiling, so a valid input is never rejected for want of an estimate. The
   playlist's per-track decode had the identical exposure and took the identical bound. Separately,
   an unreadable header is no longer permission to skip the exact sample-count check: ffprobe is
   tried second (R16's own instrument, its reading rule now shared) and a genuine double failure
   refuses. **The 1349-frame finding is classified, not fixed** — the artifact was recovered
   (1349 frames / 53.960000 s video / 54.000000 s audio), twelve fresh renders all produced 1350 with
   **one** video checksum across automatic and manual 3× alike, and every frame-producing module is
   byte-identical to the installed baseline; it is a pre-existing accepted limitation whose one new
   observation is that the accepting branch emits **no diagnostic**, left to its own task.
   **R4 (same branch) made the bound per-track rather than per-job, and measured the join before
   running it.** R3 bounded each decode but derived that bound **once**, before the playlist's
   decode loop — and every decoded track stays on disk until the join has read it, so the same
   allowance was handed out again for each track. Reproduced on the R3 tree before editing: three
   fixtures whose containers declared **0.2 s** each decoded to 5 184 102 bytes against a
   2 216 102-byte allowance — **2.34×** — with every individual track passing the reached-bound
   check honestly. The bound is now the **remaining** allowance: the one opening free-space
   measurement less the **measured** sizes of what this invocation already wrote (measured once so
   the budget cannot grow back mid-playlist, and subtracted rather than re-measured, because free
   space already excludes what is on disk and doing both would count every finished track twice).
   Also measured and also corrected: **`-fs` is a stop-when-exceeded, not a byte reservation** — R3's
   "at most one packet" was wrong by three orders of magnitude, up to **259 366 bytes** over 31
   bounded decodes spanning 50 kB–30 MB, and bounded in absolute terms rather than proportional
   (it peaks near a 5 MB limit and *falls* to 154 854 at 30 MB), so the margin is a constant ~32× the
   worst case. And because the decoded runs are exact by then, the **join** is checked before it runs
   — its own WAV ceiling and the room left beside the tracks — by the same calculator, with no
   estimate and no margin. One consequence is recorded rather than hidden: the builder's `impossible`
   branch that R3 called unreachable **is now a live path**, and that comment is corrected. An
   ordinary playlist is **byte-identical** (same SHA-256 as one built with no `-fs` anywhere), and
   the accepted residual limitations — the single 1349-frame observation, the asserted sample width
   on the ffprobe path, the unverified native dialogs and OS-visible notifications, and the absence
   of an attended owner playtest — are carried into release by explicit owner authorisation.
   Full contract: [`.claude/rules/auto-repeat.md`](.claude/rules/auto-repeat.md) and
   [`.claude/rules/audio-capacity.md`](.claude/rules/audio-capacity.md).
7b. **R11 — Raw Cutter → "Review these clips".** **Merged and deployed** (PR #85, main
   `5e8a6013`), branch `feat/fun-raw-cutter-review-these-clips-r11` off `d5bc160f`: the finished
   job's exact output directory now reaches the review surface that already exists, offered at the
   moment a job completes and cleared the moment a new one starts. Still **not** a new feature — no
   extra tab, no second review engine, no automatic scanning and no file movement. Independently
   reviewed **QUALIFIED**; its one finding (F-1 — navigating to the new folder left the previous
   folder's page actionable, so Confirm sorted the wrong one) is **fixed**, by retiring the
   server's per-owner review page rather than by greying out a button — and the fix was then
   **accepted on the deployed production build**, including a deliberately forced Confirm that the
   server refused while the retired folder's files and its durable decisions both survived intact.
7c. **R12 — Raw Cutter live Activity & Performance panel.** **Merged and deployed** (PR #82, main
   `e0bc9393`), owner-tested. The smallest possible answer to "I cannot tell whether it is
   working": a compact timing read-out under the existing bar, in both cutter modes, with no new
   progress system and no backend poll.
7d. **R13 — Video Review transfer Working overlay.** **Merged and deployed** (PR #86, main
   `c07d043a`), **production GUI accepted** on 2026-11-02: a long Confirm is now visibly busy
   before the first file moves, and a second click is structurally harmless because single-flight
   is a server-side test-and-set rather than a disabled button — a duplicate Confirm was observed
   being refused by the server on the deployed build. Progress is counted from recorded move
   outcomes and the report closes on moved / skipped / failed. The collision half was already
   solved by `collision.py`'s `SUFFIX` policy and is reused, not rebuilt; the two-step sweep
   confirmation and the no-overwrite rename are untouched, and both were verified intact in
   production. Independently reviewed three times: **F-1 and F-2 remediated**, and **F-6**, a
   vacuous test-evidence finding in the F-3 remediation, corrected and proven against four mutant
   controls. **F-2's cross-root conflict was reproduced live and refused with HTTP 409.** Still
   open rather than claimed closed: no Cancel for a transfer, no independent browser tick on the
   progress text, and hard links as two distinct durable identities.
7e. **R14 — Media Library Refresh & Maintenance.** After R13: a read-only library and cache
   inventory first, optional reversible cleanup second, optional renaming last and only on request.
   Not started, and deliberately gated on proving that every path-derived cache identity can be
   updated safely before any mass rename is attempted.
8. **R9 — Audio Layers explanation**, which costs no engine work and unblocks the existing feature.
9. **R3 / Smart Passages** and **R8 / Smart Audio Cut** stay behind all of the above. Both are
   **opt-in by design**, and neither may be mixed with Stage-5 cache identity or the existing
   Qwen worker.

> **Accepted backlog (proposed 2026-11-03 to 2026-11-04, scope accepted by the owner 2026-11-12;
> not inserted into the numbered owner priority):** **R15** Audio Cutter V2 (review consolidation →
> Folder Batch), **R16** Music Playlist Mode, and **R17** opt-in Chrome/Windows
> notifications for completed long jobs were recorded above as **ACCEPTED ROADMAP SCOPE · NOT
> IMPLEMENTED**, with **three exceptions** since: **R15-C is implemented, merged (PRs #103, #104,
> #105) and installed** as of 2026-11-13 — owner acceptance still pending; **R17-A is MERGED,
> INSTALLED, GUI SMOKE PASS and OWNER ACCEPTED** as of 2026-11-26, shipped in **PR #112** and
> installed as production release **`2194325e`**; and **R16 V1 is MERGED, INSTALLED, GUI SMOKE
> PASS and OWNER ACCEPTED** as of 2026-11-28, shipped in **PR #116** and installed as production
> release **`ff3a5ba9`** — see its own section above, which is authoritative. **R15-B is a fourth
> shipped exception as of 2026-11-29: MERGED as `16241b68` and INSTALLED, with GUI SMOKE PASS, on
> EVIDENCE-BASED owner approval — the owner performed NO attended playtest**, which is the one way
> it differs from the three above and must not be written up as owner testing. **R17-B remains
> research only** — no service worker, Push
> server, daemon, background poller or extension
> is authorised, and R17-A having shipped authorises none. **R15-A — all audio tracks from one
> video — was CANCELLED BY THE OWNER on 2026-11-27 and is no longer an active or deferred target;
> R15-B was built independently of it and acquired no dependency on it.**
> (R17-A's shipped status is stated authoritatively in its own section above, which this entry
> summarises rather than restates; the R15-A cancellation does not affect it.)
> Accepting the scope settles what the product is meant to become; it **does not
> authorise unrestricted implementation of any of them**, and each stage is built only under its own
> separately scoped, separately approved task. They do not displace R14 work or the already recorded
> product-owner priority decisions. The shared input-scanner NTFS junction safety fix they were
> originally gated behind is **no longer outstanding** — PR #88 merged on 2026-11-03 (`e6a7c0cd`).

> **The security research programme is separate and is not re-prioritised here.** PR #75, the
> Win32 primitive and the A/B/C/F owner decisions are recorded in their own evidence packages and
> in `.claude/rules/clips-preview.md`. Nothing in this product roadmap closes, reopens or
> reinterprets any of them.

---

## Related documents

| Document | What it is |
|---|---|
| [`CHANGELOG-FORK.md`](CHANGELOG-FORK.md) | What changed and when — the AGPL-3.0 §5(a) modification record |
| [`docs/claude/raw-cutter-edge-cleaner.md`](docs/claude/raw-cutter-edge-cleaner.md) | The R2 feasibility measurement, and why the obvious signal does not work |
| [`docs/claude/clips-preview-selector-v1.md`](docs/claude/clips-preview-selector-v1.md) | The R5 Clips Preview Selector specification — gallery, classification and safe file movement |
| [`docs/claude/r8-ux-refresh.md`](docs/claude/r8-ux-refresh.md) | The UX Refresh audit and record — what was observed in the running UI, the seven-tab restructure, and the measurements behind the output profiles and audio fades |
| [`docs/claude/README.md`](docs/claude/README.md) | Map of the engineering rules and reference material |
| [`README.md`](README.md) | What the application is and how to run it |
