---
paths:
  - "src/music_repeater.py"
  - "src/beatsync_fork/music_repeat.py"
  - "tests/test_music_repeat.py"
---
> Scoped rule. The always-loaded constitution is the root `CLAUDE.md`; operating policies are in
> `.claude/rules/operating-policies.md`.

# Repeat Music 1×–30× (FUN R10)

Play the selected song up to thirty times and render a **full-length music video whose later
repetitions contain newly planned shots**. Concatenating thirty copies of one render is explicitly
not the feature, and nothing here may become that.

```
ORIGINAL MUSIC ──▶ Stages 1-5 (ONCE)  ──▶ selected_beats + beat_info
ORIGINAL MUSIC ──▶ decode + concat N  ──▶ repeated master WAV, measured cycle length
beat_info + the MEASURED cycle         ──▶ extend_beat_info  ──▶ ONE extended timeline
create_music_video(repeated master, extended beats, extended beat_info)
```

Two modules, one direction:

| module | owns | may not |
|---|---|---|
| `beatsync_fork/music_repeat.py` | the control, the repeated geometry, the whole timeline extension, the read-out text | touch the filesystem, FFmpeg, a clock or randomness |
| `music_repeater.py` | the one FFmpeg decode-and-concatenate, the duration verification, the scratch lifetime | decide what a repeat *means* |

`music_repeater` imports the pure one; never the reverse. It is `audio_mixdown`'s structural
sibling — same pure/runtime split, same `session_dir` scratch ownership, same loud-failure
discipline — and deliberately **not** part of it: a repeat failure is about this render's own
generated artifact and the operator's repeat count, not about their voice clips or SFX library, so
`MusicRepeatError` is a plain `Exception` and the three `except audio_mixdown.AudioMixError`
handlers in the render body keep meaning exactly what they meant before.

## What R16 Music Playlist Mode did to this feature, which is almost nothing

**The cycle is whatever audio file R10 was handed, and that contract is what made Repeat Playlist
free.** By the time `build_repeated_music` runs on a playlist render, `local_audio_path` has been
rebound to the joined soundtrack master, so the cycle R10 measures *is* the complete ordered
playlist. The owner's deferred question — repeat the whole playlist, or each song? — is therefore
settled as **the whole playlist**, structurally rather than by a branch. Neither module here grew a
playlist parameter, a playlist import or a playlist branch, and a test asserts their *executable*
source never mentions one.

The one change: `summary_line` gained an optional `label`, defaulting to the pre-R16
`REPEAT MUSIC`, so the success panel can name the control the operator actually saw
(`REPEAT PLAYLIST` when the music is a playlist). It is a **label**, not a feature flag — the
arithmetic, the measured cycle and the total all still come from this one function reading this one
bus record, so there is still no second formatter and this module still cannot tell a playlist from
a single track. Full contract: `.claude/rules/music-playlist.md`.

## 1× is the legacy render structurally, not by value

**Every statement the feature adds to `_process_video_impl` sits behind a repeat guard** —
`music_repeat > 1` for the work, `repeated_master_path` for the cleanup and the panel line. At 1×
neither new module is even *resolved*, no file is built, no array is rebuilt and no added statement
runs. `tests/test_music_repeat.py::test_every_repeat_statement_in_the_render_body_is_behind_a_repeat_guard`
walks the real AST and asserts exactly that.

That is not stylistic. Several suites AST-extract `_process_video_impl`,
`_process_video_guarded_unlocked`, `process_video_guarded` and `render_selected_variants_guarded`
and execute them against synthesised namespaces that contain **neither** module; they pass
precisely because a 1× render never looks them up. The same constraint is why all three handler
defaults are the integer literal `1` rather than `fork_music_repeat.DEFAULT_REPEAT` — measured, not
assumed: the first draft used the constant in `process_video_guarded` and took the progress-seam
suite down at def-time. A test pins the literal equal to the real constant.

**Verified against pristine `main`** (`b90c265f`, a `--no-hardlinks` clone, the same portable
interpreter, a hash-identical FFmpeg, the identical argv): one `framemd5` digest
(`e123ef0a…`, 600 frames), one audio PCM hash (`efec99d1…`, 2 880 000 bytes) and an **empty diff**
over 83 normalised pipeline-fact lines. The *container* hash differs and a same-code control proves
why — Matroska writes a random SegmentUID, so two runs of pristine `main` differ from each other
too. **Do not use a container hash as the instrument here.**

