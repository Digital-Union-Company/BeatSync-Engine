---
paths:
  - "src/music_playlist_builder.py"
  - "src/beatsync_fork/music_playlist.py"
  - "tests/test_music_playlist.py"
---
> Scoped rule. The always-loaded constitution is the root `CLAUDE.md`; operating policies are in
> `.claude/rules/operating-policies.md`.

# Music Playlist Mode V1 (R16)

Several music files as **one ordered, continuous soundtrack** for Create Music Video. Single Track
remains the default and is structurally the pre-R16 render. Concatenating finished videos, or
looping one, is explicitly not the feature, and nothing here may become that.

```
tracks (ordered, frozen at render admission)
      │  decode each to canonical PCM, measure it, stream-copy the run
      ▼
PLAYLIST MASTER WAV  ──▶ Stages 1-5 (ONCE, over the WHOLE soundtrack)
PLAYLIST MASTER WAV  ──▶ R10 build_repeated_music (UNCHANGED)  ──▶ repeated master
create_music_video(whichever master, the extended beats, the extended beat_info)
```

Two modules, one direction, and they are `music_repeat` / `music_repeater`'s structural siblings —
same pure/runtime split, same `session_dir` scratch ownership, same loud-failure discipline:

| module | owns | may not |
|---|---|---|
| `beatsync_fork/music_playlist.py` | the Music Source control, the ordered-soundtrack model, the seven editing operations, the frozen identity, the RIFF geometry arithmetic, every read-out | touch the filesystem, FFmpeg, a clock, or any randomness outside `shuffle` |
| `music_playlist_builder.py` | the per-track decode, the one stream-copy join, the sample-count verification, the scratch lifetime, cancellation | decide what a playlist *means* |

`music_playlist_builder` imports the pure one; never the reverse. `PlaylistError` is a plain
`Exception` and is deliberately **neither** a `MusicRepeatError` **nor** an `AudioMixError`
subclass: the three features fail for unrelated reasons, and the existing handlers in the render
body must keep meaning exactly what they mean today.

## The playlist master simply IS "the music file", and that is the whole architecture

Everything downstream of the join is unaware a playlist happened. `local_audio_path` is rebound to
the master, so `analyze_beats_auto` receives the complete ordered soundtrack as its single music
file. Five consequences, and all five are the point:

- **Stages 1–5 run ONCE, over the whole soundtrack.** One beat grid, one feature pass, one section
  pass, one cut selection, one Stage-5 library.
- **Repeat Playlist repeats the WHOLE ordered playlist.** R10's `build_repeated_music` still
  receives `music_path=local_audio_path` and still measures its own cycle — and by the time it runs
  that cycle *is* the complete soundtrack. **Neither `music_repeat.py` nor `music_repeater.py`
  needed a change for this and neither got one**, beyond the one label described below. The owner's
  deferred R16 question ("whole playlist or each song?") is settled as **whole playlist**, and it is
  settled structurally rather than by a branch.
- **Nothing about the playlist can reach Stage-5 cache identity, a Qwen request, the prompt or a
  persisted record.** Stage 5 keys on the *video* sources; the music reaches it only as the one
  audio file it has always received. `CACHE_CONTRACT_VERSION` and `ANALYSIS_VERSION` are untouched
  and no cache payload gained a field. A test asserts the playlist names are absent from
  `video_analysis.py`, the Qwen worker, every `auto_mode` stage, `stage_cache.py`,
  `analysis_cache.py` and `library_prep.py`.
- **Voice, SFX and the frame-locked timeline needed no playlist awareness**, because all three are
  derived from the rendered audio file's own measured duration. `video_processor.py` and
  `ffmpeg_processing.py` are untouched.
- **The L2 process-local analysis cache always misses in playlist mode**, because the master is a
  fresh uuid path per render. That is correct rather than unfortunate — the soundtrack really is a
  new track — but it means a playlist re-render pays for Stages 1–3 again where a single-track
  re-render of the same file would not.

## Single Track is the legacy render structurally, not by value

**Every reference to either new module inside `_process_video_impl` sits behind a playlist guard**
— `playlist` for the work, `playlist_master_path` for the cleanup and the panel line. In Single
Track mode neither module is even *resolved*, no file is built and no work runs.
`tests/test_music_playlist.py::test_every_playlist_statement_in_the_render_body_is_behind_a_playlist_guard`
walks the real AST and asserts exactly that.

Outside those guards the feature adds precisely **four** statements, and none of them resolves
anything: two bare declarations (`playlist_master_path = None` before the `try`, so the `finally`
can always run — the same exception `repeated_master_path` already is — and `playlist_tracks = ()`),
and the two truthiness tests described below. Being exact about this matters more than the
rounder claim: "no added statement runs" would be false, and the property that actually holds is
the one the test enforces.

