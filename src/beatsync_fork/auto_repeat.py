#!/usr/bin/env python3
"""[FORK] Digital-Union (Auto Repeat to Fit Voice Layers V1): R7.3's fourth overflow mode.

The owner's request is one sentence: *if my voice clips do not fit, play the music again until
they do.* R7.3 defined the mode and deliberately did not offer it, because the mechanism it needs
(R10 Repeat Music) did not exist yet; R10 then shipped and
``.claude/rules/music-repeat.md`` recorded what was still missing — **not** the repeat mechanism
but this resolver:

    choose the SMALLEST repeat count in 1..30 for which every selected voice clip has a
    valid FULL-LENGTH placement, decided by ACTUAL PLACEMENT FEASIBILITY.

===============================================================================
Why summing durations is the wrong instrument, and this module refuses to do it
===============================================================================

"Total voice seconds + gaps <= music seconds" is arithmetic that answers a different question. The
real planner places a clip only on a **beat**, only after the **start delay**, only past the
**minimum gap** after the previous *placed* clip, and — when *Avoid drops* is on — only where the
clip's **whole interval** touches no ``drop``/``finale`` section. A 20 s clip can be unplaceable in
a 10-minute song whose every drop-free stretch is 18 s long, at any repeat count, and that is a
fact no duration sum can see. ``.claude/rules/audio-mixdown.md`` records it as the correction R7.3
itself made; this module's whole job is to not un-make it.

So the feasibility oracle is ``audio_mix.plan_voice_placements`` — **the shipped planner, called
unmodified** — and nothing else. The planner is *injected* (see :func:`resolve`) so a test can
observe the calls, and the default is the real function, so there is exactly one placement
algorithm in the application and this module is not a second one.

===============================================================================
``strict`` IS the feasibility question
===============================================================================

That identity is worth stating because it is why no new planner branch was needed. Under
``strict`` the planner returns a plan **only** when every clip got a whole legal placement, and
returns a :class:`audio_mix.PlacementFailure` the moment one does not. So:

    feasible(k)  <=>  plan(geometry(k), voices, config with voice_overflow='strict') is a plan

``audio_mix.py`` is therefore **not modified by this feature at all**, which is what keeps Strict,
Skip and Trim byte-for-byte the behaviour they shipped with, and keeps
``tests/test_audio_mix.py`` / ``tests/test_audio_overflow.py`` valid as independent regression
controls. The returned plan is still checked for skips and trims before it is believed — a plan
that somehow came back with either is *not* a feasible answer, and reading it as one is exactly
how "the arithmetic said it fits" would creep back in.

===============================================================================
Ascending, one count at a time, with no cleverness
===============================================================================

Candidates are tried **1, 2, 3, ... max** and the first feasible one wins. There is deliberately
no bisection and no early abandonment:

* **feasibility is not known to be monotonic for this planner.** Repeating the music tiles the
  sections, so it also tiles the *avoided* spans; a longer timeline does not necessarily contain a
  longer legal stretch. Nothing in R7.3 or R10 proves "feasible at k implies feasible at k+1", so
  a binary search would be reading a property nobody measured.
* **the answer must be the smallest count**, and only an exhaustive ascending scan can say that.
  :attr:`Resolution.attempts` records every count that was tried and why each failed, which is what
  makes the minimality claim checkable rather than asserted.

Cost is bounded and small: this is pure arithmetic over the analysis that already exists. Stages
1-5 run **once**, before any of this; no candidate count decodes, probes, renders or analyses
anything, and only the chosen count ever becomes a physical audio master.

===============================================================================
What licenses trying another count, and what does not
===============================================================================

**Only an ordinary placement-overflow result.** A ``PlacementFailure`` means *this length does not
fit*, which is precisely the question being asked, so the scan continues. Everything else keeps its
real classification and leaves this module untouched:

* an exception from the planner — a cancellation, a bad config, a programming error — is **never
  caught here**. There is no ``try`` around the planner call, so nothing can be re-typed into "try
  the next count";
* a return value that is neither a plan nor a failure raises :class:`AutoRepeatError`, because
  "I do not understand this answer" must not read as "that count did not fit".

===============================================================================
Not this module's business
===============================================================================

It decides a **number**. It does not decode, probe, concatenate, render, write, measure a disk, read
a clock or mint anything random, and it holds no path, handle, lifecycle or Gradio object. The
physical master is ``music_repeater``'s; the timeline extension is ``music_repeat``'s arithmetic,
reused rather than restated; the capacity policy is ``music_playlist``'s one calculator, called with
this feature's own peak shape and prose.

Nothing here can reach Stage-5 cache identity, a Qwen request, the prompt or a persisted record —
for R10's structural reason and not merely by policy: the resolved count does not exist as a value
anywhere in the render body until after Stage 5 has returned. ``CACHE_CONTRACT_VERSION`` and
``ANALYSIS_VERSION`` are untouched and no cache payload gained a field.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from beatsync_fork.audio_mix import (
    AudioMixPlan,
    OVERFLOW_STRICT,
    PlacementFailure,
    format_clock,
    plan_voice_placements,
    project_beat_times,
    project_sections,
)
# [FORK] Auto Repeat to Fit R2 / F1: the shared capacity vocabulary, now in `audio_master` --
# moved there, not copied, so this is still the one calculator. See that module's docstring.
from beatsync_fork.audio_master import (
    CapacityWording,
    capacity_verdict,
    repeat_stage_requirement,
    stage_wording,
)
from beatsync_fork.music_repeat import (
    MAX_REPEAT,
    MIN_REPEAT,
    extend_sections,
    extend_times,
    normalize_repeat,
    total_seconds,
)

#: [FORK] The fourth value of R7.3's ``When voice clips do not fit`` control.
#:
#: It deliberately lives **here** and not in :data:`audio_mix.OVERFLOW_POLICIES`, because it is not
#: a placement policy: it says nothing about what the planner may do to a clip that does not fit.
#: It is a statement about the **length of the music**, which puts it beside ``repeat_music`` rather
#: than beside ``skip`` and ``trim``. Two consequences, both wanted:
#:
#: * ``audio_mix.plan_voice_placements`` gained no branch and reads no new value, so Strict / Skip /
#:   Trim are structurally what they were;
#: * ``audio_mix.normalize_overflow_policy`` does not recognise this string, and its documented rule
#:   for anything unrecognised is **fall back to ``strict``** — the conservative direction. So even
#:   a mis-wired call that handed the raw widget value straight to ``AudioMixConfig`` resolves to
#:   the refusing policy, never to one that may drop or shorten speech. :func:`placement_policy`
#:   makes that mapping explicit at the call site rather than relying on it by accident.
OVERFLOW_AUTO_REPEAT = "auto_repeat"

#: The operator-readable name, for report lines. The GUI owns its own label (``ui_content.py``)
#: because that one carries emoji; this is the plain-text one a report needs.
OVERFLOW_AUTO_REPEAT_NAME = "Repeat Music to Fit"

#: The search range. Taken from R10 rather than restated: the ceiling the operator can reach with
#: the manual slider is the ceiling automatic mode may choose from, and two copies of a limit are
#: two limits waiting to disagree.
MIN_SEARCH_REPEAT = MIN_REPEAT
MAX_SEARCH_REPEAT = MAX_REPEAT

#: The bus key carrying what this render actually resolved. Diagnostics and reporting only: nothing
#: in Stage 4, Stage 5, Stage 6 or any cache reads it. One reader (:func:`summary_line`) for one
#: key, exactly as ``music_repeat.BUS_KEY`` and ``music_playlist.BUS_KEY`` are.
BUS_KEY = "auto_repeat"

#: How a capacity refusal on **this** path names what is being repeated, and what the artifacts
#: are. The arithmetic is ``music_playlist``'s one calculator; only the prose is ours.
#:
#: The remedies deliberately do **not** read "lower the repeat count": in automatic mode the
#: operator did not choose it, so telling them to lower it is advice they cannot act on. What they
#: can change is the voice selection, the placement settings, or the mode itself.
#:
#: ``{repeat}`` and ``{cycle}`` are the only fields substituted.
_AUTO_FORMAT_SUBJECT = "Repeat Music to Fit chose {repeat}x of a {cycle} soundtrack, and that"
_AUTO_FORMAT_REMEDY = ("At this length only {fits}x or less can be written, and fewer repetitions "
                       "would not have fitted the voice clips. Use fewer or shorter clips, a "
                       "shorter soundtrack, or one of the other When voice clips do not fit modes.")
_AUTO_SPACE_SUBJECT = "Repeat Music to Fit at {repeat}x"
_AUTO_SPACE_REMEDY = ("Free some space, use fewer or shorter voice clips, or choose one of the "
                      "other When voice clips do not fit modes.")

AUTO_REPEAT_WORDING = CapacityWording(
    format_subject=_AUTO_FORMAT_SUBJECT,
    format_remedy=_AUTO_FORMAT_REMEDY,
    space_subject=_AUTO_SPACE_SUBJECT,
    space_artifacts="the repeated master and the mixed voice master both exist at once",
    space_remedy=_AUTO_SPACE_REMEDY,
)

#: [FORK] Auto Repeat to Fit R2 / F1: there is deliberately no second, playlist-flavoured wording
#: any more. V1 had one, naming the joined soundtrack master among the artifacts — but the figure
#: :func:`capacity_for` now checks is the **requirement**, and the joined master is already on disk
#: by then, so naming it would describe bytes the verdict did not count. The playlist's own write
#: has its own gate, with its own prose, at ``music_playlist_builder.playlist_repeat_capacity``.


class AutoRepeatError(Exception):
    """The resolver was given something it cannot interpret.

    Deliberately **not** an ``audio_mixdown.AudioMixError`` and not a ``MusicRepeatError``: it is
    neither a statement about the operator's voice files nor one about a generated audio artifact,
    and the existing handlers in the render body must keep meaning exactly what they mean today.
    It is raised only for a planner answer this module does not recognise — never for "that count
    did not fit", which is an ordinary result and the whole point of the search.
    """


class AutoRepeatInfeasible(Exception):
    """No count in the permitted range makes the selection placeable.

    A *refusal*, carried as an exception so the render body cannot continue past it by accident.
    It carries the whole :class:`Resolution`, so the message, the per-count reasons and the
    read-out all come from the one record rather than being recomposed at the call site.
    """

    def __init__(self, resolution: "Resolution") -> None:
        super().__init__(resolution.refusal_message())
        self.resolution = resolution


# ---------------------------------------------------------------------------
# the control
# ---------------------------------------------------------------------------


def is_auto(value: Any) -> bool:
    """True only when the operator genuinely declared automatic mode.

    Exact match on the internal name, like every other control in this feature family: the radio
    stores the internal value precisely so no display prose is ever parsed back into a mode.
    Anything else — including ``None``, a stale widget value or a direct API call — is **not**
    automatic, which is the conservative direction: the three shipped policies are what an operator
    who never touched this control already has.
    """
    return isinstance(value, str) and value == OVERFLOW_AUTO_REPEAT


def placement_policy(value: Any) -> str:
    """The policy the **planner** should be given for this widget value.

    Automatic mode resolves to :data:`audio_mix.OVERFLOW_STRICT`, and that is the heart of the
    feature rather than an implementation detail: the count is chosen so that everything fits, so
    the final plan must *refuse* if anything does not. Silently skipping or trimming after the
    search had claimed a fit would make the whole resolution a lie — and the task's own rule is
    that automatic mode must never fall back to Skip or Trim.

    Any other value is returned unchanged for ``AudioMixConfig`` to normalise, so the three shipped
    policies take a byte-identical path through this function.
    """
    return OVERFLOW_STRICT if is_auto(value) else value


# ---------------------------------------------------------------------------
# geometry: exactly what the final mix will consume
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Geometry:
    """The placement inputs one candidate repeat count presents to the planner.

    ``legacy`` is load-bearing and is not a label. At 1x the render body does **not** call
    ``extend_beat_info`` — every statement R10 adds sits behind ``music_repeat > 1`` — so the music
    duration is ``beat_info['audio_duration']`` and the sections are Stage 3's own, un-re-stamped.
    At 2x and above they are the extended ones, stamped against the **measured** cycle. Probing 1x
    with extended geometry would therefore ask about a render that does not exist: the last section
    would be closed onto the cycle grid and the duration would be the measured cycle rather than
    the analysis window's own length.
    """

    repeat: int
    music_duration: float
    beat_times: tuple
    sections: tuple
    legacy: bool


def geometry_for(repeat: Any, *, base_duration: Any, base_times: Any,
                 base_sections: Any, cycle_seconds: Any) -> Geometry:
    """The exact geometry a render at ``repeat`` would place voice against.

    Built from :mod:`music_repeat`'s own arithmetic — ``extend_times`` / ``extend_sections`` /
    ``total_seconds``, called unmodified — so the resolver and the render cannot drift apart: the
    render extends the bus with those same three functions against that same measured cycle.

    ``base_sections`` is Stage 3's raw section *mappings* (``beat_info['sections']``), not an
    already-projected tuple, because ``extend_sections`` works on mappings. The projection to
    :class:`audio_mix.MusicSection` happens here, once, exactly as the render body does it.

    **Both projections are the planner's own**, and that is not tidiness. ``build_mixed_master``
    applies ``project_beat_times`` to whatever it is handed — which *sorts*, and drops non-finite
    and negative values — and ``gui.py`` applies ``project_sections`` before the call. Projecting
    here with the same two functions is what makes "the resolver asked about exactly the inputs the
    final mix will consume" an identity rather than a close approximation.
    """
    count = normalize_repeat(repeat)
    if count <= MIN_REPEAT:
        # The legacy 1x geometry, deliberately: the render body's own `music_repeat > 1` guard
        # means `extend_beat_info` is never called at 1x, so the music duration is
        # `beat_info['audio_duration']` and the sections are Stage 3's own, un-re-stamped. Probing
        # 1x with extended geometry would close the last section onto the measured cycle grid and
        # substitute the measured cycle for the analysis window's length -- asking about a render
        # that does not exist.
        return Geometry(
            repeat=count,
            music_duration=_usable_duration(base_duration),
            beat_times=project_beat_times(base_times),
            sections=project_sections(base_sections),
            legacy=True,
        )
    return Geometry(
        repeat=count,
        music_duration=total_seconds(count, cycle_seconds),
        beat_times=project_beat_times(extend_times(base_times, count, cycle_seconds)),
        sections=project_sections(extend_sections(base_sections, count, cycle_seconds)),
        legacy=False,
    )


def _usable_duration(value: Any) -> float:
    """A finite positive duration, or ``0.0``. Total: a render must not raise on a read-out value."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    if number != number or number in (float("inf"), float("-inf")) or number <= 0.0:
        return 0.0
    return number


