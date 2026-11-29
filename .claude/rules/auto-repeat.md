---
paths:
  - "src/beatsync_fork/auto_repeat.py"
  - "tests/test_auto_repeat.py"
---
> Scoped rule. The always-loaded constitution is the root `CLAUDE.md`; operating policies are in
> `.claude/rules/operating-policies.md`.

# Auto Repeat to Fit Voice Layers V1 — R7.3's fourth overflow mode

One sentence of product: *if my voice clips do not fit, play the music again until they do.*

```
choose the SMALLEST repeat count in 1..30 for which EVERY selected voice clip has a
valid FULL-LENGTH placement, decided by ACTUAL PLACEMENT FEASIBILITY
```

R7.3 defined the mode and deliberately did not offer it; R10 then shipped the repeat mechanism and
`.claude/rules/music-repeat.md` recorded what was still missing — **not** the mechanism but this
resolver. This is that resolver. It is **not** part of R10 and **not** part of R16, and those two
milestones' own contracts are unchanged.

| module | owns | may not |
|---|---|---|
| `beatsync_fork/auto_repeat.py` | the control's fourth value, the ascending search, the candidate geometry, the records, the reports, the capacity *prose* and peak *shape* | decode, probe, concatenate, render, write, measure a disk, read a clock, mint anything random, or hold a path/handle/lifecycle/Gradio object |

It depends on `audio_mix` (the planner, two projections, one clock formatter), `music_repeat` (the
range and the extension arithmetic) and `music_playlist` (the one capacity calculator). None of the
three depends on it.

## Why summing durations is the wrong instrument, and this module refuses to do it

"Total voice seconds + gaps ≤ music seconds" answers a different question. The real planner places
a clip only on a **beat**, only after the **start delay**, only past the **minimum gap** after the
previous *placed* clip, and — with *Avoid drops* on — only where the clip's **whole interval**
touches no `drop`/`finale` section. **Measured, in the suite:** a single 20 s clip against a 30 s
cycle whose drop-free stretches are at most 17 s long is refused at **all thirty** counts, because
repeating the music tiles the *avoided* spans along with everything else. Every duration sum says
yes; the planner says no. The control is `avoid_drops=False`, where the identical selection fits at
1×.

So the feasibility oracle is `audio_mix.plan_voice_placements` — **the shipped planner, called
unmodified** — and nothing else. It is *injected* (`resolve(..., plan=...)`) so a test can observe
the search, and the default is the real function, so there is exactly one placement algorithm in
the application and this module is not a second one.

## `strict` IS the feasibility question

Worth stating because it is why no planner branch was needed. Under `strict` the planner returns a
plan **only** when every clip got a whole legal placement, and returns a `PlacementFailure` the
moment one does not. So:

```
feasible(k)  <=>  plan(geometry(k), voices, config with voice_overflow='strict') is a plan
```

**`audio_mix.py` is therefore not modified by this feature at all** — asserted as absence by test.
That is what keeps Strict / Skip / Trim byte-for-byte the behaviour they shipped with, and
`tests/test_audio_mix.py` / `tests/test_audio_overflow.py` valid as independent regression
controls. `plan_voice_placements` still reads exactly its four config fields (re-derived from
source by test) and still compares against exactly its own three policy names.

The returned plan is still **checked** before it is believed: a plan carrying any skip, any trim, or
fewer placements than clips supplied is **not** a feasible answer. `strict` cannot produce one, so
that is a contract check rather than a reachable branch — and reading such a plan as "it fits" is
precisely the "the arithmetic said it fits" error this module exists to prevent.

## A repeat declaration, not a placement policy

`OVERFLOW_AUTO_REPEAT = "auto_repeat"` lives **here**, not in `audio_mix.OVERFLOW_POLICIES`, and
that is the architectural choice the whole design rests on. It says nothing about what may be done
to a clip that does not fit — it says how long the music should become — which puts it beside
`repeat_music`, not beside `skip` and `trim`. Two consequences, both wanted:

- the planner gained no branch and reads no new value, so `OVERFLOW_POLICIES` is still exactly the
  three it understands;