That is not stylistic. Several suites AST-extract `_process_video_impl`,
`_process_video_guarded_unlocked`, `process_video_guarded` and `render_selected_variants_guarded`
and execute them against synthesised namespaces containing neither module; they pass precisely
because a Single Track render never looks them up. The same constraint is why the two new handler
defaults are the literals `'single'` and `()` rather than `fork_playlist.MODE_SINGLE` /
`fork_playlist.EMPTY` — the measured def-time trap `repeat_music`'s integer literal records. Tests
pin both literals equal to the real constants.

**The feature's entire intrusion into the pre-existing primary-input checks is those two truthiness
tests**: one `elif playlist:` branch and one `not playlist and` prefix. A Single Track render
evaluates `not ()` → `True` and reaches the identical checks with the identical messages.

**Verified against pristine `main` (`13cdfa48`)**, a second worktree, the same portable interpreter,
a hash-identical FFmpeg and the identical argv: one `framemd5` digest (`cd9f9bad…`, **150 frames**)
and one audio PCM hash (`b79826cc…`) — **identical on both trees**. Do not use a container hash as
the instrument here; MP4/Matroska carry generated identifiers and two runs of the same tree differ
from each other.

## Scratch is registered before it can exist, and cleaned on every terminal path (R2 / F1)

```
scratch: list = []
def _owned(path): scratch.append(path); return path     # register, then return, in one expression
...
succeeded = False
try:   ...   succeeded = True
finally:
    for path in scratch: discard_playlist_master(path)
    if not succeeded:    discard_playlist_master(master_path)
```

The R1 shape appended a decode target to its cleanup list **after** the decode had succeeded and
been validated — but FFmpeg creates its output the moment it starts writing. Reproduced on all
four paths: a failing, timing-out, cancelled or empty-output decoder each left a partial WAV in
`session_dir` that nothing ever removed. And the master was discarded only inside
`except (PlaylistError, RenderCancelled)`, so an **unexpected** fault after the join left it too.

- **`_owned` makes forgetting harder than remembering.** It registers and returns in one
  expression, so a constructed-but-unregistered path is not expressible. A test asserts every
  `os.path.join(session_dir, …)` in the function goes through it.
- **There is no `except` clause at all**, and that is what makes the guarantee total rather than
  enumerated: a typed failure, a cancellation, a `KeyboardInterrupt` and an unexpected `OSError`
  all leave the function the same way. It is also what preserves the two contracts above it — the
  `PlaylistInputError` / `PlaylistBuildError` split `gui.py` classifies on, and `RenderCancelled`
  propagating **unchanged** so a Stop is never reported as a broken file. Nothing is caught, so
  nothing can be re-typed.
- **The children are already reaped.** `_run` kills and `communicate()`s its own `Popen` in its
  own `finally`, so by the time the cleanup runs no FFmpeg holds any of these files open — which
  on Windows is the difference between a delete and a sharing violation.
- **Only what this invocation built.** Every removable path is `os.path.join(session_dir, …)`
  carrying this call's own uuid stem; the module contains one `os.remove`, inside the one
  best-effort helper, and no `rmtree`, `rmdir`, `glob`, `listdir`, `scandir` or `walk`. A source
  file, an existing output and another invocation's scratch are all unreachable from here.

## The audio master: decode each, join once, then verify the SAMPLE COUNT

```
1. DECODE EACH   ffmpeg -i <track> -vn -map 0:a:0 -c:a pcm_s24le -ar 48000 -ac 2 -fs <remaining>
                 ...and the REMAINING allowance is re-derived per track          NN.wav
1b. CHECK        the joined master, from the tracks' MEASURED geometry: ceiling, and room left
2. JOIN          ffmpeg -f concat -safe 0 -i list.txt -c copy                      master.wav
3. VERIFY        master frames == SUM of the decoded tracks' frames, EXACTLY
                 and the probed duration agrees to within 1 ms
```

- **The one-command concat *filter* was rejected**, for the same reason `-stream_loop` was rejected
  for Repeat Music: it needs no intermediates, and it makes the result something this feature
  cannot measure. Decoding each track separately means every track's contribution is a byte run
  whose sample count is a fact on disk, so step 3 is an equality check against measured reality
  rather than an assertion about what a filtergraph probably did. It is also what makes the track
  boundaries in the render report real measurements instead of a cumulative sum of container
  metadata.
- **Step 3 is exact, not a tolerance.** A stream copy of consecutive PCM runs either reproduced
  every sample or it did not; one dropped or duplicated frame would put every later track at the
  wrong offset. The ffprobe duration check is the independent cross-check, not the primary one.
- **Two independent instruments, and a double failure is a REFUSAL (R2 / F2).** `parse_wav_header`
  is free and answers for every file FFmpeg normally writes, but returns `None` for a `data` chunk
  beyond the bounded header read and for a streamed WAV's `0`/`0xFFFFFFFF` placeholder size.
  `probe_frame_count` then measures the same file exactly: for PCM the stream's `time_base` is
  `1/sample_rate`, so `duration_ts` **is** the sample count — no seconds, no multiplying back out,
  no rounding. Verified against a real 288 000-frame 48 kHz master: the header said 288 000, so did
  ffprobe, **including on a file whose `data` chunk sat past the bounded read**. The time base is
  checked rather than assumed; an unexpected one is reported as unmeasured instead of converted.