# ---------------------------------------------------------------------------
# the records
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Attempt:
    """One candidate repeat count, and what the real planner said about it.

    ``reason`` is the planner's **own** sentence for an infeasible count, never a recomposed one,
    so the report cannot describe a refusal differently from the subsystem that produced it.
    """

    repeat: int
    feasible: bool
    music_duration: float
    placed: int
    supplied: int
    reason: str = ""


@dataclass(frozen=True)
class Resolution:
    """What automatic mode resolved, and the evidence for it.

    ``repeat`` is ``0`` when nothing in range was feasible — deliberately not ``1``, which would be
    a renderable count and could be mistaken for a decision. :attr:`ok` is the one thing callers
    branch on.
    """

    repeat: int
    attempts: tuple
    supplied: int
    base_seconds: float
    effective_seconds: float
    cycle_seconds: float
    max_repeat: int
    consulted_planner: bool = True

    @property
    def ok(self) -> bool:
        return self.repeat >= MIN_SEARCH_REPEAT

    @property
    def placed(self) -> int:
        """Clips placed in full by the winning attempt. ``0`` when nothing was feasible."""
        for attempt in self.attempts:
            if attempt.feasible:
                return attempt.placed
        return 0

    @property
    def extended(self) -> bool:
        """True only when a repeated master is actually needed."""
        return self.ok and self.repeat > MIN_SEARCH_REPEAT

    def refusal_message(self) -> str:
        """Why no count worked, and what the operator can actually do about it.

        Three actionable suggestions, in the order they are worth trying, plus the planner's own
        reason for the **last** count tried — the longest timeline, so it is the most informative
        one. There is deliberately no suggestion to switch to Skip or Trim phrased as a fallback:
        they are offered as *other modes the operator may choose*, never as something this mode
        does on their behalf.
        """
        if self.ok:
            return ""
        tail = self.attempts[-1].reason if self.attempts else ""
        detail = f" The longest timeline tried still reported: {tail}." if tail else ""
        return (
            f"Repeat Music to Fit could not place all {self.supplied} voice clip"
            f"{'' if self.supplied == 1 else 's'} at any repeat count from "
            f"{MIN_SEARCH_REPEAT}x to {self.max_repeat}x "
            f"({format_clock(self.base_seconds)} up to "
            f"{format_clock(total_seconds(self.max_repeat, self.cycle_seconds) or 0.0)}). "
            f"Nothing was rendered.{detail} "
            f"Try shorter voice clips, a smaller Minimum Gap or Voice Start Delay, or turning "
            f"Avoid drops off; or choose one of the other When voice clips do not fit modes if "
            f"you are willing to have clips skipped or shortened."
        )

    def summary_line(self) -> str:
        """One line for the success panel.

        ``''`` when nothing was resolved, and also ``''`` when no voice clips were supplied —
        there is nothing for an *automatic* mode to report about a selection that is empty, and a
        "0 of 0 placed in full" line on the success panel would be a read-out of something the
        operator never asked for. That is the same rule the bus reader :func:`summary_line`
        applies, deliberately, so the record and the panel cannot disagree.
        """
        if not self.ok or self.supplied <= 0:
            return ""
        return (f"🧩 REPEAT TO FIT: {self.repeat}x chosen · "
                f"{format_clock(self.base_seconds)} -> {format_clock(self.effective_seconds)} · "
                f"{self.placed} of {self.supplied} voice clip"
                f"{'' if self.supplied == 1 else 's'} placed in full")

    def report_lines(self) -> tuple:
        """The read-out block, prefixed to the Voice placement report.

        Every fact the feature is required to report, and nothing it cannot vouch for: the chosen
        count, the base and effective soundtrack lengths, the supply and the number placed in full.
        The counts-tried line exists so the **minimality** claim is visible to the operator rather
        than merely true — "chose 3x" means nothing without "1x and 2x were tried and did not fit".
        """
        head = [
            f"When voice does not fit: {OVERFLOW_AUTO_REPEAT_NAME} (automatic, up to "
            f"{self.max_repeat}x)",
        ]
        if not self.ok:
            head.append(f"Resolved: NOTHING FITS — refused after trying "
                        f"{len(self.attempts)} repeat count"
                        f"{'' if len(self.attempts) == 1 else 's'}")
            return tuple(head)
        head.extend([
            f"Automatically selected repeat count: {self.repeat}x",
            f"Base soundtrack: {format_clock(self.base_seconds)}",
            f"Effective soundtrack: {format_clock(self.effective_seconds)}",
            f"Voice clips: {self.supplied} supplied, {self.placed} placed in full "
            f"(0 trimmed, 0 skipped — automatic mode places every clip or refuses)",
        ])
        if not self.consulted_planner:
            head.append("No voice clips were supplied, so the music was not extended.")
        elif self.repeat > MIN_SEARCH_REPEAT:
            tried = ", ".join(f"{a.repeat}x" for a in self.attempts if not a.feasible)
            head.append(f"Smaller counts tried and refused by the placement planner: {tried}")
        else:
            head.append("Every clip fits at 1x, so the music was not repeated.")
        return tuple(head)

    def bus_record(self) -> dict:
        """The diagnostics record this feature leaves on the bus. Reporting only."""
        return {
            "repeat": int(self.repeat),
            "supplied": int(self.supplied),
            "placed": int(self.placed),
            "base_seconds": float(self.base_seconds),
            "effective_seconds": float(self.effective_seconds),
            "cycle_seconds": float(self.cycle_seconds),
            "max_repeat": int(self.max_repeat),
            "counts_tried": int(len(self.attempts)),
        }


