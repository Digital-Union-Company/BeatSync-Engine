# CLAUDE.md

Always-loaded constitution for Claude Code (claude.ai/code) in this repository. It is deliberately
short. **Subsystem detail lives in path-scoped rules under `.claude/rules/`**, declared with YAML
`paths:` frontmatter; durable history and acceptance evidence live in `docs/claude/`. See
`docs/claude/README.md` for the map, and `docs/claude/instruction-architecture.md` for why.

**How a path-scoped rule actually loads.** A `paths:` rule is conditional: it enters context when
Claude works with a matching file through the file operations that trigger rule matching — currently
documented as **Read, Write and Edit**. It is *not* triggered by every way a file can be reached. A
`grep`, a `git show`, a build command or a one-off script that happens to mention a matching path does
**not** activate its rule.

**So: before changing a repository file through Bash, a script, `git apply`, a patch or any other
non-Read/Write/Edit path, first Read the target file with the Read tool, or Read the applicable
`.claude/rules/…` file explicitly, so that file's path-scoped contract is in context before you
mutate it.** The rules in this repository are load-bearing contracts, not style notes — editing
`smart_mix.py` or `video_analysis.py` with an unreviewed shell patch is how a documented invariant
gets silently broken.

## What this is

A **Windows-only, portable** Gradio app that turns one audio track + one or more source videos into a
beat-synchronized music video (AMV/GMV). Python 3.13, no PyTorch/Transformers. GPU work is split three
ways: **CuPy CTK** (CUDA analysis), **llama.cpp Vulkan** (Qwen3-VL semantic tagging), **FFmpeg NVENC**
(encoding). All three are optional — every path degrades to CPU.

This repo contains **source only**. `bin/` (portable Python, FFmpeg, llama.cpp, GGUF models), `input/`
and `output/` are runtime directories created by the installer or at import time; they are not tracked.

Licensed AGPL-3.0; this repository is a **modified fork** — `CHANGELOG-FORK.md` is the §5(a)
modification record.

## Commands

```bat
install.bat                     :: one-time: portable Python/FFmpeg/llama.cpp/Qwen GGUF via scripts\install.ps1
run.bat                         :: Gradio UI on http://127.0.0.1:7860 (auto-steps to 7861+ if busy)
```

Running modules directly (portable interpreter; `run.bat` sets `PYTHONPATH=src`, `PYTHONUTF8=1`,
`PYTHONDONTWRITEBYTECODE=1` and puts `bin\ffmpeg` on `PATH`):

```bat
set PY=bin\python-3.13.14-embed-amd64\python.exe

%PY% -X utf8 src\logger.py           :: environment report: Python/CUDA/GPU/FFmpeg/NVENC/librosa
%PY% -X utf8 src\gui.py              :: UI without run.bat
%PY% -X utf8 src\video_processor.py <audio> <video_dir> -o out.mkv --gpu --gpu-encoder h264_nvenc
%PY% -X utf8 src\auto_mode\stage5_qwen_scene_worker.py --request req.json --response resp.json
```

`src/video_processor.py` is the **headless entry point** and the fastest way to exercise the whole
pipeline — same `analyze_beats_auto` → `create_music_video` path as the UI, but it prints everything
instead of routing through the UI's quiet console. It also exposes every creative control as a flag
(`--seed`, `--cut-density`, `--micro-cuts`, `--semantic-emphasis`, `--energy-response`,
`--motion-bias`, `--source-diversity`); those seven values are the reproducible execution contract.
`--repeat-music 1..30` rides alongside them under the same no-`type=` discipline, but is **not** one of
the seven: it changes how long the video is, not how it is edited.

### Tests

```bat
python -m pip install -r requirements-dev.txt    :: pytest only; NOT installed into bin/ by install.ps1
python -m pytest                                 :: whole suite
```

The whole suite runs on **any** recent CPython — no portable runtime, no CUDA, no FFmpeg, no models —
but it is not limited to the fork package. Three distinct tiers, and conflating them is how a false
claim gets made in either direction:

