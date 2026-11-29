---
paths:
  - "src/beatsync_fork/audio_master.py"
---
> Scoped rule. The always-loaded constitution is the root `CLAUDE.md`; operating policies are in
> `.claude/rules/operating-policies.md`.

# The canonical audio master — format, geometry, and whether one can be written

`beatsync_fork/audio_master.py` is **the one** place this application answers: what format the
canonical audio master is in, how many bytes a given length of it occupies, what its RIFF header
says, what one WAV can hold at all, and whether a particular write of one can be made here.

Four write boundaries, in three runtime modules, ask the same questions of this same arithmetic:

| boundary | module |
|---|---|
| the joined playlist master | `music_playlist_builder.build_playlist_master` |
| the decoded cycle (the **first** PCM write) | `music_repeater.prepare_cycle` |
| the repeated master | `music_repeater.repeat_prepared_cycle` |
| the mixed voice / SFX master | `audio_mixdown.build_mixed_master` |

**There is exactly one capacity calculator and this is it.** Adding a second — even "just for this
one case" — is how two limits start disagreeing, which is the defect R16's own `(N + 2)` was
introduced to correct and the defect R2 then found in `(N + 2)` itself.

## Why the module is named this and not `music_playlist`

Every one of these facts was introduced by R16, because the joined playlist master was the first
artifact that needed them, so they lived in `music_playlist.py`. **None of them is a playlist
fact.** They were *moved* here by Auto Repeat to Fit R2 — moved, not copied, and `music_playlist`
re-exports every name it used to own, so no caller changed and no pinned message changed.

The rename is load-bearing rather than cosmetic. R10 must not know that a playlist exists:
`music_repeater`'s cycle is whatever audio file it was handed, which is the entire reason Repeat
Playlist repeats the *ordered playlist* rather than each song, and
`test_neither_r10_module_LEARNED_about_a_playlist` guards it by substring over the executable
source. Importing a shared calculator out of a module called `music_playlist` would have broken
that guard for a reason with nothing to do with playlists — and weakening the guard to accommodate
the import would have eroded the claim it protects.

## Occupancy is not requirement, and a gate wants the requirement

The distinction the whole module turns on:

* **occupancy** — `repeat_render_peak_bytes`. How much disk the job holds at its worst moment,
  *including artifacts that already exist*. The right figure for a **read-out** telling an operator
  how much room the job wants.
* **requirement** — `repeat_stage_requirement`. How much more must be **written** from a given
  boundary onward. The right figure for a **gate**, because the free space it is compared against
  already excludes everything on disk.

Comparing occupancy against free space counts the already-allocated bytes twice. R16's playlist
gate did exactly that: it demanded `(N + 2) × cycle` free at a moment when the playlist master —
one of those cycles — was already written.

The partition, and the two future moments that compete for the peak:

```
                             already written        still to write
source master (if any)       always                 --
decoded cycle                iff cycle_written      otherwise 1 x
repeated master              --                     N x
mixed voice master (if any)  --                     N x

concatenate   the decoded cycle (if pending) + the repeated master
mix down      the repeated master + the mixed voice master
```

A source master never appears in a requirement: wherever one exists it was written before any
repeat boundary was reached. The decoded cycle is **not** counted at the mixdown moment, because it
is released as soon as the concatenation returns — by `build_repeated_music`'s own `finally` on the
manual path, and since R2 by `_process_video_impl` on the automatic one. For every `N >= 2` the
mixdown moment is therefore the larger whenever a mixdown follows, which is why counting only the
concatenate moment is how a check passes and the write then fails.

## `StageRequirement` carries the sentence with the number

The bytes and the phrase naming what they counted are produced **together**, deliberately. R16's
space message names "the playlist master, the repeat's own copy of it and the repeated master"
because that is what *its* figure counted; a caller counting a different set must not inherit that
sentence. `stage_wording(base, requirement)` is how a caller adopts the phrase belonging to its own
figure, and it changes nothing else about the wording.

## What a verdict is not

* **Not a reservation.** Free space is one instant on a volume any other process may fill a moment
  later. A verdict can refuse an impossible write; it can never promise a possible one.
* **Not a measurement of the artifact** unless `guaranteed` says so. That flag records whether the
  length reasoned from was measured or estimated, so an *estimated* pass is never reported as a
  promise.
* **Never a refusal on an absence.** `free_bytes` of `None` or negative, an unreadable RIFF header,
  an unusable duration — each means *this instrument could not read it*, and an unmeasured quantity
  is never a verdict. The same standing rule `frame_lock.FrameCountVerdict` records.

## A gate predicts; a bound is a fact about the write (R3 / F1)