# ---------------------------------------------------------------------------
# the search
# ---------------------------------------------------------------------------


def resolve(voices: Sequence, config: Any, *, base_duration: Any, base_times: Any,
            base_sections: Any, cycle_seconds: Any,
            max_repeat: Any = MAX_SEARCH_REPEAT,
            plan: Any = None, cancel_check: Any = None,
            on_attempt: Any = None) -> Resolution:
    """The smallest repeat count in ``1..max_repeat`` that places every clip in full.

    Raises :class:`AutoRepeatInfeasible` when there is no such count — a refusal rather than a
    quiet degradation, because the alternative is a render that dropped the operator's speech after
    being told not to.

    ``plan`` is the feasibility oracle and defaults to the real
    :func:`audio_mix.plan_voice_placements`. Injecting it is what lets a test *observe* the search
    (how many counts were tried, with what geometry) without the module ever growing a second
    placement algorithm.

    ``cancel_check`` is a **zero-argument callable**, never a ``RenderLifecycle`` — this module must
    not learn that one exists, for the same reason ``qwen_progress.stream_worker_process`` takes a
    predicate. It is called once before each candidate and whatever it raises propagates
    **unchanged**, so a cancellation stays a cancellation and is never re-typed into "that count
    did not fit".

    ``on_attempt`` receives each :class:`Attempt` as it completes, for the progress read-out. It is
    measured activity — a count that was tried — and deliberately **not** a percentage or an ETA:
    the number of counts that will be tried is not known until one of them fits.
    """
    probe = plan if plan is not None else plan_voice_placements
    limit = normalize_repeat(max_repeat)
    ordered = tuple(voices or ())
    base = _usable_duration(base_duration)
    cycle = _usable_duration(cycle_seconds)

    # No voice clips: automatic mode must not extend the music, and the planner is not consulted at
    # all. The scan below would answer 1x anyway (an empty selection has no clip to fail on), but
    # returning here makes "no voice, no extension, no placement question asked" structural rather
    # than a consequence of how an empty loop happens to behave.
    if not ordered:
        return Resolution(
            repeat=MIN_SEARCH_REPEAT, attempts=(), supplied=0,
            base_seconds=base, effective_seconds=base, cycle_seconds=cycle,
            max_repeat=limit, consulted_planner=False,
        )

    # The probe config is the operator's own placement settings with the policy forced to `strict`.
    # `dataclasses.replace` rather than a fresh construction, so every other field -- including any
    # field a future milestone appends -- is carried over rather than silently defaulted.
    probe_config = dataclasses.replace(config, voice_overflow=OVERFLOW_STRICT)

    attempts: list = []
    for count in range(MIN_SEARCH_REPEAT, limit + 1):
        if cancel_check is not None:
            cancel_check()
        geometry = geometry_for(
            count, base_duration=base, base_times=base_times,
            base_sections=base_sections, cycle_seconds=cycle)
        # Deliberately NO `try` around this call. An exception from the planner -- a cancellation
        # raised through an injected oracle, a malformed config, a programming error -- keeps its
        # own classification and leaves this function untouched. Only an ordinary overflow RESULT
        # licenses trying another count.
        outcome = probe(geometry.music_duration, geometry.beat_times,
                        geometry.sections, ordered, probe_config)
        attempt = _read_outcome(outcome, count, geometry, len(ordered))
        attempts.append(attempt)
        if on_attempt is not None:
            on_attempt(attempt)
        if attempt.feasible:
            return Resolution(
                repeat=count, attempts=tuple(attempts), supplied=len(ordered),
                base_seconds=base, effective_seconds=geometry.music_duration,
                cycle_seconds=cycle, max_repeat=limit,
            )

    raise AutoRepeatInfeasible(Resolution(
        repeat=0, attempts=tuple(attempts), supplied=len(ordered),
        base_seconds=base, effective_seconds=0.0, cycle_seconds=cycle, max_repeat=limit,
    ))


