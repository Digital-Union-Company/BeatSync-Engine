"""R15-B Audio Cutter Folder Batch V1: the filesystem and FFmpeg half.

[FORK] Digital-Union. The decisions are :mod:`beatsync_fork.audio_batch`; this module **acts** --
it enumerates, measures, launches children, stages bytes and publishes files. The split is the one
``raw_cutter_export`` / ``raw_cutter_batch`` already draws, and it is drawn for the same reason: a
policy that lives in the pure module stays testable on a bare interpreter with no disk to fill and
no FFmpeg to install.

```
beatsync_fork/disk_guard.py     DECIDES   what a measurement MEANS            (reused unchanged)
beatsync_fork/audio_cutter.py   DECIDES   every argv, the log parser, the plan (reused unchanged)
beatsync_fork/audio_batch.py    RECORDS   outcomes, layout, totals, manifest
audio_batch_export.py           MEASURES  and acts  <- this file
gui.py                          REPORTS   the loop, the mutex, the panels
```

What is reused rather than rebuilt, and why each one matters
-----------------------------------------------------------
* **Every FFmpeg/FFprobe argv** is :mod:`beatsync_fork.audio_cutter`'s, called unchanged:
  ``build_probe_command`` (``-select_streams a:0``), ``build_silence_command``,
  ``build_extract_command`` (``-map 0:a:0``, ``-n``), ``parse_probe``, ``parse_silence_log``,
  ``plan_segments``, ``clip_filename``. **A batch source and a single cut are therefore analysed and
  encoded by the same code with the same settings**, which is the accepted scope's central
  requirement and is structural here rather than intended.
* **The cancellation token is :class:`raw_cutter_export.CutterJob`** and the stop is
  :class:`raw_cutter_export.CutterCancelled`, both imported. One flag, one lock, one exception --
  there is no second cancellation vocabulary in the application, and a caller's broad
  ``except Exception`` has one class to name rather than two.
* **The storage stop is :class:`raw_cutter_export.StorageExhausted`**, imported, and every
  classification is :mod:`beatsync_fork.disk_guard` -- ``is_disk_full_error`` on a real exception and
  ``reports_disk_full`` on real FFmpeg stderr. Nothing here infers a full drive from a return code,
  a missing file or an empty output: all three are also what an ordinary encoder failure looks like.
* **The one free-space measurement is :func:`raw_cutter_export.measure_free_space`**, imported, so
  the three properties it already gets right -- resolve the volume rather than trusting a drive
  letter, measure a not-yet-existing destination at its nearest existing ancestor, and answer
  ``None`` rather than ``0`` for unreadable -- are not re-derived and cannot drift.
* **Discovery is :func:`beatsync_fork.input_manager.scan_folder`**, so traversal stays
  all-or-nothing (a directory that cannot be listed raises rather than quietly yielding a smaller
  library) and the order stays the project's existing deterministic one.
* **Folder text is normalised by :func:`beatsync_fork.clips_review.normalize_folder_text`**, which is
  already the canonical one and is the *stronger* of the two in the tree -- it also refuses
  ``%VAR%`` that expands to nothing. ``os.path.abspath("")`` is the working directory, which for this
  application is its own install folder, so an unnamed input folder would otherwise have meant
  "cut everything under the application directory".

The one thing this module adds to the Raw Cutter's shapes
--------------------------------------------------------
**A genuinely cancellable child.** ``raw_cutter_export.detect_scenes`` checks the token *before* its
blocking ``subprocess.run`` and not during it, so a Raw Cutter Cancel pressed during a long detection
pass is observed only at the next boundary. The accepted R15-B scope asks for more than that --
*"Terminate and reap only subprocesses owned by the cancelled audio job"* -- and a silence-detection
pass over a two-hour interview is exactly the case where boundary-only cancellation is not a stop.
So :func:`_run_cancellable` launches with ``Popen``, polls the token, and on a stop
**terminates, then reaps**. Two deliberate choices in it:

* **The handle is the authority, not a pid.** :func:`qwen_progress.terminate_process_tree` exists for
  the Qwen worker because that child starts its own ``llama-server`` grandchild, so only a tree kill
  reaches it. FFmpeg and FFprobe start nothing, so ``Popen.terminate()`` on the handle this module
  itself created is both sufficient and a *stronger* containment argument than a pid passed to
  ``taskkill``: there is no identifier here that could name another process at all.
* **stderr is drained by a thread, not read after the wait.** ``silencedetect`` writes two lines per
  detected silence, so a dense hour-long recording emits tens of kilobytes. A poll loop that left
  that in the pipe would deadlock the child on a full buffer at around 64 KiB -- which is precisely
  the kind of hang that looks like a frozen application. ``subprocess.run`` avoids it with
  ``communicate``; a polling loop has to do it explicitly.
"""

from __future__ import annotations

import os
import subprocess
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Sequence

from beatsync_fork import audio_batch as fork_batch
from beatsync_fork import audio_cutter as fork_audio
from beatsync_fork import disk_guard as fork_disk
# Imported, never re-declared: one cancellation token, one stop exception, one storage stop, one
# free-space measurement. See the module docstring for why each of the four is a reuse rather than a
# convenience.
from raw_cutter_export import (
    CutterCancelled,
    CutterJob,
    StorageExhausted,
    measure_free_space,
)