1. **Directly importable, bare-CPython core** — `src/beatsync_fork/*`. Imported normally and tested
   as ordinary code, which is exactly what the stdlib-only hard rule buys.
2. **Upstream seams verified without importing the runtime** — `video_analysis.py`, `gui.py`,
   `stage5_qwen_scene_worker.py`, `stage6_av_planner.py`, `stage4_select.py` and others are reached
   by `ast` inspection, by path-based `importlib` loading, and by AST-extracting real function or
   class bodies and executing them against a synthesised parent package. These are **real
   assertions about real upstream source**, not mocks — but they are seam and structure assertions,
   not integration runs.
3. **Real portable-runtime / end-to-end verification** — not in the suite. Run the CLI on a short
   audio file plus one source video and check the stage timings and the output file. A small
   opt-in tier sits between 2 and 3: `tests/test_audio_mixdown.py` exercises real FFmpeg when
   `BEATSYNC_TEST_FFMPEG` points at the portable build, and skips otherwise.

So: the upstream pipeline modules **cannot be imported** on a bare interpreter, and they are
nevertheless **not untested**. There is no linter or formatter config. Harness conventions and the
deliberate loading tricks: `.claude/rules/test-harness.md`.

## Architecture map

`gui.py` (or `video_processor.main`) → `auto_mode.analyze_beats_auto()` → `video_processor.create_music_video()`.

| Stage | File | Produces |
|---|---|---|
| 1 | `auto_mode/stage1_audio.py` | beat grid + tempo from the percussive HPSS component |
| 2 | `auto_mode/stage2_features.py` | beat-synchronous curves: energy, kick/clap/bass/hihat, novelty, impact, anchors |
| 3 | `auto_mode/stage3_sections.py` | broad musical sections (intro/verse/chorus/drop/build/outro…) |
| 4 | `auto_mode/stage4_select.py` | the deliberate subset of beats that become cuts |
| 5 | `video_analysis.py` + `auto_mode/stage5_qwen_scene_worker.py` | the visual library: scored candidate moments per source |
| 6 | `auto_mode/stage6_av_planner.py` + `video_processor.py` | candidate→segment assignment, then FFmpeg extract/concat/mux |

`analyze_beats_auto` returns `(selected_beats, beat_info)`. **`beat_info` is the pipeline's shared
bus** — `times`, `sections`, `energy_profile`, `rhythm_data`, `audio_visual_profile`,
`video_analysis`, `creative` — and is mutated downstream (`render_info`, `clip_plan_summary`) for the
UI summary. Adding a signal usually means adding a key here, not a new parameter.

## Globally load-bearing invariants

These apply in almost every session. Each has a scoped rule with the full contract.

- **Import order is load-bearing.** `logger.py` owns `setup_environment()`, which mutates
  `CUDA_PATH`/`PATH`/`PYTHONHOME` and reconfigures stdout/stderr to UTF-8. Every entry module calls it
  **before** importing cupy/gradio/cv2. Preserve the
  `from logger import setup_environment; setup_environment()` prologue and the position of later
  imports. `logger.py` also inserts `src/` into `sys.path`, so modules import each other flat
  (`from paths import …`). Importing `paths` creates `input/*` and `output/` as a side effect. →
  `.claude/rules/pipeline-core.md`
- **The hard rule for `src/beatsync_fork/`: nothing in it may import the upstream runtime** (`logger`,
  `paths`, `gradio`, `cupy`, `cv2`, `librosa`, `numpy`). That is what keeps the fork package testable
  on a bare interpreter; `tests/test_no_runtime_dependency.py` enforces it statically and
  dynamically. Several modules cite "CLAUDE.md's hard rule" in their docstrings — this is it. →
  `.claude/rules/fork-package.md`