- **The estimated path is gone, not merely unused.** R1 fell back to the source containers'
  durations, scaled so the last landed on the probed length, and handed that to the render report
  as track boundaries — estimated geometry wearing a measurement's clothes, which is exactly what
  "verify the produced audio against the actual decoded tracks" rules out. `_place_tracks` has one
  branch now and `_verify_sample_counts` has no `None` to return. `PlaylistMaster.measurement`
  says *which* instrument answered (`header` or `probe`), never *whether* one did.
  **This is a deliberate departure from `frame_lock`'s "an unmeasured count is never a refusal".**
  The two cases differ in what is at stake: `frame_lock` would be discarding a clip that is
  probably fine, while here an unmeasurable artifact means the soundtrack's own geometry — the
  thing the whole analysis and the frame-locked timeline are derived from — is unknown.
- **`-vn -map 0:a:0` is load-bearing**, not tidiness: an MP3 with cover art presents a video
  stream, and an M4A or MKV may carry several audio tracks.
- **There is no gap between two tracks, by construction**, and nothing is faded, aligned, padded or
  loudness-matched. V1 joins the songs; it does not mix them. Measured on the real fixtures: an
  18.0000 s soundtrack against 18.0000 s of container durations.
- **Heterogeneous inputs are normalised, and that is measured**: MP3/WAV/FLAC/M4A at
  44.1/48/32/22.05 kHz, stereo *and mono*, all become one 48 kHz stereo `pcm_s24le` master, with
  the mono track's length unchanged (5.0000 s).
- **The master lives in `session_dir`**, never `get_processing_dir()`, which `create_music_video`
  clears at the start of every render — the same rule and the same reason as
  `audio_mixdown.master_path_for` and `music_repeater.repeated_master_path`. Fresh uuid path per
  render, discarded on success, failure and cancellation alike; the per-track intermediates are
  removed by the builder's own `finally`.
- **Peak scratch is about TWICE the soundtrack** — every decoded track must exist while the join
  reads them — checked up front against the real volume and stated in the Render tab's read-out
  before the operator commits. A soundtrack above `MAX_MASTER_BYTES` is refused outright: a WAV
  `data` size is a 32-bit field, so a longer one would be written with a wrapped header and would
  desynchronise.
- **Each per-track decode is BOUNDED as well as predicted (R3 / F1).** `_refuse_impossible_sizes`
  sums the tracks' own **container** durations, so a container that under-reports admits a decode
  larger than the figure it was admitted on — the same exposure R3 found and closed on the decoded
  cycle. `build_decode_command`'s third argument is `audio_master.decode_write_bound(...)`, applied
  as FFmpeg's own `-fs`; `0` emits the pre-R3 argv unchanged. The prediction and the bound are given
  the **same** free-space figure, resolved once, because measuring twice would let them disagree
  about one volume inside one call. Reaching the bound is a `PlaylistBuildError` — this render's
  volume, not the operator's file — raised **before** `measure_frames`, because `-fs` exits 0 and
  FFmpeg rewrites the header to match what it wrote, so every later measurement agrees with the
  truncation. The reading rule for the secondary instrument now lives in `audio_master`
  (`parse_probe_geometry`, `PROBE_GEOMETRY_ENTRIES`) because `music_repeater` needs the identical
  one; `probe_frame_count` delegates to it and keeps only the invocation. See
  `.claude/rules/audio-capacity.md`.

## Repeat Playlist capacity and format limits (R2 / F3)

R1's capacity check knew only about the playlist: `build_playlist_master` had no `repeat`
parameter and R10 has no capacity or format check of its own. So a **20-minute playlist at 30×**
passed every gate, reached R10, wrote **10.4 GB past the 3.9 GB one-WAV ceiling**, and failed only
on R10's own duration check — *after* the write. Reproduced.

```
output   = N x cycle                        must be <= MAX_MASTER_BYTES
peak     = (N + 2) x cycle                  the playlist master + R10's copy of it + the repeated
                                            master, all on disk at the same moment
required = peak + MIN_FREE_SCRATCH_BYTES
```

- **`(N + 2)`, not `N`.** Counting only the repeated master is how a check passes and the write
  then fails. At 1× R10 is never entered, so the repeat stage contributes nothing and the build's
  own `2 ×` peak is the binding figure instead.
- **Two gates, and the verdict says which it is.** `CapacityVerdict.guaranteed` is the whole point
  of the record: before the decode the only figures are the source containers' durations, which
  are an *estimate*; afterwards the cycle is a **measurement**. The estimate runs inside
  `build_playlist_master` so an impossible job costs no decode; the guaranteed one runs in the
  render body after the master exists and before R10 is handed it — the only moment both facts are
  available. An estimated pass is never phrased as a promise.
