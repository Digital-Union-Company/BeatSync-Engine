"""R15-B Audio Cutter Folder Batch V1: the pure batch bookkeeping.

[FORK] Digital-Union. One **Start Folder Batch** press turns a whole folder of recordings -- audio
files *and* audio-bearing video containers -- into clips with no further operator interaction. This
module owns the parts of that which are **decisions** rather than actions: the per-source outcome
vocabulary, the collision-safe output layout, the totals, the manifest payload and every line of
text the operator reads.

**It decides; it never acts.** Per CLAUDE.md's hard rule it imports nothing from the upstream
runtime, and beyond that it starts no process, reads no clock, touches no file and enumerates no
directory. The FFmpeg and filesystem work is :mod:`audio_batch_export`; the loop, the mutex, the
cancellation and the progress yields are ``gui.py``.

What it deliberately does NOT do
--------------------------------
**It re-implements no part of the Audio Cutter.** The probe argv, the silence detector argv, the log
parser, the segment arithmetic, the padding/fade rules, the extraction argv, the clip filename, the
format normaliser and the encoding record are all :mod:`beatsync_fork.audio_cutter`, called
unchanged, once per source. A batch is R7 applied to many files and nothing more -- there is no
second silence planner here, no second format table and no second notion of what a clip is.

**And it adds no per-stream handling.** R15-A -- processing every audio stream of a video
independently -- was **cancelled by the owner on 2026-11-27** and is not a dependency of this
feature. Each source contributes exactly **one** result, from its **first** audio stream, which is
what ``audio_cutter.build_probe_command`` (``-select_streams a:0``) and
``audio_cutter.build_extract_command`` (``-map 0:a:0``) already do. There is no stream enumeration,
no per-track naming dimension and no per-track manifest dimension anywhere in this module, and
nothing here may acquire one.

What is genuinely new
---------------------
Three things, and only three:

1. **Collision safety across sources.** Two different inputs easily reduce to the same output
   location -- ``camA/take01.wav`` and ``camB/take01.wav`` most obviously, but also any two names
   differing only in characters a filesystem-safe stem strips, and any two differing only in
   **case**, because the target filesystem does not distinguish them. Overwriting is not an option
   anywhere in the Audio Cutter, so the layout is made unique for the WHOLE frozen input list up
   front, deterministically, by :func:`plan_item_directories`.
2. **A per-source outcome vocabulary wide enough to be honest.** In particular a video with **no
   audio stream** is a *skipped* source with a stated reason, never a failure: the file is perfectly
   good, it simply has nothing to cut. Conflating the two is how a report comes to read as a folder
   full of broken media.
3. **An ordered, frozen, per-source record** -- one entry per *discovered* source, including the
   ones a cancellation or a full drive meant were never opened.

Everything else is imported rather than restated: the Windows-safe path component and the bounded
checkpoint cadence come from :mod:`beatsync_fork.raw_cutter_batch`, which already owns both, and the
suffix list comes from :mod:`beatsync_fork.audio_cutter`, which already owns that.
"""

from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass
from typing import Any, Sequence

from beatsync_fork import audio_cutter as cutter
# The Windows-safe path component and the bounded checkpoint cadence are **imported, not restated**.
# Both are general rules about filesystems and about how often a long job may serialise a growing
# document; neither is specific to video, and a second copy of either would be a second rule over
# the same data able to drift from the first. `CHECKPOINT_MAX_WRITES` rides along for the same
# reason -- the bound is the policy, and one bound is one policy.
from beatsync_fork.raw_cutter_batch import (
    CHECKPOINT_MAX_WRITES,
    checkpoint_every,
    safe_component,
    should_checkpoint,
)

# ---------------------------------------------------------------------------------------------
# Outcome vocabulary -- what happened to ONE source
# ---------------------------------------------------------------------------------------------

#: Every clip the plan asked for was written.
OUTCOME_COMPLETED = "completed"

#: The source was read and planned successfully and genuinely has nothing worth exporting at these
#: settings -- the whole file is below the threshold, or every sound in it is shorter than the
#: minimum clip length. **A real answer about the recording, not a failure.**
OUTCOME_NO_CLIPS = "no_usable_clips"

#: FFprobe read the file and found **no audio stream**. The accepted scope's own wording: *"A video
#: with no audio is reported and skipped."*
#:
#: Deliberately **not** :data:`OUTCOME_UNREADABLE`, and this is the single most important
#: distinction in this vocabulary. A silent MP4 is not broken, is not unsupported and is not a fault
#: of any kind -- it is a perfectly good file with nothing in it for this tool to cut. Pointing the
#: batch at a folder of screen recordings would otherwise report every one of them as an unreadable
#: source, which is the same misreport the Raw Cutter's `OUTCOME_STORAGE_FULL` exists to undo one
#: category along: a report that blames the operator's media for a decision the tool made correctly.
#:
#: It is counted as **skipped**, never as failed -- see :data:`_SKIPPED`.
OUTCOME_NO_AUDIO = "no_audio_stream"

#: The probe refused it outright: missing, not a file, an unsupported suffix, or a container FFprobe
#: could not parse at all. **Never substituted by another source** -- the entry stays in the record.
OUTCOME_UNREADABLE = "unreadable_source"

#: The silence detector did not run, or ran and produced nothing usable on a file that FFprobe had
#: accepted. Distinct from :data:`OUTCOME_NO_CLIPS` **by construction**, which is the whole reason
#: the adapter's `SilenceResult` carries a `succeeded` flag rather than only a list: "the detector
#: broke" and "there is no qualifying silence in this recording" are different facts, and reporting
#: the first as the second would present one giant clip per unreadable file as a working run.
OUTCOME_DETECT_FAILED = "silence_detection_failed"

#: Some clips were written and some were not. **Never reported as completed.**
OUTCOME_PARTIAL = "partial_export"

#: Clips were planned and none of them survived.
OUTCOME_EXPORT_FAILED = "export_failed"

#: Cancelled while this source was being analysed or exported. Whatever had already been written is
#: kept, and the clips that reached disk are still offered for review.
OUTCOME_CANCELLED = "cancelled"

#: Never started, because the batch stopped before reaching it -- a cancellation, a full drive or an
#: unexpected fault. One entry per DISCOVERED source is this record's contract, so a source the run
#: never opened is stated as such rather than omitted.
OUTCOME_NOT_ATTEMPTED = "not_attempted"

