#!/usr/bin/env python3
"""[FORK] Digital-Union (Auto Repeat to Fit R2): the canonical audio master — format, geometry, room.

Everything about **the one canonical audio master** that needs no filesystem, no FFmpeg and no
clock: what format it is in, how many bytes a given length of it occupies, what its RIFF header
says, what one WAV can hold at all, and whether a particular write of one can be made here.

===============================================================================
Why this module exists at all
===============================================================================

Every one of these facts was introduced by R16 (Music Playlist Mode) and therefore lived in
:mod:`music_playlist`, because the joined playlist master was the first artifact that needed them.
They were never playlist facts. By R2 of Auto Repeat to Fit there are **four** write boundaries in
**three** runtime modules that must ask the same questions of the same arithmetic:

====================================  =========================================================
boundary                              module
====================================  =========================================================
the joined playlist master            ``music_playlist_builder.build_playlist_master``
the decoded cycle (first PCM write)   ``music_repeater.prepare_cycle``
the repeated master                   ``music_repeater.repeat_prepared_cycle``
the mixed voice / SFX master          ``audio_mixdown.build_mixed_master``
====================================  =========================================================

and the task's instruction is explicit: *"Do not introduce another independent capacity
calculator."* So there is exactly one, and it is **moved** here rather than copied — nothing is
duplicated, and :mod:`music_playlist` re-exports every name it used to own, so no caller and no
pinned message changed.

The move is also what keeps a load-bearing architectural claim **true** rather than merely
asserted. R10 must not know that a playlist exists — ``music_repeater``'s cycle is whatever audio
file it was handed, and that is the whole reason Repeat Playlist repeats the *ordered playlist*
instead of each song. A test guards it by substring. Importing a shared calculator out of a module
called ``music_playlist`` would have broken that guard for a reason that had nothing to do with
playlists, and weakening the guard to accommodate the import would have eroded the claim it
protects. Naming the vocabulary after what it actually describes fixes the cause instead.

===============================================================================
Occupancy is not requirement
===============================================================================

The distinction this module turns on, and the one R16's own playlist gate got wrong:

* **occupancy** (:func:`repeat_render_peak_bytes`) — how much disk the job holds at its worst
  moment, *including artifacts that already exist*. The right figure for a read-out that tells an
  operator how much room the job wants.
* **requirement** (:func:`repeat_stage_requirement`) — how much more must be **written** from a
  given boundary onward. The right figure for a gate, because the free space it is compared
  against already excludes everything on disk.

Comparing occupancy against free space counts the already-allocated bytes twice. See
:func:`repeat_stage_requirement` for the partition and for which future moment wins.

===============================================================================
What a verdict is not
===============================================================================

* **Not a reservation.** Free space is one instant on a volume any other process may fill a moment
  later. A verdict can refuse an impossible write; it can never promise a possible one.
* **Not a measurement of the artifact** unless it says so. ``guaranteed`` records whether the
  length it reasoned from was measured or estimated, so an *estimated* pass is never reported as a
  promise and an estimated refusal is honest about its own certainty.
* **Never a refusal on an absence.** ``free_bytes`` of ``None``, an unreadable RIFF header, an
  unusable duration — each means *this instrument could not read it*, and per this repository's
  standing rule an unmeasured quantity is never a verdict.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from beatsync_fork.audio_mix import format_clock
# The repeat count has exactly one definition in this repository. The dependency is one-way and
# acyclic: `music_repeat` knows nothing about capacity and must not.
from beatsync_fork.music_repeat import MIN_REPEAT, normalize_repeat

# ---------------------------------------------------------------------------
# the canonical format, and its two hard limits
# ---------------------------------------------------------------------------

#: Bytes per second of the canonical soundtrack master: 48 kHz, stereo, `pcm_s24le`. The same format
#: `music_repeater`, `music_playlist_builder` and `audio_mixdown` all write, so no stage downstream
#: has resampling or requantisation work to do. 48000 * 2 * 3.
MASTER_BYTES_PER_SECOND = 288_000

#: A WAV ``data`` chunk size is a 32-bit field, so one WAV cannot hold more than 4 GiB of samples.
#: At the canonical 288 kB/s that is about 4.1 hours. This ceiling sits just below it: a master
#: above it would be written with a wrapped header, every later measurement would read a wrong
#: frame count, and the operator would get an hours-long render that desynchronises.
MAX_MASTER_BYTES = 3_900_000_000

#: Headroom demanded on top of a stage's requirement before it is allowed to write. Small enough
#: to be noise on any volume a video tool is pointed at, large enough that the refusal lands before
#: the damage rather than after it.
MIN_FREE_SCRATCH_BYTES = 256 * 1024 * 1024

#: How much of a WAV header a caller reads before giving up on finding `data`. FFmpeg writes `fmt `
#: and a short `LIST INFO` before it, so this is generous by three orders of magnitude; the point
#: is only that the read is bounded and header-only.
WAV_HEADER_PROBE_BYTES = 8192


def usable_seconds(value: Any):
    """A finite, strictly positive duration, or ``None`` for "not a measurement"."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number != number or number in (float("inf"), float("-inf")) or number <= 0.0:
        return None
    return number