- **The frame-lock invariant.** `build_frame_aligned_cut_timeline()` quantizes **absolute** cut
  positions to output frames once; segment lengths are frame *differences*. Never reintroduce
  per-segment `round(duration * fps)`. If a clip fails to extract, `create_music_video` **raises**
  rather than concatenating a short timeline. → `.claude/rules/pipeline-core.md`
- **And the invariant is now enforced on the RESULT, not just the plan (FUN R10 Final Frame Fix).**
  **A segment requesting N output frames produces N, or fails clearly** — `rc=0` plus a non-empty
  MP4 is explicitly *not* proof of a correct segment, which is how a clip flush against the end of
  its source silently lost its last frame (3× / 720p25 measured 1499 frames instead of 1500;
  pre-existing, reproduced on pristine `main`). The cause is accurate `-ss` snapping the window
  start **forward** by up to one source frame, invisible mid-file and unrecoverable at EOF — *not*
  the `fps` filter, which produced 29 output frames from 35 input frames every time. The extractor
  captures FFmpeg's own written-frame count via `-progress pipe:1` (free; stderr untouched),
  confirms a suspect count against a **header-only** `nb_frames` read, and takes at most **one**
  corrected re-seek anchored on the source's end with one *source* frame of lead-in. A repeated or
  padded frame is never substituted where a real frame can be decoded; an **unmeasured** count is
  never a refusal. The first attempt's argv is unchanged apart from `-progress`, and 1× is verified
  identical to the accepted baseline frame-checksum for frame-checksum. →
  `.claude/rules/pipeline-core.md`