#: The output drive ran out of space while this source was being exported, and no clip of it
#: survived. **Deliberately distinct from :data:`OUTCOME_EXPORT_FAILED`**, which is this module's
#: word for "the encoder could not produce these clips" -- a statement about the recording or the
#: encoder. The Raw Cutter learned this the expensive way on 2026-11-16, when nine sources were
#: reported as export failures and the only broken thing was the volume. A source that DID put clips
#: on disk before the drive filled is :data:`OUTCOME_PARTIAL`, not this: it produced results, and
#: the vocabulary already has the honest word for that.
OUTCOME_STORAGE_FULL = "output_storage_full"

#: The batch hit an UNEXPECTED fault while this source was being processed, and no clip evidence
#: survived to classify it more precisely. Distinct from every outcome above because those all
#: describe a decision the tool made about the recording; this one describes the tool itself
#: breaking. It exists so a source that was genuinely opened can never be backfilled as
#: ``not_attempted``, which would claim the batch never touched it.
OUTCOME_UNEXPECTED_ERROR = "unexpected_error"

#: Operator-facing wording. A plain mapping rather than a class so the report can be rendered
#: without the batch ever having run.
OUTCOME_LABELS: dict[str, str] = {
    OUTCOME_COMPLETED: "completed",
    OUTCOME_NO_CLIPS: "no usable clips",
    # Names the FILE's property, never a fault. See `OUTCOME_NO_AUDIO`.
    OUTCOME_NO_AUDIO: "skipped - no audio stream",
    OUTCOME_UNREADABLE: "unreadable source",
    OUTCOME_DETECT_FAILED: "silence detection failed",
    OUTCOME_PARTIAL: "PARTIAL - some clips failed",
    OUTCOME_EXPORT_FAILED: "export failed",
    OUTCOME_CANCELLED: "cancelled mid-source",
    OUTCOME_NOT_ATTEMPTED: "not attempted",
    OUTCOME_UNEXPECTED_ERROR: "stopped by an unexpected error",
    # The wording names the DRIVE, never the recording. That is the whole point of the outcome
    # existing separately from `export_failed`.
    OUTCOME_STORAGE_FULL: "stopped - output drive full",
}

#: Outcomes that mean the operator has usable new clips from that source.
_PRODUCED_CLIPS = frozenset({OUTCOME_COMPLETED, OUTCOME_PARTIAL, OUTCOME_CANCELLED})

#: Outcomes that are failures of the tool or of the file, as opposed to a truthful "nothing here".
#: :data:`OUTCOME_STORAGE_FULL` is in this set because a source the operator got no clips from is a
#: loss however it happened -- the distinction that outcome draws is in the *reason given*, not in
#: whether it counts.
#:
#: :data:`OUTCOME_NO_AUDIO` is deliberately **absent**, and so is :data:`OUTCOME_NO_CLIPS`. Neither
#: is a failure of anything.
_FAILED = frozenset({OUTCOME_UNREADABLE, OUTCOME_DETECT_FAILED, OUTCOME_PARTIAL,
                     OUTCOME_EXPORT_FAILED, OUTCOME_UNEXPECTED_ERROR, OUTCOME_STORAGE_FULL})

#: Outcomes that mean "this source was deliberately passed over, with a stated reason". Exactly one
#: today. It is a frozenset rather than a comparison so that a second skip reason -- should one ever
#: be justified -- has to be added here deliberately rather than inheriting a count by accident.
_SKIPPED = frozenset({OUTCOME_NO_AUDIO})

#: Every outcome this module can record. Exported so a keyed display table can be proved to
#: **partition** what the classifier actually produces, rather than asserted to list the names
#: somebody remembered -- the discipline `.claude/rules/raw-cutter-storage.md` records for the Raw
#: Cutter's four tables.
OUTCOMES = tuple(OUTCOME_LABELS)


# ---------------------------------------------------------------------------------------------
# How the WHOLE batch ended
# ---------------------------------------------------------------------------------------------
# A per-source outcome says what happened to one file. None of them says what happened to the RUN,
# and the two must not share a flag: the Raw Cutter's R2 finding F-2 was exactly that, an unexpected
# fatal error reported through the one flag that means "the operator stopped this".

#: Ran to the end of the frozen list, nothing failed.
TERMINAL_COMPLETED = "completed"
#: Ran to the end of the frozen list; some sources failed but the batch itself was fine.
TERMINAL_COMPLETED_WITH_FAILURES = "completed_with_failures"
#: The operator pressed Cancel Batch. Finished clips are kept.
TERMINAL_CANCELLED = "cancelled"
#: The batch stopped on an unexpected error. NOT a cancellation and never reported as one.
TERMINAL_FAILED = "failed"
#: The batch stopped scheduling because the output drive filled up. A **fifth** class, not a flavour
#: of :data:`TERMINAL_FAILED`: the tool did not break, it correctly detected a condition it cannot
#: work around. It is also not a cancellation -- nobody pressed anything -- which is why it cannot
#: ride on the ``cancelled`` flag.
TERMINAL_STORAGE_FULL = "stopped_output_storage_full"
#: A run that is still going. The ONLY status a bounded per-source checkpoint may carry, and the
#: reason an incomplete record cannot be mistaken for a finished one: it is not a terminal class at
#: all, :func:`terminal_status` can never return it, it never appears in a final write, and it
#: travels beside ``"complete": false`` in the same payload. See :func:`manifest_payload`.
TERMINAL_IN_PROGRESS = "in_progress"

#: The five classes :func:`terminal_status` can actually return. Deliberately excludes
#: :data:`TERMINAL_IN_PROGRESS`, which it cannot -- a keyed table row for it would be an unreachable
#: branch, and asserting the partition against this tuple is what keeps that accurate rather than
#: approximate.
TERMINAL_STATUSES = (TERMINAL_COMPLETED, TERMINAL_COMPLETED_WITH_FAILURES, TERMINAL_CANCELLED,
                     TERMINAL_FAILED, TERMINAL_STORAGE_FULL)


