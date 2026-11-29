"""R15-B: the Audio Cutter Folder Batch's live activity read-out.

[FORK] Digital-Union. A folder batch can run for many minutes with nothing on screen moving between
sources, and a status textbox that has not changed is indistinguishable from a frozen application.
The Raw Cutter answered that with :mod:`raw_cutter_activity`, Prepare & Verify with
:mod:`prep_activity`, and the Render tab with :mod:`render_activity`. This module is the same answer
for the audio batch, and -- exactly as :mod:`render_activity` did -- it **reuses those contracts
rather than inventing a fourth**:

* the **elapsed formatter** is imported, not redefined. There is one ``format_elapsed`` in this
  codebase and two other activity modules already import that same one;
* the **two timers** are :class:`raw_cutter_activity.ActivityClock`, imported unchanged -- including
  its rule that the phase timer resets only on a real phase change, and its ``key`` parameter, which
  is what makes a per-source phase key answer *"how long has THIS source been cutting"* rather than
  running across the whole batch;
* the **tones** are the same four, so the application does not teach an operator a fourth colour
  language;
* the **browser timer contract** (``data-running``, ``data-job-token``, ``data-job-ms``,
  ``data-phase-token``, ``data-phase-ms`` and the ``.bs-cut-*-elapsed`` child classes) is the Raw
  Cutter's, unchanged, so ``gui.CUT_ACTIVITY_JS`` ticks this panel after a **one-token** broadening
  of its selector and **no new installer, timer, coordinator, worker or endpoint**.

What this module is
-------------------
Pure policy and formatting, stdlib-only, importing no upstream runtime (CLAUDE.md's hard rule for
``beatsync_fork``) -- so every honesty rule below is testable on a bare interpreter.

What this module is deliberately NOT
------------------------------------
* **Not a clock.** It reads no time source at all. Every elapsed figure is a reading the caller took
  from ``time.perf_counter()``.
* **Not a progress estimator.** No ETA, no rate, no throughput, no sources-per-second and no
  predicted finish. Segment lengths vary, a silent two-hour interview and a dense two-minute one cost
  wildly different amounts per source, and a guessed time would be a lie told with a straight face.
  A test pins that no arithmetic in here divides by an elapsed figure.
* **Not a second set of counts.** Every number it prints was folded by
  :func:`audio_batch.summarise` and handed over. There is no second counter authority.
* **Not a coordinator.** It starts nothing, owns no thread, process, queue or lock, and it is never
  an authorization boundary: it can word a panel and do nothing else.

The honesty rules, which are the whole point
--------------------------------------------
* **A percentage requires two measured integers.** :func:`completed_percent` answers ``None`` unless
  both the completed count and the discovered total are real non-negative ``int`` s with
  ``total > 0`` and ``done <= total``. ``bool`` is rejected first because it subclasses ``int``.
  ``None`` renders as an absent percentage, never as ``0 %`` -- which would be a measurement nobody
  took and reads as "stalled".
* **An uncounted operation is INDETERMINATE, and says so.** Silence detection is one opaque FFmpeg
  pass over a whole file; it has no clip counter, and inventing one would be the decoration this
  panel exists to replace. The clip row is **absent** rather than ``0 / 0``.
* **Elapsed time is not evidence of progress**, so the panel reports the two clocks and makes no
  claim about whether a long silent phase has failed.
* **A terminal panel freezes.** ``running`` is false for every terminal status, which is what tells
  the browser timer to write the server's frozen figure and stop advancing it.
"""

from __future__ import annotations

import html as _html
from dataclasses import dataclass
from typing import Any, Dict, Optional

from beatsync_fork import audio_batch as _batch
# Imported, never redefined: one elapsed formatter in this codebase, and the two timers plus their
# phase-reset rule. `ActivityClock` is deliberately reused rather than subclassed -- it is already
# pure, already takes its readings from the caller, and already derives a deterministic token from
# the start reading, which is what lets the browser anchor an interval that survives a re-render.
from beatsync_fork.raw_cutter_activity import ActivityClock, format_elapsed