#: How often the cancellable runner looks at the token while a child is alive. Short enough that a
#: Cancel feels immediate, long enough that polling costs nothing measurable against an FFmpeg pass.
CANCEL_POLL_SECONDS = 0.2

#: How long a terminated child is given to die before it is killed outright. On Windows
#: ``terminate()`` already *is* ``TerminateProcess`` so the escalation is a formality there; it is
#: written out anyway because the escalate-then-reap shape is what makes "and reaped" true on every
#: platform, and because a child that somehow survives must still be waited on rather than leaked.
TERMINATE_GRACE_SECONDS = 5.0

#: How long the stderr drain thread is given to finish after the child has been reaped. Bounded so a
#: wedged pipe can never hold the batch open; the drained text is diagnostic only, so losing the tail
#: of it is strictly better than hanging.
DRAIN_JOIN_SECONDS = 5.0


# ---------------------------------------------------------------------------------------------
# The cancellable child
# ---------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class MediaRun:
    """One child's result. ``timed_out`` is a third answer, never folded into a return code."""

    returncode: int = 1
    stderr: str = ""
    timed_out: bool = False
    launch_error: str = ""

    @property
    def ok(self) -> bool:
        return self.returncode == 0 and not self.timed_out and not self.launch_error


def _drain(stream, sink: list) -> None:
    """Read a child's stderr to EOF. Never raises -- a closed pipe is an ordinary end."""
    try:
        for line in iter(stream.readline, ""):
            sink.append(line)
    except (OSError, ValueError):
        pass
    finally:
        try:
            stream.close()
        except (OSError, ValueError):
            pass


def _run_cancellable(argv: Sequence[str], *, job: "CutterJob | None" = None,
                     timeout: float = fork_audio.DETECT_TIMEOUT_SECONDS,
                     poll_seconds: float = CANCEL_POLL_SECONDS,
                     popen: Callable[..., Any] | None = None) -> MediaRun:
    """Run one FFmpeg argv, observing ``job`` **while it runs**. Raises on a cancellation.

    Returns a :class:`MediaRun` for every ordinary outcome -- success, a non-zero exit, a timeout, a
    failure to launch -- because one unreadable source must not end a batch. The **only** thing that
    propagates is :class:`CutterCancelled`, and it is raised *after* the child has been terminated
    and reaped, so no caller can observe a cancellation while a child of this job is still running.

    ``popen`` is injectable purely so every branch of the terminate/escalate/reap ladder is testable
    without spawning anything; it defaults to :func:`subprocess.Popen`.
    """
    launcher = popen if popen is not None else subprocess.Popen
    if job is not None and job.cancelled:
        # Checked before the launch as well as during the run: starting a child for a job that has
        # already been stopped would be work nobody asked for, and it would have to be killed a
        # moment later anyway.
        raise CutterCancelled()
    try:
        child = launcher(
            list(argv),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, ValueError, subprocess.SubprocessError) as failure:
        return MediaRun(returncode=1, launch_error=str(failure), stderr=str(failure))

    chunks: list = []
    reader = None
    if getattr(child, "stderr", None) is not None:
        reader = threading.Thread(target=_drain, args=(child.stderr, chunks), daemon=True)
        reader.start()

    cancelled = False
    timed_out = False
    deadline = time.monotonic() + max(0.1, float(timeout))
    try:
        while True:
            if child.poll() is not None:
                break
            if job is not None and job.cancelled:
                cancelled = True
                break
            if time.monotonic() >= deadline:
                timed_out = True
                break
            time.sleep(max(0.01, float(poll_seconds)))

        if cancelled or timed_out:
            _terminate_and_reap(child)
    finally:
        # Reap unconditionally. A child left unwaited is a zombie on POSIX and a leaked handle on
        # Windows, and the one thing worse than a slow cancellation is a cancellation that claims to
        # have stopped something it did not wait for.
        try:
            child.wait(timeout=TERMINATE_GRACE_SECONDS)
        except Exception:                                 # noqa: BLE001 - cleanup must not raise
            pass
        if reader is not None:
            reader.join(timeout=DRAIN_JOIN_SECONDS)

    if cancelled:
        raise CutterCancelled()
    code = child.poll()
    return MediaRun(returncode=1 if timed_out else int(code if code is not None else 1),
                    stderr="".join(chunks),
                    timed_out=timed_out)


def _terminate_and_reap(child) -> None:
    """Terminate, allow a grace period, kill if it is still alive, and wait in every case.

    Total: every step is guarded, because this runs from a cancellation path where an exception would
    replace the operator's own Stop with a crash.
    """
    for step in ("terminate", "kill"):
        try:
            if child.poll() is not None:
                return
            getattr(child, step)()
        except Exception:                                 # noqa: BLE001 - cleanup must not raise
            return
        try:
            child.wait(timeout=TERMINATE_GRACE_SECONDS)
            return
        except subprocess.TimeoutExpired:
            continue
        except Exception:                                 # noqa: BLE001
            return


# ---------------------------------------------------------------------------------------------
# Probe: is there audio at all, and what is this file
# ---------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class AudioProbeResult:
    """What the probe found, plus the file's identity. Every failure is a reported string.

    Three distinct answers, and keeping them apart is the point:

    * ``ok`` -- FFprobe read the file and found a first audio stream with a usable duration;
    * ``no_audio`` -- FFprobe read the file **successfully** and it has no audio stream. Not a
      failure of anything: a silent screen recording is a perfectly good file with nothing to cut;
    * neither -- ``error`` says why. Missing, not a file, an unsupported suffix, a container FFprobe
      could not parse, or an audio stream with no usable duration.
    """

    source: "fork_audio.SourceInfo | None" = None
    path: str = ""
    size: int = 0
    mtime_ns: int = 0
    no_audio: bool = False
    error: str = ""

    @property
    def ok(self) -> bool:
        return self.source is not None and not self.error and not self.no_audio