def terminal_status(items: Sequence["BatchItem"], discovered: int, cancelled: bool,
                    fatal_error: str = "", *, storage_full: bool = False) -> str:
    """Classify how the whole run ended. One rule, used by the report AND the manifest.

    Order is the point, and every step of it was paid for once already in the Raw Cutter:

    * a **fatal error outranks a cancellation flag**, because a batch that crashed after the
      operator pressed Cancel still crashed, and calling that a clean cancellation is a misreport;
    * a **full drive outranks a cancellation** too, because a Cancel pressed while watching the run
      stop is the operator reacting to the stop rather than causing it, and reporting that as a
      clean cancellation hides the only fact worth acting on;
    * but a **crash outranks a full drive**, for the first reason again.
    """
    if str(fatal_error or "").strip():
        return TERMINAL_FAILED
    if storage_full:
        return TERMINAL_STORAGE_FULL
    if cancelled:
        return TERMINAL_CANCELLED
    if summarise(items, discovered).failed:
        return TERMINAL_COMPLETED_WITH_FAILURES
    return TERMINAL_COMPLETED


# ---------------------------------------------------------------------------------------------
# Phases
# ---------------------------------------------------------------------------------------------

#: Phase keys published in the live progress line. Probing and detection both run FFmpeg/FFprobe;
#: planning is pure arithmetic; exporting runs one FFmpeg child per clip.
PHASE_PROBE = "probing"
PHASE_DETECT = "detecting silence"
PHASE_PLAN = "planning clips"
PHASE_EXPORT = "exporting clips"
#: The authoritative record being written, published at the one moment the batch already knows it is
#: doing that. Normally sub-second and so normally not observable -- it is published because it is a
#: real operation with a real name, not to make the panel look busier than the work is.
PHASE_MANIFEST = "writing the batch record"

#: Every phase key this module publishes. Exported so the activity panel's label table can be
#: proved to cover it rather than assumed to.
PHASES = (PHASE_PROBE, PHASE_DETECT, PHASE_PLAN, PHASE_EXPORT, PHASE_MANIFEST)


# ---------------------------------------------------------------------------------------------
# The two rules the adapter asks this module for
# ---------------------------------------------------------------------------------------------

def detection_failed(returncode: Any, silences: Any, segments: Any) -> bool:
    """Did silence detection genuinely FAIL, as opposed to find nothing? **One rule, two callers.**

    This is ``gui._audio_plan``'s own condition, lifted verbatim so the batch and the single cut can
    never answer it differently:

    ```
    code != 0  AND  no silences parsed  AND  no segments planned
    ```

    Every clause is load-bearing. A non-zero exit **alone** is not a failure: plenty of real
    containers make FFmpeg emit a warning and a non-zero code while decoding the audio perfectly,
    and refusing those would reject sources the single cut accepts today. Equally, a zero exit with
    no silences is not a failure either -- it is a continuous recording, which is
    :data:`OUTCOME_NO_CLIPS` territory and a real answer about the audio.

    The distinction matters more in a batch than in a single cut, for the reason
    :data:`OUTCOME_DETECT_FAILED` records: one giant un-split clip per undecodable file would look
    like a working run.
    """
    try:
        code = int(returncode)
    except (TypeError, ValueError):
        return False
    return code != 0 and not silences and not segments


#: Output bytes per second for each format, at a given channel count. **Computed rather than guessed
#: from the source's bitrate**, which is what makes this a better estimate than the video cutter's:
#:
#: * WAV is ``pcm_s16le`` -- 2 bytes per sample per channel, exactly, with no variance at all;
#: * MP3 is ``libmp3lame`` at a **constant** bitrate, so its size is a function of duration alone and
#:   is independent of the channel count (which is precisely the property CBR was chosen for);
#: * FLAC is lossless compression of that PCM, and this is the one genuinely uncertain figure. 0.6 is
#:   a mid-range ratio for speech and music alike; near-silence compresses far better and dense
#:   material far worse, so the number is an estimate and is only ever allowed to warn.
_FLAC_RATIO = 0.6


def estimate_output_bytes(seconds: Any, channels: Any, settings: "BatchSettings") -> int | None:
    """Roughly how large ``seconds`` of output will be in this batch's format, or ``None``.

    ``None`` whenever any input is missing, non-numeric or non-positive -- **an estimate nobody can
    compute is reported as absent, never as zero.** Zero would read as "this job needs no space",
    which is the one answer that could turn a refusal into an admission.

    It is **advisory only and can never refuse a job**: it is handed to
    :func:`disk_guard.evaluate` as ``estimated_bytes``, and that function's R4-D R2 F1 rule is that
    only a *measurement* below the floor may refuse. That rule exists because the video cutter's
    estimate was measured overstating a real export by 3.1x, and a refusal built on it declined jobs
    that would have finished. This estimate is far tighter -- exact for WAV and MP3 -- but the rule
    is about *authority*, not accuracy, and it is not relaxed because the arithmetic improved.
    """
    try:
        length = float(seconds)
        rate = float(settings.sample_rate)
    except (TypeError, ValueError, AttributeError):
        return None
    if length <= 0 or rate <= 0 or length != length or rate != rate:
        return None

    resolved = cutter.normalize_format(settings.fmt)
    if resolved == cutter.FORMAT_MP3:
        try:
            kbps = float(settings.mp3_bitrate_kbps)
        except (TypeError, ValueError):
            return None
        if kbps <= 0:
            return None
        # Constant bitrate: independent of the channel count by construction.
        return int(length * kbps * 1000.0 / 8.0)

    try:
        lanes = int(channels)
    except (TypeError, ValueError):
        return None
    if lanes <= 0:
        # The probe did not report a channel count. Mono is the floor, so guessing it would
        # UNDERSTATE the size -- and an understated estimate is the one that fails to warn. Absent
        # is the honest answer.
        return None

    pcm = length * rate * lanes * 2.0            # 16-bit: two bytes per sample per channel
    if resolved == cutter.FORMAT_FLAC:
        return int(pcm * _FLAC_RATIO)
    return int(pcm)


# ---------------------------------------------------------------------------------------------
# Manifest identity
# ---------------------------------------------------------------------------------------------

MANIFEST_SCHEMA = "beatsync-audio-cutter-batch-1"
MANIFEST_FILENAME = "audio_batch_manifest.json"

#: Where a bounded in-progress checkpoint is written. **A different filename from the authoritative
#: record, and that is the mechanism rather than a convention.** Two properties fall out of it that
#: nothing else had to be written to obtain:
#:
#: * the authoritative name never holds an incomplete document, so a reader that only knows
#:   :data:`MANIFEST_FILENAME` cannot be shown a partial run as a finished one; and
#: * the final write's **no-replace** publication survives untouched -- had the checkpoint used the
#:   real name, that write's ``os.rename`` would have found the checkpoint sitting there and every
#:   checkpointed batch would have ended by reporting its own record as lost.
MANIFEST_CHECKPOINT_FILENAME = "audio_batch_manifest.partial.json"