def confirm(voices: Sequence, config: Any, *, music_duration: Any, beat_times: Any,
            sections: Any, repeat: Any, plan: Any = None) -> Attempt:
    """Re-ask the feasibility question against the **final** bus, after the timeline was extended.

    :func:`resolve` works from the measured cycle and ``music_repeat``'s own extension arithmetic,
    so by construction it asks about the geometry the render will use. This confirms it from the
    other direction: the values handed in here are read straight off the finished ``beat_info`` —
    the duration the extension actually stamped, the beat array it actually produced, the sections
    it actually re-indexed — rather than re-derived from the cycle.

    Why bother, when ``build_mixed_master`` already refuses an infeasible plan under ``strict``?
    Because *refusing* is not the same as refusing **well**. Without this, a disagreement between
    the resolver's geometry and the extension's would surface minutes later as a bare
    ``AudioMixPlanError`` naming one clip, after Stage 6 had been entered — and it would read as a
    voice problem rather than as what it is. This turns it into one truthful sentence, before any
    extraction, and it is the step that makes "no render is ever published from a mismatched final
    voice plan" something checked rather than argued.

    Nothing is re-derived and no geometry is built: ``music_duration``, ``beat_times`` and
    ``sections`` are the caller's, projected with the planner's own two projections exactly as the
    mixdown projects them.
    """
    probe = plan if plan is not None else plan_voice_placements
    ordered = tuple(voices or ())
    count = normalize_repeat(repeat)
    geometry = Geometry(
        repeat=count,
        music_duration=_usable_duration(music_duration),
        beat_times=project_beat_times(beat_times),
        sections=project_sections(sections),
        legacy=count <= MIN_REPEAT,
    )
    if not ordered:
        return Attempt(repeat=count, feasible=True,
                       music_duration=geometry.music_duration, placed=0, supplied=0)
    probe_config = dataclasses.replace(config, voice_overflow=OVERFLOW_STRICT)
    outcome = probe(geometry.music_duration, geometry.beat_times,
                    geometry.sections, ordered, probe_config)
    return _read_outcome(outcome, count, geometry, len(ordered))