## The control

`normalize_repeat` mirrors `creative.normalize_control`'s explicit type boundary: `bool` rejected
first, whole ints and whole floats clamped into 1…30, plain decimal strings accepted, and a
**fractional** value falling back to 1 rather than being floored — `4.5` is not a request for four
repetitions and truncating would render a length nobody chose. Nothing may raise mid-render.

Normalisation happens **once**, at the render boundary in `_process_video_guarded_unlocked`, beside
the creative profile and both mix configs, so `_process_video_impl` branches on a plain int it can
trust. The `!= 1` pre-check in front of it is the explicit legacy branch this repository prefers
over "the new code with a neutral value"; every other value, valid or malformed, goes through the
one normaliser, so there is no second interpretation of what a repeat count means. A test asserts
`gui.py` contains exactly one `normalize_repeat(` call.

## The audio master: decode once, concatenate, then verify

```
1. ffmpeg -i <music> -vn -map 0:a:0 -c:a pcm_s24le -ar 48000 -ac 2   cycle.wav
2. ffmpeg -f concat -safe 0 -i list.txt -c copy                      repeated.wav
3. probe repeated.wav; require |produced - N × cycle| <= 1 ms, or FAIL THE RENDER
```

- **`-stream_loop` was rejected.** It loops by seeking the *input* back to the start, so for a
  compressed source the decoder's delay/padding handling and the loop's timestamp continuity both
  become part of the result, and neither is something this feature can measure or promise. Decoding
  once to PCM and stream-copying that exact byte run makes every repetition bit-identical to the
  first by construction and leaves nothing between two cycles for a gap to live in.
  **Measured:** the three cycles of a real 3× master are byte-identical PCM (`892a2370…`).
- **`-vn -map 0:a:0` is load-bearing**, not tidiness: an MP3 with embedded cover art presents a
  video stream, and an MKV may carry several audio tracks. The first audio stream is the one
  BeatSync analysed, so it is the one that must be repeated.
- **Step 3 is a contract, not a sanity check.** The frame-locked timeline is derived from the
  rendered audio file's duration while the analysis is stamped at multiples of `cycle_seconds`, so a
  master that is not exactly `N` cycles long would shift every cut after the first repetition.
- **`cycle_seconds` is the MEASURED duration of the produced cycle**, never the analysis window's
  own `len(y) / sr`. The two differ by well under a millisecond, and thirty cycles is where that
  stops being nothing.
- **The master lives in `session_dir`**, never `get_processing_dir()`, which `create_music_video`
  clears at the start of every render — the same rule and the same reason as
  `audio_mixdown.master_path_for`. It is invocation-owned scratch with a fresh uuid path, discarded
  on success, failure and cancellation alike; the two intermediates are removed by the function's
  own `finally`. The operator's music file is opened read-only and nothing is ever written into
  their Media Library.
- **There is no fallback to one repetition.** Finishing a three-minute video for an operator who
  asked for fifteen minutes is a plausible-looking render that silently ignored the request, which
  is exactly what Audio Layers refuses to do for voice. A failure is `UNKNOWN_FATAL` — fail-closed,
  because this repository has no structured FFmpeg diagnostic classification able to tell a broken
  binary from a full disk.

## The timeline extension

Applied **after** `analyze_beats_auto` returns. Three consequences, and all three are the point:

- Stages 1–5 run **once** at every repeat count. Measured peak working set: **482.3 MB at 30×
  against 475.3 MB at 1×** on the same fixture.
- The repeat count **cannot reach Stage-5 cache identity, a Qwen request, the prompt or a persisted
  record** — not by policy but because it does not exist as a value in the render body until after
  Stage 5 has returned. `CACHE_CONTRACT_VERSION` and `ANALYSIS_VERSION` are untouched and no cache
  payload gained a field. A test asserts both names are absent from `video_analysis.py`, the Qwen
  worker, every `auto_mode` stage, `stage_cache.py`, `analysis_cache.py` and `library_prep.py`.
- `audio_visual_profile` is already finished and is **deliberately left describing the track**.

`extend_beat_info` returns **new** containers and mutates nothing it was handed, so the analysis
result and the process-local Stage-3 cache entry behind it stay exactly as they were. What it
replaces, and nothing else:

```
times            every beat of every cycle, at  times[k] + c * cycle_seconds
selected_times   the same MUSICAL cut positions, once per cycle
sections         re-stamped, re-indexed, each cycle closed onto [c*D, (c+1)*D)
rhythm_patterns  rebuilt from the extended sections
energy_profile   the four BEAT-SYNCHRONOUS series tiled
rhythm_data      all thirteen series tiled
selection_info   tiled and re-pointed at the extended sections
audio_duration   repeat * cycle_seconds
music_repeat     the diagnostics record -- reporting only, read by `summary_line` alone
```

Three details that are easy to get wrong:

- **Only arrays whose length equals the original beat count are tiled.** `energy_profile`
  legitimately carries three *frame-rate* curves (`rms`, `spectral_centroid`, `zcr`) that are
  already not beat-aligned and that the planner's own `_interp_feature` check already ignores.
  Tiling those would invent an alignment nobody has; dropping them would change what a 1× render
  carries. A mis-sized series is returned **untouched**, never forced.
- **Each cycle is closed onto the grid.** Stage 3's last section ends at the analysis window's own
  duration, a hair short of the rendered cycle, and `stage6_av_planner._section_at` does a
  half-open scan that falls back to the **last** section when nothing matches — so without closure
  every cycle boundary would leave a sub-millisecond hole in which every lookup resolved to the
  final cycle's final section. Only the first start and the last end of each cycle are moved, and
  only when that keeps the section non-empty; interior boundaries are never touched.
- **Section indices are unique across the whole extended list**, because `rhythm_patterns` is keyed
  by index and `selection_info` points at section objects.

**Musical cut positions repeat; the edit does not.** Stage 6 then plans one continuous timeline over
the whole duration, carrying its running state — the recent-candidate and recent-source windows, the
usage counter and the seeded selection stream — across cycle boundaries. Measured on the real
planner over a 3× timeline: cycle 1 differs from cycle 0 in **10 of 11** cuts and cycle 2 in
**11 of 11**, with 21 distinct candidate moments over 34 cuts, and the same inputs reproduce the
same plan exactly. With a one-candidate library the cycles *are* identical — a test pins that too,
so the variety is demonstrably a property of the library rather than of randomness.

## What the rest of the app does with it

- **`video_processor.py` is untouched by this feature.** `create_music_video` renders whatever audio
  file and whatever beat array it is handed, which is exactly why R10 needed no second render
  engine; a test asserts the three render functions mention none of its names. The frame-lock
  invariant is unchanged and the repeat is simply part of the one timeline it quantises.
- **Voice and SFX are placed against the EXTENDED timeline.** The mixdown's `music_path` is
  `render_audio_path` (`repeated_master_path or local_audio_path` — at 1× the original path
  *object*), and `music_duration`, `beat_times` and `sections` all come from the extended bus.
  Measured at 5×: five 6 s clips placed at 1.3 / 10.7 / 20.0 / 30.7 / 40.0 s, three of them past the
  first repetition, none skipped and none trimmed.
- **Progress uses the existing model.** Two Stage-6 `STATE` events under `phase="music_repeat"`
  report the preparation; Stage 6 then counts against the whole timeline. No new stage, no new
  counter, no ETA.