#: Deliberately distinct from the single cut's ``AudioCutter_<stem>_<stamp>``, so a folder holding
#: both kinds of run is readable at a glance and neither can ever collide with the other.
BATCH_DIRECTORY_PREFIX = "AudioCutter_Batch_"


class BatchError(ValueError):
    """A batch request refused before any work started. Carries operator-facing text."""


# ---------------------------------------------------------------------------------------------
# Output layout
# ---------------------------------------------------------------------------------------------

def batch_directory_name(timestamp: Any) -> str:
    """``AudioCutter_Batch_<timestamp>`` -- the one new folder a batch creates.

    The timestamp is an ARGUMENT, exactly as in :func:`audio_cutter.run_directory_name`: this module
    reads no clock. Uniqueness is the caller's to enforce by refusing an occupied directory, which
    is what makes the creation itself the test.
    """
    return f"{BATCH_DIRECTORY_PREFIX}{str(timestamp).strip() or 'run'}"


def _token(source_path: Any) -> str:
    """A short deterministic tag for one source path. Stable across runs, never random.

    Derived from the **normcased absolute** path, so the tag is a property of the file rather than
    of how the operator happened to type it.
    """
    normalised = os.path.normcase(os.path.abspath(str(source_path or "")))
    return hashlib.sha1(normalised.encode("utf-8", "replace")).hexdigest()[:8]


def _relative_parts(source_path: str, scan_root: str) -> tuple[str, ...]:
    """The sanitised relative directory chain plus a per-source folder, for ONE source.

    ``camA/sub/take01.wav`` under root ``R`` becomes ``('camA', 'sub', 'take01')``. A recording
    directly in the root becomes ``('take01',)``.

    The leaf is :func:`audio_cutter.safe_stem` -- **the same function the clip filenames inside that
    folder are built from** -- so the folder and the files in it can never disagree about what the
    source was called. The directory components above it are :func:`raw_cutter_batch.safe_component`,
    which is deliberately a different rule: a component keeps its dots, because a folder legitimately
    named ``take.A`` must not collapse to ``take``, whereas a file stem has its extension split off
    by design.

    A path that does not actually sit under the root -- which enumeration should make impossible, but
    which must not be allowed to write outside the batch folder if it ever happens -- falls back to a
    hash-only name rather than to anything containing ``..``.
    """
    stem = cutter.safe_stem(source_path)
    try:
        relative = os.path.relpath(os.path.abspath(source_path), os.path.abspath(scan_root))
    except (ValueError, OSError):
        return (f"outside_{_token(source_path)}", stem)

    head, _ = os.path.split(relative)
    chain = [piece for piece in re.split(r"[\\/]+", head) if piece not in ("", ".")]
    if any(piece == ".." for piece in chain):
        return (f"outside_{_token(source_path)}", stem)
    return tuple(safe_component(piece) for piece in chain) + (stem,)


def plan_item_directories(source_paths: Sequence[str],
                          scan_root: str) -> tuple[tuple[str, ...], ...]:
    """Assign every source a UNIQUE relative output directory, deterministically.

    Uniqueness is decided across the whole frozen input list **at once**, which is the only way to
    get it: a per-file check could not know that a later file is about to sanitise down to the same
    name. Comparison is **case-insensitive**, because the target filesystem is -- ``Take01.wav`` and
    ``take01.WAV`` in one folder are two sources and one directory, and that is a real Windows
    collision rather than a theoretical one.

    First choice is the **preserved input structure**, so the output mirrors the input and is easy to
    navigate, and -- since each source gets its own folder -- :func:`audio_cutter.clip_filename` can
    keep producing ``<stem>_part_001.wav`` with no batch-specific naming dimension at all. On
    collision the colliding entry gains a deterministic tag derived from its own full path: never a
    counter alone, which would depend on enumeration order, and never randomness, which would make
    two runs of the same folder produce two different layouts. A numeric suffix is the last-resort
    tie-break for the astronomically unlikely tag collision.

    **A per-source folder rather than one flat directory, and that is a decision.** A flat layout
    would have to carry the source identity in every filename, which re-invents a naming scheme R7
    deliberately does not have, and two sources whose stems match would collide on
    ``take01_part_001.wav`` in a way no suffix rule could make readable. One folder per source also
    makes the handoff's ``recursive=True`` exactly right, which is what lets Audio Review enumerate
    the whole batch in one scan.
    """
    assigned: dict[tuple[str, ...], str] = {}
    layout: list[tuple[str, ...]] = []

    for path in source_paths:
        parts = _relative_parts(path, scan_root)
        key = tuple(piece.casefold() for piece in parts)
        if key in assigned:
            parts = parts[:-1] + (f"{parts[-1]}__{_token(path)}",)
            key = tuple(piece.casefold() for piece in parts)
            attempt = 2
            while key in assigned and attempt < 1000:
                parts = parts[:-1] + (f"{parts[-1]}_{attempt}",)
                key = tuple(piece.casefold() for piece in parts)
                attempt += 1
        assigned[key] = path
        layout.append(parts)

    return tuple(layout)