- **And the timeline may not end PAST the audio (FUN R10 A/V End Alignment).** `end_frame` is
  `seconds_to_frame_count(audio_duration, fps)`, which **rounds**, so music that is not a whole
  number of output frames planned up to half a frame beyond the audio — and final assembly's
  `-shortest` discarded the overhang: **one** frame without B-frames, **two** on an NVENC stream,
  which is the UI default. Hence the owner's real 3× render planning 20852 frames and publishing
  20850, ending 63.7 ms before its own music. **Extraction was never at fault** — the same NVENC
  render on frame-aligned music published 500 of 500 — so measure the plan against the audio before
  suspecting the extractor. The builder now steps the end back one frame only when it would overrun —
  exactly the frame `-shortest` was throwing away, so previously-correct output is unchanged and
  `plan == published`. **The clamp alone only flipped the sign**, because `-shortest` then undercut
  the *audio* by an inconsistent 0–2 PCM packets (77.3 ms on a 14-minute render), so the plan's own
  length is also passed to `concatenate_videos_ffmpeg` as `timeline_seconds` and becomes an
  output-side `-t` on all three audio-muxing branches. `-shortest` is **kept** — it still covers an
  audio file shorter than the plan. The clamp is **arithmetic only and calls nothing** (the builder is
  AST-exec'd against a two-name namespace), bounded to one frame, and inert for every frame-aligned
  fixture in the repo — which is why no existing test saw it. A ~36 ms residual at 720p30 is measured
  and deliberately left open. → `.claude/rules/pipeline-core.md`
- **Stage 5 runs out-of-process** and never loads a model in-process; the response JSON is the only
  semantic authority. The retained request/response JSON files are **intentionally** left behind for
  debugging. → `.claude/rules/stage5-worker.md`
- **Stage-5 cache contract constants.** `CACHE_CONTRACT_VERSION = "stage5_cache_v3"` owns cache
  identity *and* the persisted contract; `ANALYSIS_VERSION = "auto_av_analysis_v8_llama_vulkan_batched"`
  owns candidate scoring, window building and the candidate schema. Bump the right one, never a new
  constant. → `.claude/rules/stage5-cache-identity.md`, `.claude/rules/stage5-cache-durability.md`
- **Persisted Stage-5 semantics are media-neutral.** Stage 5 records intrinsic media truth
  (persistent); Stage 6 and the Director layers own creative interpretation (ephemeral, per render).
  Nothing about the music, the edit style or any creative control may reach a Qwen request, the
  prompt, a persisted record or Stage-5 cache identity. → `.claude/rules/stage5-worker.md`
- **Creative state is a render request, never source or media identity.** The seven resolved controls
  ride on `beat_info["creative"]`; changing one re-plans and never re-analyses. →
  `.claude/rules/creative-controls.md`
- **Repeat Music (FUN R10) extends the timeline AFTER the analysis, never during it.** The music is
  analysed **once**, on the operator's own file; a repeated `pcm_s24le` master is then built, its
  cycle length **measured**, and each cycle's beats, sections and beat-synchronous series re-stamped
  at `k × cycle`. So Stages 1–5 cost the same at 30× as at 1×, and the repeat count has no route to
  Stage-5 identity, a Qwen request or a persisted record — it does not exist as a value in the render
  body until Stage 5 has returned. **1× is the legacy path structurally**: every statement the
  feature adds sits behind a repeat guard, so at 1× neither new module is resolved. Musical cut
  positions repeat; the shots do not — Stage 6 plans one continuous timeline and carries its running
  state across cycle boundaries. → `.claude/rules/music-repeat.md`
- **Music Playlist Mode (R16) makes several songs into ONE audio file BEFORE the analysis, and
  nothing downstream knows.** The queued tracks are frozen at render admission, each is decoded to
  the canonical 48 kHz/stereo/`pcm_s24le` PCM, the runs are stream-copied into one soundtrack
  master, and `local_audio_path` is rebound to it — so `analyze_beats_auto` receives the complete
  ordered soundtrack as its single music file and Stages 1–5 run **once** over the whole thing.
  Three consequences follow for free: **Repeat Playlist repeats the WHOLE ordered playlist**
  because R10's cycle is whatever audio file it was handed (neither R10 module needed a change,
  and neither got one beyond an optional panel *label*); the playlist can reach **no** Stage-5
  cache identity, Qwen request or persisted record, because the music has only ever reached Stage 5
  as one audio file; and `video_processor.py` needed no playlist awareness, exactly as it needed no
  repeat awareness. The master's **sample count must equal the sum of the decoded tracks', exactly**
  — an unmeasurable header is a third answer, never a refusal — and a queued track that is missing,
  changed, unreadable or undecodable **fails the render** rather than yielding a shorter soundtrack.
  **Single Track is the legacy render structurally**: every reference to either new module sits
  behind a playlist guard (the only added statements outside one are two bare declarations and two
  truthiness tests), and the candidate's single-track output is frame-checksum identical to
  pristine `13cdfa48`.
  Shuffle is an explicit seeded one-time reorder — there is no randomness on the render path. →
  `.claude/rules/music-playlist.md`
- **Auto Repeat to Fit (7a) DECIDES a repeat count instead of reading one — by asking the shipped
  planner, never by summing durations.** R7.3's fourth `When voice clips do not fit` mode: the
  **smallest** count in 1…30 for which every selected voice clip has a full-length placement. The
  oracle is `audio_mix.plan_voice_placements` called **unmodified** under `strict` — which returns a
  plan only when every clip got a whole legal placement, so *"is this length feasible?"* and *"does
  strict succeed?"* are the same question. **`audio_mix.py` is not modified at all**, and the new
  value lives outside `OVERFLOW_POLICIES` because it is a statement about the length of the music,
  not about what may be done to a clip. Measured: a 20 s clip against a 30 s cycle whose drop-free
  stretches are at most 17 s is refused at **all thirty** counts, while every duration sum admits it
  at 1× — repeating the music tiles the *avoided* spans too, which is also why the scan is
  **ascending and exhaustive** rather than a bisection. Stages 1–5 still run **once**: the
  resolution sits immediately after the one `analyze_beats_auto` call, which is the earliest safe
  point because the beat grid and sections it needs come from Stages 1–3 *inside* that same call.
  **One** decode serves the whole search (`music_repeater` split into `prepare_cycle` /
  `repeat_prepared_cycle`, with `build_repeated_music` unchanged in every observable respect) and
  only the chosen count is concatenated. The manual slider is **neutralised, never read** — forced
  to 1 at the boundary — and disabled by `interactive=`, **never** `value=`, so the operator's own
  number survives; it is the one widget this feature writes, pinned as an exact list of one.
  Capacity reuses the one calculator with a stricter peak (the **mixdown** moment is `2N × cycle`
  and automatic mode always has voice), and **refuses** rather than lowering the count. Variant Lab
  needed no change: the declaration rides on the already-batch-frozen `voice_overflow`. →
  `.claude/rules/auto-repeat.md`