# ---------------------------------------------------------------------------------------------
# Status vocabulary
# ---------------------------------------------------------------------------------------------
# Seven, and the split matters: `CANCELLING` is a RUNNING state -- the operator has pressed Cancel
# and the batch is finishing the step it is in -- while `CANCELLED` is terminal. The Raw Cutter's
# panel has no running cancellation state, which is why it renders `STATUS_STOPPING` in the past
# tense on terminal frames only; the accepted R15-B scope asks for a visible Cancelling state, so
# the two are separate tokens here.

STATUS_RUNNING = "running"
STATUS_CANCELLING = "cancelling"
STATUS_COMPLETED = "completed"
STATUS_PARTIAL = "partial"
STATUS_FAILED = "failed"
STATUS_CANCELLED = "cancelled"
#: A batch refused before it started. **Not a cancellation**, and deliberately not spelled as one --
#: the operator did not stop anything, so neither does this panel.
STATUS_NOT_RUN = "not_run"

#: The states during which the browser keeps advancing the clocks.
ACTIVE_STATUSES = (STATUS_RUNNING, STATUS_CANCELLING)
#: The states on which both timers freeze.
TERMINAL_STATUSES = (STATUS_COMPLETED, STATUS_PARTIAL, STATUS_FAILED, STATUS_CANCELLED,
                     STATUS_NOT_RUN)
PANEL_STATUSES = ACTIVE_STATUSES + TERMINAL_STATUSES

#: What the operator reads. Past tense for every terminal state, present participle for the two
#: running ones, because a panel that says "Stopping" after the job is over is describing a wind-down
#: that already finished.
STATUS_LABELS: Dict[str, str] = {
    STATUS_RUNNING: "Running",
    STATUS_CANCELLING: "Cancelling",
    STATUS_COMPLETED: "Completed",
    STATUS_PARTIAL: "Partially completed",
    STATUS_FAILED: "Failed",
    STATUS_CANCELLED: "Cancelled",
    STATUS_NOT_RUN: "Did not run",
}

#: The same four tones `raw_cutter_activity`, `prep_activity` and `render_activity` already use, with
#: the same hex values -- re-declared here rather than imported because the sibling's map is private,
#: and pinned equal to it by test so the four panels cannot drift into four colour languages. Colour
#: is never the only signal: every state is also readable as text in `STATUS_LABELS` and as the
#: `data-status` attribute.
STATUS_COLOURS: Dict[str, str] = {
    STATUS_RUNNING: "#2ea043",        # green -- genuinely running
    STATUS_CANCELLING: "#d29922",     # amber -- stopping, not yet stopped
    STATUS_COMPLETED: "#2ea043",      # green -- a terminal success
    STATUS_PARTIAL: "#d29922",        # amber -- finished, but not everything worked
    STATUS_FAILED: "#f85149",         # red   -- a terminal failure
    STATUS_CANCELLED: "#d29922",      # amber -- stopped on request
    STATUS_NOT_RUN: "#8b949e",        # grey  -- known to be not applicable, which is not a fault
}

_NEUTRAL = "#8b949e"

# ---------------------------------------------------------------------------------------------
# Phase vocabulary
# ---------------------------------------------------------------------------------------------
# The batch's REAL operations and nothing else: a phase that names work the tool does not do would
# be exactly the decoration this panel exists to replace.

#: Before the first source is opened. The only moment the batch has no position at all.
PHASE_DISCOVERING = "Discovering files"
#: Probe, silence detection and planning collapse into ONE analysis phase on purpose -- they are one
#: operation from the operator's side, the progress line beneath already distinguishes them, and
#: collapsing them is what stops the phase timer restarting three times per source.
PHASE_ANALYZING_SOURCE = "Analyzing current source"
PHASE_CUTTING_SOURCE = "Cutting current source"
PHASE_WRITING_MANIFEST = "Writing batch record"