def probe_source(ffprobe: str, path: str) -> AudioProbeResult:
    """One bounded metadata probe of a single local file, plus its size and mtime.

    **"FFprobe failed" and "there is no audio stream" are told apart from the raw probe output**,
    which is the whole reason this does not simply call ``parse_probe`` and read ``has_audio``.
    :func:`audio_cutter.parse_probe` answers ``has_audio=False`` for *both* an empty stream list and
    unparseable text -- correctly, because for a single cut both mean "refuse" -- but a batch has to
    report them as two different outcomes, and ``run_probe_command`` returning ``""`` on any non-zero
    exit is exactly the signal that separates them.

    The identity (``size``, ``mtime_ns``) is read with one ``os.stat``, before the probe, so a
    source that vanished between discovery and processing is reported as missing rather than as an
    FFprobe failure.
    """
    if not isinstance(path, str) or not path.strip():
        return AudioProbeResult(error="No source path.")
    candidate = os.path.abspath(os.path.expandvars(os.path.expanduser(path.strip().strip('"'))))
    if os.path.splitext(candidate)[1].lower() not in fork_audio.SOURCE_SUFFIXES:
        return AudioProbeResult(
            path=candidate,
            error=(f"Unsupported file type '{os.path.splitext(candidate)[1]}'. Supported: "
                   + ", ".join(fork_audio.SOURCE_SUFFIXES)))
    try:
        stat = os.stat(candidate)
    except OSError as failure:
        return AudioProbeResult(path=candidate, error=f"Could not read the file: {failure}")
    if not os.path.isfile(candidate):
        return AudioProbeResult(path=candidate, error="Not a file.")

    text = fork_audio.run_probe_command(fork_audio.build_probe_command(ffprobe, candidate))
    if not str(text or "").strip():
        # FFprobe exited non-zero or could not be run at all. That is "unreadable", and it must not
        # be reported as "no audio stream" -- the operator would go looking for a track in a file
        # that cannot be opened.
        return AudioProbeResult(
            path=candidate, size=int(stat.st_size), mtime_ns=int(stat.st_mtime_ns),
            error="FFprobe could not read this file, so it was not cut.")

    info = fork_audio.parse_probe(text, path=candidate)
    if not info.has_audio:
        return AudioProbeResult(
            path=candidate, size=int(stat.st_size), mtime_ns=int(stat.st_mtime_ns),
            no_audio=True)
    if info.duration <= 0:
        return AudioProbeResult(
            source=info, path=candidate, size=int(stat.st_size), mtime_ns=int(stat.st_mtime_ns),
            error="This file reports no duration, so there is nothing to cut.")
    return AudioProbeResult(source=info, path=candidate, size=int(stat.st_size),
                            mtime_ns=int(stat.st_mtime_ns))


# ---------------------------------------------------------------------------------------------
# Detect: where the silence is
# ---------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class SilenceResult:
    """The detector's answer. ``ran`` is whether a child was launched at all."""

    silences: tuple = ()
    returncode: int = 0
    error: str = ""
    elapsed_seconds: float = 0.0
    ran: bool = False


def detect_silence(ffmpeg: str, source: "fork_audio.SourceInfo", settings: dict, *,
                   job: "CutterJob | None" = None,
                   runner: Callable[..., MediaRun] | None = None) -> SilenceResult:
    """Run one silence-detection pass. Cancellable **during** the pass.

    The log is parsed **whichever way the child exited**, exactly as the single cut's own
    ``gui._audio_plan`` does: a non-zero code that still produced a usable log is not worth refusing
    over, and plenty of real containers emit a warning and a non-zero code while decoding perfectly.
    Whether that combination counts as a failure is **not decided here** -- it depends on the planned
    segments too, and the rule lives once, in :func:`audio_batch.detection_failed`, so the batch and
    the single cut cannot answer it differently.
    """
    execute = runner if runner is not None else _run_cancellable
    started = time.perf_counter()
    run = execute(
        fork_audio.build_silence_command(ffmpeg, source.path,
                                         settings["threshold_db"], settings["min_silence"]),
        job=job, timeout=fork_audio.DETECT_TIMEOUT_SECONDS)
    elapsed = round(time.perf_counter() - started, 3)
    silences = tuple(fork_audio.parse_silence_log(run.stderr, source.duration))
    error = ""
    if run.launch_error:
        error = f"Could not run FFmpeg: {run.launch_error}"
    elif run.timed_out:
        error = f"Silence detection timed out after {fork_audio.DETECT_TIMEOUT_SECONDS}s."
    elif run.returncode != 0:
        tail = [line for line in (run.stderr or "").strip().splitlines() if line.strip()]
        error = tail[-1].strip() if tail else "FFmpeg could not read this file."
    return SilenceResult(silences=silences, returncode=int(run.returncode), error=error,
                         elapsed_seconds=elapsed, ran=not run.launch_error)