- **Cancellation uses the existing `RenderLifecycle`.** `build_repeated_music` has its own small
  cancellable runner (a process handle belongs to the frame that creates it — the same reason
  `audio_mixdown` does not share `ffmpeg_processing`'s), and `RenderCancelled` propagates
  **unchanged**: re-typing it would report a user's Stop as a repeat failure, and in a batch would
  describe a cancelled candidate as a problem with their repeat count. A cancelled preparation
  leaves no truncated WAV — measured at 0.05 / 0.10 / 0.18 s into a 30× concatenate, scratch empty
  every time.
- **It is a render request, not source identity and not a creative value.** The slider is wired into
  no source or preparation handler, so changing it cannot clear a confirmation (measured in the
  browser: the snapshot id survives 1 → 5 → 12 → 1 → 3). It has **zero writers** — Variant Lab must
  never vary it, because the length of the video is the operator's decision, not a value to
  randomise — and the names `repeat_music` / `music_repeat` appear in none of `creative.py`,
  `creative_recipe.py`, `variant_lab.py`, `variant_batch.py`, `presets.py`, `director.py`,
  `freestyle.py` or `render_batch.py`.
- **The Variant Lab batch freezes it once**, from its own submitted arguments, before the candidate
  loop — exactly as it freezes the audio file, the source set, the encoder and `voice_overflow`.
  Comparing candidates is only meaningful when the thing that differs between them is their creative
  settings. Measured: both candidates of a 2× batch rendered 1200 frames / 40.000000 s with
  different visual content.
- **`--repeat-music` is the headless parity**, with the six creative flags' discipline: optional,
  `default=None`, **no argparse `type=`**. It **refuses** to combine with `-s`/`-e`, because
  trimming the analysis window and repeating it have two incompatible readings (and
  `create_music_video` would re-apply the same window to the repeated master and clamp it back to
  one excerpt). The GUI has no trim controls, so the feature is unrestricted there.

## Two pre-existing defects this feature surfaced, and did not itself fix

> **Both have since been corrected, in the extractor / frame-lock contract rather than here.** The
> flush-at-EOF frame loss below was fixed by the FUN R10 Final Frame Fix, and the owner's real 3×
> render then exposed a second, unrelated one: the timeline's end is `round(audio_duration × fps)`,
> which for music that is not a whole number of frames plans up to half a frame past the audio, and
> `-shortest` discards the overhang — one frame on a stream without B-frames, **two** on an NVENC
> stream. Neither is caused by Repeat Music and neither was fixed inside it: both live in
> `.claude/rules/pipeline-core.md`. The repeat count is still not a parameter of either correction,
> and `video_processor.py`'s only change is the end-boundary clamp in
> `build_frame_aligned_cut_timeline`, which a 1× render takes identically.
>
> One consequence for this rule's own measurements: `cycle_seconds` is a *measured* duration and is
> almost never a whole number of output frames, so a repeated master's total is almost always in the
> clamped case. A repeated render's published frame count is therefore
> `floor(repeat × cycle_seconds × fps)` rather than `round(...)` whenever the two differ — at most one
> frame, and the same rule a 1× render of the same music follows.

A clip positioned **flush against the end of a source** loses its last frame:
`start=28.84s, dur=1.16s` on a 30.00 s source yields 28 frames instead of 29 at 25 fps, and 34
instead of 35 at 30 fps — **identically on pristine `main`'s own extractor**, so R10 does not cause
it. A longer timeline draws more clips from the same sources and therefore meets the case more
often (a 3× 720p25 render measured 1499 frames instead of 1500). The cause is
`extract_clip_segment_ffmpeg_detailed` plus a planner `start_time` clamped to
`video_duration - source_duration`, with `create_music_video` not verifying the frames a clip
actually produced. It belongs to the extractor / frame-lock contract in
`.claude/rules/pipeline-core.md`, and fixing it inside a creative feature would be exactly the kind
of unscoped change this repository's rule layout exists to prevent.

## What Auto Repeat to Fit did to this feature, which is one split and nothing else

**Auto Repeat to Fit** — choosing the smallest repeat count up to 30 that makes a voice selection
placeable — now exists and is **still not part of R10**. It lives in
`beatsync_fork/auto_repeat.py`; full contract in `.claude/rules/auto-repeat.md`. It is decided by
actual placement feasibility, never by summing durations, which is the correction
`.claude/rules/audio-mixdown.md` records for R7.3.

One change reached this feature, and it is an **extraction**: automatic mode has to know how long
one repetition is *before* it can choose how many to make, so `build_repeated_music`'s own body is
now two named halves.

```
prepare_cycle(music, session_dir)      step 1 alone: decode to canonical PCM + MEASURE. Takes NO count.
repeat_prepared_cycle(cycle, n, ...)   steps 2-3 alone: concatenate + verify the arithmetic
build_repeated_music(...)              = the two, in order, with the cycle discarded by its finally
```

- **`build_repeated_music` is unchanged in every observable respect**: the same 1× refusal *before
  any decode*, the same validation order, the same messages, the same verification, the same
  discards, and the same `RepeatedMusic` with `prepare_seconds` still spanning both FFmpeg runs.
  Every existing caller — production and test — is unaffected.
- **There is still exactly one decode argv and one concat argv in the module**, asserted over the
  real call sites, so there is still one answer to "how long is one repetition?".
- **`prepare_cycle` takes no repeat count, deliberately.** The rule that 1× is a programming error
  belongs to the *repeat*, not to the decode: automatic mode legitimately decodes a cycle and then
  resolves 1×, in which case no master is built and the original file stays the render audio
  exactly as it does on the legacy path.
- **Ownership of the cycle moved, and that is the point.** `repeat_prepared_cycle` does **not**
  remove it — on the automatic path that same cycle may already have answered thirty feasibility
  questions, so the one frame that knows when it is finished with it removes it. For a manual
  repeat that is `build_repeated_music`'s own `finally`; for an automatic one it is
  `_process_video_impl`'s, behind an auto-repeat guard, exactly as it discards the mixed and
  repeated masters.
- **The timeline extension is reused, not restated.** `extend_times` / `extend_sections` /
  `total_seconds` are what the resolver builds every candidate's geometry from, and equality
  against all three is asserted — so the resolver and the render cannot drift apart. The resolver
  additionally probes **1× with the LEGACY geometry**, because the render body's own
  `music_repeat > 1` guard means `extend_beat_info` is never called there.
- **The slider gained its first writer**, `voice_overflow.change`, pinned as an exact list of one
  and permitted to change `interactive=` only — never `value=`. See `.claude/rules/auto-repeat.md`
  for why that is an extension of the zero-writer rule's purpose rather than a weakening of it.

## Not implemented, and deliberately so

**An arbitrary target output duration** — "make it about ten minutes" — is a different feature
asking a different question (which count is *closest*, not which is *smallest that fits*), and
mixing the two would make Auto Repeat to Fit's promise ambiguous. There is still **no CLI flag**
for voice, so the headless entry point has no clips to fit and its argv is untouched.


## R2 — both phases are now guarded write boundaries

[FORK] Auto Repeat to Fit R2 closed the gap R16 recorded here as "fixing it belongs in a task
permitted to change `music_repeater.py`". **The manual Single Track repeat now has the same
WAV-format and scratch-capacity protection the playlist has had since R16-R2**, and it has it at
the two places that actually write:

- `prepare_cycle(..., estimated_seconds=...)` → `cycle_capacity` guards the **first PCM write**.
  The length is an *estimate* (the artifact cannot be measured before it exists), so the verdict
  says "about". **R3 replaced R2's `estimated_seconds is None` skip** — see below.
- `repeat_prepared_cycle(...)` → `repeat_capacity` guards the **concatenation**, `guaranteed=True`,
  from the measured cycle. Every one of the four shapes — manual or automatic, single track or
  playlist — comes through this one gate.

Both delegate to the one calculator in `beatsync_fork/audio_master.py`; see
`.claude/rules/audio-capacity.md`, including why that module is not called `music_playlist`.

### `MusicRepeatRequestError`, and why it is a subclass

The WAV format ceiling is a fact about the **request** — the music file and the count, both frozen
for a whole Variant Lab batch — so every candidate would hit it identically and `gui.py` maps it to
`SHARED_FATAL`. Space stays `MusicRepeatError` → `UNKNOWN_FATAL`, fail-closed. It is a **subclass**
deliberately: every pre-existing `except MusicRepeatError` still catches it, so a caller that has
not learned the split keeps the conservative classification rather than losing the refusal. The
`gui.py` handler is therefore ordered **before** the base clause, and a test pins that order —
behind it, it would never run.


## R3 — the first write is BOUNDED, and a geometry has two instruments

R2's gate is a prediction about a length, and this is the one boundary with no trustworthy length
yet. Two holes an estimate cannot close, both measured on the R2 tree before being changed:

**An unusable estimate made the gate vacuous.** `master_bytes(0.0)` is `0`, a zero requirement skips
the space comparison, and the verdict came back `ok` having compared nothing. `gui.py` reaches here
with `float(beat_info.get('audio_duration') or 0.0)`, and `0.0` is not `None`, so R2's test armed a
gate that protected nothing. `prepare_cycle` now decides on **usability**, not on `is not None`, so
`0.0`, `None` and `NaN` all take the honest "no length known" path.

**An underestimate wrote past its own budget** — a 1 s estimate on a 292 096-byte allowance decoded
3 456 102 bytes. So the decode now also carries `audio_master.decode_write_bound(...)` as FFmpeg's
own `-fs`, and `build_decode_command`'s third argument is that limit. `0` emits the pre-R3 argv byte
for byte.

**Reaching the bound is a refusal, because an exit code cannot report it.** `-fs` stops FFmpeg and
exits **0**, and FFmpeg then rewrites the WAV header to match what it wrote — the short file is
internally consistent and R2's three checks accepted it (a 12.0 s source under a 1 MB limit produced
1 056 870 bytes declaring 3.669333 s, accepted as a complete cycle). `_refuse_for_bound` compares
the produced size against the limit, **before** any geometry is read, because every later measurement
agrees with the truncation. Silently shortening the operator's music is worse than refusing.