- **And a capacity gate belongs AT the write, counting only what is still unwritten (R2).** V1 ran
  its verdict *after* `prepare_cycle` had already decoded a full-length PCM master, so the one write
  automatic mode makes before a count exists was unguarded — as was the **manual** Single Track
  repeat, which R16 had deliberately left open, and the **mixed master**, which had no gate on any
  path including a plain 1× Audio Layers render. There is now one gate at each of the four write
  boundaries, all delegating to the single calculator, which moved to
  `beatsync_fork/audio_master.py` — moved, not copied, re-exported, and **renamed because R10 must
  not know a playlist exists**. The figure is the **requirement** (what is still to be written), not
  the **occupancy** (what exists at once): free space already excludes everything on disk, so R16's
  gate double-counted the playlist master by a whole cycle while omitting the mixed master
  entirely — wrong in both directions at once. `capacity_for` lost its `playlist` flag because the
  corrected figure made it change nothing. 1× is no longer an unconditional pass (the mixed master
  is still a write), the decoded cycle is released the moment the master exists, a truncated or
  non-canonical cycle is **refused** rather than measured, the repeated master is verified by
  **exact sample count**, and both phases plus the mixdown clean up on *every* exception rather than
  on two anticipated types. An **unmeasured** quantity is still never a refusal. →
  `.claude/rules/audio-capacity.md`, `.claude/rules/auto-repeat.md`
- **And a gate PREDICTS, so the first write is also BOUNDED (R3).** A verdict reasons about a
  *length*, and the first PCM write is the one boundary with no trustworthy length yet. Two holes an
  estimate cannot close, both measured on the R2 tree first: an **unusable** estimate made the gate
  vacuous — `master_bytes(0.0)` is 0, a zero requirement skips the space comparison, and `gui.py`
  passes exactly that whenever `beat_info['audio_duration']` is missing, so `is not None` armed a
  gate that protected nothing — and an **underestimate** admitted 3 456 102 bytes on a 292 096-byte
  allowance. So `audio_master.decode_write_bound` (the smaller of the format ceiling and
  `free − reserve`) rides both the cycle decode and the playlist's per-track decode as FFmpeg's own
  `-fs`. **Reaching the bound is a refusal, because `rc=0` cannot report it**: `-fs` stops FFmpeg,
  exits **0**, and FFmpeg then rewrites the WAV header to match what it wrote, so a 12.0 s source
  under a 1 MB limit produced a self-consistent 3.669333 s file that R2's format, truncation *and*
  header-versus-probe checks all accepted as a complete cycle — silently shortening the operator's
  music, the one outcome worse than refusing. `produced >= limit` is exact (a natural finish stops at
  its true size) and is checked **before** any geometry is read. An unmeasured volume bounds nothing
  beyond the ceiling, so a valid input is never rejected for want of an estimate — **an unavailable
  measurement and a measured insufficiency are different answers.** Separately, an unreadable header
  is no longer permission to skip the **exact** sample-count check: ffprobe's `duration_ts` in a
  `1/sample_rate` time base is tried second (R16's own instrument, its reading rule now shared from
  `audio_master`), and a genuine double failure **refuses** for the decoded cycle and the repeated
  master alike. R3 changed **no** timeline, extraction or assembly module.
  → `.claude/rules/audio-capacity.md`, `.claude/rules/music-repeat.md`