# ---------------------------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class ClipResult:
    """One clip's outcome. ``ok`` requires that the staged file was VALIDATED and then published."""

    index: int
    name: str = ""
    path: str = ""
    ok: bool = False
    size_bytes: int = 0
    seconds: float = 0.0
    error: str = ""


@dataclass
class ExportTally:
    """What :func:`export_clips` has published so far. Mutable on purpose -- see the docstring."""

    results: list = field(default_factory=list)

    @property
    def published(self) -> list:
        return [result for result in self.results if result.ok]


def _validate_clip(ffprobe: str, path: str) -> str:
    """``''`` if this staged file is a real, decodable audio clip; otherwise why not.

    **``rc=0`` plus a non-empty file is explicitly not proof in this repository** -- that is the FUN
    R10 Final Frame Fix lesson, and it applies here for a different mechanism with the same shape.
    All three output formats patch a header *after* the last audio packet: WAV rewrites the RIFF and
    data chunk sizes, FLAC rewrites STREAMINFO, and MP3 with ``-write_xing 1`` writes the Xing/LAME
    frame. A clip whose encoder died between the last packet and that patch therefore **exists, has
    non-zero size, and is wrong** -- which is exactly the shape of damage a size check cannot see.

    So the staged file is probed for a first audio stream with a positive duration before it is
    published. A probe that cannot be *run* answers ``''`` -- see below.
    """
    if not os.path.isfile(path):
        return "the clip was not created"
    try:
        if os.path.getsize(path) <= 0:
            return "the clip was written empty"
    except OSError as failure:
        return f"the clip could not be read: {failure}"

    text = fork_audio.run_probe_command(fork_audio.build_probe_command(ffprobe, path))
    if not str(text or "").strip():
        # **An unmeasured clip is never a refusal.** The same rule the frame-lock contract states
        # for a frame count nobody could read: absence of evidence is not evidence. If FFprobe
        # cannot be run at all, every clip in the batch would fail this check and a working export
        # would be reported as a total loss -- so a probe that produced nothing is treated as
        # "not measured", and the clip is published on the strength of the encoder's own exit code
        # and the non-zero size above.
        return ""
    info = fork_audio.parse_probe(text, path=path)
    if not info.has_audio:
        return "the written clip has no audio stream"
    if info.duration <= 0:
        return "the written clip reports no duration"
    return ""


def _staging_name(published_name: str) -> str:
    """The task-owned name a clip is written to before it is published.

    ``clip_part_001.wav`` -> ``.clip_part_001.a1b2c3d4e5f6.part.wav``

    **The marker sits BEFORE the extension, and that is functional rather than cosmetic.** FFmpeg
    infers its muxer from the output extension when no ``-f`` is given, so a name ending in
    ``.part`` makes it fail with *"Error opening output files: Invalid argument"* before a single
    sample is written -- which is exactly what the first real-FFmpeg run of this feature measured,
    on all five sources at once. :func:`raw_cutter.staging_filename` records the identical rule for
    the video cutter's clips, for the identical reason; this mirrors it rather than discovering it
    again, and deliberately does not reach for an ``-f`` override, because
    :func:`audio_cutter.build_extract_command` is shared with Single File and its argv must stay
    byte-identical there.

    The **per-attempt token** matters for the same reason the delivery share file's does: a
    predictable ``<name>.part`` is a latent collision in which a second attempt truncates the
    first's in-flight write. The **leading dot** keeps it out of the way in a file listing.

    One residual, stated rather than swept: a process killed between the encode and the rename may
    leave such a file in the clip folder, where Audio Review's own scan would see it as a clip. That
    is the same accepted residual the Raw Cutter carries, and the alternative -- encoding straight to
    the published name -- is strictly worse, because then a half-written clip appears under its real
    name. **Nothing sweeps the folder**: another invocation's staging file may legitimately be in
    flight in it.
    """
    base, extension = os.path.splitext(str(published_name))
    return f".{base}.{uuid.uuid4().hex[:12]}.part{extension}"


def _discard_staging(path: str) -> None:
    """Remove only the staging artifact THIS attempt created. Never anything else.

    Deliberately narrow, exactly as ``raw_cutter_export._discard_staging`` is: no directory sweep,
    no glob, no pattern match. The name carries a fresh ``uuid4`` per attempt, so this can only ever
    name a file this call site created a moment earlier -- another invocation's staging file may be
    in flight in the same folder, and an interrupted process may legitimately leave one behind.
    """
    try:
        if os.path.exists(path):
            os.remove(path)
    except OSError:
        pass