A verdict reasons about a **length**, and the first PCM write is the one boundary where no
trustworthy length exists yet — the entire purpose of decoding is to measure the cycle so a repeat
count can be *chosen*. R2 guarded it with an estimate, which leaves two holes an estimate cannot
close, both **measured on the R2 tree** before being changed:

* an **unusable** estimate makes the gate vacuous. `master_bytes(0.0)` is `0`, a zero requirement
  skips the space comparison entirely (`free >= 0 and peak and …`), and the verdict returns `ok`
  having compared nothing. `gui.py` passes exactly that — `float(beat_info.get('audio_duration') or
  0.0)` — whenever the key is missing, and `0.0` is not `None`, so R2's `is not None` test armed a
  gate that protected nothing;
* an **underestimate** admits a write larger than the figure it was admitted on. A one-second
  estimate on a 292 096-byte allowance decoded 3 456 102 bytes — 11.83×.

So `decode_write_bound` returns the largest a single decoded master may **physically** be — the
smaller of the format ceiling and `free − reserve` — and it rides the decode as FFmpeg's own `-fs`.
The ceiling applies even when the volume cannot be measured, because a 32-bit `data` size is a
property of the format, not of a disk. An unmeasured volume still bounds nothing beyond the ceiling,
so **a valid input is never rejected for want of an estimate**; it is rejected only on a figure that
was measured. That is the distinction between an *unavailable measurement* and a *measured
insufficiency*, and the two produce different outcomes.

**The bound alone would be worse than nothing, because `rc=0` cannot report it.** FFmpeg honours
`-fs` by stopping and exiting **0**, and it then rewrites the WAV header to match what it actually
wrote — so the short file's header, declared payload length and probed duration all agree with each
other and disagree only with the source. Measured: a 12.0 s source under a 1 000 000-byte limit
produced 1 056 870 bytes declaring 3.669333 s, and R2's format, truncation and header-versus-probe
checks accepted all three as a complete canonical cycle. Silently shortening the operator's music is
a worse failure than refusing.

Hence `WriteBound.reached_by(produced)`: FFmpeg stops *after* exceeding the limit, and a decode that
finishes naturally stops at its own true size, so `produced >= limit` holds exactly when the artifact
was at least as large as the bound. One comparison, no tolerance. A reached bound is refused and the
partial file is discarded.

> **R3 described the overshoot as "at most the packet it was writing". That is measured to be
> false** — see the R4 section below. The *discriminator* is unaffected, because it only needs the
> overshoot to be non-negative; what the mistake affected was the belief that `-fs` reserves bytes.

The **playlist** per-track decode carries the identical exposure — `_refuse_impossible_sizes` sums
the tracks' *container* durations — and takes the identical bound. Both callers resolve the
free-space figure **once** and hand it to the gate and the bound together; measuring twice would let
the two disagree about one volume inside one call.

## One bound per artifact is not one bound for the job (R4 / F1)

A bound on *each write* is not a bound on *the writes*. R3 derived `decode_write_bound` once, before
the playlist's decode loop, and handed that one limit to every track — and every decoded track stays
on disk until the join has read it. So the allowance was spent several times over:

> Measured on the R3 tree before any edit (R4 acceptance evidence): three fixtures
> whose containers declared 0.2 s each, on an allowance of 2 216 102 bytes, decoded to 5 184 102
> bytes — **2.34× the allowance**, with every individual track passing `reached_by` honestly,
> because the largest was 2 016 102.

`written_bytes` closes it: the bound handed to the next decode is the **remaining** allowance.
Three properties make that correct rather than merely smaller:

* **the volume is measured once.** Free space is resolved at the start and the budget is consumed
  monotonically. Re-measuring per artifact would let the budget *grow* again when some other process
  frees space, which is the opposite of a budget;
* **what was already written is subtracted, and only once.** Free space already excludes what is on
  disk, so re-measuring *and* subtracting would count every finished track twice. One or the other —
  and the one that cannot drift upward is the subtraction;
* **the figures subtracted are measured, not predicted.** The container duration is precisely the
  number that cannot be trusted here, and `-fs` overshoots whatever it was told, so only
  `os.path.getsize` of the finished artifact knows what the last decode really cost.

### `-fs` is a stop-when-exceeded, not a byte reservation

This is why `overshoot_margin_bytes` exists, and it is the part R3 got wrong. FFmpeg finishes the
packet in flight, so a decode told `N` produces more than `N`:

| limit | produced | overshoot |
|---|---|---|
| 50 000 | 73 830 | 23 830 |
| 1 000 000 | 1 056 870 | 56 870 |
| 5 000 000 | 5 259 366 | **259 366** |
| 30 000 000 | 30 154 854 | 154 854 |

