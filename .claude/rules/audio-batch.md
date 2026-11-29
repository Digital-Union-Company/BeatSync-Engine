---
paths:
  - "src/beatsync_fork/audio_batch.py"
  - "src/beatsync_fork/audio_batch_activity.py"
  - "src/audio_batch_export.py"
  - "tests/test_audio_batch.py"
  - "tests/test_audio_batch_loop.py"
  - "tests/test_audio_batch_ffmpeg.py"
---
> Scoped rule. The always-loaded constitution is the root `CLAUDE.md`; operating policies are in
> `.claude/rules/operating-policies.md`. The behaviour this composes over is
> `.claude/rules/audio-review.md` (R7/R7.2/R15-C — the single cut, the one review surface and the
> handoff); the shapes it mirrors are `.claude/rules/raw-cutter-storage.md` (R4-D) and the Raw
> Cutter R11/R12 bullets in `.claude/rules/gui-integration.md`; the notification contract is
> `.claude/rules/desktop-notifications.md`; the GUI seam is `.claude/rules/gui-integration.md`.

# R15-B Audio Cutter Folder Batch V1

**One Start Folder Batch press cuts a whole folder of recordings — supported audio files *and*
audio-bearing video containers — with no per-file approval.** It is the shipped Audio Cutter applied
to many files and **nothing more**: same argv builders, same log parser, same segment arithmetic,
same padding and fade rules, same formats, same manifest vocabulary for a segment.

```
beatsync_fork/audio_cutter.py           the CUT, unchanged and called per source
beatsync_fork/audio_batch.py            DECIDES: outcomes, layout, totals, manifest, every sentence
beatsync_fork/audio_batch_activity.py   DECIDES: the activity panel's wording and honesty rules
beatsync_fork/disk_guard.py             DECIDES: what a free-space measurement MEANS (reused as is)
audio_batch_export.py                   MEASURES and ACTS: children, staging, publication, records
gui.py                                  REPORTS: the loop, the mutex, the panels, the handoff
```

## It adds no per-stream handling, and must not acquire one

**R15-A — processing every audio stream of a video independently — was cancelled by the owner on
2026-11-27 and is not a dependency of this feature.** Each source contributes exactly **one**
result, from its **first** audio stream, which is what `audio_cutter.build_probe_command`
(`-select_streams a:0`) and `build_extract_command` (`-map 0:a:0`) already do.

There is no stream enumeration, no per-track naming dimension and no per-track manifest dimension
anywhere in this subsystem. The manifest records `"audio_stream": "a:0"` as a **fact** rather than
leaving a reader to infer it from the absence of a dimension.

**Measured, not asserted.** The real-FFmpeg tier builds an MKV whose first audio track is **mono**
and whose second is **stereo**, and then probes the published clip. Channel layout is preserved by
omission — there is no `-ac` in any branch of `build_extract_command` — so the published channel
count *is* the answer to which stream was decoded. Measured: source `a:0=1ch, a:1=2ch` → published
`1ch`, **one** output folder, **one** manifest row. A stereo source separately stays `2ch`, which is
the other half of the same property.

## One algorithm, two entry points — structurally, not by intention

`BatchSettings.as_settings()` returns **exactly the dict shape `gui._audio_settings` produces for a
single cut**, and it is what every per-source call into `audio_cutter` is handed. A test pins its
key set against the single-cut resolver's own `Return` node, so the two cannot drift.

Consequences that are requirements:

- **The six cutting controls are shared widgets, not copies.** Threshold, minimum silence, padding,
  minimum clip length, format and soft edges feed both modes, so there is exactly one value per
  setting on the screen. *Do not add a batch-only algorithm setting* — the accepted scope forbids it
  and the shared-resolver test would stop meaning anything.
- **The suffix list is `audio_cutter.SOURCE_SUFFIXES`, imported.** A batch accepts exactly what
  Single File accepts because there is no second list.
- **`audio_batch.detection_failed` is the single cut's own three-clause rule**, lifted verbatim and
  pinned against `gui._audio_plan`'s shipped expression. Every clause is load-bearing: a non-zero
  exit **alone** is not a failure (real containers warn and still decode), and a clean exit with no
  silence is a continuous recording rather than a fault.
- **MP3 is probed once for the whole batch**, through the single cut's own `_audio_mp3_problem`. A
  missing `libmp3lame` would otherwise be discovered as every clip of every source failing with an
  FFmpeg error the operator cannot read.

## The outcome vocabulary, and the one distinction that matters most

Eleven per-source outcomes. **`OUTCOME_NO_AUDIO` is the important one**: FFprobe read the file
successfully and it has no audio stream, so it is **skipped with a stated reason** — counted in
`skipped`, never in `failed`, and its label names the file's property rather than a fault.

A folder of screen recordings is an ordinary thing to point this at. Reporting every one of them as
an unreadable source would send the operator looking for tracks that are not there, and it is the
same misreport one category along that `OUTCOME_STORAGE_FULL` exists to undo.

**"FFprobe failed" and "there is no audio stream" are told apart from the RAW PROBE OUTPUT**, which
is why `probe_source` does not simply read `parse_probe().has_audio`. That answers `False` for both
— correctly, because a single cut refuses either way — but a batch has to report them as two
different outcomes, and `run_probe_command` returning `""` on any non-zero exit is exactly the
signal that separates them. Measured against real FFmpeg: a silent MP4 probes cleanly with an empty
stream list, and a file of text bytes with a `.wav` extension makes FFprobe exit non-zero.