#: Terminal.
PHASE_COMPLETED = "Completed"
PHASE_PARTIAL = "Partially completed"
PHASE_CANCELLED = "Cancelled"
PHASE_FAILED = "Failed"
PHASE_NOT_RUN = "Did not run"

#: The batch publishes its own phase keys; this is the one place they become English.
BATCH_PHASE_LABELS: Dict[str, str] = {
    _batch.PHASE_PROBE: PHASE_ANALYZING_SOURCE,
    _batch.PHASE_DETECT: PHASE_ANALYZING_SOURCE,
    _batch.PHASE_PLAN: PHASE_ANALYZING_SOURCE,
    _batch.PHASE_EXPORT: PHASE_CUTTING_SOURCE,
    _batch.PHASE_MANIFEST: PHASE_WRITING_MANIFEST,
}

#: Whether an FFmpeg-family child is genuinely running during each phase. Stated from what the batch
#: actually does -- the probe runs FFprobe, detection and extraction run FFmpeg, planning is pure
#: arithmetic and the record is a JSON write -- rather than inferred from "a job is running", which
#: would report Active for work that is entirely in Python.
BATCH_FFMPEG_ACTIVE: Dict[str, bool] = {
    _batch.PHASE_PROBE: True,
    _batch.PHASE_DETECT: True,
    _batch.PHASE_PLAN: False,
    _batch.PHASE_EXPORT: True,
    _batch.PHASE_MANIFEST: False,
}

#: Which phases have **no measurable sub-progress at all**. Silence detection is one opaque FFmpeg
#: pass over the whole file: FFmpeg reports nothing this tool can turn into a fraction, so the panel
#: says *working, amount unknown* instead of inventing one. Exporting does have a measurable counter
#: -- published clips over planned clips -- which is why it is absent from this set.
INDETERMINATE_PHASES = frozenset({_batch.PHASE_PROBE, _batch.PHASE_DETECT, _batch.PHASE_PLAN,
                                  _batch.PHASE_MANIFEST})

#: Qwen has no part in the Audio Cutter at all. Saying so plainly is the honest answer; a red
#: "Offline" would report a component this workflow never asks for as a fault.
QWEN_TEXT = "Not used in the Audio Cutter"

#: The audio encoder is decided per batch by the format selector, so unlike the video cutter there is
#: no GPU encoder to name and nothing to be unavailable. The row is simply the format.
GPU_TEXT = "Not used - audio encoding is CPU only"

#: The class the panel carries, and the token `gui.CUT_ACTIVITY_JS`'s selector was broadened by.
#: Deliberately its own class rather than `bs-cut-activity`: that one is the Raw Cutter's, two suites
#: assert the render panel does not carry it, and a shared class would make these panels
#: indistinguishable to any future selector that needs to tell them apart.
PANEL_CLASS = "bs-audio-activity"


def batch_phase_label(phase: Optional[str]) -> str:
    """The English for a published batch phase.

    An absent or unrecognised phase is the discovery/startup frame -- the one moment the batch
    legitimately has no source to be working on.
    """
    return BATCH_PHASE_LABELS.get(str(phase or ""), PHASE_DISCOVERING)


def batch_ffmpeg_active(phase: Optional[str]) -> bool:
    """An unpublished or absent phase answers ``False``: before the first source is opened nothing
    has been started, and claiming Active there would be a guess."""
    return BATCH_FFMPEG_ACTIVE.get(str(phase or ""), False)


def phase_is_indeterminate(phase: Optional[str]) -> bool:
    """Does this phase genuinely have no measurable sub-progress? Unknown phases answer ``True``.

    That direction is deliberate: an unrecognised phase is one whose progress this module cannot
    vouch for, and the safe answer to "can I show a fraction?" is no.
    """
    key = str(phase or "")
    return key not in BATCH_FFMPEG_ACTIVE or key in INDETERMINATE_PHASES