Measured across three sources and ten limits spanning 50 kB to 30 MB — 31 bounded decodes,
recorded in the R4 acceptance evidence. Two things follow, and the
first is what made a fixed constant safe to choose:

* the overshoot is **bounded in absolute terms, not proportional**. Over a 50 kB–5 MB span it looks
  like a stable ~5% of the limit, which would make any fixed margin useless at the 3.9 GB ceiling —
  but it peaks near 5 MB and then *falls*, to 0.5% at 30 MB. Had the sweep stopped at 1.5 MB the
  wrong shape would have been inferred;
* it is three orders of magnitude larger than one 24 576-byte PCM packet, so "at most the packet in
  flight" was never a safe margin.

`FS_OVERSHOOT_MARGIN_BYTES` is therefore ~32× the worst case observed and still far below
`MIN_FREE_SCRATCH_BYTES`, the reserve it exists to keep intact. It is generous rather than tight for
a second reason: **an observed envelope on one build is not a documented guarantee.**

A margin that cannot be funded is a refusal, never an unbounded decode — and it makes one branch
live that R3 recorded as unreachable defence in depth: a playlist whose containers under-report
clears `_refuse_impossible_sizes` (which never reasons about the margin) and arrives at the opening
bound with less than the margin to spend. That note in `music_playlist_builder` is corrected rather
than left standing.

### The join is measured, so it needs no estimate and no margin

By the time the decodes are done, every run's geometry is exact and the join is a `-c copy` of them
— so `_refuse_for_measured_join` asks both remaining questions without a qualifier: does the joined
master exceed the WAV ceiling, and does it still fit beside the decoded tracks that must stay on disk
while the join reads them. It reuses the **same** calculator with `written_bytes` from the loop, so
there is no second definition of "room left" to disagree with the per-track bound, and
`overshoot_margin_bytes=0` because the join carries no `-fs` at all.

`WriteBound.impossible` is tested **before** `reached_by`, because a zero limit means "no room at
all" and `reached_by` answers `False` to every size against it. That is the same inversion R3
recorded for `build_decode_command`, in a second place.

This supersedes nothing about the estimate: `_refuse_impossible_sizes` still runs first and still
earns its place by refusing the obviously impossible *before* paying for a decode. What changed is
that a container that under-reports can no longer carry its error all the way to the write — measured
understatement on the R3 tree, 5 011 506 bytes on a three-track fixture.

## Two instruments, or refuse (R3 / F2)

A geometry that cannot be read is not permission to skip the check that needed it. `parse_wav_header`
is free and answers for every file FFmpeg normally writes; `parse_probe_geometry` reads ffprobe's
`duration_ts` in a `1/sample_rate` time base, which **is** the sample count rather than a duration
that would have to be multiplied back out and rounded. The time base is checked, never assumed.

Both live here for the reason the calculator does: R16 established the approach for the joined
playlist master, and R3 needs the identical rule for the decoded cycle and the repeated master, in a
module that may not import one named for playlists. `music_playlist_builder.probe_frame_count`
delegates its reading here; only the invocation stays with each caller, because a process handle
belongs to the frame that creates it.

`PROBE_GEOMETRY_ENTRIES` sits beside the parser because the query and the parse are **one contract**:
a field dropped from the query becomes a `KeyError` in the parse, and the measurement would
degrade silently to "unmeasured". Reference the constant; never retype the query.

An unmeasured count remains *never a refusal on the measurement itself* — but it is also never
evidence of success. Where an exact equality is the whole point, a double instrument failure
**refuses truthfully** rather than reporting an unperformed check as a passed one.

## Two refusals, deliberately distinguished

`REFUSAL_FORMAT` is a fact about what was **requested** — `N × cycle` cannot be one WAV on any
volume, ever — so every candidate of a Variant Lab batch would hit it identically, and callers map
it to `SHARED_FATAL`. `REFUSAL_SPACE` is a fact about **one volume at one instant**, which a later
candidate might not hit, so callers map it to `UNKNOWN_FATAL`, fail-closed. Never collapse them.

## Wording is prose and nothing else

`CapacityWording`'s defaults are R16's playlist text, character for character, which is why every
pre-R16-R2 caller still produces a byte-identical message and why a test can pin both messages
against the literals. `REPEAT_WORDING` is the **manual** operator's — it says "soundtrack", which is
accurate for a single track and a joined playlist alike, and it suggests lowering the count, which a
manual operator can act on. `auto_repeat.AUTO_REPEAT_WORDING` is the automatic one, and does not,
because that operator did not choose the count. `MIXDOWN_WORDING` names no count at all.

**A wording may never carry arithmetic.** `test_the_wording_parameter_carries_no_arithmetic` pins
it both structurally and behaviourally; a wording that changed a figure would be the second
calculator this module exists to prevent.