Three answers that are deliberately **not** failures: `no_audio_stream` (skipped), `no_usable_clips`
(a real answer about the recording), and a `completed` source that happens to have changed on disk.
`partial_export` is counted in **both** `partial` and `failed` — it produced clips and it also lost
some, and hiding either half would be the dishonest report the vocabulary exists to avoid.

## The layout: collision-safe across the whole frozen list

One folder per source, mirroring the input structure, with the leaf from
`audio_cutter.safe_stem` — **the same function the clip filenames inside it are built from**, so the
folder and its files can never disagree about what the source was called. Directory components above
it use `raw_cutter_batch.safe_component`, imported, which is deliberately a *different* rule: a
component keeps its dots, because a folder named `take.A` must not collapse to `take`.

- **Uniqueness is decided across the whole frozen list at once.** A per-file check cannot know that
  a *later* file is about to sanitise to the same name.
- **Comparison is case-insensitive, because the target filesystem is.** `Take01.wav` and
  `take01.WAV` in one folder are two sources and one directory — a real Windows collision, and the
  second entry gains a deterministic tag derived from its own normcased absolute path. **Never a
  counter alone** (which would depend on enumeration order) and **never randomness** (which would
  make two runs of the same folder produce two different layouts).
- **A per-source folder rather than one flat directory, and that is a decision.** A flat layout
  would have to carry source identity in every filename, re-inventing a naming scheme R7
  deliberately does not have, and two sources with matching stems would collide on
  `take_part_001.wav` in a way no suffix rule could make readable. It is also what makes the
  handoff's `recursive=True` exactly right.
- **A path that does not sit under the scan root falls back to a hash-only name**, never to anything
  containing `..`, and Windows reserved device names can never become a folder.

## Staging: the marker goes BEFORE the extension

```
clip_part_001.wav  ->  .clip_part_001.a1b2c3d4e5f6.part.wav
```

**This is functional, not cosmetic, and the first real-FFmpeg run of this feature proved it the
expensive way:** FFmpeg infers its muxer from the output extension when no `-f` is given, so a name
ending in `.part` fails with *"Error opening output files: Invalid argument"* **before a single
sample is written** — measured on all five sources of the first end-to-end run at once.
`raw_cutter.staging_filename` records the identical rule for video clips, for the identical reason;
`_staging_name` mirrors it rather than discovering it again.

**Do not reach for an `-f` override instead.** `audio_cutter.build_extract_command` is shared with
Single File and its argv must stay byte-identical there.

The **per-attempt token** matters for the reason the delivery share file's does: a predictable
`<name>.part` is a latent collision in which a second attempt truncates the first's in-flight write.
The **leading dot** keeps it out of the way in a listing.

**One residual, stated rather than swept.** A process killed between the encode and the rename may
leave such a file in the clip folder, where Audio Review's own scan would see it as a clip. That is
the same accepted residual the Raw Cutter carries, and the alternative — encoding straight to the
published name — is strictly worse, because then a *half-written clip appears under its real name*.
**Nothing sweeps the folder**: another invocation's staging file may legitimately be in flight in it,
and `_discard_staging` removes only the one path this attempt created.

## Publication: validated, then no-replace

```
encode to staging  ->  _validate_clip  ->  one same-directory os.rename  ->  published
```

- **`rc=0` plus a non-empty file is explicitly not proof in this repository** (FUN R10 Final Frame
  Fix), and the mechanism here is the same shape for a different reason: **all three formats patch a
  header after the last audio packet** — WAV rewrites its RIFF/data sizes, FLAC rewrites STREAMINFO,
  MP3 writes the Xing/LAME frame. A clip whose encoder died in between therefore **exists, has
  non-zero size, and is wrong**, which is exactly the damage a size check cannot see. So the staged
  file is probed for a first audio stream with a positive duration before it is published.
- **An unmeasured clip is never a refusal.** If FFprobe cannot be run at all, every clip in the
  batch would fail validation and a working export would be reported as a total loss — so a
  validation probe that produced nothing is treated as *not measured* and the clip is published on
  the encoder's own exit code and the non-zero size. Absence of evidence is not evidence.
- **Publication is one same-directory `os.rename`**, which on Windows **fails** rather than
  replacing. Staging lives *inside* the item directory, so `EXDEV` is structurally impossible and
  the capacity preflight needs no second measurement for staged bytes. **If staging ever moves out
  of the item directory, that preflight needs a second measurement on the same day.**
- **A fresh batch directory per run** (`exist_ok=False`: the creation *is* the test), so overwriting
  is impossible without an existence check a second press could race.

## Storage: R4-D's rules, reused rather than re-derived

Every classification is `beatsync_fork.disk_guard`, unchanged — `is_disk_full_error` on a real
exception and `reports_disk_full` on real FFmpeg stderr. **Nothing here infers a full drive from a
return code, a missing output file or an empty output**: all three are also what an ordinary encoder
failure looks like.

- **Only a MEASUREMENT may refuse. An estimate may only ever warn.** The one free-space measurement
  is `raw_cutter_export.measure_free_space`, imported, so its three hard-won properties (resolve the
  volume rather than trusting a drive letter, measure a not-yet-existing destination at its nearest
  existing ancestor, answer `None` rather than `0` for unreadable) are not re-derived.
- **The 64 MiB floor is reused and is justified for audio on its own terms** rather than inherited.
  `disk_guard`'s argument is that an MP4 is not finished until its trailer is written after the last
  packet; all three audio formats have the same property (see *Publication* above), so the damage
  mode is identical and the margin is too.