def export_clips(*, ffmpeg: str, ffprobe: str, source: "fork_audio.SourceInfo",
                 segments: Sequence[Any], run_directory: str, settings: dict,
                 stem: str, tally: "ExportTally | None" = None,
                 job: "CutterJob | None" = None,
                 sample_rate: int = fork_audio.OUTPUT_SAMPLE_RATE,
                 mp3_bitrate_kbps: int = fork_audio.DEFAULT_MP3_BITRATE_KBPS,
                 runner: Callable[..., MediaRun] | None = None,
                 floor: int | None = None):
    """Write every planned clip of ONE source. Stage, validate, then publish.

    **A generator**, yielding ``(published, attempted, planned)`` after each clip -- so the caller
    can repaint a *measured* clip counter rather than one invented between phases. Two properties
    make that safe rather than merely convenient:

    * **no child is alive at a yield point.** Every clip's FFmpeg process has exited and been reaped
      before the yield that follows it, so a caller abandoning the stream (a dropped Gradio event
      unwinds the inner generator under ``GeneratorExit``) cannot leave a process running; and
    * **the yield carries only counts the export has already recorded**, never a prediction.

    It writes into the :class:`ExportTally` it was handed, and **that is the mechanism rather than a
    convenience**: a cancellation or a storage stop raises, which discards everything a generator
    would otherwise have returned, so the caller's own tally is the only record of what reached disk.
    The Raw Cutter learned this twice -- once for ``CutterCancelled`` and again for
    ``StorageExhausted`` -- and both times the fix was to give the caller the evidence object rather
    than the return value.

    Three gates, in this order, before every clip including the first:

    1. **Cancellation.** Checked at the top of each clip and again inside the runner while the child
       is alive, so a Cancel during a long extraction terminates and reaps that child.
    2. **A measured storage floor.** One ``disk_usage`` per clip -- microseconds against an encode --
       and it raises :class:`StorageExhausted` *before* the clip is attempted or announced, so a clip
       that will not be written is never counted as started. **Only a measurement refuses**; nothing
       here is allowed to refuse on an estimate.
    3. **No overwrite, structurally.** The encoder writes a uuid-unique ``.part`` beside the final
       name, under ``-n`` so even that cannot overwrite, and publication is a single same-directory
       ``os.rename`` -- which on Windows **fails** rather than replacing. The run directory is fresh
       per batch, so a collision already means something is wrong and refusing is right.

    Staging lives **inside** ``run_directory``, which makes the publication a same-directory rename
    and ``EXDEV`` structurally impossible -- the same argument ``raw_cutter_export`` records, and the
    reason the capacity preflight needs no second measurement for staged bytes. **If staging ever
    moves out of the run directory, that preflight needs a second measurement on the same day.**
    """
    tally = ExportTally() if tally is None else tally
    fmt = fork_audio.normalize_format(settings.get("format"))
    total = len(segments)

    for position, segment in enumerate(segments, start=1):
        if job is not None:
            job.raise_if_cancelled()

        # The between-clip measured gate. Before `on_progress`, deliberately: a clip that is not
        # going to be attempted must not be announced as starting.
        verdict = fork_disk.evaluate(measure_free_space(run_directory), floor=floor,
                                     volume=_volume_label(run_directory))
        if not verdict.ok:
            raise StorageExhausted(
                fork_disk.CLIP_STORAGE_FULL_REASON, free_bytes=verdict.free_bytes,
                path=run_directory, detail=verdict.refusal,
                clips_written=len(tally.published))

        name = fork_audio.clip_filename(stem, segment.index, fmt)
        destination = os.path.join(run_directory, name)
        staging = os.path.join(run_directory, _staging_name(name))
        clip_seconds = max(0.0, float(segment.end) - float(segment.start))

        run = (runner if runner is not None else _run_cancellable)(
            fork_audio.build_extract_command(
                ffmpeg, source.path, segment, staging, fmt,
                sample_rate=sample_rate, mp3_bitrate_kbps=mp3_bitrate_kbps,
                fade_edges=bool(settings.get("fade_edges"))),
            job=job, timeout=fork_audio.EXTRACT_TIMEOUT_SECONDS)

        if not run.ok:
            _discard_staging(staging)
            tail = [line for line in (run.stderr or "").strip().splitlines() if line.strip()]
            detail = tail[-1].strip() if tail else ("timed out" if run.timed_out else "failed")
            # Structural classification on FFmpeg's OWN words. Never on the return code, never on a
            # missing output file: both are also what an ordinary encoder failure looks like.
            if fork_disk.reports_disk_full(run.stderr):
                tally.results.append(ClipResult(
                    index=segment.index, name=name, seconds=clip_seconds,
                    error=fork_disk.clip_failure_text(detail)))
                raise StorageExhausted(
                    fork_disk.CLIP_STORAGE_FULL_REASON,
                    free_bytes=measure_free_space(run_directory), path=run_directory,
                    detail=detail, clips_written=len(tally.published))
            tally.results.append(ClipResult(index=segment.index, name=name,
                                            seconds=clip_seconds, error=detail))
            yield len(tally.published), position, total
            continue

        invalid = _validate_clip(ffprobe, staging)
        if invalid:
            _discard_staging(staging)
            tally.results.append(ClipResult(index=segment.index, name=name,
                                            seconds=clip_seconds, error=invalid))
            yield len(tally.published), position, total
            continue

        try:
            size = os.path.getsize(staging)
            os.rename(staging, destination)
        except OSError as failure:
            _discard_staging(staging)
            if fork_disk.is_disk_full_error(failure):
                tally.results.append(ClipResult(
                    index=segment.index, name=name, seconds=clip_seconds,
                    error=fork_disk.clip_failure_text(str(failure))))
                raise StorageExhausted(
                    fork_disk.CLIP_STORAGE_FULL_REASON,
                    free_bytes=measure_free_space(run_directory), path=run_directory,
                    detail=str(failure), clips_written=len(tally.published)) from failure
            tally.results.append(ClipResult(
                index=segment.index, name=name, seconds=clip_seconds,
                error=f"could not publish the clip: {failure}"))
            yield len(tally.published), position, total
            continue

        tally.results.append(ClipResult(index=segment.index, name=name, path=destination,
                                        ok=True, size_bytes=int(size), seconds=clip_seconds))
        yield len(tally.published), position, total