def output_root_conflict(scan_root: str, output_root: str) -> str:
    """Refuse an output root that lies inside the source tree, or vice versa. ``''`` means fine.

    **Why it is refused rather than tolerated, and why the audio case is if anything stronger than
    the video one.** This batch writes ``.wav`` / ``.flac`` / ``.mp3``, and every one of those three
    is in :data:`audio_cutter.AUDIO_SUFFIXES` -- the very list the enumeration feeding it accepts. An
    output folder inside the scanned tree therefore means a later run, or a re-scan, **ingests this
    run's own clips and cuts them again**, each pass splitting the previous pass's fragments further.
    Nesting the other way round is refused too: a source tree inside the output folder is the same
    loop seen from the other end, and it also means a clip and its own source sit in one tree with
    nothing to tell them apart.

    This is not the same protection as "never ingest THIS batch's outputs", which is structural: the
    input list is frozen before the batch directory is created, so this run cannot reach its own
    output. This check is what stops the *next* run doing so.

    **Both paths must already be fully resolved by the caller** (``os.path.realpath``), because the
    comparison has to see through a junction or a symlink: ``J:\\clips`` may well BE
    ``J:\\recordings\\clips``, and a string comparison of the unresolved names would happily accept
    it. Resolution touches the filesystem, so it belongs in the adapter; the decision belongs here.

    The containment *decision* is deliberately identical to
    :func:`raw_cutter_batch.output_root_conflict` -- same drive test, same equality test, same
    ``commonpath`` in both directions, never a string prefix, so ``clips-old`` is not inside
    ``clips``. Only the **wording** differs, because an audio operator is not looking at footage, and
    a test pins that the two functions refuse exactly the same configurations so the pair cannot
    drift apart.
    """
    source = os.path.normcase(os.path.abspath(scan_root))
    target = os.path.normcase(os.path.abspath(output_root))

    if os.path.splitdrive(source)[0] != os.path.splitdrive(target)[0]:
        return ""
    if source == target:
        return ("The output folder is the source folder. Choose a different output folder so the "
                "batch cannot re-ingest the clips it writes.")
    try:
        shared = os.path.commonpath([source, target])
    except ValueError:
        return ""
    if shared == source:
        return ("The output folder is inside the source folder. Choose one outside it, so a later "
                "scan cannot pick up the clips this batch writes and cut them again.")
    if shared == target:
        return ("The source folder is inside the output folder. Choose an output folder that does "
                "not contain your recordings, so clips and sources never mix.")
    return ""


# ---------------------------------------------------------------------------------------------
# Records
# ---------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class BatchSettings:
    """The cutting settings for the whole batch. One set, applied to every source.

    They are **shared with Single File mode rather than duplicated**: the same threshold, minimum
    silence, padding, minimum clip length, format and soft-edges widgets feed both, so there is
    exactly one value per cutting setting on the screen and no second algorithm to tune. The accepted
    scope requires precisely that -- *"Reuse the current audio-cutting settings and normalization
    rules. Do not introduce separate algorithm settings for batch mode."*

    The defaults are :mod:`audio_cutter`'s own, so a ``BatchSettings()`` built with no arguments
    describes exactly what a default single cut would do.
    """

    threshold_db: float = cutter.DEFAULT_THRESHOLD_DB
    min_silence: float = cutter.DEFAULT_MIN_SILENCE
    pad: float = cutter.DEFAULT_PAD
    min_clip: float = cutter.DEFAULT_MIN_CLIP
    fmt: str = cutter.FORMAT_WAV
    fade_edges: bool = False
    recursive: bool = True
    sample_rate: int = cutter.OUTPUT_SAMPLE_RATE
    mp3_bitrate_kbps: int = cutter.DEFAULT_MP3_BITRATE_KBPS

    def as_settings(self) -> dict:
        """The **exact** dict shape ``gui._audio_settings`` produces for a single cut.

        This is the seam that makes "one algorithm, two entry points" structural rather than
        intended: every per-source call into :mod:`audio_cutter` -- the detector argv, the planner,
        the plan summary, the manifest's ``settings`` block -- is handed *this*, so a batch source
        and a single cut with the same numbers cannot be analysed differently. A test pins the key
        set against the single-cut resolver's.
        """
        return {
            "threshold_db": float(self.threshold_db),
            "min_silence": float(self.min_silence),
            "pad": float(self.pad),
            "min_clip": float(self.min_clip),
            "format": cutter.normalize_format(self.fmt),
            "fade_edges": bool(self.fade_edges),
        }

    def encoding(self) -> dict:
        """:func:`audio_cutter.encoding_record` for this batch, so the manifest says what was used."""
        return cutter.encoding_record(self.fmt, self.sample_rate, self.mp3_bitrate_kbps)

    def describe(self) -> str:
        """One line naming every setting that affected the cut. Read by the report and the panel."""
        resolved = cutter.normalize_format(self.fmt)
        text = (f"silence below {self.threshold_db:g} dB lasting at least {self.min_silence:g}s is "
                f"a gap; {self.pad:g}s kept on each side; clips under {self.min_clip:g}s dropped; "
                f"{resolved.upper()} at {int(self.sample_rate)} Hz")
        if resolved == cutter.FORMAT_MP3:
            text += f" {int(self.mp3_bitrate_kbps)} kbps CBR"
        # Appended ONLY when soft edges are on, so a default batch's settings line -- which the
        # report, the panel and several assertions read -- is the shorter sentence rather than one
        # carrying a clause about a feature that did nothing.
        if self.fade_edges:
            text += "; soft edges on"
        return text


@dataclass(frozen=True)
class BatchItem:
    """The outcome of one source. Immutable once recorded.

    ``source_size`` / ``source_mtime_ns`` are the **identity** fields the accepted scope asks the
    manifest to record. They are the same three-part identity (`path`, `size`, `mtime_ns`) that
    `input_confirmation.SourceSnapshot` and `audio_review.decision_identity` already use, so "is
    this the file the batch actually cut?" is answerable afterwards with the same comparison the rest
    of the application makes.
    """

    index: int
    source_path: str
    relative_parts: tuple[str, ...] = ()
    outcome: str = OUTCOME_NOT_ATTEMPTED
    clips_planned: int = 0
    clips_written: int = 0
    exported_seconds: float = 0.0
    bytes_written: int = 0
    output_directory: str = ""
    error: str = ""
    seconds: float = 0.0
    #: Intrinsic facts about the source, as FFprobe reported them. All default to a falsy value so
    #: an item recorded before the probe ran -- `not_attempted`, `unreadable_source` -- is valid and
    #: simply carries nothing it could not know.
    source_duration: float = 0.0
    source_codec: str = ""
    source_sample_rate: int = 0
    source_channels: int = 0
    source_size: int = 0
    source_mtime_ns: int = 0
    #: True when the file's size or mtime differed from the identity frozen at discovery. The clips
    #: are of the file's **current** content and the identity recorded above is the one actually
    #: observed, so this is a note rather than a failure: a changed file is a reason to be truthful
    #: about what was cut, not a reason to refuse to cut it. Surfaced in the report and the manifest
    #: so a reader is never left to infer it from a mismatch they cannot see.
    source_changed: bool = False
    silences_found: int = 0
    #: Per-clip rows, exactly as :func:`audio_cutter.manifest_payload` would record them for a
    #: single cut: index, source start/end/duration, the output filename, and whether it landed.
    segments: tuple = ()

    @property
    def basename(self) -> str:
        return os.path.basename(self.source_path)

    @property
    def relative_output(self) -> str:
        return "/".join(self.relative_parts)

    @property
    def label(self) -> str:
        return OUTCOME_LABELS.get(self.outcome, self.outcome)

    @property
    def produced_clips(self) -> bool:
        return self.outcome in _PRODUCED_CLIPS and self.clips_written > 0