- `audio_mix.normalize_overflow_policy` does not recognise the string, and its documented rule for
  anything unrecognised is **fall back to `strict`**. So even a mis-wired call that handed the raw
  widget value straight to `AudioMixConfig` resolves to the *refusing* policy, never to one that
  may drop or shorten speech. `placement_policy()` makes that mapping explicit at the render
  boundary rather than relying on it by accident; a test pins both halves.

`MIN_SEARCH_REPEAT` / `MAX_SEARCH_REPEAT` are **imported from R10**, never restated: the ceiling the
operator can reach with the manual slider is the ceiling automatic mode may choose from, and two
copies of a limit are two limits waiting to disagree.

## Ascending, one count at a time, with no cleverness

Candidates are tried **1, 2, 3, … 30** and the first feasible one wins. There is deliberately no
bisection and no early abandonment:

- **feasibility is not known to be monotonic for this planner.** Repeating the music tiles the
  avoided spans too, so a longer timeline does not necessarily contain a longer legal stretch.
  Nothing in R7.3 or R10 proves "feasible at k ⇒ feasible at k+1", so a binary search would be
  reading a property nobody measured.
- **the answer must be the smallest count**, and only an exhaustive ascending scan can say that.
  `Resolution.attempts` records every count tried and the planner's **own** reason for each
  refusal, which is what makes the minimality claim checkable rather than asserted — and what the
  report shows the operator (`Smaller counts tried and refused by the placement planner: 1x, 2x`).

Cost is bounded and small: pure arithmetic over an analysis that already exists. **Stages 1–5 run
once**, before any of this; no candidate count decodes, probes, renders or analyses anything, and
only the chosen count is ever concatenated. Measured: 30 counts in **19 ms**.

**An empty voice selection returns 1× without consulting the planner at all.** The scan would
answer 1× anyway, but returning early makes "no voice, no extension, no placement question asked"
structural rather than a consequence of how an empty loop happens to behave. `summary_line()` is
`''` there too, so the success panel gains nothing.

## The geometry is exactly what the final mix will consume

Built from `music_repeat`'s own `extend_times` / `extend_sections` / `total_seconds`, called
unmodified, and projected with the planner's own `project_beat_times` / `project_sections` — the
same two the mixdown applies. Equality against all five is asserted by test, so the resolver and
the render cannot drift apart.

**1× is probed with the LEGACY geometry, and that distinction is load-bearing.** The render body's
own `music_repeat > 1` guard means `extend_beat_info` is never called at 1×, so the music duration
is `beat_info['audio_duration']` and the sections are Stage 3's own, un-re-stamped. Probing 1× with
extended geometry would close the last section onto the measured cycle grid and substitute the
measured cycle for the analysis window's length — asking about a render that does not exist. The
two genuinely differ (the suite's fixture: a 29.5 s analysis window against a 30.0 s measured
cycle).

### The agreement check

`confirm()` re-asks the question against the **finished bus** — the duration the extension actually
stamped, the beat array it actually produced, the sections it actually re-indexed — rather than
re-deriving them from the cycle. `build_mixed_master` would refuse an infeasible plan anyway under
`strict`, and *that* is the real guarantee that no render is published from a voice plan that does
not fit. What `confirm` adds is a truthful **diagnosis**: without it a disagreement would surface
minutes later as a bare `AudioMixPlanError` naming one clip, after Stage 6 had been entered, and
would read as a problem with the operator's voice files rather than as a geometry mismatch inside
this feature.

## Only an ordinary overflow result licenses trying another count

- a `PlacementFailure` means *this length does not fit*, which is the question being asked, so the
  scan continues;
- an **exception** from the planner is **never caught** — there is no `try` around the call, so a
  cancellation, a malformed config or a programming error keeps its own classification. A test
  asserts `resolve`'s body contains no `Try` node at all;
- a return value that is neither a plan nor a failure raises `AutoRepeatError`, because "I do not
  understand this answer" must not read as "that count did not fit".

**Cancellation is read through a zero-argument callable**, `cancel_check`, called once before each
candidate — never a `RenderLifecycle`, which this module must not learn exists. The same discipline
`qwen_progress.stream_worker_process` follows, and for the same reason. The names
`RenderLifecycle` / `RenderCancelled` / `raise_if_cancelled` are asserted absent from the module's
executable source.