def mismatch_message(resolution: Resolution, attempt: Attempt) -> str:
    """The sentence a failed :func:`confirm` produces. Names both geometries, blames neither file."""
    return (
        f"Repeat Music to Fit resolved {resolution.repeat}x against a measured "
        f"{format_clock(resolution.cycle_seconds)} cycle, but the extended timeline it produced "
        f"({format_clock(attempt.music_duration)}) does not place all {attempt.supplied} voice "
        f"clip{'' if attempt.supplied == 1 else 's'} in full: {attempt.reason}. Nothing was "
        f"rendered, because a render published from a voice plan that no longer fits would be "
        f"missing speech the resolution had already promised."
    )


def _read_outcome(outcome: Any, count: int, geometry: Geometry, supplied: int) -> Attempt:
    """Interpret one planner answer. Raises on an answer this module does not recognise.

    The ``skipped``/``trimmed`` check is not defensive noise. ``strict`` cannot produce either, so
    if one ever appeared it would mean the planner's contract had changed underneath this
    feature — and reading such a plan as "it fits" is precisely the "the arithmetic said it fits"
    error this module exists to prevent. A plan that dropped or shortened a clip is **not** a
    feasible answer, at any count.
    """
    if isinstance(outcome, PlacementFailure):
        return Attempt(repeat=count, feasible=False,
                       music_duration=geometry.music_duration, placed=0,
                       supplied=supplied, reason=str(outcome.reason))
    if isinstance(outcome, AudioMixPlan):
        if outcome.skipped or outcome.trimmed_count:
            return Attempt(
                repeat=count, feasible=False, music_duration=geometry.music_duration,
                placed=outcome.whole_count, supplied=supplied,
                reason=(f"{outcome.skipped_count} clip(s) skipped and "
                        f"{outcome.trimmed_count} trimmed, so not every clip plays in full"))
        if outcome.whole_count != supplied:
            return Attempt(
                repeat=count, feasible=False, music_duration=geometry.music_duration,
                placed=outcome.whole_count, supplied=supplied,
                reason=(f"only {outcome.whole_count} of {supplied} clip(s) were placed"))
        return Attempt(repeat=count, feasible=True,
                       music_duration=geometry.music_duration,
                       placed=outcome.whole_count, supplied=supplied)
    raise AutoRepeatError(
        f"The voice placement planner answered with {type(outcome).__name__}, which Repeat Music "
        f"to Fit cannot interpret as either a plan or a placement failure.")