@dataclass(frozen=True)
class BatchTotals:
    """The headline counts. One fold, read by the report, the panel, the manifest, the handoff and
    the notification alike, so a sixth reading of a batch cannot disagree with the other five."""

    discovered: int = 0
    attempted: int = 0
    completed: int = 0
    no_clips: int = 0
    skipped: int = 0
    failed: int = 0
    partial: int = 0
    cancelled: int = 0
    not_attempted: int = 0
    clips_written: int = 0
    clips_planned: int = 0
    exported_seconds: float = 0.0
    bytes_written: int = 0
    silences_found: int = 0


def summarise(items: Sequence[BatchItem], discovered: int) -> BatchTotals:
    """Fold the per-source outcomes into the headline counts.

    ``attempted`` counts sources the batch actually started on -- anything that is not
    ``not_attempted`` -- so a cancelled batch never claims to have attempted files it never opened.

    A ``partial`` source is counted in **both** ``partial`` and ``failed``: it produced clips and it
    also lost some, and hiding either half would be the dishonest report this exists to avoid.

    ``skipped`` and ``no_clips`` are counted **separately from each other and from ``failed``**. The
    three are different answers -- *"this file has no audio"*, *"this recording has nothing worth
    exporting at these settings"* and *"something went wrong"* -- and an operator acts differently on
    each. Collapsing them is how a batch of silent screen recordings comes to read as a folder of
    broken media.
    """
    outcomes = [item.outcome for item in items]
    return BatchTotals(
        discovered=discovered,
        attempted=sum(1 for o in outcomes if o != OUTCOME_NOT_ATTEMPTED),
        completed=outcomes.count(OUTCOME_COMPLETED),
        no_clips=outcomes.count(OUTCOME_NO_CLIPS),
        skipped=sum(1 for o in outcomes if o in _SKIPPED),
        failed=sum(1 for o in outcomes if o in _FAILED),
        partial=outcomes.count(OUTCOME_PARTIAL),
        cancelled=outcomes.count(OUTCOME_CANCELLED),
        not_attempted=outcomes.count(OUTCOME_NOT_ATTEMPTED),
        clips_written=sum(item.clips_written for item in items),
        clips_planned=sum(item.clips_planned for item in items),
        exported_seconds=round(sum(item.exported_seconds for item in items), 3),
        bytes_written=sum(item.bytes_written for item in items),
        silences_found=sum(item.silences_found for item in items),
    )


# ---------------------------------------------------------------------------------------------
# Live progress
# ---------------------------------------------------------------------------------------------

def progress_text(position: int, total: int, basename: str, phase: str,
                  items: Sequence[BatchItem], batch_directory: str) -> str:
    """The live status line while a batch runs.

    Deliberately coarse: between sources, and at the start of each slow phase. Per-clip stderr
    parsing would buy an operator nothing on a job measured in seconds per source, and the activity
    panel beside this already carries the measured clip counter where one exists.
    """
    totals = summarise(items, total)
    lines = [
        f"Batch running - source {position} of {total}",
        f"  {basename or '(unknown)'}",
        f"  phase: {phase}",
        "",
        f"completed {totals.completed}   no usable clips {totals.no_clips}   "
        f"skipped {totals.skipped}   failed {totals.failed}",
        f"clips written so far: {totals.clips_written}",
    ]
    if batch_directory:
        lines.extend(["", f"Output: {batch_directory}"])
    lines.extend(["", "Press Cancel Batch to stop. Finished clips are always kept."])
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------------
# Discovery read-out
# ---------------------------------------------------------------------------------------------

def supported_suffixes() -> tuple[str, ...]:
    """What the batch accepts, taken from :mod:`audio_cutter` rather than restated.

    This is the one list the single-file mode accepts too, which is the requirement: *"a batch must
    accept exactly what Single File mode accepts"*. Importing it rather than copying it is what makes
    that structural -- there is no second list here to fall out of step.
    """
    return tuple(cutter.SOURCE_SUFFIXES)


def discovery_text(count: int, root: str, recursive: bool, rejected: int = 0) -> str:
    """The read-only count shown before a batch starts. Reads nothing but the numbers."""
    if not count:
        return (f"No supported audio or video files found under:\n{root}\n\n"
                f"Supported: {', '.join(supported_suffixes())}."
                + ("" if recursive else "\nSubfolders were not included - turn on "
                                        "'Include subfolders' if the recordings are nested."))
    lines = [f"{count} file(s) ready to process under:", root,
             f"Subfolders: {'included' if recursive else 'not included'}"]
    if rejected:
        lines.append(f"{rejected} other file(s) were skipped as unsupported or unreadable.")
    lines.extend([
        "",
        "A video with no audio track is counted here and skipped during the batch - whether a file "
        "has audio is only knowable by probing it, which this count deliberately does not do.",
        "Nothing has been read or written yet - this is only a file count.",
    ])
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------------
# Final report
# ---------------------------------------------------------------------------------------------