- **`audio_batch.estimate_output_bytes` is a genuinely better estimate than the video cutter's** —
  exact for WAV (`2 × channels × rate`) and for MP3 (CBR, so independent of channel count), and a
  ratio for FLAC. **It still cannot refuse anything.** The rule is about *authority*, not accuracy,
  and it is not relaxed because the arithmetic improved. An estimate nobody can compute is `None`,
  **never `0`** — zero would read as "this job needs no space", the one answer that could turn a
  refusal into an admission. An unreported channel count is `None` rather than guessed at mono,
  because guessing low is the direction that fails to warn.
- **Five terminal classes, and one that is not terminal.** `TERMINAL_STORAGE_FULL` is a fifth class,
  not a flavour of `TERMINAL_FAILED`: the tool did not break. `TERMINAL_IN_PROGRESS` is
  checkpoint-only and `terminal_status` can never return it — asserted by *calling* the classifier
  over every combination, so a keyed table row for it would be a provably unreachable branch.
- **Ordering in `terminal_status`:** `fatal_error` → `storage_full` → `cancelled` → failures →
  completed. A crash after the drive filled still crashed; a Cancel pressed while watching the run
  stop is the operator reacting to the stop rather than causing it.
- **A source that published clips before the stop is `PARTIAL`**, not the storage outcome, and the
  storage branch sits **below** the complete check — so a source whose every planned clip reached
  disk is complete whatever stopped the batch afterwards.
- **The preserved-clip count in the stop sentence is the WHOLE batch's.** `note_storage_stop`
  records *facts* (it happened, the measured free bytes, what the OS or FFmpeg said) and renders
  nothing; `storage_report()` renders them lazily at each terminal site, **after** every outcome is
  in `items`. That ordering **is** the R4-D R2 F3 finding, not an incidental detail of it: composing
  the sentence at the raise site leaves only the *current* source's count in scope — zero in exactly
  the case that matters. Measured here: a batch whose first source wrote 3 clips and whose second
  filled the drive says *"3 clip(s) were finished before it stopped"*.
- **A storage stop suppresses the "try a lower threshold" advice.** It can easily end with sources
  reporting no usable clips, which is that advice's trigger. The settings were fine; the volume was
  not.
- **Nothing is deleted to recover space, ever**, and there is no retry: a volume that is full does
  not empty itself while a batch waits.

## Cancellation: a child is TERMINATED, not waited out

The token is `raw_cutter_export.CutterJob` and the stop is `CutterCancelled`, both **imported** —
one cancellation vocabulary in the application, so a caller's broad `except Exception` has one class
to name rather than two.

**What R15-B adds rather than inherits:** `raw_cutter_export.detect_scenes` checks its token
*before* a blocking `subprocess.run` and not during it, so a Raw Cutter Cancel during a long pass is
observed only at the next boundary. `audio_batch_export._run_cancellable` launches with `Popen`,
**polls the token while the child is alive**, and on a stop terminates → grace → kills → **reaps**.

- **The handle is the authority, never a pid.** `qwen_progress.terminate_process_tree` exists
  because the Qwen worker starts its own `llama-server` grandchild; FFmpeg and FFprobe start
  nothing, so `Popen.terminate()` on the handle this module itself created is sufficient *and* a
  stronger containment argument — there is no identifier here that could name another process at
  all. A test asserts `taskkill`, `terminate_process_tree`, `os.kill` and `psutil` appear nowhere in
  the module's **code** (docstrings stripped, because the module's own prose names what it does not
  use — the trap `disk_guard`'s guard records).
- **stderr is drained by a thread, not read after the wait.** `silencedetect` writes two lines per
  detected silence, so a dense hour-long recording emits tens of kilobytes; a poll loop that left it
  in the pipe would deadlock the child on a full buffer at around 64 KiB — precisely the hang that
  looks like a frozen application. Measured: 40 000 stderr lines (>400 KB) drained with no deadlock.
- **A job already cancelled launches no child at all.**
- **Three observation points**, and the vocabulary distinguishes what each leaves behind: the **loop
  head** (every later source `not_attempted`, and the source that had finished stays `completed`),
  **during analysis** (`cancelled`, nothing written), and **between clips** (`cancelled`, with every
  published clip kept). A source the batch had **opened** is `cancelled`, never `not_attempted` —
  which would claim the run never touched a file whose clips are in the output folder.
- **A cancellation adds no delete path.** Nothing already written is removed and no output folder is
  deleted.
- Measured on a real child: cancellation fired from inside a `Popen` spy the instant the real
  detection child existed → the child's `poll()` is not `None` (reaped) and not `0` (terminated, not
  completed), the run ended in well under the source's own decode time, and nothing was written.

## Admission: a NARROW mutex, and a refusal rather than a queue

`_AUDIO_CUT_LOCK` is a **new, narrow** mutex taken non-blockingly by `_on_audio_cut` **and**
`_on_audio_batch_run`. It is deliberately **not** `_RENDER_LOCK`:

- `_RENDER_LOCK` exists for two measured reasons and the Audio Cutter triggers neither.
  `create_music_video` clears a process-global `input/processing` directory, so two renders would
  delete each other's in-flight clips; and S2-A/D0 traced clip-extraction timeouts to concurrent
  FFprobe reads against the drive a render extracts from. The Audio Cutter touches
  `input/processing` not at all, writes nothing into `output/`, and reads only the operator's own
  chosen sources.
- The accepted scope says exactly this: *"reuse existing admission mechanisms where appropriate
  without globally serializing unrelated operations unnecessarily."*
- `tests/test_render_activity.py` pins the non-blocking `_RENDER_LOCK.acquire()` holder count at
  **six** precisely so a seventh has to be argued for. R15-B does not need to be that seventh.

What it *does* serialise is exactly what the scope asks — *"Prevent overlapping Single File and
Folder Batch audio-cutting operations"* — and nothing else.