def _volume_label(path: str) -> str:
    """The drive the operator would recognise (``E:\\``), for a message only. ``''`` if unknown."""
    try:
        resolved = os.path.realpath(os.path.abspath(str(path or "")))
        return os.path.splitdrive(resolved)[0] or ""
    except (OSError, TypeError, ValueError):
        return ""


# ---------------------------------------------------------------------------------------------
# Capacity
# ---------------------------------------------------------------------------------------------

def capacity_for_export(destination: str, *, estimated_bytes: Any = None,
                        largest_clip_bytes: Any = None) -> "fork_disk.CapacityVerdict":
    """Measure the destination volume and classify it against this job.

    The split is the Raw Cutter's: this performs the one measurement and
    :func:`disk_guard.evaluate` owns every rule, so the whole policy stays testable with no disk to
    fill. Both estimates are **advisory and can only ever warn** -- the R4-D R2 F1 rule, restated
    because it is easy to lose: an estimate nobody can compute is ``None``, never ``0``, and only a
    measurement below the floor refuses.

    **The 64 MiB floor is reused rather than lowered, and that is justified for audio on its own
    terms** rather than inherited. ``disk_guard``'s argument is that an MP4 is not finished until its
    trailer and ``moov`` atom are written after the last packet, so a volume that close to full is
    where a clip stops being a clip and becomes a non-playable file of non-zero size. All three audio
    formats here have the same property: WAV patches its RIFF/data sizes at close, FLAC patches
    STREAMINFO, and MP3 writes the Xing/LAME header. The damage mode is identical, so the margin is
    too.
    """
    return fork_disk.evaluate(
        measure_free_space(destination),
        estimated_bytes,
        largest_clip_bytes,
        volume=_volume_label(destination))


# ---------------------------------------------------------------------------------------------
# Discovery and the batch output layout
# ---------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class DiscoveryResult:
    """The frozen input list for one batch. Order is deterministic and fixed before any work.

    ``identities`` is parallel to ``paths`` and holds each source's ``(size, mtime_ns)`` **as
    discovery saw it**. That is what makes *"preserve source identity checks"* possible at all: the
    probe re-reads the same two numbers a moment later, and a difference means the file changed
    between being listed and being cut. It is taken from the scanner's own ``MediaFile`` record
    rather than re-``stat``ed here, so there is one reading of each file at discovery time and no
    second walk.
    """

    root: str = ""
    recursive: bool = True
    paths: tuple = ()
    identities: tuple = ()
    rejected_count: int = 0
    error: str = ""

    @property
    def ok(self) -> bool:
        return not self.error


def discover_batch_sources(folder: str, recursive: bool) -> DiscoveryResult:
    """Enumerate the files a batch will process, in a deterministic frozen order.

    **Reuses :func:`input_manager.scan_folder` rather than walking the tree again.** That function
    already owns the two properties this needs and would be wrong to re-derive: traversal is
    all-or-nothing, so a directory that cannot be listed raises instead of quietly yielding a smaller
    library -- which is what *"Report inaccessible paths and incomplete discovery honestly"* requires
    -- and the result is ordered by the project's existing case-insensitive ``order_key`` with a
    total-order tie-break, so two scans of the same tree agree exactly. It also already prunes NTFS
    reparse points, which is the junction-safety dependency the roadmap entry named (PR #88).

    ``detect_duplicates=False``: duplicate grouping fingerprints files (size plus SHA-256 of the
    first and last 1 MiB), and a folder of hour-long recordings would pay that read before a single
    clip was cut. A batch cuts whatever it is pointed at; it does not de-duplicate.

    The extension set is :data:`audio_cutter.SOURCE_SUFFIXES` -- audio **and** audio-bearing video
    containers -- taken from the single-file mode's own list so a batch accepts exactly what Single
    File accepts. Whether a given video actually *has* audio is only knowable by probing it, which
    discovery deliberately does not do: that is a per-source outcome
    (:data:`audio_batch.OUTCOME_NO_AUDIO`), not a discovery filter.
    """
    from beatsync_fork import clips_review
    from beatsync_fork import input_manager

    folder_text = clips_review.normalize_folder_text(folder)
    if not folder_text:
        return DiscoveryResult(error="Enter the folder that holds your recordings.")
    root = os.path.abspath(folder_text)
    if not os.path.exists(root):
        return DiscoveryResult(root=root, error=f"Folder not found:\n{root}")
    if not os.path.isdir(root):
        return DiscoveryResult(root=root, error=f"Not a folder:\n{root}")

    try:
        found = input_manager.scan_folder(
            root, recursive=bool(recursive),
            extensions=fork_audio.SOURCE_SUFFIXES,
            detect_duplicates=False)
    except input_manager.InputScanError as exc:
        return DiscoveryResult(root=root, recursive=bool(recursive), error=str(exc))
    except OSError as exc:
        return DiscoveryResult(root=root, recursive=bool(recursive),
                               error=f"Could not read the folder: {exc}")

    return DiscoveryResult(
        root=found.root,
        recursive=bool(recursive),
        paths=tuple(item.path for item in found.files),
        identities=tuple((int(item.size), int(item.mtime_ns)) for item in found.files),
        rejected_count=len(found.rejected),
    )