def summary_text(items: Sequence[BatchItem], discovered: int, settings: BatchSettings,
                 batch_directory: str, elapsed_seconds: float, cancelled: bool,
                 input_root: str = "", max_listed: int = 40, *,
                 fatal_error: str = "", manifest_error: str = "",
                 storage_full: bool = False, storage_detail: str = "") -> str:
    """The end-of-batch report. Honest after failure, after a full drive and after cancellation.

    It never calls a partial source complete, never presents unattempted sources as clean, never
    describes a skipped silent video as a failure, and never claims the record was saved -- the
    caller measures that write and passes the result in, so the claim **reports** rather than
    predicts. Every one of those four is a mistake the Raw Cutter's own report made at some point and
    had to be corrected; none of them is re-derived here.
    """
    totals = summarise(items, discovered)
    status = terminal_status(items, discovered, cancelled, fatal_error, storage_full=storage_full)
    headline, icon = {
        TERMINAL_FAILED: ("Batch stopped on an unexpected error", "❌"),
        TERMINAL_STORAGE_FULL: ("Batch stopped - the output drive is full", "🛑"),
        TERMINAL_CANCELLED: ("Batch cancelled", "⏹️"),
        TERMINAL_COMPLETED_WITH_FAILURES: ("Batch finished with failures", "⚠️"),
        TERMINAL_COMPLETED: ("Batch finished", "✅"),
    }[status]

    lines = [f"{icon} {headline}", ""]
    if status == TERMINAL_FAILED:
        lines.extend([
            f"The batch did not run to the end: {str(fatal_error).strip()}",
            "Everything below is what had already been done when it stopped. Clips that were "
            "written are still on disk, and your source files were not modified.",
            "",
        ])
    elif status == TERMINAL_STORAGE_FULL:
        # The three sentences the Raw Cutter's 2026-11-16 report was missing -- the cause is the
        # VOLUME and not the recordings, what was written is still there, and the retry goes
        # somewhere new. Nothing here is conditional on a count: a batch that stopped on its first
        # clip needs the same three facts as one that stopped on its thousandth.
        lines.extend([
            "The batch stopped scheduling work because the output drive ran out of space. This is "
            "not a problem with your source files, and nothing was deleted to make room.",
            "Clips that were already written are still on disk, and your source files were not "
            "modified. Sources after the one it stopped on were not attempted.",
            "Free some space, then start the batch again - it will write into a new output folder "
            "and will not touch this one.",
            "",
        ])
        detail = " ".join(str(storage_detail or "").split())
        if detail:
            lines.extend([detail, ""])
    lines.extend([
        f"Discovered       {totals.discovered} file(s)" + (f" under {input_root}"
                                                           if input_root else ""),
        f"Attempted        {totals.attempted}",
        f"Completed        {totals.completed}",
        f"No usable clips  {totals.no_clips}",
        f"Skipped          {totals.skipped}" + ("   (no audio stream)" if totals.skipped else ""),
        f"Failed / partial {totals.failed}"
        + (f"   (of which partial: {totals.partial})" if totals.partial else ""),
    ])
    if totals.cancelled:
        lines.append(f"Cancelled        {totals.cancelled} (mid-source; finished clips kept)")
    if totals.not_attempted:
        lines.append(f"Not attempted    {totals.not_attempted}")
    lines.extend([
        "",
        f"Clips exported   {totals.clips_written}"
        + (f" of {totals.clips_planned} planned" if totals.clips_planned else ""),
        f"Audio exported   {cutter.format_timecode(totals.exported_seconds)}"
        f"   ({_format_size(totals.bytes_written)})",
        f"Elapsed          {cutter.format_timecode(max(0.0, elapsed_seconds))}",
        "",
        f"Output folder:\n{batch_directory}" if batch_directory
        else "No output folder was created.",
        "",
        f"Settings: {settings.describe()}",
    ])

    # Reported separately from the outcome table, because a changed source is orthogonal to how its
    # cut went: it can be `completed` and still be worth telling the operator about.
    changed = [item for item in items if item.source_changed]
    if changed:
        lines.extend(["",
                      f"{len(changed)} source(s) changed on disk after the batch started. Their "
                      f"clips are of the file's CURRENT content, and the record stores the identity "
                      f"actually observed:"])
        for item in changed[:max_listed]:
            lines.append(f"  {item.basename}")
        if len(changed) > max_listed:
            lines.append(f"  ... and {len(changed) - max_listed} more")

    interesting = [item for item in items if item.outcome != OUTCOME_COMPLETED]
    if interesting:
        lines.extend(["", "Sources needing attention:"])
        for item in interesting[:max_listed]:
            detail = f" - {item.error}" if item.error else ""
            written = (f" [{item.clips_written}/{item.clips_planned} clips kept]"
                       if item.clips_written else "")
            lines.append(f"  {item.basename}: {item.label}{written}{detail}")
        if len(interesting) > max_listed:
            lines.append(f"  ... and {len(interesting) - max_listed} more "
                         f"(the manifest lists every source)")

    lines.append("")
    # Report the write, never predict it. A batch that exported clips is NOT failed because its
    # bookkeeping file could not be saved -- so a manifest failure is a warning that names the clips
    # as still good, and never changes a single source outcome.
    if not batch_directory:
        pass
    elif manifest_error:
        lines.extend([
            f"⚠️ The per-source record could NOT be saved: {manifest_error}",
            f"The clips counted above were still exported and are on disk. Only "
            f"{MANIFEST_FILENAME} is missing.",
        ])
    else:
        lines.append(f"A full per-source record was written to {MANIFEST_FILENAME} in the "
                     f"output folder.")
    lines.append("Your source files were not modified. This splits on silence only - it does not "
                 "detect words or sentences, and it cannot tell speech from music.")
    # A storage stop suppresses the settings advice, and that is a correctness fix rather than
    # tidiness: a batch stopped by a full drive can easily end with sources reporting no usable
    # clips, which is exactly this condition -- and telling the operator to lower their threshold
    # would send them to change a setting that had nothing to do with it.
    if not cancelled and not storage_full and totals.no_clips and not totals.clips_written:
        lines.append("Nothing qualified at these settings. Try a lower (more negative) silence "
                     "threshold, a longer minimum silence, or a shorter minimum clip length.")
    return "\n".join(lines)


def _format_size(total_bytes: Any) -> str:
    """Decimal byte sizes, so the number matches what Windows Explorer shows for the same folder.

    Local rather than imported: `raw_cutter.format_size` is the sibling of this, and importing it
    would make this module depend on the whole video cutter for one string. It is three lines.
    """
    try:
        value = float(total_bytes or 0)
    except (TypeError, ValueError):
        return "0 B"
    if value < 0:
        value = 0.0
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1000 or unit == "TB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1000.0
    return f"{value:.1f} TB"


# ---------------------------------------------------------------------------------------------
# Manifest
# ---------------------------------------------------------------------------------------------