# ---------------------------------------------------------------------------
# capacity: one calculator, this feature's own peak shape and prose
# ---------------------------------------------------------------------------


def capacity_for(resolution: Resolution, *, free_bytes: Any = None,
                 min_free_bytes: int = 0,
                 ceiling_bytes: Any = None):
    """The capacity verdict for the **resolved** count. Refuses; never promises.

    Delegates the whole calculation to ``music_playlist.capacity_verdict`` — there is one capacity
    calculator in this application and this is not a second one — and supplies only two things of
    its own:

    * **the peak shape.** Automatic mode always has voice clips, so a mixed master the same length
      as the repeated one is always built, and it coexists with the repeated master it is mixed
      from. That moment is ``2N x cycle`` (plus the playlist master, where there is one), which is
      larger than the concatenate moment's ``N + 1`` for every ``N >= 2``. Counting only the
      concatenate moment is how a check passes and the write then fails.
    * **the prose**, so the refusal names *Repeat Music to Fit* and suggests fewer or shorter voice
      clips rather than a shorter playlist.

    [FORK] Auto Repeat to Fit R2 / F1 removed the ``playlist`` parameter V1 had. It had become
    genuinely vestigial: once the figure is the requirement rather than the occupancy it no longer
    counts the joined playlist master — that artifact is already on disk — so a sentence naming it
    would be describing bytes this verdict did not count. The two wordings' remaining fields were
    already identical, which left the flag changing nothing at all. A playlist render still gets
    playlist-named prose where it is true: at ``playlist_repeat_capacity``, the gate for the
    playlist's own write.

    ``guaranteed=True``: the cycle this is computed from is the **measured** duration of the
    decoded cycle, taken before any count was chosen. Nothing here is a reservation — free space is
    one instant on a volume any other process may fill a moment later.

    [FORK] Auto Repeat to Fit R2 / F1 + F2. Two corrections:

    * **1x is no longer an unconditional pass.** V1 returned a passing verdict for it on the
      grounds that no repeated master is built — true, and beside the point, because by the time
      this is asked automatic mode has *already* decoded a cycle and will still mix a full-length
      voice master. The requirement at 1x is that mixed master, and it is now checked. (The
      mixdown's own boundary rechecks it immediately before writing, which is where a figure
      measured here stops being current.)
    * **the figure is the requirement, not the occupancy.** V1 passed
      ``repeat_render_peak_bytes``, which counts the decoded cycle and the playlist master —
      both of which are already on disk at this moment and therefore already absent from the free
      space this is compared against. Counting them was a double-count that made the gate refuse
      renders that would have fitted. ``playlist`` consequently no longer changes the arithmetic at
      all; it still selects the prose.
    """
    requirement = repeat_stage_requirement(
        resolution.cycle_seconds, resolution.repeat, cycle_written=True, mixed_master=True)
    kwargs = {} if ceiling_bytes is None else {"ceiling_bytes": ceiling_bytes}
    return capacity_verdict(
        resolution.cycle_seconds, resolution.repeat,
        free_bytes=free_bytes, guaranteed=True,
        min_free_bytes=min_free_bytes, peak_bytes=requirement.bytes_needed,
        wording=stage_wording(AUTO_REPEAT_WORDING, requirement),
        **kwargs)