- **Nothing here is a reservation.** Free space is one instant on a volume any other process may
  fill a moment later. It can refuse an impossible job; it cannot promise a possible one.
- **Unmeasured free space is never a refusal** — the format ceiling is arithmetic and still runs.
- **The two refusals carry different types on purpose.** A **format** refusal (`PlaylistInputError`
  → `SHARED_FATAL`) is a fact about the request, and repeat and playlist are both batch-frozen, so
  every candidate would hit it identically. A **space** refusal (`PlaylistBuildError` →
  `UNKNOWN_FATAL`) is a fact about one volume at one instant, which a later candidate might not
  hit.
- **The message is actionable, and the read-out says it first.** It names the figure, the ceiling
  or the free space, and the repeat count that *would* fit (`Lower the repeat count to 11x or
  less`). `repeat_estimate_markdown` shows the same refusal on the slider, from the same
  `capacity_verdict`, so the two cannot disagree and the operator learns before committing.
- **One definition of the ceiling**, in the pure module, because R2 needs the same number for two
  artifacts. Two copies of a limit are two limits waiting to disagree.
- **`capacity_verdict` is THE capacity calculator in this application, and Auto Repeat to Fit
  generalised it rather than writing a second one.** Two keyword-only parameters were added, both
  defaulting to R16's own answer so every pre-existing call is byte-identical — and both of R16's
  messages are pinned against their literals by test:

  * **`peak_bytes`**. `repeat_peak_bytes` is now a *named case* of `repeat_render_peak_bytes`,
    which takes the larger of two moments instead of only the concatenate one:

    ```
    concatenate   [playlist master] + R10's decoded cycle copy + the repeated master  = P + 1 + N
    mix down      [playlist master] + the repeated master + the mixed voice master    = P + 2N
    ```

    For every `N >= 2` the **mixdown** moment is larger, and automatic mode *always* has voice
    clips — so counting only the concatenate moment there would be the same mistake R16's own
    `(N + 2)` was introduced to correct, one artifact further along. `repeat_peak_bytes`'s answer
    is unchanged for every existing caller.
  * **`wording`**, a `CapacityWording` record of prose only. The arithmetic is shared; what a
    refusal *calls* the artifact is per-feature, because "shorten the playlist" is unhelpful advice
    to someone rendering a single track, and the automatic variants must not say "lower the repeat
    count" at all — in automatic mode the operator did not choose it. `{fits}` moved out of the
    sentence and into the remedy for exactly that reason.
- **R10's own module was untouched by R16.** The task's instruction was to preserve Single Track
  and Repeat Music behaviour, so the guard lived on the playlist path, and the single-track
  exposure was recorded as *"fixing it belongs in a task that may change `music_repeater.py`"*.

  **Auto Repeat to Fit is that task, and it closed the exposure for the automatic path** — it
  checks the resolved count against the format ceiling and the measured volume before anything is
  written, using the generalised peak above. **Two residuals are deliberately left open rather than
  changed under an automatic-mode heading:** a *manual* `Repeat Music` 30× of a long single track
  is still unguarded, and the *manual* `Repeat Playlist` gate above still counts only the
  concatenate moment, so a manual playlist repeat **with voice** is checked less strictly than an
  automatic one. Both are pre-existing, and an automatic refusal is strictly stronger than the
  manual one — never weaker.

## Validation is of the WHOLE selection, and never returns a subset

`prepare_playlist_tracks` runs **before Stage 1 and before any decoding**, so a fixable input
problem costs no analysis and no FFmpeg work. Every queued entry must survive into validation: a
non-empty playlist may never come back as a smaller valid subset, so the collection is taken whole,
each entry is checked **in playlist order**, and the *first* unusable one raises. This is
`prepare_voice_inputs`' contract, restated for the primary input — rendering four of five queued
songs is a plausible-looking result that silently ignored the request.

Checked, in this order: a usable path value; a supported extension; the file exists and is a file;
it is not empty; **its recorded size and `mtime_ns` still match** (so a file *replaced* between
queueing and rendering is reported rather than silently rendered); ffprobe reports a usable
duration. A recorded identity of `0/0` means "never probed" rather than "probed as empty" and is
not treated as a change, which is what lets a playlist restored from a bare path list still render.

**And again at the CONSUMPTION boundary (R2 / F2).** The preflight runs before Stage 1; the decode
runs after Stage 5, minutes later on a cold library. R1 handed the decode `(path, duration)` pairs,
which carried nothing to re-check, so a track replaced in that window was decoded without comment —
reproduced. `prepare_playlist_tracks` now returns `ValidatedTrack` records carrying the identity it
actually saw (from its own `stat`, so a track queued as a bare path gains one to be held to), and
`build_playlist_master` re-stats each file immediately before reading its bytes. A change there is
`PlaylistInputError`, naming the track and saying nothing was rendered.