**The refusal is a REFUSAL, not a postponement.** All four registrations carry
`concurrency_limit=None` and join no concurrency group. Measured twice on the pinned
`gradio==6.19.0` — by MEDIA-VERIFY-S2-A R3 and again, in this application over HTTP, by
UX-RENDER-ACTIVITY R2 (14 admissions, zero refusals across seven overlap cases) — a shared lane of 1
does **not** refuse a competing click: it holds the event **undelivered** and then runs it in full
against the arguments captured when it was pressed. **The mutex can only refuse an event the queue
actually delivers.**

`_AUDIO_BATCH_JOB` is a one-slot token with its own lock, deliberately **separate from
`_cutter_job`**: sharing that slot would make the Raw Cutter's Cancel stop an audio batch and the
audio Cancel stop a video batch — two controls each able to terminate a job it does not name. The
one-slot shape is sound for the same reason the Raw Cutter's is: the mutex admits one audio job at a
time.

### R2/F2 — ADMISSION IS FIRST, and the V1 ordering was a defect

> **V1 said: "All validation happens BEFORE the mutex is taken … a refused batch therefore holds no
> lock, creates no directory and announces nothing." That claim was right about the goal and wrong
> about the cost, and it is superseded.**

The preflight it put ahead of admission is not instantaneous: it contains an `-encoders` child, two
`realpath` resolutions and **a full recursive folder scan**, which on a real library is minutes.
Measured on the V1 tree: a competing Start whose scan **began** during an active job and finished
after that job released the lock went on to **acquire it** — admitted as a delayed second job,
which created a batch directory and published three clips where the press should have been refused
outright. The single cut had the same shape one step smaller, with a real FFprobe of the operator's
file ahead of the lock.

So the non-blocking `acquire` is now the **first** thing both entry points do, and nothing slow runs
ahead of it:

- **Only pure resolution stays outside** — `_audio_settings` and `BatchSettings`, which read widget
  values and touch no disk and no process. *Pure and inexpensive validation may remain outside
  admission; probing, scanning and encoder checks may not.*
- **The validation order and every refusal message are unchanged**, in both modes. The only
  behaviour that differs is which answer a *contended* press gets: the truthful busy refusal instead
  of a probe it was never going to be allowed to use.
- A refused batch still **creates no directory and still announces nothing**. It now also holds the
  mutex for the few milliseconds the validation takes, and gives it back from the preflight's own
  `finally` on every one of those paths — including the abandoned-stream one, where `GeneratorExit`
  unwinds through it.
- **Two scopes, not one.** The batch body keeps its original `try/finally` untouched, so moving
  admission re-indented, re-ordered and disturbed nothing in the loop, the storage clauses, the
  cancellation clauses or the single finalisation.
- **`validated` flips LAST**, after `plan_item_directories` and `_audio_tools()`. V1 ran those two
  unprotected between `_install_audio_job` and its `try`, so a missing FFmpeg raised there and
  **stranded the mutex** — locking the operator out of both modes until a restart. Moving admission
  is the edit that gets to close that gap, so it does.
- **Do not add a second admission coordinator**, and do not widen this to serialise unrelated render
  work: the narrow mutex is still correct for the reasons above, and the accepted scope still forbids
  globally serialising operations that do not conflict.

**The mutex is released on every terminal path**, including the abandoned-stream one, from a
`finally` whose cleanup calls stay top-level statements: stranding it would lock the operator out
of both Audio Cutter modes until the app was restarted.

### R2/F1 — the job is OWNED, by an invocation and by a browser session

V1's `_on_audio_batch_cancel` **took no arguments** and reached the process-global token directly,
so it was a stop aimed at whatever happened to be installed when the click landed. Three
consequences, all reproduced before anything was changed:

| reproduced on V1 | now |
|---|---|
| a delayed Cancel belonging to a batch that had **already finished** cancelled the NEXT batch | refused |
| a **second browser session** that never started a batch cancelled the owner's — **and received the owner's panel HTML**, i.e. another operator's source names and counts | refused, and nothing is published |
| a **refused** competing Start published its own zeroed frame into the shared panel slot and then **cleared it**, after which the owner's Cancel could not render `Cancelling` at all | the owner's facts are byte-identical across the refusal |

The mechanism is the one this application already uses for renders (`_active_render_slot`), reused
rather than reinvented:

- **`_AUDIO_BATCH_JOB` holds `(invocation_id, job)`**, never a bare job. The module-level value
  stays exactly `None` — `test_no_new_coordinator_was_introduced` pins that literal.
- **The id is minted per admitted batch** with `uuid.uuid4()`, published into that page's own
  `gr.State` (`audio_batch_invocation_state`) on the first running frame and **cleared on the
  terminal one**. It is the eighth output of the Start registration and the **one** input of the
  Cancel registration.
- **Cross-session refusal is structural, not a check.** A page that never ran a batch holds `''`,
  which matches nothing. There is no session-hash comparison to get wrong.
- **`_clear_audio_job` is identity-scoped and takes the panel facts with it, on the same guarded
  lines.** A stale finaliser can therefore never unregister a newer batch, and the two can never
  disagree about which batch is live.
- **`_publish_audio_panel` writes only when the JOB slot names that invocation** — the job slot is
  the authority, not the panel's own contents, so an id that was never admitted cannot seed it.
  `_audio_panel_facts` answers `{}` for every case a Cancel must not paint: nothing running, already
  finalised, no frame yet, or somebody else's.
- **`_audio_cancel_requested` is scoped too**, so a wrapper driving a refused press cannot read
  another batch's cancellation flag and label its own frame `Cancelling`.