def usable_int(value: Any) -> int:
    """A non-negative whole number, or ``0``. Totality helpers must never raise on stale state.

    ``OverflowError`` is caught alongside the usual two because ``int(float("inf"))`` raises it and
    neither of the others — a `gr.State` really can hold an infinity, and a totality helper that
    raises is not one.
    """
    try:
        number = int(value)
    except (TypeError, ValueError, OverflowError):
        return 0
    return number if number >= 0 else 0


def as_measured(value: Any) -> bool:
    """True only for a real, non-negative byte count. ``None`` is *unmeasured*, not zero."""
    if value is None or isinstance(value, bool):
        return False
    try:
        return int(value) >= 0
    except (TypeError, ValueError, OverflowError):
        return False


def format_bytes(value: Any) -> str:
    """Decimal MB/GB for one read-out line. Total; an unusable value answers ``--``."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "--"
    if number != number or number in (float("inf"), float("-inf")) or number < 0.0:
        return "--"
    if number >= 1_000_000_000:
        return f"{number / 1_000_000_000:.1f} GB"
    return f"{number / 1_000_000:.0f} MB"


def master_bytes(seconds: Any) -> int:
    """How much scratch WAV a master of this length occupies. Never negative."""
    duration = usable_seconds(seconds)
    if duration is None:
        return 0
    return int(duration * MASTER_BYTES_PER_SECOND)


def total_seconds_for(cycle_seconds: Any, count: Any) -> float:
    """``repeat × cycle``, with the repeat normalised through the one normaliser."""
    duration = usable_seconds(cycle_seconds)
    if duration is None:
        return 0.0
    return normalize_repeat(count) * duration


def repeat_output_bytes(cycle_seconds: Any, count: Any) -> int:
    """How large the finished (possibly repeated) audio master will be, in bytes."""
    return master_bytes(total_seconds_for(cycle_seconds, count))


# ---------------------------------------------------------------------------
# RIFF geometry — bytes in, numbers out
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class WavGeometry:
    """The exact PCM geometry of one canonical WAV, from its header alone."""

    channels: int
    sample_rate: int
    bits_per_sample: int
    frames: int

    @property
    def seconds(self) -> float:
        return self.frames / self.sample_rate if self.sample_rate else 0.0

    @property
    def data_bytes(self) -> int:
        """How many bytes of audio the header declares. ``0`` for a nonsensical geometry.

        [FORK] Auto Repeat to Fit R2 / F2: what a **truncation** check compares the real file size
        against. A decode killed part-way leaves a header promising samples that are not there, and
        a non-empty-file check accepts it happily.
        """
        width = self.bits_per_sample // 8
        if self.frames <= 0 or self.channels <= 0 or width <= 0:
            return 0
        return self.frames * self.channels * width


def parse_wav_header(header: Any):
    """:class:`WavGeometry` from the leading bytes of a RIFF/WAVE file, or ``None``.

    Why a hand-rolled chunk walk rather than :mod:`wave`: the verifications this feeds are
    **sample-count equality** checks, and they have to be able to answer "I could not measure this"
    distinctly from "this is wrong". :mod:`wave` raises for several shapes a real FFmpeg-written
    24-bit file can take, and an exception is the one answer that must not be read as a mismatch —
    the same rule ``frame_lock.FrameCountVerdict`` records: **an unmeasured count is never a
    refusal**. So: walk the chunks, return the geometry when `fmt ` and `data` are both present and
    consistent, and ``None`` for every other shape.

    Returning ``None`` also covers the deliberately-bounded read: if `data` has not been reached
    within :data:`WAV_HEADER_PROBE_BYTES` the answer is "unmeasured", never "zero frames".
    """
    if not isinstance(header, (bytes, bytearray, memoryview)):
        return None
    raw = bytes(header)
    if len(raw) < 12 or raw[0:4] != b"RIFF" or raw[8:12] != b"WAVE":
        return None

    channels = sample_rate = bits = 0
    offset = 12
    while offset + 8 <= len(raw):
        chunk_id = raw[offset:offset + 4]
        chunk_size = int.from_bytes(raw[offset + 4:offset + 8], "little")
        body = offset + 8
        if chunk_id == b"fmt " and chunk_size >= 16 and body + 16 <= len(raw):
            channels = int.from_bytes(raw[body + 2:body + 4], "little")
            sample_rate = int.from_bytes(raw[body + 4:body + 8], "little")
            bits = int.from_bytes(raw[body + 14:body + 16], "little")
        elif chunk_id == b"data":
            frame_bytes = channels * (bits // 8)
            if channels <= 0 or sample_rate <= 0 or bits <= 0 or frame_bytes <= 0:
                return None
            # A streamed WAV can carry 0 or 0xFFFFFFFF here, neither of which is a measurement.
            if chunk_size <= 0 or chunk_size == 0xFFFFFFFF:
                return None
            return WavGeometry(channels=channels, sample_rate=sample_rate,
                               bits_per_sample=bits, frames=chunk_size // frame_bytes)
        # Chunks are word-aligned: an odd size is followed by one pad byte.
        offset = body + chunk_size + (chunk_size & 1)
    return None


# ---------------------------------------------------------------------------
# refusal codes and the verdict
# ---------------------------------------------------------------------------

#: Refusal codes. Each is a different fact about the request, and the GUI classifies them
#: differently: a format refusal is about what was asked for and every candidate of a batch would
#: hit it identically; a space refusal is about this volume at this instant and is not.
REFUSAL_NONE = ""
REFUSAL_FORMAT = "format_ceiling"
REFUSAL_SPACE = "insufficient_space"


@dataclass(frozen=True, slots=True)
class CapacityVerdict:
    """Whether a requested master — repeated or not — can actually be written.

    **``guaranteed`` is the whole point of this record.** Before anything is decoded the only
    figures available are the source containers' own durations, which are an *estimate*: a VBR
    MP3's container duration is routinely a few milliseconds out, and the decode is what settles
    it. Once a master exists its cycle length is a **measurement**. The same arithmetic serves
    both, and the verdict says which it was given, so a refusal can be honest about its own
    certainty and an *estimated* pass is never reported as a promise.

    Nothing here is a reservation either. Free space is one instant on a volume any other process
    may fill a moment later; this can refuse an impossible job, never promise a possible one.
    """

    reason: str = REFUSAL_NONE
    message: str = ""
    guaranteed: bool = False
    repeat: int = 1
    cycle_seconds: float = 0.0
    output_seconds: float = 0.0
    output_bytes: int = 0
    peak_bytes: int = 0
    free_bytes: int = -1

    @property
    def ok(self) -> bool:
        return self.reason == REFUSAL_NONE


@dataclass(frozen=True, slots=True)
class CapacityWording:
    """How a capacity refusal names the thing being written. **Prose only — no arithmetic.**

    :func:`capacity_verdict` is the one capacity calculator in this application and must stay one;
    what a refusal *calls* the artifact, though, is per-feature — "shorten the playlist" is
    unhelpful advice to someone rendering a single track, "Repeat Playlist" is simply the wrong
    control name, and "lower the repeat count" is advice an **automatic** mode's operator cannot
    act on because they did not choose it.

    So the arithmetic is shared and the sentences are parameters. The defaults are R16's own
    playlist text, character for character — which is why every pre-R16-R2 caller still produces a
    byte-identical message, and why a test can pin both messages against the literals. A caller
    with different prose names it explicitly; :data:`PLAYLIST_WORDING` is the default under its own
    name so that choosing it can also be explicit.

    Three fields are substituted: ``{repeat}``, ``{cycle}`` (already clock-formatted) and
    ``{fits}`` — the largest repeat count that *would* fit the format ceiling.
    """

    format_subject: str = "Repeat Playlist {repeat}x of a {cycle} playlist"
    format_remedy: str = "Lower the repeat count to {fits}x or less, or shorten the playlist."
    space_subject: str = "Repeat Playlist {repeat}x"
    space_artifacts: str = ("the playlist master, the repeat's own copy of it and the repeated "
                           "master all exist at once")
    space_remedy: str = "Lower the repeat count, shorten the playlist, or free some space."


#: R16's own wording, and the default. Named so a caller can be explicit about choosing it.
PLAYLIST_WORDING = CapacityWording()

#: [FORK] Auto Repeat to Fit R2 / F1. A **manual** repeat, of either a single track or a joined
#: playlist. It says "soundtrack" deliberately: that is accurate for both shapes, which is what
#: lets ``music_repeater`` guard every repeat without learning which shape it is in. And unlike
#: automatic mode the operator *did* choose this count, so "lower it" is advice they can act on.
REPEAT_WORDING = CapacityWording(
    format_subject="Repeat Music {repeat}x of a {cycle} soundtrack",
    format_remedy="Lower the repeat count to {fits}x or less, or use a shorter soundtrack.",
    space_subject="Repeat Music {repeat}x",
    space_artifacts="the decoded cycle and the repeated master both have to be written",
    space_remedy="Lower the repeat count, use a shorter soundtrack, or free some space.",
)

#: [FORK] Auto Repeat to Fit R2 / F2. The Audio Layers / Smart Mix mixdown's own write boundary.
#: It names no repeat count at all, because the mixed master is one soundtrack-length artifact
#: whether the music was repeated or not — which is exactly why it needed its own wording rather
#: than borrowing a repeat's.
MIXDOWN_WORDING = CapacityWording(
    format_subject="The Audio Layers mixed master",
    format_remedy="Use a shorter soundtrack, or fewer repetitions.",
    space_subject="the Audio Layers mixed master",
    space_artifacts="it has to be written alongside the music it is mixed from",
    space_remedy="Free some space, use a shorter soundtrack, or use fewer repetitions.",
)


# ---------------------------------------------------------------------------
# occupancy
# ---------------------------------------------------------------------------


def repeat_render_peak_bytes(cycle_seconds: Any, count: Any, *, source_master: bool = True,
                             mixed_master: bool = False) -> int:
    """Peak temporary audio bytes a repeated render **holds at once** — total occupancy.

    The figure for a read-out, not for a gate: see this module's docstring, and
    :func:`repeat_stage_requirement` for the gate's figure.

    Two moments can be the peak, and the larger wins::

        concatenate   [source master] + the decoded cycle copy + the repeated master
                      = (P + 1 + N) x cycle
        mix down      [source master] + the repeated master + the mixed voice master
                      = (P + 2N) x cycle

    where ``P`` is 1 with a persistent source master (a joined playlist) and 0 without. For every
    ``N >= 2`` the mixdown moment is the larger of the two whenever a mixdown follows.

    At 1x no repeated master is built, so there is no repeat-stage peak at all and the answer is
    ``0``; the caller's own pre-existing requirement is the binding figure instead.
    """
    repeat = normalize_repeat(count)
    if repeat <= MIN_REPEAT:
        return 0
    one = master_bytes(cycle_seconds)
    persistent = 1 if source_master else 0
    concatenate = persistent + 1 + repeat
    mixdown = (persistent + 2 * repeat) if mixed_master else 0
    return one * max(concatenate, mixdown)


# ---------------------------------------------------------------------------
# requirement — what a boundary must still write
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class StageRequirement:
    """What one write boundary must still be able to write, and **what that figure counted**.

    [FORK] Auto Repeat to Fit R2. The two fields are produced together, deliberately, because the
    alternative is a sentence and an arithmetic that drift apart: R16's own space message names
    "the playlist master, the repeat's own copy of it and the repeated master" because that was
    what *its* figure counted, and a caller counting a different set of artifacts must not inherit
    that sentence. :func:`stage_wording` is how a caller adopts the phrase belonging to its figure.
    """

    bytes_needed: int = 0
    artifacts: str = ""

    @property
    def wanted(self) -> bool:
        """True when there is anything left to write — so nothing to check when there is not."""
        return self.bytes_needed > 0


def repeat_stage_requirement(cycle_seconds: Any, count: Any, *, cycle_written: bool = False,
                             mixed_master: bool = False) -> StageRequirement:
    """Bytes a repeat stage must still **write**, at its own overlapping peak.

    [FORK] Auto Repeat to Fit R2 / F1 + F2. Deliberately **not**
    :func:`repeat_render_peak_bytes`, and the difference is the whole reason it was added — R16's
    playlist gate compared occupancy against free space and so demanded ``(N + 2) × cycle`` free at
    a moment when the playlist master, one of those cycles, was already on disk.

    The artifacts are partitioned by whether they exist yet::

                                     already written        still to write
        source master (if any)       always                 --
        decoded cycle                iff cycle_written      otherwise 1 x
        repeated master              --                     N x
        mixed voice master (if any)  --                     N x

    and two future moments compete for the peak::

        concatenate   the decoded cycle (if pending) + the repeated master
        mix down      the repeated master + the mixed voice master

    A source master never appears: wherever one exists it was written before any repeat boundary
    was reached, so counting it is exactly the double-count this function exists to stop.

    The decoded cycle is **not** counted at the mixdown moment, because it is released as soon as
    the concatenation returns — on the manual path by ``build_repeated_music``'s own ``finally``,
    and since R2 on the automatic path too. For every ``N >= 2`` the mixdown moment is therefore
    the larger of the two whenever a mixdown follows, which is why counting only the concatenate
    moment is how a check passes and the write then fails.

    At 1x no repeated master is built at all, so the only pending artifact is the mixed master, one
    soundtrack long — and with no mixdown either there is nothing to check and the answer is ``0``.
    A zero requirement is a *no-op gate*, never a pass that was reasoned about.
    """
    repeat = normalize_repeat(count)
    one = master_bytes(cycle_seconds)
    if repeat <= MIN_REPEAT:
        if not mixed_master:
            return StageRequirement()
        return StageRequirement(bytes_needed=one,
                                artifacts=MIXDOWN_WORDING.space_artifacts)
    pending_cycle = 0 if cycle_written else 1
    concatenate = pending_cycle + repeat
    mixing = (2 * repeat) if mixed_master else 0
    if mixing > concatenate:
        return StageRequirement(
            bytes_needed=one * mixing,
            artifacts="the repeated master and the mixed voice master both have to be written")
    if pending_cycle:
        return StageRequirement(
            bytes_needed=one * concatenate,
            artifacts="the decoded cycle and the repeated master both have to be written")
    return StageRequirement(bytes_needed=one * concatenate,
                            artifacts="the repeated master has to be written")


def stage_wording(base: CapacityWording, requirement: Any) -> CapacityWording:
    """``base``, with its space artifacts replaced by what this requirement actually counted.

    Returns ``base`` unchanged for anything that is not a :class:`StageRequirement` carrying a
    phrase, so a caller that has no figure keeps its own default sentence rather than losing it.
    """
    if not isinstance(requirement, StageRequirement) or not requirement.artifacts:
        return base
    return replace(base, space_artifacts=requirement.artifacts)


# ---------------------------------------------------------------------------
# the one calculator
# ---------------------------------------------------------------------------


def capacity_verdict(cycle_seconds: Any, count: Any, free_bytes: Any = None, *,
                     guaranteed: bool = False, min_free_bytes: int = 0,
                     ceiling_bytes: int = MAX_MASTER_BYTES,
                     peak_bytes: Any = None,
                     wording: CapacityWording = PLAYLIST_WORDING) -> CapacityVerdict:
    """Can this master be written? Refuse the impossible; never promise the possible.

    Two independent impossibilities, deliberately distinguished because they are different facts
    with different fixes and different batch semantics:

    * **the format's own ceiling** — ``N × cycle`` above ``ceiling_bytes`` cannot be one WAV at
      all, on any volume, ever. Lowering the repeat count or shortening the audio is the fix, and
      every candidate of a batch would hit it identically;
    * **this volume, right now** — the requirement plus the caller's reserve against the free space
      actually measured. Freeing space or asking for less is the fix, and it may be transient.

    ``free_bytes`` of ``None`` or a negative value means **unmeasured**, which is never a refusal:
    the format check still runs, and the space check is simply not performed. That is the same rule
    the sample-count verifications follow — an instrument that could not read must not become a
    verdict.

    ``peak_bytes`` is the figure to check the volume against. ``None`` means "the playlist repeat's
    own occupancy", computed here, which is what R16's callers pass; a caller whose pipeline holds
    a *different* set of artifacts supplies its own figure rather than this function guessing which
    shape it is in, and ``0`` means there is nothing left to write.
    """
    repeat = normalize_repeat(count)
    duration = usable_seconds(cycle_seconds) or 0.0
    output_seconds = total_seconds_for(duration, repeat)
    output = master_bytes(output_seconds)
    peak = (repeat_render_peak_bytes(duration, repeat) if peak_bytes is None
            else max(0, usable_int(peak_bytes)))
    free = usable_int(free_bytes) if as_measured(free_bytes) else -1
    common = dict(guaranteed=bool(guaranteed), repeat=repeat, cycle_seconds=float(duration),
                  output_seconds=float(output_seconds), output_bytes=int(output),
                  peak_bytes=int(peak), free_bytes=int(free))
    named = dict(repeat=repeat, cycle=format_clock(duration),
                 fits=max(1, int(ceiling_bytes // max(1, master_bytes(duration)))))

    if output > ceiling_bytes:
        qualifier = "" if guaranteed else "about "
        return CapacityVerdict(
            reason=REFUSAL_FORMAT,
            message=(f"{wording.format_subject.format(**named)} is "
                     f"{qualifier}{format_clock(output_seconds)} of audio "
                     f"({format_bytes(output)}), which is more than one WAV soundtrack file can "
                     f"hold ({format_bytes(ceiling_bytes)}). "
                     f"{wording.format_remedy.format(**named)}"),
            **common)

    if free >= 0 and peak and free < peak + max(0, int(min_free_bytes)):
        needed = peak + max(0, int(min_free_bytes))
        qualifier = "needs" if guaranteed else "needs about"
        return CapacityVerdict(
            reason=REFUSAL_SPACE,
            message=(f"Not enough temporary space for "
                     f"{wording.space_subject.format(**named)}: it {qualifier} "
                     f"{format_bytes(needed)} while "
                     f"{wording.space_artifacts.format(**named)}, and {format_bytes(free)} is "
                     f"free. {wording.space_remedy.format(**named)}"),
            **common)

    return CapacityVerdict(**common)


__all__ = [
    "MASTER_BYTES_PER_SECOND",
    "MAX_MASTER_BYTES",
    "MIN_FREE_SCRATCH_BYTES",
    "MIXDOWN_WORDING",
    "PLAYLIST_WORDING",
    "REFUSAL_FORMAT",
    "REFUSAL_NONE",
    "REFUSAL_SPACE",
    "REPEAT_WORDING",
    "WAV_HEADER_PROBE_BYTES",
    "CapacityVerdict",
    "CapacityWording",
    "StageRequirement",
    "WavGeometry",
    "as_measured",
    "capacity_verdict",
    "format_bytes",
    "master_bytes",
    "parse_wav_header",
    "repeat_output_bytes",
    "repeat_render_peak_bytes",
    "repeat_stage_requirement",
    "stage_wording",
    "total_seconds_for",
    "usable_int",
    "usable_seconds",
]