`build_playlist_master` accepts **only** `ValidatedTrack`, deliberately rather than both shapes:
two accepted shapes is two interpretations of "a track that passed the preflight", and the one
without an identity is precisely the one that would skip this check. Because the Variant Lab batch
re-enters the render core per candidate, every candidate re-runs both the preflight and this
boundary check against the live files.

**There is no fallback to a shorter soundtrack and none to the Single Track picker.** Two failure
classes, because the render body classifies them differently and must not guess:

| raised | means | `RenderOutcomeKind` |
|---|---|---|
| `PlaylistInputError` | a queued track is missing, changed, unreadable, unsupported, empty or undecodable | `SHARED_FATAL` — the files are frozen for a whole batch, so every candidate fails identically |
| `PlaylistBuildError` | producing or verifying the master failed | `UNKNOWN_FATAL` — fail-closed; a timeout, a non-zero FFmpeg or a sample-count mismatch is indistinguishable here from a broken binary or a full disk |

`RenderCancelled` propagates **unchanged** through both and is never re-typed: re-typing it would
report a user's Stop as a broken music file, and in a batch would describe a cancelled candidate as
a problem with their playlist. Both clauses are narrow and are named **before** any generic handler
— `RenderCancelled` is an ordinary `Exception`.

## The seven editing operations

All pure, all total, all returning a **new** playlist, none of them silently deduplicating.

```
add_tracks      append the chosen files in FILENAME order, keeping the queue already there
remove_tracks   drop the selected positions; the selection comes back empty
move_up         each selected track one position earlier; a blocked block moves as a whole
move_down       the mirror image
shuffle         ONE seeded reorder, performed when the button is pressed
sort_by_name    stable, case-insensitive, filename first
clear           an empty queue
```

- **Order is identity.** Two playlists holding the same files in a different order are different
  soundtracks — the beats, the sections and therefore the whole edit differ.
- **A repeated track is kept.** Listing a song twice is an intentional repeat inside the
  soundtrack; dropping it would render a shorter video than the operator asked for. The selector's
  *values* are positions rather than names, which is what keeps a duplicated song editable
  unambiguously.
- **Ordering an ADDITION is deliberate.** A native multi-select dialog returns whatever order the
  OS supplies, not the operator's click order — the measured defect `audio_mix.voice_order_key`
  exists for — so that key is reused here rather than a second ordering rule being invented.
  Measured in the browser: a picker handing over `03, 01, 02, 04` produced a queue of
  `01, 02, 03, 04`. Existing tracks are never reordered by an Add.
- **The selection FOLLOWS the tracks.** `move_up` / `move_down` return the new selection, so
  repeated presses walk a track to the end and stop. Measured in the browser: four presses of Move
  Up walked track 4 to position 2 and Move Down took it back. A stale selection pointing at
  positions that no longer exist is how the next press removes the wrong track.
- **Shuffle is explicit, seeded and one-time.** The result is written straight into the queue the
  operator is looking at and the render freezes whatever is in that queue, so **there is no
  randomisation anywhere on the render path**. The seed is printed in the notice so an arrangement
  worth keeping can be recreated. It mints through the existing `variation.random_seed()` — the one
  place in this app that mints one — and is therefore the **fifth** entry in
  `test_variant_lab.py::test_only_the_shared_helper_owns_the_draw`'s exact list.
- **Nothing on disk is ever deleted.** Remove and Clear empty a queue; the notices say so.

## The render-admission freeze

The ordered soundtrack is captured **once**, at the same render boundary the creative profile, both
mix configs and the repeat count are resolved at — so nothing downstream ever sees a live widget
value, and an operator who reorders the queue while a render or a Variant Lab batch is running
cannot reach it.

```
playlist = ()
if music_source != 'single':
    frozen_queue = fork_playlist.freeze_queue(music_source, playlist_state)
    if frozen_queue.refusal():  ->  SHARED_FATAL, BEFORE RENDER_STARTED_KEY is set
    playlist = frozen_queue.entries
```

**The freeze reports what it could not use (R2 / F2).** `playlist_from_entries` is a projection and
skips what it cannot read — that is what a projection is for — and it truncates past
`MAX_TRACKS`. R1 took its output as the frozen queue, so a three-row state froze as two and
rendered a soundtrack missing a song (`3 rows submitted -> 2 frozen`, reproduced), and a 205-row
state rendered its first 200 in silence. `FrozenQueue` now carries `submitted`, `usable`,
`dropped` and `over_limit`, and `refusal()` turns any of the three unrenderable shapes — empty,
lossy, over-limit — into one operator-facing sentence that the gate refuses on. **The 200-track
limit is still enforced; what changed is that it is enforced visibly.** One refusal branch covers
all three, because the pure record decides *which* sentence applies and the gate only decides what
to do about it.

- The `!= 'single'` pre-check is the explicit legacy branch this repository prefers over "the new
  code with a neutral value". Every other value, valid or malformed, goes through the **one**
  normaliser inside `freeze_queue`, which answers an empty queue for anything that is not a
  playlist declaration — so there is no second interpretation of what Music Source means. A test
  asserts `gui.py` contains exactly one `freeze_queue(` call.