- **And one bound per ARTIFACT is not a bound on the JOB (R4).** R3 derived the bound once, before
  the playlist's decode loop, and reused it for every track — but each decoded track stays on disk
  until the join has read it, so the allowance was handed out again each time. Measured on the R3
  tree before editing: three fixtures whose containers declared **0.2 s** each decoded to 5 184 102
  bytes against a 2 216 102-byte allowance, **2.34×**, with every individual track passing
  `reached_by` honestly. So the bound is now the **remaining** allowance — the one opening free-space
  measurement less the **measured** sizes of what this invocation already wrote. Measured once so the
  budget cannot grow back mid-playlist, and *subtracted* rather than re-measured because free space
  already excludes what is on disk and doing both would count every finished track twice. **`-fs` is
  a stop-when-exceeded, not a byte reservation** — R3's "at most one packet" is measured false, up to
  **259 366 bytes** across 31 bounded decodes, so `FS_OVERSHOOT_MARGIN_BYTES` is the gap between what
  FFmpeg is told and what it may write (bounded in absolute terms, not proportional: it peaks near a
  5 MB limit and *falls* to 154 854 at 30 MB, which is why a constant is the right shape and why it
  is ~32× the worst case). And because the decoded runs are then measured exactly, the **join** is
  checked before it runs — its own WAV ceiling and the room left beside the tracks — by the same
  calculator, with no estimate and no margin, since a `-c copy` of measured runs carries no `-fs`.
  One honest consequence: the builder's `impossible` branch that R3 recorded as unreachable **is now
  live**, and that comment is corrected rather than left standing. An ordinary playlist is
  byte-identical, same SHA-256 as one built with no `-fs` anywhere.
  → `.claude/rules/audio-capacity.md`, `.claude/rules/music-playlist.md`
- **The Audio Cutter Folder Batch (R15-B) is the shipped single cut applied to many files, and
  nothing more.** `audio_cutter` is called unchanged once per source;
  `audio_batch.BatchSettings.as_settings()` returns the **exact** dict `gui._audio_settings`
  produces, pinned against that resolver's own `Return` node, so the six cutting controls are the
  *same widgets* both modes read and a batch provably cannot be tuned differently. **R15-A stayed
  cancelled** — one result per source from its **first** audio stream, measured by publishing a
  **1ch** clip from an MKV whose second track is stereo (channel layout is preserved by omission, so
  the published channel count *is* which stream was decoded). A video with **no audio stream** is
  `skipped` with a stated reason, never `failed`, and "FFprobe failed" is told apart from "no audio
  stream" from the **raw probe output**, because `parse_probe().has_audio` answers `False` for both.
  Clips are **staged, validated by FFprobe, then published by one no-replace same-directory
  rename** — and the staging marker sits *before* the extension, because FFmpeg infers its muxer
  from the extension and a name ending in `.part` writes nothing at all (measured, on all five
  sources of the first real run). Admission is a **new narrow mutex, deliberately not
  `_RENDER_LOCK`**: it serialises Single File against Folder Batch and nothing else, because the
  Audio Cutter touches neither `input/processing` nor `output/` nor a render's sources. Cancel
  **terminates and reaps the live FFmpeg child** rather than waiting it out, which is the one thing
  the Raw Cutter's boundary-only stop does not do. The review handoff is **R15-C's, untouched** — a
  `MODE_BATCH` record into the existing `audio_handoff_state`, so there is no second review surface
  and no second source-discovery engine.
  **And the mutex is taken FIRST, before any probing (R2/F2).** V1 validated ahead of it — an
  `-encoders` child, an FFprobe of the operator's file, a **full recursive folder scan** — so a
  competing press whose scan spanned the active job's release was measured *acquiring the lock* and
  running as a delayed second job. Only pure widget resolution may precede admission now; every
  refusal message and the validation order are unchanged. **A Cancel names the batch it belongs to
  (R2/F1):** `_AUDIO_BATCH_JOB` holds `(invocation_id, job)` and the id rides in that page's own
  `gr.State`, because V1's argument-less handler let a stale press cancel the *next* batch and let a
  second browser session both stop and **read the panel of** a batch it did not own. A page that
  never ran a batch holds `''` and matches nothing, so cross-session refusal is structural — and a
  **refused** competing Start can no longer overwrite or clear the running batch's panel facts.
  **A refused press also writes NOTHING to that `gr.State` (R3/F1)**: a refusal is *delivered* to a
  session that may have its own batch running — a rapid double-press on Start was measured doing
  exactly that — so publishing `''` there disarmed that session's Cancel until the next running
  frame. It yields `gr.skip()`, and only an admitted batch may clear the slot; the same correction
  `UX-RENDER-ACTIVITY R2/F1` already made for `render_invocation_state`. →
  `.claude/rules/audio-batch.md`