An unavailable measurement and a measured insufficiency stay different answers: with no estimate and
no readable free-space figure the decode proceeds under the format ceiling alone, so a valid input is
never rejected for want of an estimate.

**And an unreadable header is no longer permission to skip the exact check.** `measure_cycle_geometry`
tries the bounded RIFF parse, then `probe_cycle_geometry` — ffprobe's `duration_ts` in a
`1/sample_rate` time base, R16's own instrument, with the reading rule shared from `audio_master`
rather than restated here. A genuine double failure **refuses**, for the decoded cycle and for the
repeated master alike. R2 returned instead, leaving the sample-count equality unperformed while the
render continued; one dropped sample is 0.021 ms, well inside the 1 ms duration tolerance that was
then the only authority. A `PreparedCycle` this module produces therefore always carries a real
`frames`, and `_verify_repeated_frames` refuses on a zero rather than skipping.

R3 changed **no** timeline, extraction or assembly module — `video_processor.py`,
`ffmpeg_processing.py`, `frame_lock.py`, `stage6_av_planner.py` and `music_repeat.py` are
byte-identical to the installed baseline `c369934a`.

### R4 — the bound allows for `-fs` overshooting it

[FORK] Auto Repeat to Fit R4 / F1. **R3 said the overshoot is "at most the packet FFmpeg was
writing". That is measured to be wrong**, and the sentence above is corrected accordingly: `-fs` is
a stop-when-exceeded, so FFmpeg finishes the packet in flight and a decode told `N` produces more
than `N` — up to **259 366 bytes**, three orders of magnitude past one 24 576-byte PCM packet
(31 bounded decodes, three sources, 50 kB–30 MB; `.claude/rules/audio-capacity.md` has the table).