- **What crosses into the pipeline is plain primitives**: a tuple of
  `(path, size, mtime_ns, duration)` tuples of `str`/`int`/`float`. Gradio deep-copies `gr.State`,
  and several suites execute `_process_video_impl` against a namespace holding no fork module —
  the same discipline Freestyle's eleven-value tuple follows, for the same measured reasons.
- **An unrenderable queue in playlist mode is a refusal, never a fall back to the Single Track
  picker**, which would render music the operator did not ask for, or nothing at all, without
  saying which. It happens before `RENDER_STARTED_KEY`, so a refused click raises no desktop
  notification — exactly as a source-gate refusal does not.

## The Render tab

```
music_source            gr.Radio   'single' (default) | 'playlist'
single_track_group      the UNCHANGED gr.File drop zone, only WRAPPED so one mode shows at a time
playlist_group          playlist_summary · playlist_selected · 7 buttons · playlist_notice
playlist_state          gr.State(())   -- the ONE authority on what the soundtrack is
repeat_music_heading    gr.Markdown    "Repeat Music" | "Repeat Playlist"
repeat_music            UNCHANGED slider, now show_label=False
repeat_music_estimate   mode-aware, written by the ONE read-out handler
```

- **The repetition control is renamed by a HEADING, never by writing the slider.** `repeat_music`
  must stay a **zero-writer** widget — the length of the video is the operator's decision — so the
  slider carries `show_label=False` and the name lives in a sibling `gr.Markdown`. This is exactly
  the pattern the Video Source radio already uses, and the `label=` constant is still passed, so
  assistive technology and every test that reads it are unaffected. Writing `gr.update(label=…)` to
  the slider would have been the easy way and is forbidden by
  `test_music_repeat.py::test_the_slider_has_no_writer_anywhere_in_the_app`.
- **`_on_repeat_music_change` is the ONE read-out function for both modes**, which is why the seven
  playlist handlers call it rather than formatting an estimate of their own. In playlist mode it
  probes **nothing**: every queued length was measured when the track was added, and re-probing a
  40-track playlist on every slider nudge would be a visible stall for a number already known.
- **The seven buttons write one projection** — `playlist_outputs`, as ONE tuple — for the same
  reason `_cut_handoff` returns the record and the button that reads it together: writing the state
  and the things that read it separately is how a selection outlives the rows it points at.
- **Switching modes discards neither the track nor the queue.** `music_source.change` writes the
  two panels' visibility, the heading and the two read-outs — never `audio_input`, never
  `playlist_state`. Measured in the browser: a 4-track queue survived a Playlist → Single Track →
  Playlist round trip intact.
- **Add tracks opens the native multi-select dialog**, through the same hardened machinery every
  folder field in this app uses (`-STA`, the start path and filter carried in the environment
  rather than on the command line, a bounded wait). Cancel, timeout and any failure to show the
  dialog all leave the queue **exactly** as it was, so pressing Add tracks can only ever add.
  Nothing is uploaded and nothing is copied: the queue holds the operator's own absolute paths,
  which is also what keeps a 40-track playlist out of Gradio's upload scratch. `gui.py` gains **no**
  `subprocess` call site — the dialog is delegated to `desktop_folders.pick_files`, exactly as
  `pick_folder` and `pick_file` already are, and that module's `subprocess.run` site count is why.
  **The reverted `audio_input` Browse experiment is not being revived**: that measurement is about
  a `gr.File` refusing to display an external path, and this button writes a `gr.State`.
- **A file the operator chose that cannot be used is skipped and COUNTED**, never queued with an
  invented length — and the notice says how many. Measured in the browser: four files handed over
  in an unusable path form produced `Added 0 of 4 chosen file(s) … 4 file(s) were not added`.

## Isolation: it is a render request, not source identity

Neither widget is wired into a source or preparation handler, so editing the playlist cannot clear
a confirmed **video** source set, start a scan or touch Media Library Preparation. Measured in the
browser against a live confirmation: the snapshot id `598f5a9448b7` survived Add tracks, Shuffle,
Sort, Remove and both mode switches, and Create Music Video stayed enabled throughout.

The converse half is the point of the split: editing the playlist **does** invalidate every
audio-dependent read-out, because the playlist handlers are the ones that write them.

Nothing about a playlist reaches `creative.py`, `creative_recipe.py`, `variant_lab.py`,
`variant_batch.py`, `presets.py`, `director.py`, `freestyle.py`, `render_batch.py` or
`variation.py` — creative variation must never modify the soundtrack's order or length.