- **Cancellation (C3-R1A, extended into Stage 5 by FUN Stage-5 Cancel).** Exactly one
  `RenderLifecycle` per top-level render event — one Create Music Video click, or the **whole**
  2–4-candidate batch. FFmpeg-class children are terminated *and reaped* before `RenderCancelled`
  propagates. **Stage 5 is cancellable during the pass**: the token now reaches `video_analysis.py`
  and the Qwen worker wait, which tree-terminates the worker *and* its `llama-server` grandchild;
  C3-R1A's `BOUNDARY_ONLY_CANCEL` clause for Stage 5 is superseded, after an owner incident in which
  a cold library kept analysing for about an hour after Cancel. The worker **process** still holds no
  token, Stages 1–3 are still uncancellable mid-stage, a cancellation adds **no cache write path**,
  and completed records survive. `RenderCancelled` is an ordinary `Exception`, so every broad
  `except Exception` on the render path must name it **before** the generic handler — the two that
  matter most are Stage 5's serial retry and `analyze_beats_auto`'s Stage-5 handler, which would
  otherwise have continued into Stage 6 on fallback sampling. Abandoning a stream is **not** a
  Cancel, only a plain string enters `gr.State`, and the durable promotion is the one SUCCESS commit
  point. → `.claude/rules/render-worker.md`, `.claude/rules/variant-lab.md` (C3-R1A),
  `.claude/rules/pipeline-core.md`
- **The Stage-5 cache directory is resolved per invocation, and is not part of identity.**
  `input/video_analysis_cache` is the local default; a per-user setting at
  `%LOCALAPPDATA%\BeatSync\shared-config.json` — deliberately outside every checkout — can point
  every installation at one shared folder. Records are portable *because* the directory was never a
  signature component, so this is a location change, never a migration: `CACHE_CONTRACT_VERSION` and
  `ANALYSIS_VERSION` are untouched. Retained Qwen worker request/response JSON stays local. →
  `.claude/rules/shared-analysis-cache.md`, `.claude/rules/stage5-cache-identity.md`
- **Progress is structured, not printed.** In GUI runs stdout/stderr go to a discarded `QuietConsole`,
  so a plain `print()` inside the pipeline is invisible in the UI — emit a `ProgressEvent`. Never
  touch a Gradio component from a worker thread, and never invent an ETA. →
  `.claude/rules/progress-events.md`
- **Create Music Video is gated on an explicitly confirmed source set**, identified by a
  `SourceSnapshot` (ordered path + size + mtime_ns, mode, scan root, recursive flag), not a count. →
  `.claude/rules/input-gate.md`
- **Windows-only by construction**: `.exe` paths, `CREATE_NO_WINDOW`, `chcp 65001`, PowerShell
  installer, embedded-Python `._pth` patched to include `..\..\src`. →
  `.claude/rules/platform-and-packaging.md`
- **Upstream files are touched only at small call sites marked `# [FORK]`.** Grep for `[FORK]` to
  enumerate the entire divergence surface.