- **The owning invocation rides WITH the facts** under `_invocation`, exactly as `_job_started` and
  `_phase_started` already do, and is popped before the mapping reaches
  `AudioBatchActivityState(**facts)` — which takes no such keyword. No fourth module-level name.
- **A late `Cancelling` frame cannot replace a terminal one.** The inner generator's `finally` runs
  *before* the wrapper's terminal frame is composed, so by the time the real outcome is on screen the
  facts are gone and a late press answers `gr.skip()`. **Residual, stated rather than swept:** the
  two are separate HTTP events and the server does not control their delivery order, so a press
  whose read lands in the sub-millisecond window before that clear can still be delivered after the
  terminal frame. The render panel carries the same residual for the same reason.
- **A REFUSED press writes NOTHING to that state (R3/F1).** R2 made the id per-session, which was
  right, and then had the refusal publish `''` into it. That is not harmless: a refusal is
  **delivered to a session that may have its own batch running**. Measured in a browser on
  `60571ae4`, a rapid double-press on Start delivered the refusal's own frames — the
  *"already running"* status line **and** its `not_run` panel — into the very session whose batch
  was live. Blanking the id there **disarms that session's Cancel for a batch that is still
  running**, until the owning generator's next running frame happens to rewrite it. The gap is one
  frame: about a second across many small sources, but the *whole* of a long `detecting silence`
  pass on a single large recording — exactly when an operator reaches for Cancel.

  So a press holding no invocation id yields `gr.skip()` for that output on **every** frame,
  including its terminal one, and only an **admitted** batch may clear the slot (`sink['invocation']`
  exists only for one). This is the identical correction `UX-RENDER-ACTIVITY R2/F1` already made for
  `render_invocation_state` — `render_selected_variants`' refusals yield `gr.skip()` in the same
  words and for the same reason. **R15-B did not inherit it; it does now.** Two tests pin both
  directions, because a fix that wrote nothing at all would break Cancel outright.
- Everything the V1 browser measurement established is **preserved**: the job token is reused and
  never minted, both clocks are recomputed at press time from the stored monotonic readings, and a
  press with nothing running answers `gr.skip()` rather than `''`.

## Roots, discovery and the re-ingestion loop

- **Folder text is normalised by `clips_review.normalize_folder_text`**, the canonical one and the
  stronger of the two in the tree (it also refuses `%VAR%` that expands to nothing).
  `os.path.abspath("")` is the working directory — this application's own install folder — so an
  unnamed input folder would otherwise mean *"cut everything under the application directory"*.
  **Both fields are validated before `abspath`**, which is the ordering that matters.