**The Variant Lab freezes it once**, from its own submitted arguments, before the candidate loop —
exactly as it freezes the audio file, the source set, the encoder, `voice_overflow` (which since
Auto Repeat to Fit also carries the automatic-mode declaration, so that feature needed no batch
change at all) and the repeat count. Comparing candidates is only meaningful when the thing that differs between them is their
creative settings. Measured on a real 2-candidate batch over a 3-track playlist: both candidates
450 frames, both 18.000000 s, and **byte-identical audio** (`ee7adf2d…`) with different video.

## Reporting

One line on the success panel, and only when the render was a playlist render — a Single Track
panel is character for character what it was. It is read back off the bus through the pure module's
single reader/formatter, never from the queue widget or the frozen tuple: the panel must report
what the render **did**, and the measured track offsets are a fact only the prepared soundtrack
knows.

```
🎼 MUSIC PLAYLIST: 3 tracks · 00:18 soundtrack
   1. 00:00  01_low_120bpm.mp3  (00:06)
   2. 00:06  02_mid_90bpm.wav   (00:05)
   3. 00:11  03_high_150bpm.flac (00:07)
🔁 REPEAT PLAYLIST: 2x - 00:18 -> 00:36
```

The repeat line is **R10's own**, from R10's one reader reading R10's one bus record. R16 changed
exactly one thing about it: `summary_line` gained an optional `label`, defaulting to the pre-R16
wording, so the panel can name the control the operator actually saw. The arithmetic, the measured
cycle and the total are untouched, there is still no second formatter, and `music_repeat.py` still
cannot tell a playlist from a single track. The playlist's own bus record carries **no** repeat
count, for the same reason: one fact with two independently-formatted views is how a panel starts
disagreeing with itself.

Progress uses the existing model: Stage-1 `STATE` events under `phase="music_playlist"`, one per
decoded track. No new stage, no new counter, no ETA.

## Measured end to end

Real portable FFmpeg, real pipeline, real browser. Full logs and JSON in the task's evidence folder.

| what | result |
|---|---|
| single track, candidate vs pristine `13cdfa48` | **identical** framemd5 `cd9f9bad…`, 150 frames, audio PCM `b79826cc…` |
| 3-track playlist + voice + SFX (CPU) | 450 frames published = contract 450; A/V **0.0 ms** apart; music heard as 220 → 660 → 1320 Hz |
| voice placement | audible at 1.1 / 2.1 / 5.1 / 6.1 / 7.1 / 11.1 / 12.1 s — **three of the seven windows past the first track** |
| Repeat Playlist 2× | 900 frames = contract; tones **A B C A B C**, not A A B B C C; 15 cuts against 7 at 1× |
| 4-track playlist via the browser, **NVENC** | 551 frames published = contract 551; audio and video both 22.040000 s |
| Variant Lab 2 candidates | identical audio bytes, 450 frames each, different video |
| builder, 36 real-FFmpeg checks | 36/36 — exact sample counts, measured boundaries, heterogeneous inputs, six loud failures, three cancellations, no scratch left on any path |

### R2 final hardening, measured

Each finding was **reproduced against the R1 candidate `f8d6aa0a` first**, with a deterministic
fake FFmpeg driving the decoder behaviours a real one shows only occasionally (a partial write then
a non-zero exit; a partial write then a hang; a zero-byte output; a header past the bounded read;
an artifact neither instrument can read). The same harness, pointed at the fixed tree, reproduces
none of them.

| | R1 candidate `f8d6aa0a` | after R2 |
|---|---|---|
| failing / empty / timed-out / cancelled decoder | **partial WAV left in `session_dir`**, four for four | scratch empty, four for four |
| unexpected fault after the join | **master left on disk** | removed |
| header past the bounded read | geometry **estimated**, reported as boundaries | measured by ffprobe (`measurement=probe`) |
| neither instrument can read it | geometry **estimated** | `PlaylistBuildError`, refused |
| malformed row in the queue | `3 submitted -> 2 frozen`, rendered | refused, naming `1 of the 3 tracks` |
| 205-row queue | silently truncated to 200 | refused, naming the limit |
| track replaced after the preflight | decoded without comment | `PlaylistInputError` at the consumption boundary |
| 20-minute playlist at 30× | 10.4 GB written past a 3.9 GB ceiling, caught after the write | refused up front, `Lower the repeat count to 11x or less` |
| peak larger than the volume | not checked at all | refused, naming both figures |

**13 / 13 reproduced before, 0 / 15 after.** Plus 36/36 real-FFmpeg builder checks, 18/18 rendered
measurements (including a 2× playlist publishing **900 of 900** frames with A/V 0.0 ms apart and
the tone sequence **A B C A B C**), and 1 579 focused regression tests.

**Known limitations, measured and left open:** the L2 cache miss described above; and a *manual*
30× **single-track** render of a song longer than about 8¼ minutes still exceeds the one-WAV
ceiling unguarded — pre-existing R10 behaviour and outside R16's scope. Auto Repeat to Fit
(`.claude/rules/auto-repeat.md`) closed that exposure for the **automatic** path, where the count is
chosen rather than typed; the manual sliders are unchanged. **Not implemented and deliberately so:** crossfades, DJ
mixing, automatic loudness mastering, per-song repeat, and a CLI flag — `video_processor.py`'s
headless entry point renders a single audio file, exactly as it did, and R16 adds nothing to its
argv.