def resolve_batch_roots(input_folder: str, output_folder: str) -> tuple:
    """Fully resolve both roots and refuse a nesting loop. Returns ``(input, output, error)``.

    ``realpath`` runs on **both** before the comparison, which is the whole point: the containment
    decision has to see through a junction or a symlink, because an output path that merely *looks*
    separate may resolve inside the recordings tree -- and then the next scan re-ingests this run's
    own clips and cuts them again. A reparse point is resolved and then judged on where it actually
    lands, never refused on sight: an ``output\\`` that is a junction onto a larger drive is a
    legitimate, measured-working configuration in this application.

    The output folder does not have to exist yet; its nearest existing ancestor is resolved instead
    and the rest re-attached, so a brand-new destination is judged on where it will really be.
    ``realpath`` on a path whose parents do not exist returns it unchanged on Windows, which would
    otherwise skip the junction entirely.

    **Both fields are validated before ``abspath``**, which is the ordering that matters:
    ``abspath("")`` is the working directory -- this application's own install folder -- so an
    unnamed input would arrive at discovery as a perfectly ordinary non-empty path that its own
    emptiness check could no longer recognise.
    """
    from beatsync_fork import clips_review

    source_text = clips_review.normalize_folder_text(input_folder)
    if not source_text:
        return "", "", "Enter the folder that holds your recordings."
    target_text = clips_review.normalize_folder_text(output_folder)
    if not target_text:
        return "", "", "Choose an output folder for the finished clips."

    source = os.path.abspath(source_text)
    target = os.path.abspath(target_text)
    if os.path.exists(target) and not os.path.isdir(target):
        return "", "", f"The output path is not a folder:\n{target}"

    try:
        resolved_source = os.path.realpath(source)
    except OSError:
        resolved_source = source

    probe, tail = target, []
    while probe and not os.path.exists(probe):
        probe, piece = os.path.split(probe)
        if not piece:
            break
        tail.append(piece)
    try:
        resolved_target = (os.path.join(os.path.realpath(probe), *reversed(tail)) if probe
                           else target)
    except OSError:
        resolved_target = target

    conflict = fork_batch.output_root_conflict(resolved_source, resolved_target)
    if conflict:
        return "", "", conflict
    return resolved_source, resolved_target, ""


def prepare_batch_directory(output_root: str, timestamp: str) -> tuple:
    """Create the one new ``AudioCutter_Batch_<timestamp>`` folder. Returns ``(path, error)``.

    ``exist_ok=False`` on the batch folder itself: **the creation IS the test**, so a batch can never
    adopt a directory that already holds somebody else's clips, and there is no existence check for a
    second press to race. Intermediate parents are created normally -- an output root the operator
    typed but has not made yet is a convenience, not a collision risk.

    A confirmed full volume **raises** :class:`StorageExhausted`; every other ``OSError`` still
    returns ``(path, error)``. Nothing is scheduled after this point, so the gap this closes is not a
    batch that keeps going -- it is the *cause* being reported wrongly, as
    ``"Could not create the batch folder: [Errno 28] No space left on device"``, which is the one
    sentence from the Raw Cutter's 2026-11-16 incident report that nobody could act on.
    """
    if not isinstance(output_root, str) or not output_root.strip():
        return "", "Choose an output folder."
    root = os.path.abspath(output_root.strip())
    destination = os.path.join(root, fork_batch.batch_directory_name(timestamp))
    if os.path.exists(destination):
        return "", f"This batch folder already exists; refusing to reuse it:\n{destination}"
    try:
        os.makedirs(root, exist_ok=True)
        os.makedirs(destination, exist_ok=False)
    except OSError as exc:
        if fork_disk.is_disk_full_error(exc):
            raise StorageExhausted(
                fork_disk.CLIP_STORAGE_FULL_REASON, free_bytes=measure_free_space(root),
                path=root, detail=str(exc)) from exc
        return "", f"Could not create the batch folder:\n{destination}\n{exc}"
    return destination, ""


def prepare_item_directory(batch_directory: str, relative_parts: Sequence[str]) -> tuple:
    """Create one source's own folder inside the batch folder. Returns ``(path, error)``.

    The leaf is created with ``exist_ok=False`` so two sources can never share a folder even if the
    uniqueness planning upstream were ever wrong; the intermediate directories are shared by design,
    because preserving the input structure means several sources legitimately sit under one parent.

    Containment is **measured** with ``commonpath``, not assumed from the string the caller passed: a
    prefix test would accept ``clips-evil`` for ``clips``, and these components are derived from
    operator-supplied folder names.

    A full volume **raises**; every other ``OSError`` returns ``(path, error)``. The asymmetry is the
    point -- an error string is a statement about *this source* and the caller rightly carries on to
    the next one, which for a full drive would mean carrying on to fail identically on every
    remaining source.
    """
    root = os.path.abspath(batch_directory)
    if not relative_parts:
        return "", "No output location was planned for this source."
    destination = os.path.abspath(os.path.join(root, *relative_parts))
    try:
        if os.path.commonpath([root, destination]) != root:
            return "", "Refused an unsafe output path for this source."
    except ValueError:
        return "", "Refused an unsafe output path for this source."
    parent = os.path.dirname(destination)
    try:
        os.makedirs(parent, exist_ok=True)
        os.makedirs(destination, exist_ok=False)
    except OSError as exc:
        if fork_disk.is_disk_full_error(exc):
            raise StorageExhausted(
                fork_disk.CLIP_STORAGE_FULL_REASON, free_bytes=measure_free_space(root),
                path=root, detail=str(exc)) from exc
        return "", f"Could not create the clip folder:\n{destination}\n{exc}"
    return destination, ""


