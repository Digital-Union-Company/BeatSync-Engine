#!/usr/bin/env python3
"""[FORK] Digital-Union (FUN R10 Repeat Music): the runtime half — producing the repeated master.

:mod:`beatsync_fork.music_repeat` decides *what* a repeat means (the control, the geometry, the
timeline extension). This module does the one thing that needs the portable FFmpeg: it turns the
operator's music file into a temporary audio master that contains that music ``N`` times, exactly,
and reports the measured length of **one** cycle so the pure module can re-stamp the analysis
against the artifact that will actually be rendered.

The dependency is one-way: this module imports the pure one, never the reverse.

===============================================================================
Two commands, and why it is not one
===============================================================================

::

    1. DECODE ONCE   ffmpeg -i <music> -vn -map 0:a:0 -c:a pcm_s24le -ar 48000 -ac 2 cycle.wav
    2. CONCATENATE   ffmpeg -f concat -safe 0 -i list.txt -c copy repeated.wav
    3. VERIFY        the repeated file's measured duration == N * the cycle's, within one frame

The obvious one-command form, ``-stream_loop N-1 -i <music> …``, was rejected: it loops by seeking
the *input* back to the start, so for a compressed source the decoder's delay/padding handling and
the loop's timestamp continuity both become part of the result, and neither is something this
feature can measure or promise. Decoding **once** to PCM and then concatenating that exact byte
run makes every repetition bit-identical to the first by construction, leaves no gap at a
repetition boundary (there is nothing between two PCM runs), and makes the total sample count an
exact multiple — which is what "deterministic repeated duration" has to mean.

Step 3 is not ceremony. The whole frame-locked cut timeline is derived from the rendered audio
file's duration, and the pure module stamps 30 cycles at ``k * cycle_seconds``; if the master were
not exactly ``N`` cycles long, every later cut would drift against the music. So the arithmetic is
checked against the artifact rather than assumed, and a mismatch **fails the render** instead of
producing a plausible-looking video that slides out of sync.

``pcm_s24le`` / 48 kHz / stereo is the same format :mod:`audio_mixdown` writes its mixed master in
and the same one final assembly lays down, so neither stage has any resampling or requantisation to
do and nothing lossy is introduced between the operator's file and the finished video.

===============================================================================
Where the file lives, and who deletes it
===============================================================================

The master goes in ``session_dir`` — **never** ``get_processing_dir()``, which
``create_music_video`` clears at the start of every render and which would therefore delete this
file moments after it was written, long before assembly reads it. Same rule, same reason, as
``audio_mixdown.master_path_for``.

It is invocation-owned scratch: a fresh uuid path per render, and :func:`discard_repeated_master`
removes it on every terminal path — success, failure and cancellation alike. The operator's own
music file is opened read-only and is never moved, rewritten or deleted, and nothing is ever
written into their Media Library.

===============================================================================
Failure is loud
===============================================================================

If the operator asked for 5x and this cannot deliver 5x, the render stops. Falling back to one
repetition would produce a finished three-minute video for someone who asked for fifteen minutes —
a plausible-looking result that silently ignored the request, which is exactly the failure mode
:mod:`audio_mixdown` refuses for voice.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import time
import uuid
from dataclasses import dataclass

from ffmpeg_processing import FFMPEG_PATH, FFPROBE_PATH

from beatsync_fork import music_repeat as fork_music_repeat
# [FORK] Auto Repeat to Fit R2 (F1/F2): the ONE capacity calculator, the ONE format ceiling, the
# ONE scratch reserve and the ONE RIFF header parser in this application.
#
# `audio_master` is where those live, and the module exists under that name precisely so that this
# import can be made: every one of them was introduced by R16 and therefore sat in
# `music_playlist`, but none of them is a playlist fact, and R10 must not know that a playlist
# exists -- its cycle is whatever audio file it was handed, which is the whole reason Repeat
# Playlist repeats the ordered playlist rather than each song. A test guards that by substring.
# The dependency added here is one-way and acyclic: `audio_master` imports `audio_mix` and
# `music_repeat`, both pure, and neither imports this module.
from beatsync_fork import audio_master as fork_capacity
# [FORK] Digital-Union (C3-R1A/FUN Stage-5 Cancel): the pure cancellation contract. This module
# keeps its own small cancellable runner below rather than importing `ffmpeg_processing` or
# `audio_mixdown`'s -- the process handle always belongs to the call frame that creates it, which is
# the same reason those two runtime modules do not share one either.
from beatsync_fork.render_worker import RenderCancelled

#: The temporary master's format. Identical to what `audio_mixdown` and final assembly already
#: encode, so no stage downstream has resampling or requantisation work to do.
CYCLE_SAMPLE_RATE = 48_000
CYCLE_CHANNELS = 2
CYCLE_CODEC = "pcm_s24le"

#: Stated so the geometry verification below can check what the decode was *asked* for rather than
#: re-deriving a sample width from a codec name. ``pcm_s24le`` is 24 bits.
CYCLE_BITS_PER_SAMPLE = 24

#: How far the produced master may differ from ``repeat * cycle``. One PCM sample at 48 kHz is
#: 0.021 ms; 1 ms is generous against ffprobe's reporting precision and still far below one video
#: frame, which is what matters because `create_music_video` derives the frame-locked timeline from
#: this file's duration.
DURATION_TOLERANCE_SECONDS = 0.001

#: Decoding and concatenating is linear in the music's length and in the repeat count, and at 30x
#: it writes well over a gigabyte, so this is deliberately generous rather than tight. A real
#: timeout is still a stuck FFmpeg and is reported as one; it is never confused with a Stop.
_DECODE_TIMEOUT_SECONDS = 900
_CONCAT_TIMEOUT_SECONDS = 1800
_PROBE_TIMEOUT_SECONDS = 60

#: Same shape as the two existing runners' poll/grace pair, deliberately its own values.
_CANCEL_POLL_SECONDS = 0.15
_TERMINATE_GRACE_SECONDS = 5.0

#: Bounded so a loudly-failing FFmpeg cannot paste megabytes into a status panel.
_STDERR_TAIL = 1200


class MusicRepeatError(Exception):
    """Producing or verifying the repeated master failed. Carries a short, bounded reason.

    Deliberately **not** an ``audio_mixdown.AudioMixError`` subclass. The two features fail for
    unrelated reasons and `gui.py` classifies them differently: a repeat failure is about this
    render's own generated artifact and the operator's repeat count, not about their voice clips or
    their SFX library, and the three ``except audio_mixdown.AudioMixError`` handlers in the render
    body must keep meaning exactly what they mean today.
    """


class MusicRepeatRequestError(MusicRepeatError):
    """[FORK] Auto Repeat to Fit R2 / F1: a fact about what was **requested**, not about this run.

    Raised only for the WAV format ceiling: ``N × cycle`` above
    :data:`audio_master.MAX_MASTER_BYTES` cannot be one WAV on any volume, ever. The repeat count
    and the music file are both frozen for a whole Variant Lab batch, so every candidate would hit
    it identically — which is the ``SHARED_FATAL`` classification, exactly as R16 classifies the
    same refusal for a playlist.

    A **subclass**, deliberately: every pre-existing ``except MusicRepeatError`` handler still
    catches it, so a caller that has not learned to tell the two apart keeps the conservative
    ``UNKNOWN_FATAL`` behaviour it has today rather than losing the refusal entirely.
    """


def _refuse_for_capacity(verdict) -> None:
    """Turn a refusing :class:`audio_master.CapacityVerdict` into the right exception type.

    [FORK] Auto Repeat to Fit R2 / F1. The same split
    :func:`music_playlist_builder.raise_for_capacity` makes, and for the same reason — a **format**
    refusal is frozen for the batch, a **space** refusal is one volume at one instant — but raising
    this module's own types, because a repeat failure is not a playlist failure and `gui.py`'s
    existing handlers must keep meaning what they mean.
    """
    if verdict.ok:
        return
    if verdict.reason == fork_capacity.REFUSAL_FORMAT:
        raise MusicRepeatRequestError(verdict.message)
    raise MusicRepeatError(verdict.message)


def read_cycle_geometry(path: str):
    """The PCM geometry of a canonical WAV from its header, or ``None`` when it cannot be read.

    [FORK] Auto Repeat to Fit R2 / F2. Header-only and bounded — it reads
    :data:`audio_master.WAV_HEADER_PROBE_BYTES` and hands the bytes to the **pure** parser, which
    is the one RIFF reader in this application rather than a second one written for this module.

    ``None`` means *this instrument could not read it*, which per the repository's own rule is
    never a refusal: an unmeasured geometry leaves the ffprobe duration standing alone, exactly as
    it stood alone before R2. What it must never become is a claim of zero frames.
    """
    try:
        with open(path, "rb") as handle:
            return fork_capacity.parse_wav_header(
                handle.read(fork_capacity.WAV_HEADER_PROBE_BYTES))
    except OSError:
        return None


def probe_cycle_geometry(path: str, lifecycle=None):
    """The exact sample count of one PCM artifact, from ffprobe. ``None`` when unmeasurable.

    [FORK] Auto Repeat to Fit R3 / F2. The **second** instrument, and the reason this module no
    longer has a path on which an exact verification is quietly skipped. The reading rule — that for
    a PCM stream ``duration_ts`` in a ``1/sample_rate`` time base *is* the sample count, and that a
    different time base means unmeasured rather than converted — is
    :func:`audio_master.parse_probe_geometry`, shared with the only other module that needed it
    rather than restated here.

    Never raises for a measurement failure: an instrument that cannot read must not become a
    verdict. It is the **caller** that decides a double failure is fatal, and since R3 it does.
    """
    if lifecycle is not None:
        lifecycle.raise_if_cancelled()
    command = [FFPROBE_PATH, "-v", "error", "-select_streams", "a:0",
               "-show_entries", fork_capacity.PROBE_GEOMETRY_ENTRIES,
               "-of", "default=noprint_wrappers=1", path]
    try:
        result = _run(command, _PROBE_TIMEOUT_SECONDS, lifecycle=lifecycle)
    except subprocess.TimeoutExpired:
        return None
    if result.returncode != 0:
        return None
    return fork_capacity.parse_probe_geometry(result.stdout, CYCLE_BITS_PER_SAMPLE)


def measure_cycle_geometry(path: str, lifecycle=None):
    """``(geometry, instrument)`` for one PCM artifact, or ``(None, '')`` if neither could read it.

    [FORK] Auto Repeat to Fit R3 / F2. The header parse is free and answers for every file FFmpeg
    normally writes; ffprobe is the fallback and is exact. Two independent instruments is what lets
    this module **require** a real sample count instead of treating an unreadable header as
    permission to skip the only check that can catch a single dropped sample.

    ``(None, '')`` is still distinguishable from a wrong answer, which is the whole point — the
    caller refuses truthfully on it rather than reporting an unverified master as verified.
    """
    geometry = read_cycle_geometry(path)
    if geometry is not None:
        return geometry, fork_capacity.MEASURED_BY_HEADER
    geometry = probe_cycle_geometry(path, lifecycle=lifecycle)
    if geometry is not None:
        return geometry, fork_capacity.MEASURED_BY_PROBE
    return None, ""


def _refuse_unmeasurable(what: str) -> None:
    """Neither instrument could establish the geometry of an artifact THIS module just produced.

    [FORK] Auto Repeat to Fit R3 / F2. R2 returned instead, which left the exact sample-count
    equality unperformed while the render proceeded as though it had passed. An unmeasured count is
    never a *refusal on the measurement* — but it is also never evidence of success, and the task is
    explicit: do not treat an unmeasured sample count as successful exact verification. So the
    render stops and says which artifact could not be measured, exactly as R16 already does for the
    joined playlist master.
    """
    raise MusicRepeatError(
        f"Could not measure {what}: neither the WAV header nor ffprobe reported a usable sample "
        f"count, so it could not be verified. Nothing was rendered.")


def _refuse_for_bound(bound, produced_bytes: int) -> None:
    """Refuse a decode that reached its physical bound. ``rc=0`` is not proof of a complete decode.

    [FORK] Auto Repeat to Fit R3 / F1. The classification mirrors :func:`_refuse_for_capacity`,
    because it is the same two facts: the **format ceiling** is frozen for a whole Variant Lab batch
    and every candidate would hit it identically, while **this volume right now** is one instant.

    The message says the decode was *cut short*, never that the music is that length — which is the
    precise lie a silent ``-fs`` would otherwise tell, since the truncated file's header, payload
    and probed duration all agree with each other.
    """
    if not bound.reached_by(produced_bytes):
        return
    # `format_bytes` answers "0 MB" below a megabyte, which is the one figure this sentence must not
    # print -- a nearly-full volume is exactly when an operator reads it. Presentation only, local
    # to this message, and it defers to the shared formatter everywhere that formatter is legible.
    limit = (fork_capacity.format_bytes(bound.limit_bytes) if bound.limit_bytes >= 1_000_000
             else f"{bound.limit_bytes} bytes")
    if bound.from_ceiling:
        raise MusicRepeatRequestError(
            f"This soundtrack is longer than one WAV file can hold ({limit}): decoding it reached "
            f"that ceiling after {fork_capacity.format_bytes(produced_bytes)}, so only part of it "
            f"was written and that part was discarded. Use a shorter soundtrack.")
    raise MusicRepeatError(
        f"Not enough temporary space to decode the music: the decode reached the {limit} this "
        f"volume allows and was stopped part-way, so the partial audio was discarded. Free some "
        f"space, or use a shorter soundtrack.")


def _verify_cycle_geometry(path: str, geometry, cycle_seconds: float) -> None:
    """Refuse a decoded cycle that is not canonical, is truncated, or disagrees with ffprobe.

    [FORK] Auto Repeat to Fit R2 / F2. Three independent checks, and each one is a *measurement*
    rather than an absence:

    * **the format is what the decode asked for** — channels, sample rate and sample width. A
      master in some other geometry would be stream-copied `N` times into a file every later stage
      measures with the canonical arithmetic;
    * **the payload is actually present** — the file must be at least as large as the ``data``
      chunk it declares, plus the 44-byte minimum RIFF header. This is what catches a **truncated**
      PCM run: a decode killed part-way leaves a header promising samples that are not there, and
      ``getsize() > 0`` — the only check before R2 — accepts it happily;
    * **two instruments agree** — the header's own ``frames / sample_rate`` against ffprobe's
      measured duration, within the existing one-millisecond tolerance.

    A ``geometry`` of ``None`` returns without refusing, for the reason
    :func:`read_cycle_geometry` records.
    """
    if geometry is None:
        return
    if (geometry.channels != CYCLE_CHANNELS
            or geometry.sample_rate != CYCLE_SAMPLE_RATE
            or geometry.bits_per_sample != CYCLE_BITS_PER_SAMPLE):
        raise MusicRepeatError(
            f"The decoded music cycle is {geometry.channels}ch / {geometry.sample_rate} Hz / "
            f"{geometry.bits_per_sample}-bit, not the expected {CYCLE_CHANNELS}ch / "
            f"{CYCLE_SAMPLE_RATE} Hz / {CYCLE_BITS_PER_SAMPLE}-bit")
    if geometry.frames <= 0:
        raise MusicRepeatError("The decoded music cycle declares no audio samples")
    declared = geometry.frames * geometry.channels * (geometry.bits_per_sample // 8)
    try:
        actual = os.path.getsize(path)
    except OSError:
        return                                      # unmeasured, and so not a refusal
    if actual < declared + 44:
        raise MusicRepeatError(
            f"The decoded music cycle is truncated: its header declares {declared} bytes of audio "
            f"but the file is only {actual} bytes")
    drift = abs(geometry.seconds - cycle_seconds)
    if drift > DURATION_TOLERANCE_SECONDS:
        raise MusicRepeatError(
            f"The decoded music cycle measures {geometry.seconds:.3f}s by its header but "
            f"{cycle_seconds:.3f}s by ffprobe ({drift * 1000:.1f} ms apart)")


@dataclass(frozen=True)
class PreparedCycle:
    """[FORK] Auto Repeat to Fit V1: one decoded, canonical, **measured** PCM cycle.

    This exists because automatic mode has to ask "how long is one repetition?" *before* it can
    choose how many repetitions to make, and the only honest answer is the measured duration of
    the artifact that will actually be concatenated — never the source container's metadata and
    never the analysis window's own ``len(y) / sr``. :func:`build_repeated_music` already measured
    exactly this, halfway through its own body; the split makes that measurement available to a
    caller that needs it one decision earlier.

    **The cycle is decoded once and reused**, which is the whole point: a 30-count feasibility
    search costs one decode, not thirty, and only the chosen count is ever concatenated.

    The path is the caller's to discard — :func:`discard_repeated_master` is the one way — because
    the caller is the only frame that knows when its search is finished.
    """

    path: str
    cycle_seconds: float
    prepare_seconds: float
    #: [FORK] Auto Repeat to Fit R2 / F2: the cycle's **exact sample count**. Carried so the
    #: concatenation can be verified by sample-count *equality* rather than only by a duration
    #: tolerance — a stream copy of consecutive PCM runs either reproduced every sample or it did
    #: not, and one dropped sample is 0.021 ms, well inside that tolerance.
    #:
    #: [FORK] Auto Repeat to Fit R3 / F2: **a cycle this module produces always carries a real
    #: count.** The header is tried first and ffprobe second, and a double failure refuses rather
    #: than returning 0 — so the default below is reachable only by a caller constructing the record
    #: by hand, and :func:`_verify_repeated_frames` refuses on it rather than skipping the check.
    frames: int = 0


@dataclass(frozen=True)
class RepeatedMusic:
    """What one successful preparation produced. Immutable, and carries no handle of any kind.

    ``cycle_seconds`` is the **measured** duration of one repetition of the master on disk, which
    is the value the pure module must stamp its offsets with — not the analysis window's own
    ``len(y) / sr``, and not a number derived from the source file's container metadata.
    """

    path: str
    repeat: int
    cycle_seconds: float
    total_seconds: float
    prepare_seconds: float

    def describe(self) -> str:
        return fork_music_repeat.describe(self.repeat, self.cycle_seconds)


def _tail(text) -> str:
    if not text:
        return ""
    collapsed = " ".join(str(text).split())
    return collapsed[-_STDERR_TAIL:]


def _run(command, timeout, lifecycle=None):
    """Run one FFmpeg/FFprobe command. ``lifecycle`` defaults to ``None`` (blocking, unchanged).

    Mirrors ``audio_mixdown._run``'s cancellable shape exactly, as its own independent
    implementation, so the child this frame creates is reaped by this frame. A real timeout still
    raises ``subprocess.TimeoutExpired``; only a matching cancellation raises ``RenderCancelled``,
    and only after the child is provably reaped.
    """
    if lifecycle is None:
        return subprocess.run(command, capture_output=True, text=True, timeout=timeout,
                              check=False)

    started = time.perf_counter()
    proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        while True:
            try:
                stdout, stderr = proc.communicate(timeout=_CANCEL_POLL_SECONDS)
                return subprocess.CompletedProcess(command, proc.returncode, stdout, stderr)
            except subprocess.TimeoutExpired:
                if lifecycle.cancel_requested():
                    proc.terminate()
                    try:
                        proc.communicate(timeout=_TERMINATE_GRACE_SECONDS)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.communicate(timeout=_TERMINATE_GRACE_SECONDS)
                    raise RenderCancelled("repeated music preparation cancelled")
                if time.perf_counter() - started > timeout:
                    proc.kill()
                    proc.communicate(timeout=_TERMINATE_GRACE_SECONDS)
                    raise subprocess.TimeoutExpired(command, timeout)
    finally:
        if proc.poll() is None:
            try:
                proc.kill()
                proc.communicate(timeout=_TERMINATE_GRACE_SECONDS)
            except Exception:
                pass


def repeated_master_path(session_dir: str) -> str:
    """A fresh master path per render, so a stale repeat can never be picked up by a later one."""
    return os.path.join(session_dir, f"beatsync_repeat_{uuid.uuid4().hex}.wav")


def build_decode_command(music_path: str, output_path: str, limit_bytes=0) -> list:
    """The step-1 argv: decode the operator's music to one canonical PCM cycle.

    ``-vn`` and ``-map 0:a:0`` together are what make this a decode of *the music* rather than of
    whatever else the container holds: an MP3 with embedded cover art presents a video stream, and
    an MKV may carry several audio tracks. The first audio stream is the one BeatSync analysed, so
    it is the one that must be repeated.

    ``-nostdin`` because this runs inside a GUI worker thread with no console to read from, and
    ``-y`` because the destination is a uuid path this process just minted.

    [FORK] Auto Repeat to Fit R3 / F1. ``limit_bytes`` adds ``-fs``, FFmpeg's own output-size limit,
    which is what makes the **physical** write bounded rather than merely predicted. It is an
    *output* option and so is placed with the output, immediately before the destination.

    ``0`` — the default — emits the pre-R3 argv unchanged, byte for byte, so a caller that supplies
    no bound is in exactly the position it was before and every pinned argv still matches.

    The bound alone is deliberately **not** the whole fix: FFmpeg honours ``-fs`` by stopping and
    exiting **0**, so the caller must still ask whether the limit was reached. See
    :meth:`audio_master.WriteBound.reached_by`.

    The coercion is inline rather than ``fork_capacity.usable_int``: the argv builders are
    deliberately **dependency-free** so the suite can execute them against a namespace holding
    nothing but the format constants, and a module reference here would break that. It is a local
    totality guard on one argument, not a second definition of any rule.
    """
    try:
        limit = int(limit_bytes)
    except (TypeError, ValueError, OverflowError):
        limit = 0
    return [
        FFMPEG_PATH, "-nostdin", "-y",
        "-i", music_path,
        "-vn", "-map", "0:a:0",
        "-c:a", CYCLE_CODEC,
        "-ar", str(CYCLE_SAMPLE_RATE),
        "-ac", str(CYCLE_CHANNELS),
        *(("-fs", str(limit)) if limit > 0 else ()),
        output_path,
    ]


def build_concat_command(list_path: str, output_path: str) -> list:
    """The step-2 argv: stream-copy the one decoded cycle ``N`` times into the master.

    ``-c copy`` is the whole point — the repetitions are byte-identical runs of the same PCM, so
    there is no re-encode, no requantisation and nothing between two cycles for a gap to live in.
    ``-safe 0`` is required because the list holds an absolute path.
    """
    return [
        FFMPEG_PATH, "-nostdin", "-y",
        "-f", "concat", "-safe", "0",
        "-i", list_path,
        "-c", "copy",
        output_path,
    ]


def build_concat_list(cycle_path: str, repeat: int) -> str:
    """The concat demuxer's list file contents: the same decoded cycle, ``repeat`` times.

    Separators are normalised to ``/`` — the demuxer accepts them on Windows and they need no
    escaping — and a literal single quote is escaped the way the demuxer specifies, so a path under
    a user profile containing an apostrophe cannot break the file or inject a directive.
    """
    quoted = str(cycle_path).replace("\\", "/").replace("'", "'\\''")
    return "".join(f"file '{quoted}'\n" for _ in range(max(1, int(repeat))))


def probe_duration(path: str, lifecycle=None) -> float:
    """Media duration in seconds, via the project's portable ffprobe.

    Raises rather than guessing: ``ffmpeg_processing.get_video_duration`` answers ``10.0`` when a
    probe fails, which is right for its caller and catastrophic here — a guessed cycle length would
    stamp every repetition at the wrong offset and desynchronise the whole video.
    """
    if lifecycle is not None:
        lifecycle.raise_if_cancelled()
    command = [FFPROBE_PATH, "-v", "error", "-show_entries", "format=duration",
               "-of", "default=noprint_wrappers=1:nokey=1", path]
    try:
        result = _run(command, _PROBE_TIMEOUT_SECONDS, lifecycle=lifecycle)
    except subprocess.TimeoutExpired:
        raise MusicRepeatError(f"Timed out reading the duration of {os.path.basename(path)}")
    if result.returncode != 0:
        raise MusicRepeatError(
            f"Could not read {os.path.basename(path)}: {_tail(result.stderr) or 'ffprobe failed'}")
    try:
        duration = float(result.stdout.strip())
    except (TypeError, ValueError):
        raise MusicRepeatError(f"Could not read a duration from {os.path.basename(path)}")
    if duration != duration or duration in (float("inf"), float("-inf")) or duration <= 0.0:
        raise MusicRepeatError(
            f"{os.path.basename(path)} reports an unusable duration ({result.stdout.strip()})")
    return duration


def discard_repeated_master(path) -> None:
    """Best-effort removal of a temporary master. Never raises: cleanup must not mask a result."""
    if not path:
        return
    try:
        if os.path.isfile(path):
            os.remove(path)
    except OSError:
        pass


def free_space(session_dir: str):
    """Free bytes on the scratch volume, or ``None`` when it cannot be measured.

    [FORK] Auto Repeat to Fit R2 / F2. Separated out for exactly the reason
    :func:`music_playlist_builder.free_space` is: it lets the capacity policy be *given* a number,
    real or injected, so the regression suite drives every refusal without filling a physical
    drive. ``None`` is **unmeasured**, which is never a refusal — and a measurement is never a
    reservation either: any other process may take the space a moment later.
    """
    try:
        return shutil.disk_usage(session_dir).free
    except OSError:
        return None


def cycle_capacity(estimated_seconds, session_dir: str, *, free_bytes=None,
                   min_free_bytes=fork_capacity.MIN_FREE_SCRATCH_BYTES, ceiling_bytes=None):
    """Can **one** decoded cycle be written here? An *estimate*, and it says so.

    [FORK] Auto Repeat to Fit R2 / F2. This guards the **first PCM write** — the one write that had
    no gate at all before R2, on either the manual or the automatic path.

    It asks only about the cycle, deliberately. On the automatic path the repeat count does not
    exist yet (the whole purpose of decoding is to measure the cycle so a count can be *chosen*),
    so the only honest question here is whether the artifact about to be written can be. Refusing
    on a 30x worst case that may never be requested would be exactly the "unjustified hard
    refusal" an uncertain estimate must not become; the chosen count gets its own guaranteed gate
    in :func:`repeat_prepared_cycle`.

    ``estimated_seconds`` is an estimate — the analysed or container duration of the operator's own
    file, not a measurement of the artifact, which cannot exist before it is written. The verdict
    carries ``guaranteed=False`` so its message says "about". An unusable duration yields a passing
    verdict rather than a refusal: an instrument that could not read must not become a judgement.
    """
    requirement = fork_capacity.StageRequirement(
        bytes_needed=fork_capacity.master_bytes(estimated_seconds),
        artifacts="the decoded cycle has to be written")
    measured_free = free_space(session_dir) if free_bytes is None else free_bytes
    kwargs = {} if ceiling_bytes is None else {"ceiling_bytes": ceiling_bytes}
    return fork_capacity.capacity_verdict(
        estimated_seconds, 1,
        free_bytes=measured_free,
        guaranteed=False,
        min_free_bytes=min_free_bytes,
        peak_bytes=requirement.bytes_needed,
        wording=fork_capacity.stage_wording(fork_capacity.REPEAT_WORDING, requirement),
        **kwargs)


def prepare_cycle(music_path: str, session_dir: str, lifecycle=None, *,
                  estimated_seconds=None, free_bytes=None,
                  min_free_bytes=fork_capacity.MIN_FREE_SCRATCH_BYTES,
                  ceiling_bytes=None) -> PreparedCycle:
    """[FORK] Auto Repeat to Fit V1: **step 1 alone** — decode one canonical PCM cycle and measure it.

    This is :func:`build_repeated_music`'s own first half, extracted verbatim so there is still
    exactly one decode argv, one measurement rule and one set of failure messages in this module.
    Automatic mode needs the measured cycle *before* it can choose a count, and a second decoder
    written for that purpose would be a second answer to "how long is one repetition?".

    It takes **no repeat count**, deliberately. :func:`build_repeated_music`'s rule that a count of
    1 is a programming error belongs to the *repeat*, not to the decode: automatic mode legitimately
    decodes a cycle and then resolves 1x, in which case no master is built at all and the original
    music file stays the render audio exactly as it does on the legacy path.

    The returned path is the caller's to discard. A failure or a cancellation discards the partial
    decode here, so nothing truncated is left for anything to read, and ``RenderCancelled``
    propagates **unchanged**.

    [FORK] Auto Repeat to Fit R2 / F2. Three changes, all of them about this write actually being
    safe to make:

    * **the write is guarded before it starts** (:func:`cycle_capacity`). Pre-R2 this function
      decoded a full-length PCM master with no capacity or format check whatsoever — the gap the
      task names;
    * **the result is verified as a complete, canonical cycle**, not merely as a non-empty file
      (:func:`_verify_cycle_geometry`). ``getsize() > 0`` accepts a truncated decode, and a
      truncated cycle stream-copied ``N`` times is a master whose every later offset is wrong;
    * **cleanup runs on any exception**, not only on the two types named here. An ``OSError`` from
      ``getsize``, a ``MemoryError``, a ``KeyboardInterrupt`` or any future failure left the
      partial decode behind; now nothing does. The exception itself is always re-raised unchanged —
      a cancellation stays a cancellation and an unexpected error keeps its real classification.

    [FORK] Auto Repeat to Fit R3 / F1 + F2. R2's gate is a *prediction*, and the first PCM write is
    the one boundary where no trustworthy length exists yet. Three consequences, all measured on the
    R2 tree before being changed:

    * **the write is BOUNDED, not only predicted** (:func:`audio_master.decode_write_bound`). An
      unusable estimate made the gate vacuous — ``master_bytes(0.0)`` is ``0``, a zero requirement
      skips the space comparison, and `gui.py` passes exactly that whenever
      ``beat_info['audio_duration']`` is missing — and an underestimate admitted a write larger than
      its own budget (a 1 s estimate on a 292 096-byte allowance decoded 3 456 102 bytes). The
      ceiling and the measured reserve are now enforced on the artifact itself;
    * **reaching the bound is a refusal, because an exit code cannot report it.** ``-fs`` stops
      FFmpeg and exits **0**, and it then rewrites the WAV header to match what it wrote — so the
      short file is internally consistent and R2's format, truncation and header-versus-probe checks
      all passed it (measured: a 12.0 s source under a 1 000 000-byte limit produced 1 056 870 bytes
      declaring 3.669333 s, accepted as a complete canonical cycle). :func:`_refuse_for_bound`
      compares the produced size against the limit instead;
    * **an unusable estimate is treated as ABSENT rather than as a pass.** ``0.0``, ``None`` and
      ``NaN`` now take the same path, which is honest about having no number — and is never a
      refusal on its own, because the bound protects the write regardless. A valid input is
      therefore never rejected for want of an estimate; it is rejected only on a figure that was
      actually measured, which is the distinction between an unavailable measurement and a measured
      insufficiency.

    The free-space figure is resolved **once** and shared by the gate and the bound. Measuring twice
    would let the two disagree about the same volume in the same call.
    """
    if lifecycle is not None:
        lifecycle.raise_if_cancelled()
    if not music_path or not os.path.isfile(music_path):
        raise MusicRepeatError(
            f"Could not read the music file to repeat: {music_path or '(none)'}")
    if not session_dir or not os.path.isdir(session_dir):
        raise MusicRepeatError(
            "The render session folder is unavailable, so no repeated master can be written.")
    measured_free = free_space(session_dir) if free_bytes is None else free_bytes
    # An UNUSABLE estimate is an absent one. Arming the gate with 0.0 produced a verdict that had
    # reasoned about nothing and reported it as a pass; the bound below is what actually protects
    # this write when no length is known.
    if fork_capacity.usable_seconds(estimated_seconds) is not None:
        _refuse_for_capacity(cycle_capacity(
            estimated_seconds, session_dir, free_bytes=measured_free,
            min_free_bytes=min_free_bytes, ceiling_bytes=ceiling_bytes))
    bound = fork_capacity.decode_write_bound(
        measured_free, min_free_bytes=min_free_bytes,
        ceiling_bytes=(fork_capacity.MAX_MASTER_BYTES if ceiling_bytes is None
                       else ceiling_bytes))
    if bound.impossible:
        # No room for any artifact at all, on a figure that WAS measured. Refuse before starting an
        # FFmpeg whose only possible outcome is a partial file.
        raise MusicRepeatError(
            f"Not enough temporary space to decode the music: "
            f"{fork_capacity.format_bytes(fork_capacity.usable_int(measured_free))} is free and "
            f"the render keeps {fork_capacity.format_bytes(min_free_bytes)} in reserve. Free some "
            f"space, or use a shorter soundtrack.")

    started = time.perf_counter()
    cycle_path = os.path.join(session_dir,
                              f"beatsync_repeat_cycle_{uuid.uuid4().hex}.wav")
    try:
        try:
            decoded = _run(build_decode_command(music_path, cycle_path, bound.limit_bytes),
                           _DECODE_TIMEOUT_SECONDS, lifecycle=lifecycle)
        except subprocess.TimeoutExpired:
            raise MusicRepeatError("Timed out decoding the music for Repeat Music")
        if decoded.returncode != 0:
            raise MusicRepeatError(
                f"Could not decode the music for Repeat Music: "
                f"{_tail(decoded.stderr) or 'FFmpeg failed'}")
        if not os.path.isfile(cycle_path) or os.path.getsize(cycle_path) <= 0:
            raise MusicRepeatError("Repeat Music produced no decoded audio to repeat")
        # BEFORE any geometry is read: a bounded decode is self-consistent, so every later check
        # would agree with it. This is the only place the truncation is visible.
        _refuse_for_bound(bound, os.path.getsize(cycle_path))

        cycle_seconds = probe_duration(cycle_path, lifecycle=lifecycle)
        geometry, _instrument = measure_cycle_geometry(cycle_path, lifecycle=lifecycle)
        if geometry is None:
            _refuse_unmeasurable("the decoded music cycle")
        _verify_cycle_geometry(cycle_path, geometry, cycle_seconds)
    except BaseException:
        # EVERY exception discards the partial decode, not just the two this function raises
        # deliberately: a truncated WAV left in `session_dir` is read by nothing today and must not
        # become readable by anything tomorrow. Re-raised unchanged, so no classification is lost.
        discard_repeated_master(cycle_path)
        raise

    return PreparedCycle(path=cycle_path, cycle_seconds=cycle_seconds,
                         prepare_seconds=time.perf_counter() - started,
                         frames=(0 if geometry is None else int(geometry.frames)))


def repeat_capacity(cycle_seconds, repeat, session_dir: str, *, free_bytes=None,
                    min_free_bytes=fork_capacity.MIN_FREE_SCRATCH_BYTES,
                    mixed_master=False, wording=None, ceiling_bytes=None):
    """The **guaranteed** verdict for the concatenation, from the MEASURED cycle on disk.

    [FORK] Auto Repeat to Fit R2 / F1 + F2. This is the gate the manual Single Track path never
    had, and it is reached by every one of the four shapes — manual or automatic, single track or
    playlist — because all four come through :func:`repeat_prepared_cycle`.

    ``guaranteed=True``: by this point the cycle is the probed, geometry-verified duration of an
    artifact that exists, not a container's estimate.

    The requirement counts only what is **still to be written** — the repeated master, and the
    mixed voice master where one follows. The decoded cycle is already on disk and therefore
    already absent from the free-space measurement, which is why ``cycle_written=True``.

    ``wording`` is how a caller says whose refusal this is, and it carries no arithmetic at all.
    The default, :data:`audio_master.REPEAT_WORDING`, is the **manual** operator's: it says
    "soundtrack" rather than "track" or "playlist" so that one sentence is accurate for both
    shapes, and it suggests lowering the repeat count, which a manual operator can act on. An
    automatic render passes its own, because *it* chose the count and that advice would be
    useless. This is the whole of what either mode means to this function.
    """
    requirement = fork_capacity.repeat_stage_requirement(
        cycle_seconds, repeat, cycle_written=True, mixed_master=bool(mixed_master))
    base = fork_capacity.REPEAT_WORDING if wording is None else wording
    if not requirement.wanted:
        return fork_capacity.capacity_verdict(cycle_seconds, repeat, free_bytes=None,
                                              guaranteed=True, peak_bytes=0, wording=base)
    measured_free = free_space(session_dir) if free_bytes is None else free_bytes
    kwargs = {} if ceiling_bytes is None else {"ceiling_bytes": ceiling_bytes}
    return fork_capacity.capacity_verdict(
        cycle_seconds, repeat,
        free_bytes=measured_free,
        guaranteed=True,
        min_free_bytes=min_free_bytes,
        peak_bytes=requirement.bytes_needed,
        wording=fork_capacity.stage_wording(base, requirement),
        **kwargs)


def _verify_repeated_frames(path: str, cycle_frames: int, count: int, lifecycle=None) -> None:
    """The **exact** verification: the master's frame count *is* ``count × cycle_frames``.

    [FORK] Auto Repeat to Fit R2 / F2, and the same rule R16's own ``_verify_sample_counts``
    states: not within a tolerance. A stream copy of consecutive identical PCM runs either
    reproduced every sample or it did not, and a single dropped or duplicated sample is a defect
    that a millisecond tolerance would wave through.

    It is additional to the duration check, never a replacement for it.

    [FORK] Auto Repeat to Fit R3 / F2. **There is no longer an answer that skips it.** R2 returned
    early when the cycle's own frame count was unknown or the master's header was unreadable, which
    left the one check able to catch a single dropped sample unperformed while the render continued
    as though it had passed — and a dropped sample is 0.021 ms, far inside the duration tolerance
    that was then the only authority. ffprobe is tried before giving up
    (:func:`measure_cycle_geometry`), and a genuine double failure **refuses**, exactly as R16
    already refuses for the joined playlist master.
    """
    if cycle_frames <= 0:
        # The cycle's own count is the other half of the equality, so an unknown one makes the
        # verification impossible rather than unnecessary. `prepare_cycle` cannot produce this since
        # R3 — it refuses first — so reaching here means a caller built a `PreparedCycle` by hand.
        _refuse_unmeasurable("the decoded cycle this master was built from")
    geometry, _instrument = measure_cycle_geometry(path, lifecycle=lifecycle)
    if geometry is None:
        _refuse_unmeasurable("the repeated music master")
    expected = cycle_frames * count
    if geometry.frames != expected:
        raise MusicRepeatError(
            f"The repeated master holds {geometry.frames} audio frames but {count}x "
            f"{cycle_frames} is {expected} ({geometry.frames - expected:+d})")


def repeat_prepared_cycle(cycle: PreparedCycle, repeat, session_dir: str,
                          lifecycle=None, *, free_bytes=None,
                          min_free_bytes=fork_capacity.MIN_FREE_SCRATCH_BYTES,
                          mixed_master=False, wording=None,
                          ceiling_bytes=None) -> RepeatedMusic:
    """[FORK] Auto Repeat to Fit V1: **steps 2 and 3 alone** — concatenate the cycle, then verify.

    The second half of :func:`build_repeated_music`, extracted verbatim. It does **not** discard
    the prepared cycle: that artifact belongs to whoever decoded it, and on the automatic path the
    same cycle may already have answered thirty feasibility questions before this is called. The
    concat list is this function's own and is removed by its own ``finally``.

    A count of 1 is still refused here, with the identical message, for the identical reason: the
    1x render path must never produce a master, and failing loudly beats silently returning
    something non-repeating.

    [FORK] Auto Repeat to Fit R2 / F1 + F2. Three changes, matching :func:`prepare_cycle`'s:

    * **the concatenation is guarded before it starts** (:func:`repeat_capacity`), which is where
      the manual Single Track repeat finally acquires the WAV-format and scratch-capacity
      protection R16 gave only the playlist. Every shape reaches this one gate;
    * **the master is verified by exact sample count** as well as by duration
      (:func:`_verify_repeated_frames`);
    * **cleanup runs on any exception**, not only on the two named types.
    """
    count = fork_music_repeat.normalize_repeat(repeat)
    if count <= fork_music_repeat.MIN_REPEAT:
        raise MusicRepeatError(
            "Repeat Music is 1x; the original music file is the render audio and no repeated "
            "master may be produced.")
    if lifecycle is not None:
        lifecycle.raise_if_cancelled()
    if not cycle or not cycle.path or not os.path.isfile(cycle.path):
        raise MusicRepeatError(
            "The decoded music cycle is unavailable, so no repeated master can be written.")
    if not session_dir or not os.path.isdir(session_dir):
        raise MusicRepeatError(
            "The render session folder is unavailable, so no repeated master can be written.")
    _refuse_for_capacity(repeat_capacity(
        cycle.cycle_seconds, count, session_dir, free_bytes=free_bytes,
        min_free_bytes=min_free_bytes, mixed_master=mixed_master, wording=wording,
        ceiling_bytes=ceiling_bytes))

    started = time.perf_counter()
    cycle_seconds = cycle.cycle_seconds
    list_path = os.path.join(session_dir, f"beatsync_repeat_list_{uuid.uuid4().hex}.txt")
    master_path = repeated_master_path(session_dir)

    try:
        # ---- 2. concatenate it `count` times --------------------------------------------
        with open(list_path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(build_concat_list(cycle.path, count))

        try:
            joined = _run(build_concat_command(list_path, master_path),
                          _CONCAT_TIMEOUT_SECONDS, lifecycle=lifecycle)
        except subprocess.TimeoutExpired:
            raise MusicRepeatError(f"Timed out repeating the music {count}x")
        if joined.returncode != 0:
            raise MusicRepeatError(
                f"Could not repeat the music {count}x: {_tail(joined.stderr) or 'FFmpeg failed'}")
        if not os.path.isfile(master_path):
            raise MusicRepeatError("Repeat Music produced no output file")
        if os.path.getsize(master_path) <= 0:
            raise MusicRepeatError("Repeat Music produced an empty output file")

        # ---- 3. verify the arithmetic against the artifact ------------------------------
        produced = probe_duration(master_path, lifecycle=lifecycle)
        expected = fork_music_repeat.total_seconds(count, cycle_seconds)
        drift = abs(produced - expected)
        if drift > DURATION_TOLERANCE_SECONDS:
            # Load-bearing: the frame-locked cut timeline comes from this file's duration and the
            # analysis is stamped at multiples of `cycle_seconds`, so a master that is not exactly
            # `count` cycles long would shift every cut after the first repetition.
            raise MusicRepeatError(
                f"Repeated audio is {produced:.3f}s but {count}x "
                f"{cycle_seconds:.3f}s is {expected:.3f}s ({drift * 1000:.1f} ms drift)")
        # [FORK] Auto Repeat to Fit R2 / F2: and the exact one. R3: unconditionally, with ffprobe as
        # the second instrument and a refusal where neither can read.
        _verify_repeated_frames(master_path, int(getattr(cycle, "frames", 0) or 0), count,
                                lifecycle=lifecycle)
    except BaseException:
        # EVERY exception discards the partial master, not just the two raised deliberately here: a
        # truncated WAV left in `session_dir` would be read by nothing today, and must not become
        # readable by anything tomorrow. The exception itself is re-raised unchanged -- a
        # cancellation stays a cancellation and an unexpected error keeps its real classification.
        discard_repeated_master(master_path)
        raise
    finally:
        discard_repeated_master(list_path)

    return RepeatedMusic(
        path=master_path,
        repeat=count,
        cycle_seconds=cycle_seconds,
        total_seconds=expected,
        prepare_seconds=cycle.prepare_seconds + (time.perf_counter() - started),
    )


def build_repeated_music(music_path: str, repeat, session_dir: str,
                         lifecycle=None, *, estimated_seconds=None, free_bytes=None,
                         min_free_bytes=fork_capacity.MIN_FREE_SCRATCH_BYTES,
                         mixed_master=False, wording=None,
                         ceiling_bytes=None) -> RepeatedMusic:
    """Produce the repeated audio master. Raises :class:`MusicRepeatError` on any failure.

    Callers must already have decided that a repeat is wanted — ``repeat`` is normalised here
    anyway, but a value of 1 is a programming error rather than a no-op, because the 1x render path
    must never reach this module at all. It raises instead of quietly returning the original file,
    so a mis-wired caller is loud rather than silently non-repeating.

    The two intermediates this function creates (the decoded cycle and the concat list) are its own
    and are removed before it returns, on every path. The master it returns is the caller's to
    discard; :func:`discard_repeated_master` is the one way to do that.

    ``RenderCancelled`` propagates **unchanged** — never re-typed into a
    :class:`MusicRepeatError`. Re-typing it would report a user's Stop as a repeat failure, and in a
    Variant Lab batch would describe a cancelled candidate as a problem with their repeat count.
    Partial output is discarded on that path too, so a cancelled preparation leaves no truncated WAV
    behind for anything to read.

    [FORK] Auto Repeat to Fit V1: this is now ``prepare_cycle`` + ``repeat_prepared_cycle``, in
    that order, with the cycle discarded by this function's own ``finally`` — exactly the artifact
    lifetime it always had. **Its contract is unchanged in every observable respect**: the same
    1x refusal *before any decode*, the same validation order, the same messages, the same
    verification, the same discards, and the same ``RepeatedMusic`` with ``prepare_seconds``
    still spanning both FFmpeg runs. Every existing caller — production and test — is unaffected.

    [FORK] Auto Repeat to Fit R2 / F1 + F2: it now forwards the capacity keywords to both halves,
    which is how the **manual** Single Track repeat — the one shape R16 deliberately left
    unguarded, recorded as a known limitation — acquires exactly the protection the other three
    have. Every keyword defaults to the pre-R2 behaviour, so a caller that passes none is guarded
    only at the concatenation (where the cycle is measured and no estimate is needed) and is never
    refused on a number nobody supplied.
    """
    count = fork_music_repeat.normalize_repeat(repeat)
    if count <= fork_music_repeat.MIN_REPEAT:
        raise MusicRepeatError(
            "Repeat Music is 1x; the original music file is the render audio and no repeated "
            "master may be produced.")
    prepared = prepare_cycle(music_path, session_dir, lifecycle=lifecycle,
                             estimated_seconds=estimated_seconds, free_bytes=free_bytes,
                             min_free_bytes=min_free_bytes, ceiling_bytes=ceiling_bytes)
    try:
        return repeat_prepared_cycle(prepared, count, session_dir, lifecycle=lifecycle,
                                     free_bytes=free_bytes, min_free_bytes=min_free_bytes,
                                     mixed_master=mixed_master, wording=wording,
                                     ceiling_bytes=ceiling_bytes)
    finally:
        discard_repeated_master(prepared.path)


__all__ = [
    "CYCLE_BITS_PER_SAMPLE",
    "CYCLE_CHANNELS",
    "CYCLE_CODEC",
    "CYCLE_SAMPLE_RATE",
    "DURATION_TOLERANCE_SECONDS",
    "MusicRepeatError",
    "MusicRepeatRequestError",
    "PreparedCycle",
    "RepeatedMusic",
    "build_concat_command",
    "build_concat_list",
    "build_decode_command",
    "build_repeated_music",
    "cycle_capacity",
    "discard_repeated_master",
    "free_space",
    "measure_cycle_geometry",
    "prepare_cycle",
    "probe_cycle_geometry",
    "probe_duration",
    "read_cycle_geometry",
    "repeat_capacity",
    "repeat_prepared_cycle",
    "repeated_master_path",
]