`AutoRepeatError` and `AutoRepeatInfeasible` are both plain `Exception`s and deliberately **not**
`AudioMixError` or `MusicRepeatError` subclasses: the existing handlers in the render body must
keep meaning exactly what they mean today.

## Where it sits in the render body, and why not earlier

```
analyze_beats_auto(local_audio_path)            <- Stages 1-5, ONCE
    |
    +-- prepare_cycle(...)                      <- ONE decode, measured
    +-- resolve(...)                            <- pure; 1..30 against the real planner
    +-- capacity_for(...)                       <- refuse before anything is written
    +-- music_repeat = resolution.repeat
    |
R10's existing block, from that same cycle      <- repeat_prepared_cycle(...)
    +-- extend_beat_info(...)                   <- unchanged
    +-- confirm(...)                            <- the agreement check
    |
build_mixed_master(...) -> create_music_video(...)
```

**The task asked for the count to be resolved before expensive video analysis "wherever safely
compatible with the existing pipeline", and it is not.** The beat grid and the sections the planner
needs are produced by Stages 1–3, which run inside the *same* `analyze_beats_auto` call as Stage 5.
There is no seam between them that does not mean a second analysis pass over the same music — which
is exactly what "use a single analysis of the base soundtrack" forbids. So this is the **earliest
safe point**: immediately after the one analysis returns, and before anything physical is built.
Stage 6 extraction and encoding, which is where a render's real cost is, has not started.

**The manual slider's submitted value is never read on this path.** The render boundary forces
`repeat_music` to `1` when automatic mode is declared, so the playlist's own pre-analysis
repeat-capacity gate, the playlist builder's pre-admission estimate and R10's whole block all read
`1` until the resolver has answered. That is what makes "the operator's manual value survives in
their session while provably influencing nothing" structural; a test asserts the ordering (neither
value is read before it is rebound).

### `music_repeater` was split, and `build_repeated_music` is unchanged in every observable respect

Automatic mode needs the **measured** cycle one decision earlier than R10 needed it, so R10's own
body is now two named halves:

```
prepare_cycle(music, session_dir)        decode to canonical PCM + measure   (takes NO count)
repeat_prepared_cycle(cycle, n, ...)     concatenate + verify the arithmetic
build_repeated_music(...)                = prepare_cycle + repeat_prepared_cycle, cycle discarded
```

`build_repeated_music` keeps the same 1× refusal **before any decode**, the same validation order,
the same messages, the same verification, the same discards and the same `RepeatedMusic` with
`prepare_seconds` still spanning both FFmpeg runs. Every existing caller is unaffected. There is
still **exactly one** decode argv and one concat argv in the module, asserted by test.

**Ownership of the cycle moved deliberately.** `repeat_prepared_cycle` does **not** remove it: on
the automatic path that same cycle may already have answered thirty feasibility questions, so the
one frame that knows when it is finished with it is the one that removes it — `_process_video_impl`'s
`finally`, behind an auto-repeat guard, exactly as it discards the mixed and repeated masters.

## Capacity: one calculator, this feature's peak shape and prose

The arithmetic is `music_playlist.capacity_verdict`, which is **the** capacity calculator in this
application and stays one. Two things are supplied per feature instead:

- **the peak shape.** Automatic mode always has voice clips, so a mixed master the same length as
  the repeated one is **always** built, and it coexists with the repeated master it is mixed from.
  `repeat_render_peak_bytes` generalises R16's `(N + 2)` into the larger of two moments:

  ```
  concatenate   [playlist master] + R10's decoded cycle copy + the repeated master  = P + 1 + N
  mix down      [playlist master] + the repeated master + the mixed voice master    = P + 2N
  ```

  For every `N >= 2` the mixdown moment is larger, which is the whole reason the generalisation was
  needed: counting only the concatenate moment is how a check passes and the write then fails — the
  same mistake R16's own `(N + 2)` was introduced to correct, one artifact further along.
  `repeat_peak_bytes` is now a **named case** of it (`source_master=True, mixed_master=False`) and
  its answer is unchanged for every existing caller, pinned by test.

- **the prose**, as a `CapacityWording` record whose defaults are R16's text *character for
  character* — both R16 messages are pinned against their literals. The automatic variants name
  *Repeat Music to Fit* and deliberately do **not** say "lower the repeat count": in automatic mode
  the operator did not choose it, so that is advice they cannot act on. They suggest fewer or
  shorter clips, a shorter soundtrack, or another mode. `{fits}` moved out of the sentence into the
  remedy for exactly that reason.