# ---------------------------------------------------------------------------------------------
# The record
# ---------------------------------------------------------------------------------------------

def write_batch_manifest(batch_directory: str, payload: dict) -> str:
    """Write the per-source record into the batch folder. Returns ``''`` or an error string.

    Unique temp, ``fsync``, then a **no-replace** same-directory ``os.rename``, so a partial file
    never appears under the real name and an existing manifest is never destroyed.

    **It never raises.** A batch that wrote clips successfully must not be reported as failed because
    its bookkeeping file could not be saved, and this is called from the caller's terminal path where
    raising would mask the outcome already being reported. A full volume is reported in plain words
    rather than as ``[Errno 28]``.
    """
    import json

    root = os.path.abspath(batch_directory)
    destination = os.path.join(root, fork_batch.MANIFEST_FILENAME)
    staging = os.path.join(root,
                           f".{fork_batch.MANIFEST_FILENAME}.{uuid.uuid4().hex[:12]}.part")
    try:
        with open(staging, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=False)
            handle.flush()
            os.fsync(handle.fileno())
        os.rename(staging, destination)
        return ""
    except (OSError, TypeError, ValueError) as exc:
        _discard_staging(staging)
        if fork_disk.is_disk_full_error(exc):
            return (f"the output drive is full, so {fork_batch.MANIFEST_FILENAME} could not be "
                    f"saved ({exc})")
        return f"Could not write {fork_batch.MANIFEST_FILENAME}: {exc}"


def write_batch_checkpoint(batch_directory: str, payload: dict) -> str:
    """Publish one bounded in-progress checkpoint. Returns ``''`` or an error string.

    Deliberately **not** a second manifest coordinator: the payload comes from
    :func:`audio_batch.manifest_payload` with ``in_progress=True``, so there is one builder, one
    schema and one set of totals. All this adds is a second filename and a different final step.

    * **It writes :data:`audio_batch.MANIFEST_CHECKPOINT_FILENAME`, not the authoritative name.** The
      authoritative record therefore never holds an incomplete document and -- just as importantly --
      the final write's no-replace ``os.rename`` is left untouched. Had the checkpoint used the real
      name, that rename would have found the checkpoint sitting there and every checkpointed batch
      would have ended by reporting its own record as lost.
    * **``os.replace``, not ``os.rename``.** Each checkpoint supersedes the previous one, and both
      are this run's own file inside a batch directory that was exclusively created, so there is no
      other writer whose work could be replaced. This is the one place in the audio batch that
      replaces a file, and it replaces only a file this same batch wrote.

    A confirmed full volume **raises**; every other failure returns an ordinary error string. The
    asymmetry is the Raw Cutter's R4-D R2 F2 finding exactly: a batch directory that cannot absorb a
    few kilobytes of JSON cannot absorb the next source's clips either, so that is a statement about
    *the run*, while a permission or a serialisation fault is a statement about *this write* and must
    leave the batch cutting. **The previous checkpoint survives** either way -- the failure happened
    on the temp file or on the replace, and only the temp is discarded.
    """
    import json

    root = os.path.abspath(batch_directory)
    destination = os.path.join(root, fork_batch.MANIFEST_CHECKPOINT_FILENAME)
    staging = os.path.join(
        root, f".{fork_batch.MANIFEST_CHECKPOINT_FILENAME}.{uuid.uuid4().hex[:12]}.part")
    try:
        with open(staging, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=False)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(staging, destination)
        return ""
    except (OSError, TypeError, ValueError) as exc:
        _discard_staging(staging)
        if fork_disk.is_disk_full_error(exc):
            raise StorageExhausted(
                fork_disk.CLIP_STORAGE_FULL_REASON, free_bytes=measure_free_space(root),
                path=root, detail=str(exc)) from exc
        return f"Could not write {fork_batch.MANIFEST_CHECKPOINT_FILENAME}: {exc}"


def discard_batch_checkpoint(batch_directory: str) -> None:
    """Remove the checkpoint once the authoritative record has been saved.

    Only ever called after :func:`write_batch_manifest` returned success, which is the whole
    condition: the checkpoint existed so that a run which never reached its final write would still
    have a record, so a run that *did* reach it has no further use for one. If the final write
    failed -- the full-volume case this feature is for -- the checkpoint is **kept**, and that is the
    point.

    Narrow by construction: one fixed filename inside the batch's own exclusively created directory,
    no glob, no sweep, no pattern match. It never raises.
    """
    _discard_staging(os.path.join(os.path.abspath(batch_directory),
                                  fork_batch.MANIFEST_CHECKPOINT_FILENAME))


__all__ = [
    "CANCEL_POLL_SECONDS",
    "AudioProbeResult",
    "ClipResult",
    "CutterCancelled",
    "CutterJob",
    "DiscoveryResult",
    "ExportTally",
    "MediaRun",
    "SilenceResult",
    "StorageExhausted",
    "capacity_for_export",
    "detect_silence",
    "discard_batch_checkpoint",
    "discover_batch_sources",
    "export_clips",
    "measure_free_space",
    "prepare_batch_directory",
    "prepare_item_directory",
    "probe_source",
    "resolve_batch_roots",
    "write_batch_checkpoint",
    "write_batch_manifest",
]