## R2 — the gate's two corrections, and where the calculator went

[FORK] Auto Repeat to Fit R2. `playlist_repeat_capacity` now asks for the **requirement** rather
than the occupancy, which moves it in both directions at once:

- it no longer demands space for the **playlist master**, which is already on disk at that moment
  and therefore already absent from the free space the figure is compared against. R16 counted it,
  so the gate over-demanded one whole cycle and could refuse a render that would have fitted;
- it now counts the **mixed voice master** when `mixed_master=True` says one will follow — a
  full-length artifact that coexists with the repeated master. R16 counted only the concatenate
  moment, so for every `N >= 2` with Audio Layers or Smart Mix active the gate under-demanded,
  which is how a check passes and the write then fails. `gui.py` reads the flag from
  `prepared_voices`, a decided fact at that point, never speculated from a Smart Mix setting that
  may still resolve to zero placements.

`mixed_master` defaults to `False`, so a caller that does not say keeps R16's own concatenate-only
question — narrowed by the double-count fix and widened by nothing it did not ask for.

**The calculator itself moved to `beatsync_fork/audio_master.py`** — moved, not copied, with every
name re-exported here, so no caller and no pinned message changed. The reason is in
`.claude/rules/audio-capacity.md`, and it is not cosmetic: R10 must not know a playlist exists, and
importing a shared calculator out of a module called `music_playlist` would have broken the guard
that protects exactly that claim. `MIN_FREE_SCRATCH_BYTES` moved with it for the same reason
`MAX_MASTER_BYTES` already lived in the pure module, and `music_playlist_builder` re-exports it.

`test_neither_r10_module_LEARNED_about_a_playlist` now reads the **executable** source of both R10
modules rather than the raw file, because `music_repeater`'s comments have to explain why the
calculator it imports lives where it does — that explanation is the invariant being *defended*, and
a guard failing on it was testing prose. The guard still catches every import, identifier,
parameter and call; `test_the_wording_parameter_carries_no_arithmetic` pins the one thing stripped
comments could otherwise have hidden.

## R4 — the allowance is per TRACK, and the join is measured before it runs

[FORK] Auto Repeat to Fit R4 / F1. R3 bounded each decode with FFmpeg's own `-fs`, and derived that
bound **once** before the loop. Every decoded track stays on disk until the join has read it, so the
same allowance was handed out again for each track and spent several times over:

> Measured on the R3 tree before any edit: three fixtures whose containers declared **0.2 s** each,
> on an allowance of 2 216 102 bytes, decoded to 5 184 102 bytes — **2.34×** — with every individual
> track passing `reached_by` honestly, because the largest was 2 016 102. The up-front estimate
> understated the playlist by 5 011 506 bytes and had no way to find out.

Two changes, both inside the existing builder and the existing calculator:

- **the remaining allowance is re-derived before each decode**, from the one opening free-space
  measurement less the **measured** sizes of the artifacts this invocation has already written. The
  volume is measured once so the budget cannot grow again mid-playlist; the written bytes are
  subtracted rather than re-measured because free space already excludes what is on disk, and doing
  both would count every finished track twice. Measured after: the per-track bound falls
  41 611 392 → 24 331 290 → 4 171 188 across a three-track playlist and refuses the third by name,
  where R3's single bound admitted all three for 1.21× its allowance;
- **the join is checked against the tracks' MEASURED geometry** (`_refuse_for_measured_join`), which
  is the first moment both questions can be asked without a qualifier — the joined master's own WAV
  ceiling, and whether it fits beside the decoded tracks. It reuses the same calculator with the
  loop's running total, so there is no second definition of "room left", and asks for no `-fs`
  margin because the join carries no `-fs`.

**`-fs` is a stop-when-exceeded, not a byte reservation**, which R3 described as "at most the packet
in flight" and is measured to be wrong — up to 259 366 bytes, three orders of magnitude past one
24 576-byte PCM packet. `FS_OVERSHOOT_MARGIN_BYTES` is the gap between what FFmpeg is told and what
it may write; the measurements and why the constant has the shape it does are in
`.claude/rules/audio-capacity.md`.

One consequence is recorded rather than hidden: the builder's `opening_bound.impossible` branch,
which R3 documented as unreachable defence in depth, **is now a live path** — the margin can exceed
what an under-reporting playlist's estimate left behind, and that refusal lands before any FFmpeg is
started. The comment in the source is corrected.

Unchanged by all of it: the whole-selection validation, the consumption-boundary identity re-check,
the exact sample-count verification, the 1 ms cross-check, cancellation propagating untyped, and the
single `finally` that cleans every owned path on every terminal path. An ordinary playlist still
produces a **byte-identical** master — verified against one built with no `-fs` anywhere, same
SHA-256.