**It refuses; it never silently lowers the count and never truncates the soundtrack.** A smaller
count was already proven not to fit the voice clips, so reducing it would discard speech the
resolution had promised. `guaranteed=True` because the cycle is a measurement taken before any
count was chosen — and nothing here is a reservation: free space is one instant on a volume any
other process may fill a moment later.

**This closes the pre-existing single-track exposure** that `.claude/rules/music-playlist.md`
recorded as *"fixing it belongs in a task permitted to change `music_repeater.py`"* — for the
automatic path. **Known limitation, recorded rather than fixed:** a *manual* `Repeat Music` 30× of a
long single track is still unguarded, and the *manual* `Repeat Playlist` gate still counts only the
concatenate moment, so a manual playlist repeat with voice is checked less strictly than an
automatic one. Both are pre-existing behaviour, outside this feature's accepted scope, and
deliberately not changed under an automatic-mode heading.

## The GUI

```
voice_overflow          the EXISTING gr.Radio, one choice appended LAST
repeat_music            disabled while automatic mode is selected -- interactive=, NEVER value=
repeat_music_estimate   the automatic notice instead of a duration estimate
```

- **The slider now has exactly ONE audited writer**, `voice_overflow.change`, pinned as an **exact
  list**. R10 asserted zero writers on the grounds that the length of the video is the operator's
  decision, and R16 renamed the control with a sibling heading rather than write it. Automatic mode
  is the operator *choosing to hand the length over*, and a control that no longer applies has to
  say so — so the guard is extended by one named entry, the way the three Variant Lab audio writers
  and the six creative sliders' matrices were, and **never relaxed to a containment check**.
- **`value=` is never written, and that is the load-bearing half.** The slider keeps the operator's
  number, so switching back to Strict / Skip / Trim restores it exactly — there is nothing to
  restore because nothing was taken away. Asserted structurally over every `gr.update(` in the
  handler, because a later `value=` here would overwrite a setting the operator cannot get back.
- **No fabricated estimate.** `estimate_markdown()` takes **no arguments**, which is the point
  rather than an omission: the count is decided from the real beat grid and the real sections, so
  every figure composable before the render would be invented. It states that the count is
  automatic, that it is the smallest one that works, the 30× ceiling, and that nothing is dropped
  or shortened.
- **`voice_overflow` is threaded into all ten writers of that read-out** — matched positionally by
  **name** against each handler's own trailing defaulted parameter — because `_on_repeat_music_change`
  is the one read-out function and the playlist handlers are its other callers. Without it, editing
  the queue while automatic mode was armed would repaint exactly the estimate the suppression
  exists to prevent.
- **The radio itself is still a zero-writer configuration widget.** It is the operator's decision
  about whether their speech may be dropped, shortened — or now whether the video may get longer.
  Variant Lab must never vary it.
- Progress is the existing model: Stage-6 `STATE` events under `phase="auto_repeat"`, one per count
  tried, plus one for the decision. **Measured activity, never a percentage or an ETA** — how many
  counts will be tried is not known until one of them fits, so any denominator would be invented.

## Reporting

The resolution's block is **prefixed** to the Voice placement report, never merged into it:

```
When voice does not fit: Repeat Music to Fit (automatic, up to 30x)
Automatically selected repeat count: 3x
Base soundtrack: 00:12
Effective soundtrack: 00:36
Voice clips: 5 supplied, 5 placed in full (0 trimmed, 0 skipped - automatic mode places every clip or refuses)
Smaller counts tried and refused by the placement planner: 1x, 2x

Audio Layers
...
When voice does not fit: Strict / Error          <- the plan's own line, deliberately UNCHANGED
```

That last line is **truthful and is left alone**: `strict` *is* the policy the planner ran under, so
nothing was dropped or shortened. Rewriting it would make the report lie about the planner to make
it agree with the control's label. `audio_plan.report_lines()` also stays the single formatter of
everything it owns, and `gui.py` formats neither block.

One success-panel line, read off the bus by one reader (`auto_repeat.summary_line`), placed **after**
R10's repeat line so the panel reads in the order the facts were established:

```
🧩 REPEAT TO FIT: 3x chosen · 00:12 -> 00:36 · 5 of 5 voice clips placed in full
```

The repeat count appears in R10's record too, and that is **not** one fact with two views: R10's
says *how many repetitions this render played* — the same number a manual 3× render records — while
this one says *that the number was chosen automatically, out of which range, after how many counts
were refused*. The second fact is the one the operator cannot get anywhere else.

## Strict / Skip / Trim and manual repeat are structurally unchanged

Every reference to this module inside `_process_video_impl` sits behind an auto-repeat guard, walked
over the real AST, so a render in any of the three shipped modes resolves no new module, decodes no
cycle, consults no planner and executes one added statement. **Being exact about this matters more
than the rounder claim:** outside those guards the feature adds exactly **two bare declarations**
(`auto_repeat_cycle = None`, `auto_repeat_resolution = None`) before the `try`, so the `finally` can
always run — the same exception `repeated_master_path` and `playlist_master_path` already are. A
test pins that list.

**One narrowing is stated rather than hidden.** Automatic mode reuses `music_playlist_builder`'s
free-space reading, so a **Single Track render in automatic mode** does resolve that module —
R16's guard test learned `auto_repeat` as a third accepted condition. What is unchanged is the part
that matters: *no render that was possible before this feature resolves either playlist module.*
State R16's property as "Single Track in a pre-existing overflow mode", not as "Single Track".

The boundary pre-check is a **string literal** (`voice_overflow == 'auto_repeat'`), for the measured
def-time reason `repeat_music`'s integer literal and `voice_overflow`'s own `'strict'` literal
already record: several suites AST-extract `_process_video_guarded_unlocked` and execute it against
namespaces where no fork module exists. A test pins the literal equal to the real constant.

## Variant Lab needed no code change, and that is a verified claim

The declaration rides on `voice_overflow`, which `render_selected_variants_guarded` already freezes
from its **own** submitted arguments before the candidate loop — exactly as it freezes the audio
file, the source set, the encoder, the repeat count and the playlist. Inside the batch wrapper
`voice_overflow` appears exactly twice (the frozen parameter, and the keyword passed to each
candidate) and is **never assigned**, asserted by test, so one candidate cannot mutate another's
frozen request. The batch deliberately takes **no** second declaration parameter, which would be a
route for a candidate's request to disagree with the radio the batch was launched from.

**Each candidate resolves independently** against its own effective settings, inside its own
`_process_video_guarded_unlocked` call. Reuse "only when the placement-relevant inputs are
demonstrably identical" is satisfied by **not reusing at all**: the resolution is pure arithmetic
over an analysis each candidate already pays for, so repeating it costs nothing, while a carried
count would be shared mutable state in a path whose entire design is that each candidate's request
is frozen and independent. No `fork_auto_repeat` name appears in the batch wrapper. One lifecycle,
one repeat count per candidate and one terminal notification for the batch are all untouched.

## Isolation

The resolved count reaches **no** Stage-5 cache identity, Qwen request, prompt or persisted record —
for R10's structural reason and not merely by policy: it does not exist as a value in the render
body until after Stage 5 has returned. `CACHE_CONTRACT_VERSION` and `ANALYSIS_VERSION` are
untouched and no cache payload gained a field. The names are asserted absent from
`video_analysis.py`, the Qwen worker, every `auto_mode` stage, `stage_cache.py`,
`analysis_cache.py`, `library_prep.py`, all nine creative modules, `video_processor.py`,
`ffmpeg_processing.py` and `audio_mixdown.py`.

## Measured end to end

Real portable FFmpeg 8.1.2, the real pipeline, the candidate's own `bin/ffmpeg`, an isolated
Stage-5 store and output directory, `BEATSYNC_DISABLE_QWEN=1`. Full logs and JSON in the task's
evidence folder.