def _usable_count(value: Any) -> Optional[int]:
    """A real non-negative ``int``, or ``None``.

    ``bool`` is rejected **first**, because ``bool`` subclasses ``int`` and ``True`` would otherwise
    render as the count ``1``. A float is rejected too: ``3.0 completed`` makes an operator distrust
    the whole line, and rounding it would report a number nobody measured.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if value >= 0 else None


def completed_percent(done: Any, total: Any) -> Optional[float]:
    """The completed-source percentage, or ``None`` when it was not measured.

    Both figures must be real non-negative ``int`` s, ``total`` must be positive, and ``done`` may
    not exceed it -- a count larger than the list it is counted against is a bug, and rendering it as
    ``140 %`` would present one. ``None`` means *the panel shows no percentage*, which is different
    from and strictly more honest than ``0 %``.

    This is the **only** route to any percentage in this module, and a test pins that ``* 100`` occurs
    exactly once in it.
    """
    numerator = _usable_count(done)
    denominator = _usable_count(total)
    if numerator is None or denominator is None or denominator <= 0:
        return None
    if numerator > denominator:
        return None
    return (numerator / denominator) * 100.0


@dataclass(frozen=True)
class AudioBatchActivityState:
    """One rendering of the panel: what is happening, for how long, on what, and with what result.

    Frozen, and every field is something the caller actually knew. Anything it did not know is
    ``None`` -- which is **not** the same as zero and renders as an absent row rather than as a
    confident ``0``.
    """

    status: str
    phase: str
    job_token: str
    phase_token: str
    job_ms: int
    phase_ms: int
    running: bool = True
    #: The current source, and where it sits in the frozen list.
    source: str = ""
    position: Optional[int] = None
    position_total: Optional[int] = None
    #: Measured clip progress for the current source, where a counter exists at all.
    clip_done: Optional[int] = None
    clip_total: Optional[int] = None
    #: Whether the phase has no measurable sub-progress. Published as `data-indeterminate` so a test
    #: never has to infer it from the absence of a row.
    indeterminate: bool = False
    #: The batch-wide folded counts. All optional, all from `audio_batch.summarise`.
    completed: Optional[int] = None
    skipped: Optional[int] = None
    failed: Optional[int] = None
    no_clips: Optional[int] = None
    clips_published: Optional[int] = None
    #: Whether an FFmpeg-family child is running right now. ``None`` is *unknown*, never *idle*.
    ffmpeg: Optional[bool] = None
    #: The output format, as the row that replaces the video panel's encoder row.
    encoding: str = ""
    #: One short line beneath the rows. Never composed here from a template with a number in it --
    #: the caller passes exactly what it wants said.
    detail: str = ""

    @property
    def status_label(self) -> str:
        return STATUS_LABELS.get(self.status, str(self.status).title())

    @property
    def status_colour(self) -> str:
        return STATUS_COLOURS.get(self.status, _NEUTRAL)

    @property
    def completed_percent(self) -> Optional[float]:
        return completed_percent(self.completed, self.position_total)


def _row(label: str, value: str, *, colour: str = "", value_class: str = "",
         dot: str = "") -> str:
    """One ``label: value`` line. Everything is escaped; nothing here trusts a filename."""
    swatch = ("<span style=\"display:inline-block;width:7px;height:7px;border-radius:50%%;"
              "background:%s;margin-right:6px;vertical-align:middle;\"></span>" % dot) if dot \
        else ""
    style = "font-variant-numeric:tabular-nums;" + (("color:%s;" % colour) if colour else "")
    cls = (" class=\"%s\"" % value_class) if value_class else ""
    return ("<div style=\"display:flex;gap:8px;justify-content:space-between;\">"
            "<span style=\"opacity:.6;\">%s</span>"
            "<span%s style=\"%s\">%s%s</span></div>"
            % (_html.escape(label), cls, style, swatch, _html.escape(value)))


def _one_line(text: Any) -> str:
    """Collapse whitespace, so a multi-line FFmpeg fragment cannot break the grid."""
    return " ".join(str(text or "").split())


def activity_html(state: AudioBatchActivityState) -> str:
    """The compact panel, as an HTML fragment for the bottom of the batch progress panel.

    The ``data-*`` attributes are the stable contract, and they are **the Raw Cutter's**:
    ``data-running``, ``data-job-token``, ``data-job-ms``, ``data-phase-token``, ``data-phase-ms``,
    ``data-phase`` and ``data-status``, plus the ``.bs-cut-job-elapsed`` / ``.bs-cut-phase-elapsed``
    child classes the browser interval writes into. Reusing them is what makes this panel tick with
    no new installer; ``data-indeterminate`` and ``data-completed-pct`` are the two additions, and
    both are read by tests rather than by the browser.

    The elapsed figures are also written as **text**, server-side. That is deliberate: with the
    client-side interval blocked or not yet installed, the panel is still correct as of the moment it
    was emitted rather than empty. The interval only ever overwrites a *running* panel.
    """
    rows = [_row("Status", state.status_label, colour=state.status_colour,
                 dot=state.status_colour),
            _row("Current phase", state.phase),
            _row("Elapsed", format_elapsed(state.job_ms), value_class="bs-cut-job-elapsed"),
            _row("Phase elapsed", format_elapsed(state.phase_ms),
                 value_class="bs-cut-phase-elapsed")]

    position = _usable_count(state.position)
    total = _usable_count(state.position_total)
    if position and total:
        rows.append(_row("Source", "%d / %d" % (position, total)))
    if state.source:
        rows.append(_row("File", _one_line(state.source)))

    # The completed-source count and its percentage. Both halves are measured, and the percentage is
    # omitted rather than guessed when either half is not -- which is why this is one row with an
    # optional tail rather than two rows that could disagree.
    completed = _usable_count(state.completed)
    if completed is not None and total:
        percent = completed_percent(completed, total)
        tail = "" if percent is None else "   (%.0f%%)" % percent
        rows.append(_row("Completed", "%d / %d%s" % (completed, total, tail)))
    elif completed is not None:
        rows.append(_row("Completed", "%d" % completed))

    for label, value in (("Skipped", state.skipped), ("No usable clips", state.no_clips),
                         ("Failed", state.failed)):
        count = _usable_count(value)
        if count is not None:
            rows.append(_row(label, "%d" % count))

    published = _usable_count(state.clips_published)
    if published is not None:
        rows.append(_row("Clips published", "%d" % published))

    # Measured clip progress for the current source, WHERE ONE EXISTS. Absent -- not `0 / 0` -- for
    # every phase that has no counter, which is what `indeterminate` records.
    clip_done = _usable_count(state.clip_done)
    clip_total = _usable_count(state.clip_total)
    if clip_done is not None and clip_total:
        rows.append(_row("Clip", "%d / %d" % (clip_done, clip_total)))
    elif state.indeterminate and state.running:
        rows.append(_row("Clip", "not counted in this phase", colour=_NEUTRAL))

    if state.ffmpeg is not None:
        rows.append(_row("FFmpeg", "Active" if state.ffmpeg else "Idle",
                         dot=STATUS_COLOURS[STATUS_RUNNING] if state.ffmpeg else _NEUTRAL))
    if state.encoding:
        rows.append(_row("Output", _one_line(state.encoding)))
    rows.append(_row("Qwen", QWEN_TEXT, colour=_NEUTRAL))
    rows.append(_row("GPU usage", GPU_TEXT, colour=_NEUTRAL))

    detail = _one_line(state.detail)
    if detail:
        rows.append("<div style=\"opacity:.7;margin-top:4px;\">%s</div>"
                    % _html.escape(detail))

    percent = state.completed_percent
    return (
        "<div class=\"%s\" data-running=\"%s\" data-job-token=\"%s\" data-job-ms=\"%d\" "
        "data-phase-token=\"%s\" data-phase-ms=\"%d\" data-phase=\"%s\" data-status=\"%s\" "
        "data-indeterminate=\"%s\" data-completed-pct=\"%s\" data-ffmpeg=\"%s\" "
        "style=\"margin-top:10px;padding-top:8px;border-top:1px solid rgba(255,255,255,.10);"
        "font-size:.85em;display:grid;gap:3px;\">"
        "<div style=\"opacity:.55;letter-spacing:.04em;text-transform:uppercase;"
        "font-size:.9em;margin-bottom:2px;\">Activity &amp; Performance</div>"
        "%s</div>"
        % (PANEL_CLASS,
           "1" if state.running else "0",
           _html.escape(state.job_token, quote=True),
           state.job_ms,
           _html.escape(state.phase_token, quote=True),
           state.phase_ms,
           _html.escape(state.phase, quote=True),
           _html.escape(state.status, quote=True),
           "1" if state.indeterminate else "0",
           "" if percent is None else "%.0f" % percent,
           "unknown" if state.ffmpeg is None else ("active" if state.ffmpeg else "idle"),
           "".join(rows)))


#: The fields a `Cancelling` frame must REUSE from the running job rather than recompute, and the
#: two it must replace. `status` and `running` are the two it replaces; everything else -- above all
#: `job_token` and `job_ms` -- is carried over, because the browser anchors its interval on the
#: token and a fresh one would reset the clock to zero and make a stop look like a job that had just
#: started.
_CARRIED_FIELDS = ("phase", "job_token", "phase_token", "job_ms", "phase_ms", "source",
                   "position", "position_total", "clip_done", "clip_total", "indeterminate",
                   "completed", "skipped", "failed", "no_clips", "clips_published",
                   "ffmpeg", "encoding", "detail")


def panel_facts(state: AudioBatchActivityState) -> dict:
    """The plain primitives of ``state``, minus ``status`` and ``running``.

    What a caller stores so that a later event -- in practice the Cancel button -- can publish a
    frame carrying this job's **own** tokens and elapsed figures. Deliberately a dict of primitives
    rather than the record itself: nothing live, nothing shared, and it round-trips straight back
    into the constructor.
    """
    return {name: getattr(state, name) for name in _CARRIED_FIELDS}


def snapshot(clock: ActivityClock, now: float, *, status: str = STATUS_RUNNING,
             running: bool = True, phase: str = "", **facts) -> AudioBatchActivityState:
    """Freeze one reading of ``clock`` into a state record. Reads no clock of its own.

    The tokens come from :class:`ActivityClock` unchanged, which is the whole reuse: a re-emitted
    panel carrying the *same* token corrects the browser's display without restarting its interval,
    which is precisely what a Gradio re-render must not do.
    """
    base = clock.snapshot(now, running=running, phase=phase or clock.phase)
    return AudioBatchActivityState(
        status=status,
        phase=base.phase,
        job_token=base.job_token,
        phase_token=base.phase_token,
        job_ms=base.job_ms,
        phase_ms=base.phase_ms,
        running=running,
        **facts)


__all__ = [
    "ACTIVE_STATUSES",
    "BATCH_FFMPEG_ACTIVE",
    "BATCH_PHASE_LABELS",
    "GPU_TEXT",
    "INDETERMINATE_PHASES",
    "PANEL_CLASS",
    "PANEL_STATUSES",
    "PHASE_ANALYZING_SOURCE",
    "PHASE_CANCELLED",
    "PHASE_COMPLETED",
    "PHASE_CUTTING_SOURCE",
    "PHASE_DISCOVERING",
    "PHASE_FAILED",
    "PHASE_NOT_RUN",
    "PHASE_PARTIAL",
    "PHASE_WRITING_MANIFEST",
    "QWEN_TEXT",
    "STATUS_CANCELLED",
    "STATUS_CANCELLING",
    "STATUS_COLOURS",
    "STATUS_COMPLETED",
    "STATUS_FAILED",
    "STATUS_LABELS",
    "STATUS_NOT_RUN",
    "STATUS_PARTIAL",
    "STATUS_RUNNING",
    "TERMINAL_STATUSES",
    "ActivityClock",
    "AudioBatchActivityState",
    "activity_html",
    "batch_ffmpeg_active",
    "batch_phase_label",
    "completed_percent",
    "format_elapsed",
    "panel_facts",
    "phase_is_indeterminate",
    "snapshot",
]