# ---------------------------------------------------------------------------
# the pre-render read-out
# ---------------------------------------------------------------------------


def estimate_markdown() -> str:
    """What the Render tab shows in place of the ``03:30 x 5 = 17:30`` estimate.

    It takes **no arguments**, and that is the entire point rather than an omission: in automatic
    mode there is no number to show yet. The count is decided from the actual beat grid and the
    actual sections, which do not exist until the analysis has run, so every figure that *could* be
    composed here would be invented — and a confident wrong duration is worse than no duration.
    ``music_repeat.estimate_markdown`` already applies that rule to an unreadable music file; this
    is the same rule for a length that has not been decided.

    What it does say is what the operator can actually rely on: that the count is automatic, that
    it is the smallest one that works, the ceiling, and that nothing is dropped or shortened.
    """
    return (
        f"**Repeat Music: automatic.** The smallest number of repetitions from "
        f"{MIN_SEARCH_REPEAT}x to {MAX_SEARCH_REPEAT}x that lets **every** voice clip play in "
        f"full is chosen when you render — so there is no estimate to show yet.  \n"
        f"Nothing is skipped or shortened: if no repeat count up to {MAX_SEARCH_REPEAT}x fits, "
        f"the render is refused and says why."
    )


# ---------------------------------------------------------------------------
# the one bus reader
# ---------------------------------------------------------------------------