| scenario | chose | minimal? | frames | video / audio | decodes |
|---|---|---|---|---|---|
| single track 12 s, five 4 s clips | **3×** | yes (1× and 2× refused by the planner) | 900 | 36.000000 / 36.000000 | yes |
| single track 12 s, one **20 s** clip | **2×** | yes (1× refused) | 600 | 24.000000 / 24.000000 | yes |
| single track 12 s, one 4 s clip | **1×** | vacuous — no smaller count exists | 300 | 12.000000 / 12.000000 | yes |
| **playlist** 6+5+7 = 18 s, five 4 s clips | **3×** | yes (1× and 2× refused) | 1350 | 54.000000 / 54.000000 | yes |
| single track, **no voice clips** | 1×, block not entered | n/a | 300 | 12.000000 / 12.000000 | yes |
| single track 12 s, one **361 s** clip | **refused** | n/a | — | nothing rendered | n/a |

- **Minimality is re-derived independently**, by a second harness-owned analysis plus the real
  planner over every count from 1 to the chosen one. It agreed with the resolver in every case, and
  the planner's own refusal reasons are recorded (`Voice 3 (4.0s) has no legal placement after
  10.0s` at 1×; `Voice 5 (4.0s) has no legal placement after 22.0s` at 2×).
- **Frame counts are exact**: 36 × 25 = 900, 24 × 25 = 600, 54 × 25 = 1350. Audio and video
  durations are identical to six decimal places in every render.
- **The voice is in the final MIX, not just in the plan.** Measured by loudness on the published
  file: every planned window is louder than the music-only mean, at a ratio of **×2.71 to ×2.95**.
  Loudness rather than pitch, because one fixture's voice tone (900 Hz) sits 20 Hz from the
  single-track bed's own harmonic — and a frequency sweep that cannot separate them must not be
  presented as if it could.
- **The repeated playlist's order is the WHOLE ordered playlist**, measured from the published
  file's own audio over the music-only seconds: **A → B → C → A → B → C → A → B → C**, three
  complete cycles, never `A A B B C C`.
- **Three of the five clips in the 3× single-track render land past the first repetition** (12.0 s,
  17.0 s, 24.0 s of a 36 s timeline), which is the feature doing the thing it exists for.
- **The refusal is a refusal**: `SHARED_FATAL`, no output file, and one truthful sentence carrying
  the planner's own reason plus three actionable suggestions — and it never offers to skip or trim
  on the operator's behalf.

### Twelve mutation controls

Every one of the claims above was checked against a deliberately broken tree, one break at a time:
a search starting at 2×; a bisection instead of a scan; automatic mode reaching the planner as
itself; a skipped plan read as a fit; 1× probed with extended geometry; the search catching planner
exceptions and continuing; the manual slider not neutralised; the interlock writing a value; the
capacity check ignoring the mixdown moment; the generalised peak dropping the persistent master; the
read-out showing an estimate in automatic mode; and `confirm` removed from the render body.
**12 / 12 were caught.** The harness is `evidence/mutants.py` in the task folder.

## Not implemented, and deliberately so

- **no arbitrary target output duration.** "Make it about ten minutes" is a different feature with a
  different question (which count is *closest*, not which is *smallest that fits*), and mixing them
  would make the mode's promise ambiguous.
- **no second placement algorithm**, no new anchor rule, no automatic trimming or dropping, no
  per-song playlist repeat, no crossfade or DJ mixing.
- **no CLI flag.** Audio Layers has none, so the headless entry point has no voice clips to fit;
  `video_processor.py`'s argv is untouched.
- **capacity refusal is covered by unit tests with injected figures, not by filling a disk.** The
  format ceiling and the space reserve are both driven through the real calculator with real
  arithmetic; no physical volume was filled, which the task forbids.


---

# R2 — final capacity and integration hardening

V1 shipped the resolver, the rendering behaviour and the accepted GUI presentation, and left four
things open that R2 closes. None of the V1 behaviour above changes: the ascending scan, the
`strict` oracle, minimality, full-length placement, frame locking, playlist ordering and Stage-5
cache independence are all exactly as recorded.

## What was wrong, and what it cost

**The capacity verdict ran AFTER the first PCM write.** `capacity_for` sat below
`music_repeater.prepare_cycle` in the render body, and `prepare_cycle` decodes a full-length
canonical master. So the one write automatic mode makes *before* a count exists was made with no
capacity and no format check of any kind. The gate now travels with the call:
`prepare_cycle(..., estimated_seconds=...)` refuses before FFmpeg is launched, and the refusal is
proven to be a pre-write refusal by recording that `_run` was never reached.

**1× was an unconditional pass.** V1 returned `ok` with `peak_bytes == 0` for a resolved count of 1,
reasoning that no repeated master is built. True, and beside the point — by the time the question
is asked, automatic mode has already decoded a cycle and will still mix a full-length voice master.
The requirement at 1× is that mixed master, and it is now checked.

**The figure was occupancy, not requirement.** `capacity_for` passed `repeat_render_peak_bytes`,
which counts the decoded cycle and the joined playlist master — both already on disk at that
moment, and therefore already absent from the free space the figure is compared against. The gate
demanded a whole cycle more than the write needs and could refuse a render that would have fitted.
See `.claude/rules/audio-capacity.md` for the occupancy/requirement partition.

**`capacity_for` lost its `playlist` parameter**, because once the figure stopped counting the
joined master the flag changed nothing at all, and a parameter that provably does nothing is worse
than no parameter. A playlist render still gets playlist-named prose where it is true: at
`music_playlist_builder.playlist_repeat_capacity`, the gate for the playlist's own write.

## The automatic path's refusals, and whose they are

A refusal reaching the operator in automatic mode must not advise them to lower a count they did
not choose. Two places carry that:

- `AUTO_REPEAT_WORDING` — `capacity_for`'s own prose, unchanged from V1;
- `wording=fork_auto_repeat.AUTO_REPEAT_WORDING`, passed to `repeat_prepared_cycle` so the
  **concatenation's** gate speaks in the same voice. The manual branch passes no wording and takes
  `audio_master.REPEAT_WORDING`, which does say "lower the repeat count", because that operator
  chose it.

The render body's refusal label follows the same rule: `_repeat_label` is *Repeat Music to Fit* on
the automatic branch and *Repeat Music* on the manual one, for the reason
`music_repeat.summary_line` takes a label at all.

## The decoded cycle is released when the master exists

V1 held it to the `finally`, so it coexisted with the mixdown — a full-length PCM file nothing
reads, occupying scratch the requirement arithmetic deliberately does not reserve. It is now
discarded immediately after `repeat_prepared_cycle` returns, which is also what makes
`cycle_written=True` honest at the mixdown moment. The `finally` keeps its own discard as an
idempotent backstop, so a failure between the two still cleans up.

## Verified, and what was deliberately not claimed

A real browser **playlist** auto-repeat render was driven end to end: a real click on *Add tracks…*
built a 3-track ordered queue, automatic mode chose **3×** (1× and 2× refused by the real planner),
and the published file measured **1350 frames**, 54.000000 s video and audio, `pcm_s24le`, decoding
clean — with the soundtrack order read back out of the published audio as `A B C A B C A B C`.

The **native Add tracks dialog remains unverified.** The isolated launcher replaces exactly one
function, `desktop_folders.run_picker_command`, which is the single place that spawns the
PowerShell child holding the dialog; everything from `parse_multi_picker_output` onward is real.
Nothing on the far side of that seam was exercised and nothing here claims otherwise.

A real two-candidate **Variant Lab** batch resolved 3× independently per candidate, placed 5 of 5
clips in full in each, and produced **exactly one** terminal notification envelope
(`job=variant_batch`, `2 completed, 0 failed`) — counted by instrumenting the dispatcher, because
the preference is off by default and no envelope is generated at all until it is on. With the
manual slider standing at **7 and disabled**, both candidates still published 54 s / 1350 frames,
not 126 s. A shared impossible placement produced `0 / 2 succeeded; stopped on candidate 1` with
*1 candidate not attempted* — the `SHARED_FATAL` semantics, unchanged.

**One finding, pre-existing and left open.** In one batch run, candidate 2 published **1349**
frames against 54.000 s of audio — one frame short, 40 ms at 25 fps. The identical candidate
published 1350 on a later run of the same recipe, so it is **not deterministic**, and R2 changed no
timeline code (`video_processor.py`, `ffmpeg_processing.py`, `frame_lock.py`,
`stage6_av_planner.py` and `music_repeat.py` are byte-identical to V1). Re-running the V1
end-to-end harness on the R2 tree reproduced its frame counts exactly — 900 / 600 / 300 / 1350 /
300 / refused. It is the extractor's documented "an **unmeasured** count is never a refusal" path,
the same class as the ~36 ms residual the root `CLAUDE.md` records as deliberately left open.