def manifest_payload(items: Sequence[BatchItem], discovered: int, settings: BatchSettings,
                     batch_directory: str, input_root: str, started_at: str, finished_at: str,
                     elapsed_seconds: float, cancelled: bool, *,
                     fatal_error: str = "", storage_full: bool = False,
                     in_progress: bool = False) -> dict:
    """The machine-readable record, as a plain dict of primitives.

    A dict rather than serialised text so this module needs no ``json`` import and the adapter owns
    the write. **One record per DISCOVERED source, including the ones never attempted** -- a manifest
    that silently omitted them would read as a complete run.

    What each source row carries is the accepted scope's own list: *source identity* (path, size,
    mtime_ns, duration, codec, sample rate, channels), *the effective settings* (one block for the
    whole batch, because there is one set), *planned and published clip counts*, *the actual output
    path*, *segment information* and *the outcome*.

    ``in_progress`` is what makes a bounded checkpoint safe to publish:

    * ``"complete"`` is a top-level boolean -- ``False`` for a checkpoint, ``True`` for a final write
      -- so "did this run finish?" has one field to answer it rather than needing a reader to
      interpret a status vocabulary; and
    * ``terminal_status`` becomes :data:`TERMINAL_IN_PROGRESS`, which is **not** one of the five
      terminal classes, so a reader that switches on that field cannot land on a finished-looking
      branch either.

    A checkpoint also **never claims a terminal cause**: ``cancelled``, ``fatal_error`` and
    ``storage_full`` are forced empty on that path, because a run that is still going has not been
    cancelled, has not crashed and has not yet met a full volume -- and carrying a caller's in-flight
    flags into a partial record is how a checkpoint would begin asserting an outcome it cannot know.
    """
    totals = summarise(items, discovered)
    running = bool(in_progress)
    return {
        "schema": MANIFEST_SCHEMA,
        # The one field a reader needs for "is this a finished run?".
        "complete": not running,
        "cancelled": False if running else bool(cancelled),
        "terminal_status": (TERMINAL_IN_PROGRESS if running else terminal_status(
            items, discovered, cancelled, fatal_error, storage_full=storage_full)),
        "fatal_error": "" if running else str(fatal_error or ""),
        # Recorded beside the terminal class so a reader can tell a batch stopped by a full volume
        # from one that merely had failures, without string-matching a headline.
        "output_storage_full": False if running else bool(storage_full),
        "started_at": str(started_at),
        "finished_at": str(finished_at),
        "elapsed_seconds": round(max(0.0, float(elapsed_seconds)), 3),
        "input_root": str(input_root),
        "recursive": bool(settings.recursive),
        "output_directory": str(batch_directory),
        # ONE settings block for the whole batch, because there is one set of settings. The shape is
        # deliberately the single cut's own `settings` dict plus the two encoding parameters, so a
        # reader that already understands `audio_manifest.json` understands this too.
        "settings": dict(settings.as_settings()),
        "encoding": dict(settings.encoding()),
        # The scope asks for ONE result per source from its FIRST audio stream. Recorded as a fact
        # rather than left to be inferred from the absence of a per-track dimension, so a reader
        # never has to wonder whether a track was dropped.
        "audio_stream": "a:0",
        "totals": {
            "discovered": totals.discovered,
            "attempted": totals.attempted,
            "completed": totals.completed,
            "no_usable_clips": totals.no_clips,
            "skipped": totals.skipped,
            "failed_or_partial": totals.failed,
            "partial": totals.partial,
            "cancelled": totals.cancelled,
            "not_attempted": totals.not_attempted,
            "clips_written": totals.clips_written,
            "clips_planned": totals.clips_planned,
            "exported_seconds": totals.exported_seconds,
            "bytes_written": totals.bytes_written,
            "silences_found": totals.silences_found,
        },
        "sources": [
            {
                "index": item.index,
                "source": item.source_path,
                "source_identity": {
                    "size": int(item.source_size),
                    "mtime_ns": int(item.source_mtime_ns),
                    # Whether this differed from the identity frozen at discovery. Recorded as a
                    # field rather than left to a reader comparing two numbers they do not have.
                    "changed_since_discovery": bool(item.source_changed),
                },
                "source_audio": {
                    "duration": round(float(item.source_duration), 6),
                    "codec": item.source_codec,
                    "sample_rate": int(item.source_sample_rate),
                    "channels": int(item.source_channels),
                },
                "relative_output": item.relative_output,
                "output_directory": item.output_directory,
                "outcome": item.outcome,
                "silences_found": int(item.silences_found),
                "clips_planned": item.clips_planned,
                "clips_written": item.clips_written,
                "exported_seconds": round(float(item.exported_seconds), 3),
                "bytes_written": int(item.bytes_written),
                "seconds": round(float(item.seconds), 3),
                "error": item.error,
                "segments": [dict(row) for row in (item.segments or ())],
            }
            for item in items
        ],
    }


__all__ = [
    "BATCH_DIRECTORY_PREFIX",
    "CHECKPOINT_MAX_WRITES",
    "MANIFEST_CHECKPOINT_FILENAME",
    "MANIFEST_FILENAME",
    "MANIFEST_SCHEMA",
    "OUTCOMES",
    "OUTCOME_CANCELLED",
    "OUTCOME_COMPLETED",
    "OUTCOME_DETECT_FAILED",
    "OUTCOME_EXPORT_FAILED",
    "OUTCOME_LABELS",
    "OUTCOME_NOT_ATTEMPTED",
    "OUTCOME_NO_AUDIO",
    "OUTCOME_NO_CLIPS",
    "OUTCOME_PARTIAL",
    "OUTCOME_STORAGE_FULL",
    "OUTCOME_UNEXPECTED_ERROR",
    "OUTCOME_UNREADABLE",
    "PHASES",
    "PHASE_DETECT",
    "PHASE_EXPORT",
    "PHASE_MANIFEST",
    "PHASE_PLAN",
    "PHASE_PROBE",
    "TERMINAL_CANCELLED",
    "TERMINAL_COMPLETED",
    "TERMINAL_COMPLETED_WITH_FAILURES",
    "TERMINAL_FAILED",
    "TERMINAL_IN_PROGRESS",
    "TERMINAL_STATUSES",
    "TERMINAL_STORAGE_FULL",
    "BatchError",
    "BatchItem",
    "BatchSettings",
    "BatchTotals",
    "batch_directory_name",
    "checkpoint_every",
    "detection_failed",
    "discovery_text",
    "estimate_output_bytes",
    "manifest_payload",
    "output_root_conflict",
    "plan_item_directories",
    "progress_text",
    "safe_component",
    "should_checkpoint",
    "summarise",
    "summary_text",
    "supported_suffixes",
    "terminal_status",
]