- **Discovery is `input_manager.scan_folder`**, so traversal stays all-or-nothing (a directory that
  cannot be listed raises rather than quietly yielding a smaller library — which is what *"report
  inaccessible paths and incomplete discovery honestly"* requires), the order stays the project's
  deterministic one, and NTFS reparse points stay pruned (the junction-safety dependency the roadmap
  entry named, PR #88). `detect_duplicates=False`: a batch cuts whatever it is pointed at.
- **NTFS junctions, measured with real ones** (`mklink /J`), in all three directions:
  * an **output root that is a junction INTO the source tree** is refused — `realpath` runs on both
    roots before the containment decision, so the loop is caught through the link rather than
    accepted because the unresolved names look separate;
  * an **output root that is a junction elsewhere** is **allowed**, and the clips really land on the
    other side of it. This is the positive control, and it is what stops the rule above becoming
    "refuse reparse points on sight" — an `output\` that is a junction onto a larger drive is a
    legitimate, measured-working configuration in this application;
  * a **junction INSIDE the source tree refuses the whole scan, in words**, because `scan_folder`
    does (PR #88, the dependency the roadmap entry named). The batch inherits that by *using* the
    shared scanner rather than walking the tree itself, and surfaces the refusal instead of working
    around it. Both alternatives are worse: descending would cut the same recordings twice and loop
    forever on a self-referential junction, and silently pruning would report a count that omitted
    files the operator can see in that folder. **Count Files says the same thing**, so they find out
    before pressing Start.
- **An output root inside the source tree is refused, and vice versa.** Everything this batch writes
  — `.wav`, `.flac`, `.mp3` — is in the very list its enumeration accepts, so an output folder
  inside the scanned tree means a later run **re-ingests this run's own clips and cuts them again**,
  each pass splitting the previous pass's fragments further. `realpath` runs on **both** roots first,
  because the decision has to see through a junction; a reparse point is resolved and judged on where
  it lands, never refused on sight.
- **This run can never ingest its own output**, and that is structural rather than checked: the
  input list is frozen before the batch directory exists.
- **The containment decision is identical to `raw_cutter_batch.output_root_conflict`** and only the
  wording differs (an audio operator is not looking at footage). A test pins that the two refuse
  exactly the same configurations, so the pair cannot drift.
- **Discovery deliberately does not probe for audio.** Whether a given MP4 has a track is only
  knowable by opening it, and probing a folder of hour-long videos to produce a *count* would cost
  minutes for a number. `discovery_text` says so in those words rather than leaving the operator to
  find the gap when the report disagrees with the count.

## Source identity

`DiscoveryResult.identities` is parallel to `paths` and holds each source's `(size, mtime_ns)` **as
discovery saw it**, taken from the scanner's own `MediaFile` record rather than re-`stat`ed. The
probe re-reads the same two numbers a moment later.

**A difference is a NOTE, not a refusal.** The clips are of the file's current content, the manifest
stores the identity **actually observed** plus `changed_since_discovery: true`, and the report names
the affected sources separately from the outcome table — because a changed source is orthogonal to
how its cut went and can be `completed` and still worth mentioning. Refusing to cut a file because
somebody touched it is not a service to anyone.

## The record

One `manifest_payload` builder, one schema (`beatsync-audio-cutter-batch-1`), one set of totals —
used for the final write **and** for the bounded checkpoint with `in_progress=True`.

- **One row per DISCOVERED source**, including the ones never attempted. A manifest that omitted
  them would read as a complete run.
- **The checkpoint has its own filename, and that is the mechanism rather than a convention.** The
  authoritative name never holds an incomplete document, **and** the final write's no-replace
  `os.rename` cannot collide with a checkpoint — had the checkpoint used the real name, every
  checkpointed batch would have ended by reporting its own record as lost.
- **It cannot be mistaken for a finished run:** `complete: false`, a non-terminal status, and
  `cancelled` / `fatal_error` / `output_storage_full` forced empty. A run that is still going has
  not been cancelled, has not crashed and has not met a full volume, and carrying a caller's
  in-flight flags into a partial record is how a checkpoint would start asserting an outcome nobody
  measured.
- **Bounded**: `CHECKPOINT_MAX_WRITES` per batch however many sources, through the pure
  deterministic `checkpoint_every` / `should_checkpoint` **imported from `raw_cutter_batch`** — no
  clock, so a batch's cadence is a fact about that batch rather than about how fast the machine was.
  The **last** source gets none; finalisation follows it immediately with the same information.
- **`os.replace` is permitted for the checkpoint and nowhere else**, and it replaces only a file this
  same batch wrote inside a directory it exclusively created.
- **Discarded when the final write succeeds, KEPT when it fails.** The failure is the case it exists
  for.
- **One failure is final**: checkpointing is switched off for good, because one failed write per
  remaining source is the unbounded retry R4-D forbids. A bookkeeping failure **never changes a
  source outcome**.
- **`write_batch_manifest` never raises**, and the caller **reports** the write rather than
  predicting it: `finalise` returns the error string and the report says the clips are still good.
- **A confirmed full volume raises from the checkpoint write; every other failure returns a string.**
  The asymmetry is R4-D R2 F2 exactly: a batch directory that cannot absorb a few kilobytes of JSON
  cannot absorb the next source's clips either, so that is a statement about *the run* — while a
  permission or a serialisation fault is a statement about *this write* and must leave the batch
  cutting. It is caught inside `record` rather than propagated, because `record` is also called from
  the loop's own `except` clauses; it sets a flag the loop honours at the **top** of the next
  iteration, provably before that source is touched.

## The activity panel

Its own module, its own `PANEL_CLASS = "bs-audio-activity"`, and it **reuses the Raw Cutter's
contracts rather than inventing a fourth** — the same choice `render_activity.py` made:

- `format_elapsed` and `ActivityClock` are **imported**, including the clock's rule that the phase
  timer resets only on a real phase change and its `key` parameter, which is what makes a
  `(position, phase)` key answer *"how long has THIS source been cutting"*;
- the four **tones** are the same hex values, pinned equal to `raw_cutter_activity`'s by test;
- the **browser timer contract** (`data-running`, `data-job-token`, `data-job-ms`,
  `data-phase-token`, `data-phase-ms`, and the `.bs-cut-*-elapsed` child classes) is the Raw
  Cutter's, unchanged, so `gui.CUT_ACTIVITY_JS` ticks this panel after a **one-token** broadening of
  its selector and **no new installer, timer, coordinator, worker or endpoint**. That selector list
  is written out in full on purpose: adding a panel has to be a decision taken in the test, not a
  selector that quietly widens.

Honesty rules, which are the whole point:

- **A percentage requires two measured integers.** `completed_percent` answers `None` unless both are
  real non-negative `int`s with `total > 0` and `done <= total`; `bool` is rejected first because it
  subclasses `int`. `None` renders as an **absent** percentage, never `0 %`. It is the **only** route
  to any percentage in the module, pinned by a `* 100.0` occurrence count.
- **An uncounted phase is INDETERMINATE and says so.** Silence detection is one opaque FFmpeg pass
  with no clip counter; the clip row is **absent** rather than `0 / 0`.
- **No ETA, rate, speed or throughput.** Pinned over the module's **identifiers**, not its text — a
  three-letter substring ban is unsafe in both directions, and this suite proved it twice on its
  first two runs (first the docstring explaining that there is no ETA, then the word `detail`).
- **`CANCELLING` is a running state and `CANCELLED` is terminal**, as two separate tokens. The Raw
  Cutter's panel has no running cancellation state, which is why it renders `STOPPING` in the past
  tense on terminal frames only; the accepted scope asks for a visible Cancelling state.

  **And the LOOP CANNOT PUBLISH IT — the Cancel event must.** Measured in a browser: a cancelled
  run went `running` → `cancelled` 301 ms apart with no `cancelling` sample at all. That is not a
  sampling artefact. The stop is observed inside `_run_cancellable`, which terminates the child and
  raises; the loop then breaks straight to finalisation, so **there is no yield in between** for the
  frame to ride on. A status the panel declares and never renders is exactly the decoration this
  panel exists to replace.

  So `_on_audio_batch_cancel` publishes it, from `_AUDIO_BATCH_PANEL` — the last running frame's
  facts, as plain primitives, **and only when the slot names the invocation the press carries**
  (R2/F1, above: V1 published from that slot unconditionally, which is how a refused competing
  Start wiped it and how a second browser session read it). This is the correction
  UX-RENDER-ACTIVITY R2/F2 made for the render panel, for the same reason. Three properties, each
  of which the first attempt got wrong and a browser caught:

  * **The job token is REUSED, never minted.** The browser anchors its interval on
    `data-job-token`, so a fresh one resets the clock to zero and makes a stop look like a job that
    had just started.
  * **The elapsed figures are RECOMPUTED at press time**, from a stored monotonic start reading —
    not carried over. A frame is published only at a phase or clip boundary, so the last one can be
    seconds old: measured, a `Cancelling` panel read **`00:00` seven seconds into a run** whose last
    frame had been emitted at 249 ms. After the fix the same press rendered **`00:07`**.
  * **Nothing live goes into that slot** — no clock object, no job, no handle. Only the integers and
    strings the last frame already rendered, plus two `perf_counter` readings. It is cleared at the
    terminal frame, so a press after the run publishes `gr.skip()` rather than reviving a panel for
    a job that has finished. `gr.skip()`, never `''`: an empty string blanks a `gr.HTML`.

  The state is genuinely **transient** — observed for about 54 ms before the terminal frame
  replaced it, because these clips stop almost instantly. Do not claim more than that: on a real
  recording the stop takes longer, but how much longer has not been measured.
- **A terminal panel freezes** (`data-running="0"`), which is what tells the browser to write the
  server's figure and stop advancing it. The phase timer is **not** restarted on the terminal label:
  what an operator wants from a finished job is how long its last real phase took.
- **The elapsed figures are also written as text, server-side**, so a panel is correct as of the
  moment it was emitted even with the client interval blocked or not yet installed.

The **bar** is the existing `_cut_progress_html`, with one new keyword-only `elem_prefix` whose
default reproduces the pre-R15-B markup **byte for byte**. It exists because a document-wide `id`
may appear once and this is the third panel built by that renderer; a string default keeps the
AST-extraction namespace at its pinned two names.

## The handoff reuses R15-C entirely

`audio_handoff_state` is the **existing** state the single cut writes, and the existing
`audio_open_preview_btn` / `_on_audio_open_in_library` read it **unchanged** — so there is no second
review surface, no second button and no change to the handoff handler. That is what the scope's *"do
not create a second review or source-discovery engine"* asks for, and `.claude/rules/audio-review.md`
anticipated it (*"it is still parameterised by an `_AudioSurface` … because R15-B's Folder Batch is
expected to want it"*).

- **`MODE_BATCH`**, which is what makes `cut_handoff.recursive_for` answer `True` — exactly right
  here, because one folder per source means Audio Review has to recurse to see the clips at all.
- **The count is `sink['clips']`**, the sum of per-source `clips_written`, so a batch whose every
  source failed offers **nothing** even though it has a directory. `build` answers `None` below one
  published clip, which is the gate.
- **The outcome comes from the same `TERMINAL_*` class the headline uses** (`_AUDIO_BATCH_HANDOFF`,
  a fourth rendering of one classifier), so *"never offer a job that did not run"* holds without a
  second check: a run with no terminal class resolves to no outcome, which `build` refuses.
- **Every running and refused frame emits `None`**, so a batch still working cannot leave the offer
  pointing at the previous job.
- **A cancelled batch and a storage stop still offer what they kept.** A full drive is a reason to
  stop writing, never a reason to withhold clips the operator already has.
- **A lost manifest does not withhold review**: the clips are on disk either way.
- **Retirement is the existing mechanism**, untouched — `_on_audio_open_in_library` revokes Audio
  Review's page through `_audio_retire_page`, and navigating still scans, classifies, moves and
  deletes **nothing**.

## Exactly one notification for the whole batch

`JOB_AUDIO_CUTTER_BATCH` is its own job kind — a folder batch is the thing an operator walks away
from, and a toast reading *"Audio Cutter finished"* after a 60-source run says nothing about which
job it was. **One notification per admitted batch**, from the single terminal frame;
`_PRODUCER_CALLS` pins the count at 1, which is what makes "never one per source and never one per
clip" structural.

**What counts as "this source went right" is FOUR outcomes**, three of them R17-A R2 F1's for the
Raw Cutter batch and the fourth this feature's own:

| contributes | why |
|---|---|
| `completed` | obvious |
| `no_clips` | read and planned successfully, genuinely nothing worth exporting |
| `partial` | published some clips and lost the rest; counted in `failed` too, so it contributes to **both** sides |
| `skipped` | **R15-B's own addition.** A folder of silent screen recordings is correctly skipped end to end, and folding those to zero would announce a FAILURE of a batch that did exactly what it should |

- **`terminal_status` chooses the RULE; the counts decide the outcome** for the two "ran to the end"
  classes. A batch whose every source failed arrives at `completed_with_failures` too, and
  announcing that as *finished with problems* is the cheerful reading of a total loss.
- **A storage stop can never be announced as SUCCESS** — that answer is absent by construction on
  that branch rather than filtered afterwards.
- **A clean run whose RECORD was lost is qualified to PARTIAL**, so the toast agrees with the
  headline, the panel and the summary.
- **A refusal announces nothing.** A test asserts the two rule sets plus the storage branch
  **partition** `TERMINAL_STATUSES`, so a new terminal class cannot fall silently into the `return`
  that means "never started".

## Testing it: three tiers, and do not conflate them

1. **Imported as ordinary code** — the two fork modules are stdlib-only by rule, so the vocabulary,
   the layout, the totals, the manifest, every report sentence and every panel honesty rule are
   plain Python tests.
2. **The real shipped bodies of the two un-importable modules, executed against a synthesised
   namespace.** `audio_batch_export.py` reaches the runtime through `raw_cutter_export` →
   `ffmpeg_processing` → `logger` → librosa, and `gui.py` cannot be imported at all. REAL in that
   tier: the loop, the outcome ladder, the three storage clauses, the cancellation clauses, the
   terminal classification, staging, `_validate_clip`, the no-replace rename, containment,
   `measure_free_space`, `disk_guard`, `scan_folder`, the manifest and checkpoint writes, the
   handoff and the notification translator. Replaced: the FFmpeg children, and nothing else.
3. **Real FFmpeg, opt-in** on `BEATSYNC_TEST_FFMPEG`. This is where the audio is actually measured.

Four harness rules, each of which something here paid for:

- **Extract the exception classes ONCE and share the objects.** The correctness claim is that the
  handler names `CutterCancelled` and `StorageExhausted` *before* its generic clause, and a second
  `exec` of those class statements produces **different** classes — so a test raising its own copy
  would make a correct tree look broken, or a broken one look right.
- **Execute into a REAL registered module's `__dict__`**, not a bare dict. `@dataclass` resolves
  string annotations through `sys.modules.get(cls.__module__)`, and a namespace that only *claims* a
  `__name__` yields an `AttributeError` that says nothing about the feature.
- **Inject at the seam the product can actually reach.** The first draft raised `OSError(ENOSPC)`
  from the runner; the shipped `_run_cancellable` catches every launch `OSError` and reports it as a
  `MediaRun`, so that state does not exist. The real injection points are the publication
  `os.rename`, FFmpeg's own stderr, and the module-level floor the between-clip gate resolves at
  **call** time.
- **No drive is ever filled, and none needs to be.** Filling a volume would be slow,
  machine-specific, and would prove nothing the injection does not.
- **A harness that injects a name hides the absence of that name.** `_AUDIO_BATCH_PANEL` was first
  written as `_AUDIO_BATCH_PANEL: Dict[str, Any] = {}`. A **module**-level annotation is evaluated
  at import time (PEP 526) — unlike a local one, which is why `sink: Dict[str, Any] = {}` inside a
  handler is fine — and `gui.py` imports `Dict` but not `Any`. **Every test passed and the
  application refused to start**, because the AST namespace injects `Any=object` for the extracted
  bodies' benefit. The guard is now general rather than a patch:
  `test_every_name_gui_uses_at_module_level_is_actually_available_there` walks every top-level
  statement of the real file and requires each name it *evaluates* to be a builtin, an import
  (including everything `from ui_content import *` really binds), or something bound at module
  level. It was proved to fail on the defect before being relied on.
- **A test that checks one of four renderings is how a disagreement reaches a browser.** The
  one-line status box read `✅ Batch finished.` over a panel reading `Batch finished with failures`
  in its failed tone. `test_all_four_renderings_of_the_terminal_class_agree` checks the status line,
  the panel title, the panel status token and the summary headline together.
- **Do not reuse one output root across two runs in a test.** The batch folder is named from a
  one-second timestamp, so two runs inside the same second collide on it and the second is
  **refused** — correct product behaviour (`exist_ok=False`) that makes any such test a clock race.
  Give each run its own root, and assert the same-second refusal deterministically by pre-creating
  the folder.

**What the real-FFmpeg tier measured** (9 sources, portable FFmpeg 8.1.2): 7 completed, 1 skipped
(`no_audio_stream`, a real silent MP4), 1 failed (`unreadable_source`, real text bytes under a
`.wav` name); **17 clips published and 17/17 fully decoded with clean stderr**; `pcm_s16le`/`s16` at
48 000 Hz throughout; mono preserved from a mono source and **stereo preserved from a stereo one**;
the two-track MKV published **1ch from `a:0`** in **one** folder with **one** manifest row; planned
versus published segment duration **0.0 ms**; and all three formats written with the right codec and
decoding cleanly.

## Two existing guards were EXTENDED, and both were strengthened in the same edit

A full-suite run caught these, and both were doing exactly what they were written to do — refusing
a new module-level name until somebody argues for it. Neither was relaxed:

- **`test_the_handoff_is_session_state_and_never_a_process_global`** bans any module-level name
  containing "handoff". Its purpose is that a handoff **record** must live in `gr.State`, because a
  process-global one would let one operator's cut redirect another's review. `_AUDIO_BATCH_HANDOFF`
  is not a record — it is a frozen table of `fork_handoff.OUTCOME_*` constants, exactly like the
  already-permitted `_CUT_BATCH_HANDOFF`. The allowlist gained one name, **and the test now proves
  the exception**: both names must be `ast.Dict`s whose every value is one of those constants. That
  check is what makes the allowlist safe rather than a hole.
- **`test_no_new_coordinator_was_introduced`** bans `Lock` / `Thread` in any module-level `_AUDIO*`
  assignment. R15-C's boundary is about the review **page lifecycle**; `_AUDIO_CUT_LOCK` is the
  Audio **Cutter's** job admission, a concern that did not exist when that test was written, and
  joining `_RENDER_LOCK` instead was rejected on measured grounds. The two lock names are allowed
  **by exact name and by exact value** (`threading.Lock()`), the two slots are asserted to be
  exactly `None` and `{}`, and the `ScanCoordinator` ban stays **absolute for every name** — which
  is the part of that rule genuinely about review. A fourth name has to be argued for there.

## What R15-B is not

It adds no second review surface, no second source-discovery engine, no second silence planner, no
second format table, no second cancellation vocabulary, no second storage classifier, no new
top-level tab, no new progress or notification coordinator, no new environment variable, and no new
`subprocess.run` call site in `gui.py`. It changes no render, playlist, Raw Cutter or Audio Review
behaviour, reaches no Stage-5 request, Qwen prompt, persisted record or cache identity, and grants no
cleanup, deletion, migration or retention authority of any kind.