def bus_record(beat_info: Any) -> Mapping | None:
    """The diagnostics record this feature left on the bus, or ``None``.

    One reader for one key, exactly as ``music_repeat.bus_record`` is the one reader of
    ``"music_repeat"``, so the resolution's facts cannot fork into two independently-parsed views.
    """
    if not isinstance(beat_info, Mapping):
        return None
    record = beat_info.get(BUS_KEY)
    return record if isinstance(record, Mapping) else None


def summary_line(beat_info: Any) -> str:
    """``🧩 REPEAT TO FIT: 3x chosen · …`` for the success panel, or ``''``.

    Reads the bus record and formats it; it never recomputes, re-measures or re-derives anything,
    so the panel can never become a second authority on what the render actually did.
    """
    record = bus_record(beat_info)
    if record is None:
        return ""
    repeat = normalize_repeat(record.get("repeat"))
    supplied = record.get("supplied")
    if not isinstance(supplied, int) or isinstance(supplied, bool) or supplied <= 0:
        return ""
    placed = record.get("placed")
    placed = placed if isinstance(placed, int) and not isinstance(placed, bool) else 0
    base = _usable_duration(record.get("base_seconds"))
    effective = _usable_duration(record.get("effective_seconds"))
    return (f"🧩 REPEAT TO FIT: {repeat}x chosen · "
            f"{format_clock(base)} -> {format_clock(effective)} · "
            f"{placed} of {supplied} voice clip{'' if supplied == 1 else 's'} placed in full")


__all__ = [
    "AUTO_REPEAT_WORDING",
    "Attempt",
    "AutoRepeatError",
    "AutoRepeatInfeasible",
    "BUS_KEY",
    "Geometry",
    "MAX_SEARCH_REPEAT",
    "MIN_SEARCH_REPEAT",
    "OVERFLOW_AUTO_REPEAT",
    "OVERFLOW_AUTO_REPEAT_NAME",
    "Resolution",
    "bus_record",
    "capacity_for",
    "confirm",
    "estimate_markdown",
    "geometry_for",
    "is_auto",
    "mismatch_message",
    "placement_policy",
    "resolve",
    "summary_line",
]