## Hard safety floor

The full, operative policies are `.claude/rules/operating-policies.md` (unscoped, always active:
`DU-REPO-WORKFLOW-v1`, `PCBUS-HK-v1`, `PCBUS-WATCHDOG-v1`, `PCBUS-PF-v2`). Read it before any
repository mutation, any wait on an external result, **and any task that creates files outside this
repository** — that file carries the operative storage, ownership, retention and quarantine rules.
The non-negotiables, restated here deliberately because getting one wrong is expensive:

- **Never force-push and never rewrite published history** unless the task explicitly authorizes it.
  Push the branch the task was done on; never push implementation work directly to `main`; never merge
  a PR unless explicitly authorized.
- **Authorized work left only on local disk is not finished.** Complete it, verify the full diff and
  the applicable checks, commit, push, then verify `LOCAL_HEAD == REMOTE_BRANCH_HEAD` against the
  *actual* remote. Never commit or push merely to make a failed task look complete — stop and report
  the blocker. An explicit READ ONLY / NO COMMIT / NO PUSH instruction overrides this default.
- **Never `git add .`** — stage explicit authorized paths, and preserve pre-existing uncommitted work
  outside task scope.
- **Temporary work goes outside the repository** — `Storage Policy: PCBUS-PF-v2`. New task work goes
  in an **exclusively claimed** workspace under this machine's declared `PROJECT_HOT_WORKSPACE_ROOT`
  (`<HOT>`); retained evidence, reviews, playtests, backups and exports go under its declared
  `PROJECT_FILES_ROOT` (`<DURABLE>`). Root values come from the machine's own verified configuration
  and are **not** hardcoded here. **The `C:\tmp\…` convention is retired for new work**; workspaces
  and evidence already there stay put and are never migrated, rewritten or cleaned as housekeeping.
  **If this machine's two roots are not declared, or a declared root is unavailable, stop and ask** —
  never guess a drive letter, never fall back to `C:\tmp` or `%TEMP%`, never create a compatibility
  junction. Plan the location before creating the file; temp storage is a workspace, never an archive.
  The operative rules — ownership, nesting, capacity, retention classes, copy-verify-release ordering
  and quarantine — are in `.claude/rules/operating-policies.md`. Stronger BeatSync-specific retention
  rules override them, and none of this grants new Git, cleanup, migration or deployment authority.
- **`input/video_analysis_cache/` and `output/` are preserved by policy**, `.gitignore`
  notwithstanding — the cache is deliberately retained (including the retained Qwen request/response
  JSON) and `output/` holds the user's rendered videos. Never clear either as housekeeping, and never
  destroy audit / acceptance / verification evidence because a milestone completed. **A configured
  *shared* analysis cache carries the same protection and more**: it is read by several
  installations, so clearing it costs every one of them — including the production install nobody is
  currently looking at. The only path that may ever delete from it is the operator's own Cache
  Management button, behind its confirmation, and it warns that the folder is shared first.
- **Clean up only what your own task created.** Never infer staleness from age, never disturb another
  session's files, and never remove, prune or reset a git worktree or clone as housekeeping.
- **Waiting on an external result**: after at most **20 minutes** without a surfaced terminal state,
  run a fresh, independent, **read-only** query against the authoritative source and surface an
  interim status. Silence is not evidence of "still running". A recheck never authorizes a rerun,
  retry, `workflow_dispatch`, empty commit or force push. (`jq` is **not** installed in this machine's
  Git Bash — use `gh --jq`.)

## Environment variables

All optional tuning knobs; the table is in `.claude/rules/pipeline-core.md`. The ones that matter most
often: `BEATSYNC_DISABLE_QWEN=1` (deterministic analysis only), `BEATSYNC_QWEN_MAX_WINDOWS` /
`_FRAME_WIDTH` / `_MAX_NEW_TOKENS` (the three settings that **do** re-key the Stage-5 cache), and
`GRADIO_SERVER_PORT`.