`decode_write_bound` therefore subtracts `FS_OVERSHOOT_MARGIN_BYTES` as well as the reserve, so the
bound constrains what is **written** rather than what FFmpeg was *told*. `reached_by` is unaffected:
it only ever needed the overshoot to be non-negative.

This module's own correction is that one subtraction, inherited from the shared calculator — R4's
substantive work is in the **playlist** builder, where one bound was being reused for many tracks
(`.claude/rules/music-playlist.md`). `prepare_cycle` writes one artifact against a fresh
measurement, so it passes no `written_bytes` and needs none: when Repeat Playlist is above 1× the
playlist master is already on disk, and the free-space figure this module measures therefore already
excludes it.

The one visible consequence: a volume with less than the margin to spare now refuses **before**
starting FFmpeg rather than after `-fs` cuts the decode short. Both refusals already existed; which
one fires moved by one branch, which is why
`test_f1_r3_no_estimate_no_longer_means_no_protection` injects 10 MB where it injected 2 MB — the
assertion is unchanged, only the figure that isolates that boundary.

R4 again changed no timeline, extraction or assembly module.

### The artifacts are verified, not merely non-empty

`getsize() > 0` accepts a decode killed part-way: the header promises samples that are not in the
file. `_verify_cycle_geometry` refuses a cycle that is not canonical (channels / rate / width), one
whose declared `data` size exceeds the bytes actually present (**truncation**), or one whose header
and ffprobe disagree by more than the existing 1 ms tolerance. `_verify_repeated_frames` then checks
the repeated master by **exact sample count** — `count × cycle_frames`, not a tolerance, the same
rule R16's `_verify_sample_counts` states — because one dropped sample is 0.021 ms and the duration
check would wave it through.

An unreadable header is a **third answer**: `read_cycle_geometry` returns `None`, `PreparedCycle.
frames` records 0, the exact check is skipped and the duration check stands alone exactly as it did
before R2. An unmeasured quantity is never a refusal.

### Cleanup is on EVERY exception

Both phases caught only `(MusicRepeatError, RenderCancelled)`, so an `OSError` from a `getsize`, a
`MemoryError` or any future failure type left a full-length partial PCM file in `session_dir`. Both
now use `except BaseException: discard; raise` — re-raised unchanged, so a cancellation stays a
cancellation and an unexpected error keeps its real classification. The old AST test pinning the
literal handler tuple was replaced by a behavioural one that drives a real `RenderCancelled` through
both phases and asserts the type survives **and** nothing is left behind: the tuple was the
spelling, not the property.
