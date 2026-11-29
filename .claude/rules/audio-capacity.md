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
