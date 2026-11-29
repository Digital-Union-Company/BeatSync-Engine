"""Auto Repeat to Fit Voice Layers V1 — R7.3's fourth overflow mode.

One sentence of product: *if my voice clips do not fit, play the music again until they do* —
choosing the **smallest** repeat count in 1..30 that places **every** clip in full, decided by
**actual placement feasibility** and never by summing durations.

The suite is organised around the claims that make that true rather than around the files:

1.  the control is a **repeat declaration, not a placement policy** — ``audio_mix.py`` is
    unmodified, its three policies are untouched, and the planner gained no branch;
2.  the search is **ascending, exhaustive and minimal**, driven by the real shipped planner;
3.  the geometry each candidate is probed with is **exactly** what the final mix will consume —
    including the deliberate 1x/legacy distinction;
4.  **duration arithmetic is not the oracle**: a selection whose total comfortably fits can still
    be refused at every count, and is;
5.  **only an ordinary overflow result** licenses trying another count — a cancellation, a bad
    config or an unrecognised answer all keep their own classification;
6.  the **capacity** gate is the existing one calculator, given this feature's own peak shape and
    prose, and it closes the pre-existing single-track exposure;
7.  **Strict / Skip / Trim and manual repeat are structurally unchanged** — every statement the
    feature adds to ``gui.py`` sits behind an auto-repeat guard, asserted over the real AST;
8.  the resolved count reaches **no** Stage-5 cache identity, Qwen request, creative recipe or
    source identity;
9.  the Variant Lab freezes the declaration once and resolves each candidate independently.

Loading techniques are the established ones: the pure fork modules import normally; ``gui.py`` and
``music_repeater.py`` are reached by AST inspection and by AST-extracting real bodies; and the real
``plan_voice_placements`` is the feasibility oracle throughout, never a stub, except where a stub
is the only way to *observe* that the oracle was called.
"""

from __future__ import annotations

import ast
import dataclasses
import os

import pytest

from beatsync_fork import audio_mix as fork_audio_mix
from beatsync_fork import auto_repeat as A
from beatsync_fork import music_playlist as fork_playlist
from beatsync_fork import music_repeat as fork_music_repeat

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SRC = os.path.join(_REPO_ROOT, "src")
_GUI = os.path.join(_SRC, "gui.py")
_REPEATER = os.path.join(_SRC, "music_repeater.py")
_AUDIO_MIX = os.path.join(_SRC, "beatsync_fork", "audio_mix.py")


def _tree(path: str) -> ast.Module:
    with open(path, "r", encoding="utf-8") as handle:
        return ast.parse(handle.read(), filename=path)


def _func(path: str, name: str) -> ast.FunctionDef:
    for node in ast.walk(_tree(path)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            return node
    raise AssertionError(f"{name} not found in {path}")


def _body(path: str, name: str) -> str:
    return "\n".join(ast.unparse(statement) for statement in _func(path, name).body)


_AUTO = os.path.join(_SRC, "beatsync_fork", "auto_repeat.py")


def _executable_source(path: str) -> str:
    """The module's code with every docstring removed.

    Needed because this module deliberately *names* in prose the things it must never *do* -- its
    own docstrings explain that it is not an ``AudioMixError``, that it mints nothing random, and
    that it never learns ``RenderLifecycle`` exists -- so a substring check over the raw file would
    be satisfied by the explanation itself. The same helper, for the same measured reason,
    ``test_music_repeat.py`` already carries.
    """
    tree = _tree(path)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = getattr(node, "body", None)
            if (body and isinstance(body[0], ast.Expr)
                    and isinstance(body[0].value, ast.Constant)
                    and isinstance(body[0].value.value, str)):
                node.body = body[1:] or [ast.Pass()]
    return ast.unparse(ast.fix_missing_locations(tree))


# ===========================================================================
# fixtures: a small, exactly-known musical geometry
# ===========================================================================
#
# One 30-second cycle, a beat on every whole second, and section layouts chosen so each claim has a
# control. Nothing here is random and nothing is probed: the planner is pure, so the whole search
# can be driven from arithmetic a reader can check by hand.


CYCLE = 30.0
BEATS = tuple(float(i) for i in range(31))

#: No avoided span at all, so the only bound is the music's own length.
OPEN_SECTIONS = ({"index": 0, "start": 0.0, "end": CYCLE, "type": "verse"},)

#: A drop at the very END of the cycle, so no drop-free stretch can ever span a cycle join. The
#: longest legal room is 17.0 s (11.0 -> 28.0), at EVERY repeat count. This is the fixture that
#: makes "feasibility is not a duration sum" demonstrable.
CLOSED_SECTIONS = (
    {"index": 0, "start": 0.0, "end": 9.0, "type": "verse"},
    {"index": 1, "start": 9.0, "end": 11.0, "type": "drop"},
    {"index": 2, "start": 11.0, "end": 28.0, "type": "verse"},
    {"index": 3, "start": 28.0, "end": CYCLE, "type": "drop"},
)


def voices(*durations: float) -> tuple:
    return tuple(fork_audio_mix.VoiceInput(index=i, path=f"{i + 1:02d}_clip.wav", duration=d)
                 for i, d in enumerate(durations))


def config(**overrides) -> fork_audio_mix.AudioMixConfig:
    base = dict(start_delay_seconds=0.0, min_gap_seconds=1.0, avoid_drops=True)
    base.update(overrides)
    return fork_audio_mix.AudioMixConfig(**base)


def resolve(selection, cfg=None, sections=OPEN_SECTIONS, **kwargs):
    return A.resolve(selection, cfg if cfg is not None else config(),
                     base_duration=CYCLE, base_times=BEATS,
                     base_sections=sections, cycle_seconds=CYCLE, **kwargs)


# ===========================================================================
# 1. A REPEAT DECLARATION, NOT A PLACEMENT POLICY
# ===========================================================================


def test_the_fourth_value_is_not_one_of_the_planners_three_policies():
    """The whole architectural choice, in one assertion.

    It says nothing about what may be done to a clip that does not fit — it says how long the music
    should become — so it belongs beside `repeat_music`, not beside `skip` and `trim`. Keeping it
    out of `OVERFLOW_POLICIES` is what leaves the planner's own policy set exactly the three it
    understands.
    """
    assert A.OVERFLOW_AUTO_REPEAT == "auto_repeat"
    assert A.OVERFLOW_AUTO_REPEAT not in fork_audio_mix.OVERFLOW_POLICIES
    assert fork_audio_mix.OVERFLOW_POLICIES == ("strict", "skip", "trim")
    assert fork_audio_mix.DEFAULT_OVERFLOW_POLICY == "strict"


def test_audio_mix_is_not_modified_by_this_feature_at_all():
    """`audio_mix.py` knows nothing about automatic mode, and that is what keeps Strict / Skip /
    Trim byte-for-byte the behaviour they shipped with — and `tests/test_audio_mix.py` and
    `tests/test_audio_overflow.py` valid as independent regression controls."""
    with open(_AUDIO_MIX, "r", encoding="utf-8") as handle:
        source = handle.read()
    for forbidden in ("auto_repeat", "AUTO_REPEAT", "music_repeat", "Repeat Music to Fit",
                      "MAX_SEARCH_REPEAT"):
        assert forbidden not in source, forbidden


def test_the_planner_gained_no_branch_and_reads_no_new_value():
    """`plan_voice_placements` still reads exactly the four config fields R7.3 left it reading, and
    still compares `policy` against exactly its own three names."""
    node = _func(_AUDIO_MIX, "plan_voice_placements")
    reads = {n.attr for n in ast.walk(node)
             if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)
             and n.value.id == "config"}
    assert reads == {"avoid_drops", "voice_overflow", "start_delay_seconds", "min_gap_seconds"}
    body = ast.unparse(node)
    assert "OVERFLOW_AUTO_REPEAT" not in body
    for name in ("OVERFLOW_STRICT", "OVERFLOW_TRIM"):
        assert name in body


@pytest.mark.parametrize("value,automatic", [
    ("auto_repeat", True),
    ("strict", False), ("skip", False), ("trim", False),
    # Anything else is NOT automatic. That is the conservative direction: an operator who never
    # touched this control keeps exactly the render they already had.
    ("", False), ("AUTO_REPEAT", False), ("  auto_repeat  ", False), (None, False),
    (True, False), (0, False), (1, False), ([], False), (object(), False),
])
def test_is_auto_only_answers_true_for_a_real_declaration(value, automatic):
    assert A.is_auto(value) is automatic


def test_automatic_mode_resolves_to_strict_for_the_planner():
    """The heart of the feature: the count is chosen so that everything fits, so the final plan must
    REFUSE if anything does not. Silently skipping or trimming after the search claimed a fit would
    make the whole resolution a lie."""
    assert A.placement_policy("auto_repeat") == fork_audio_mix.OVERFLOW_STRICT
    # every other value passes through untouched, for `AudioMixConfig` to normalise as it always has
    for value in ("strict", "skip", "trim", "nonsense", None, 7):
        assert A.placement_policy(value) is value


def test_even_a_mis_wired_raw_value_cannot_authorise_dropping_speech():
    """Defence in depth, and the reason the string lives outside `OVERFLOW_POLICIES`.

    If some future call site handed the raw widget value straight to `AudioMixConfig`, R7.3's own
    documented rule for an unrecognised policy — fall back to `strict` — still applies. The explicit
    `placement_policy` call at the render boundary is what makes that correct on purpose rather
    than correct by accident.
    """
    built = fork_audio_mix.AudioMixConfig(voice_overflow=A.OVERFLOW_AUTO_REPEAT)
    assert built.voice_overflow == fork_audio_mix.OVERFLOW_STRICT


def test_the_search_range_is_r10s_and_is_not_restated():
    """Two copies of a limit are two limits waiting to disagree."""
    assert A.MIN_SEARCH_REPEAT == fork_music_repeat.MIN_REPEAT == 1
    assert A.MAX_SEARCH_REPEAT == fork_music_repeat.MAX_REPEAT == 30


# ===========================================================================
# 2. THE SEARCH: ASCENDING, EXHAUSTIVE, MINIMAL
# ===========================================================================


def test_everything_fits_at_1x_and_the_music_is_not_repeated():
    """8 + 1 + 8 + 1 + 8 = 26 s inside a 30 s cycle."""
    result = resolve(voices(8.0, 8.0, 8.0))
    assert result.repeat == 1
    assert result.ok and not result.extended
    assert result.placed == 3 and result.supplied == 3
    assert [a.repeat for a in result.attempts] == [1]
    assert result.effective_seconds == CYCLE


def test_a_known_smallest_feasible_count_greater_than_one():
    """Seven 8-second clips with a 1 s gap need 62 s of room; 30 s is not enough and 60 s is not
    either, so the answer is 3x — and 1x and 2x are *recorded* as tried and refused, which is what
    makes the minimality claim checkable rather than asserted."""
    result = resolve(voices(*([8.0] * 7)))
    assert result.repeat == 3
    assert [a.repeat for a in result.attempts] == [1, 2, 3]
    assert [a.feasible for a in result.attempts] == [False, False, True]
    assert result.placed == 7 and result.supplied == 7
    assert result.effective_seconds == pytest.approx(90.0)


def test_the_counts_are_tried_in_strictly_ascending_order_with_no_gaps():
    """No bisection, no abandonment, no cleverness: feasibility is not known to be monotonic for
    this planner, so only an exhaustive ascending scan can say "smallest"."""
    seen: list = []

    def spy(duration, beats, sections, selection, cfg):
        seen.append(duration)
        return fork_audio_mix.plan_voice_placements(duration, beats, sections, selection, cfg)

    result = resolve(voices(*([8.0] * 7)), plan=spy)
    assert result.repeat == 3
    assert seen == [CYCLE, 2 * CYCLE, 3 * CYCLE]


def test_the_search_stops_at_the_first_feasible_count():
    """It must not keep going and it must not re-ask: the first fit IS the answer."""
    calls = {"n": 0}

    def spy(*args):
        calls["n"] += 1
        return fork_audio_mix.plan_voice_placements(*args)

    resolve(voices(8.0), plan=spy)
    assert calls["n"] == 1


def test_the_exact_30x_boundary_is_reachable_and_is_the_last_count_tried():
    """A selection that fits only at the very top of the range still resolves, at exactly 30x."""
    # Measured, not guessed: with 29 s clips and a 1 s gap on a 30 s cycle, clip k can only start
    # at beat 30*(k-1) -- it needs 29 s of room and the next legal beat is 1 s later -- and it must
    # end inside the music, so 30*(k-1) + 29 <= 30*N gives k <= N. THIRTY clips therefore need
    # exactly 30x, and twenty-nine of them fit at 29x, which is the control proving the boundary is
    # the clip count rather than the ceiling.
    result = resolve(voices(*([29.0] * 30)))
    assert result.repeat == 30
    assert [a.repeat for a in result.attempts] == list(range(1, 31))
    assert result.attempts[-1].feasible is True
    assert result.placed == 30
    assert resolve(voices(*([29.0] * 29))).repeat == 29


def test_no_feasible_placement_at_any_count_is_a_refusal_not_a_degradation():
    """It refuses. It does not fall back to Skip, it does not fall back to Trim, and it does not
    quietly render the clips that happen to fit."""
    with pytest.raises(A.AutoRepeatInfeasible) as caught:
        resolve(voices(20.0), sections=CLOSED_SECTIONS)
    result = caught.value.resolution
    assert result.repeat == 0
    assert result.ok is False
    assert len(result.attempts) == A.MAX_SEARCH_REPEAT
    assert all(not a.feasible for a in result.attempts)
    message = str(caught.value)
    assert "could not place all 1 voice clip" in message
    assert "1x to 30x" in message
    assert "Nothing was rendered" in message
    # actionable, and it NEVER suggests that this mode will drop or shorten anything
    for suggestion in ("shorter voice clips", "Minimum Gap", "Avoid drops"):
        assert suggestion in message, suggestion


def test_an_empty_voice_selection_does_not_extend_the_music_and_never_asks_the_planner():
    """"If there are no voice clips, automatic mode must not extend the music unnecessarily" —
    and the planner is not even consulted, which makes it structural rather than a consequence of
    how an empty loop happens to behave."""
    def forbidden(*args):
        raise AssertionError("the planner was consulted for an empty selection")

    for empty in ((), [], None):
        result = resolve(empty, plan=forbidden)
        assert result.repeat == 1
        assert result.attempts == ()
        assert result.consulted_planner is False
        assert result.supplied == 0
        # ...and there is nothing to put on the success panel
        assert result.summary_line() == ""


def test_a_clip_longer_than_one_cycle_is_placeable_once_the_music_repeats():
    """A 40 s clip has nowhere to go in 30 s of music and fits comfortably in 60 s. This is the
    plainest case of the feature doing its job."""
    result = resolve(voices(40.0))
    assert result.repeat == 2
    assert result.attempts[0].feasible is False


# ===========================================================================
# 3. THE GEOMETRY IS WHAT THE FINAL MIX WILL CONSUME
# ===========================================================================


def test_one_x_is_probed_with_the_LEGACY_geometry_not_the_extended_one():
    """The render body's own `music_repeat > 1` guard means `extend_beat_info` is never called at
    1x, so the music duration is `beat_info['audio_duration']` and the sections are Stage 3's own.

    Probing 1x with extended geometry would close the last section onto the measured cycle grid and
    substitute the measured cycle for the analysis window's length — asking about a render that does
    not exist. The two genuinely differ, which is what makes this worth pinning: here the analysis
    window is 29.5 s while the measured cycle is 30.0 s.
    """
    geometry = A.geometry_for(1, base_duration=29.5, base_times=BEATS,
                              base_sections=CLOSED_SECTIONS, cycle_seconds=CYCLE)
    assert geometry.legacy is True
    assert geometry.music_duration == 29.5
    assert geometry.sections[-1].end == CYCLE          # Stage 3's own value, un-re-stamped
    assert len(geometry.sections) == len(CLOSED_SECTIONS)

    extended = A.geometry_for(2, base_duration=29.5, base_times=BEATS,
                              base_sections=CLOSED_SECTIONS, cycle_seconds=CYCLE)
    assert extended.legacy is False
    assert extended.music_duration == pytest.approx(60.0)
    assert len(extended.sections) == 2 * len(CLOSED_SECTIONS)


def test_the_extended_geometry_is_r10s_own_arithmetic_rather_than_a_second_copy():
    """Equality against `music_repeat`'s own three functions, so the resolver and the render cannot
    drift apart: the render extends the bus with exactly these."""
    for count in (2, 3, 7, 30):
        geometry = A.geometry_for(count, base_duration=CYCLE, base_times=BEATS,
                                  base_sections=CLOSED_SECTIONS, cycle_seconds=CYCLE)
        assert geometry.music_duration == fork_music_repeat.total_seconds(count, CYCLE)
        assert geometry.beat_times == fork_audio_mix.project_beat_times(
            fork_music_repeat.extend_times(BEATS, count, CYCLE))
        assert geometry.sections == fork_audio_mix.project_sections(
            fork_music_repeat.extend_sections(CLOSED_SECTIONS, count, CYCLE))


def test_the_geometry_uses_the_planners_own_two_projections():
    """`build_mixed_master` applies `project_beat_times` to whatever it is handed — which SORTS, and
    drops non-finite and negative values — so projecting here with the same function is what makes
    "exactly the inputs the final mix will consume" an identity rather than an approximation."""
    scrambled = (5.0, 1.0, float("nan"), -2.0, 3.0, float("inf"))
    for count in (1, 4):
        geometry = A.geometry_for(count, base_duration=CYCLE, base_times=scrambled,
                                  base_sections=OPEN_SECTIONS, cycle_seconds=CYCLE)
        assert list(geometry.beat_times) == sorted(geometry.beat_times)
        assert all(t == t and t >= 0.0 for t in geometry.beat_times)


def test_confirm_re_asks_against_the_FINAL_bus_and_agrees():
    """The agreement check, from the other direction: values read off a finished extension rather
    than re-derived from the cycle."""
    result = resolve(voices(*([8.0] * 7)))
    assert result.repeat == 3
    selected, bus = fork_music_repeat.extend_beat_info(
        BEATS, {"times": BEATS, "sections": [dict(s) for s in OPEN_SECTIONS],
                "audio_duration": CYCLE},
        result.repeat, CYCLE)
    attempt = A.confirm(voices(*([8.0] * 7)), config(),
                        music_duration=bus["audio_duration"],
                        beat_times=bus["times"], sections=bus["sections"],
                        repeat=result.repeat)
    assert attempt.feasible is True
    assert attempt.repeat == 3
    assert attempt.placed == 7
    assert attempt.music_duration == pytest.approx(90.0)


def test_confirm_refuses_a_mismatched_final_plan_with_a_truthful_sentence():
    """If the extension ever produced geometry the resolution does not fit, the refusal must read as
    a geometry mismatch inside this feature — not as a problem with the operator's voice files."""
    result = resolve(voices(*([8.0] * 7)))
    attempt = A.confirm(voices(*([8.0] * 7)), config(),
                        music_duration=CYCLE,            # as though the extension had not happened
                        beat_times=BEATS, sections=OPEN_SECTIONS, repeat=result.repeat)
    assert attempt.feasible is False
    message = A.mismatch_message(result, attempt)
    assert "resolved 3x" in message
    assert "does not place all 7 voice clips in full" in message
    assert "Nothing was rendered" in message


def test_confirm_needs_no_planner_for_an_empty_selection():
    def forbidden(*args):
        raise AssertionError("the planner was consulted")

    attempt = A.confirm((), config(), music_duration=CYCLE, beat_times=BEATS,
                        sections=OPEN_SECTIONS, repeat=3, plan=forbidden)
    assert attempt.feasible is True and attempt.supplied == 0


# ===========================================================================
# 4. DURATION ARITHMETIC IS NOT THE ORACLE
# ===========================================================================


def test_a_selection_whose_total_fits_easily_can_still_be_refused_at_every_count():
    """**The correction R7.3 recorded, enforced.**

    One 20-second clip against 30 seconds of music: every duration sum says yes, at every count.
    The real planner says no at all thirty, because *Avoid drops* leaves a longest legal stretch of
    17 s and repeating the music tiles the avoided spans along with everything else.
    """
    total = 20.0
    assert total < CYCLE, "the premise: arithmetic alone would admit this at 1x"
    with pytest.raises(A.AutoRepeatInfeasible):
        resolve(voices(total), sections=CLOSED_SECTIONS)

    # ...and the control that proves it is the DROP RULE and not the length: with Avoid drops off,
    # the identical selection and the identical sections fit at 1x.
    assert resolve(voices(total), config(avoid_drops=False),
                   sections=CLOSED_SECTIONS).repeat == 1


def test_minimum_gap_changes_the_answer_because_the_planner_reads_it():
    """Not a duration sum — but a gap really is part of the placement question, and a bigger gap
    really does need a longer song."""
    selection = voices(8.0, 8.0, 8.0)
    assert resolve(selection, config(min_gap_seconds=1.0)).repeat == 1
    assert resolve(selection, config(min_gap_seconds=8.0)).repeat == 2


def test_voice_start_delay_changes_the_answer_for_the_same_reason():
    selection = voices(9.0, 9.0, 9.0)
    assert resolve(selection, config(start_delay_seconds=0.0)).repeat == 1
    assert resolve(selection, config(start_delay_seconds=30.0)).repeat == 2


def test_avoid_drops_is_respected_over_the_WHOLE_interval_at_every_count():
    """R7.3's strongest rule, inherited rather than re-implemented: every placement the winning
    count produced must be entirely outside every avoided span of the EXTENDED timeline."""
    selection = voices(*([5.0] * 10))
    result = resolve(selection, sections=CLOSED_SECTIONS)
    assert result.extended
    geometry = A.geometry_for(result.repeat, base_duration=CYCLE, base_times=BEATS,
                              base_sections=CLOSED_SECTIONS, cycle_seconds=CYCLE)
    plan = fork_audio_mix.plan_voice_placements(
        geometry.music_duration, geometry.beat_times, geometry.sections, selection,
        dataclasses.replace(config(), voice_overflow="strict"))
    assert not isinstance(plan, fork_audio_mix.PlacementFailure)
    avoided = [s for s in geometry.sections if s.section_type in ("drop", "finale")]
    assert avoided, "the fixture must actually contain avoided spans"
    for placement in plan.placements:
        for span in avoided:
            assert not span.overlaps(placement.start, placement.end), (placement, span)


def test_the_filename_order_decides_which_clip_is_asked_about_first():
    """R7.3.1's ordering is the planner's, and automatic mode never rearranges a selection: the
    clips are probed in the order they were handed over, so an operator numbering their files
    controls the answer."""
    ordered = voices(3.0, 25.0)
    reversed_ = voices(25.0, 3.0)
    # 3 + 1 + 25 = 29 <= 30, so BOTH orders fit at 1x -- but the placements differ, and that is the
    # property worth pinning: order is preserved into the plan.
    for selection in (ordered, reversed_):
        result = resolve(selection)
        assert result.repeat == 1
        geometry = A.geometry_for(1, base_duration=CYCLE, base_times=BEATS,
                                  base_sections=OPEN_SECTIONS, cycle_seconds=CYCLE)
        plan = fork_audio_mix.plan_voice_placements(
            geometry.music_duration, geometry.beat_times, geometry.sections, selection,
            dataclasses.replace(config(), voice_overflow="strict"))
        assert [p.path for p in plan.placements] == [v.path for v in selection]


def test_a_plan_that_skipped_or_trimmed_is_never_read_as_a_fit():
    """`strict` cannot produce either, so this is a contract check rather than a reachable branch —
    and it is exactly the "the arithmetic said it fits" error the module exists to prevent. A plan
    that dropped or shortened a clip is NOT a feasible answer, at any count."""
    skipped = fork_audio_mix.AudioMixPlan(
        music_duration=CYCLE, placements=(), duck_events=(), config=config(),
        skipped=(fork_audio_mix.VoiceSkip(index=0, path="a.wav", duration=9.0,
                                          after_seconds=0.0, reason="skipped: no room"),),
        voices_supplied=1)
    with pytest.raises(A.AutoRepeatInfeasible) as caught:
        resolve(voices(9.0), plan=lambda *a: skipped)
    assert "skipped" in caught.value.resolution.attempts[0].reason

    trimmed = fork_audio_mix.AudioMixPlan(
        music_duration=CYCLE,
        placements=(fork_audio_mix.VoicePlacement(
            index=0, path="a.wav", duration=4.0, start=0.0, end=4.0, section_type="verse",
            anchor="trimmed to fit", shift_seconds=0.0, source_duration=9.0, trimmed=True),),
        duck_events=(), config=config(), voices_supplied=1)
    with pytest.raises(A.AutoRepeatInfeasible) as caught:
        resolve(voices(9.0), plan=lambda *a: trimmed)
    assert "trimmed" in caught.value.resolution.attempts[0].reason


def test_a_short_plan_with_no_skips_recorded_is_also_not_a_fit():
    """Belt and braces on the same rule: a plan that simply placed fewer clips than were supplied
    is refused by count, without relying on the skip list being populated."""
    short = fork_audio_mix.AudioMixPlan(
        music_duration=CYCLE,
        placements=(fork_audio_mix.VoicePlacement(
            index=0, path="a.wav", duration=4.0, start=0.0, end=4.0, section_type="verse",
            anchor="next legal beat", shift_seconds=0.0),),
        duck_events=(), config=config(), voices_supplied=2)
    with pytest.raises(A.AutoRepeatInfeasible) as caught:
        resolve(voices(4.0, 4.0), plan=lambda *a: short)
    assert "only 1 of 2" in caught.value.resolution.attempts[0].reason


# ===========================================================================
# 5. ONLY AN ORDINARY OVERFLOW RESULT LICENSES TRYING ANOTHER COUNT
# ===========================================================================


def test_a_cancellation_during_the_search_propagates_unchanged():
    """A user's Stop is not "that count did not fit". The token is read through a zero-argument
    callable — never a `RenderLifecycle`, which this module must not learn exists."""
    class Stop(Exception):
        pass

    calls = {"n": 0}

    def cancel_check():
        calls["n"] += 1
        if calls["n"] == 3:
            raise Stop("stopped")

    with pytest.raises(Stop):
        resolve(voices(*([8.0] * 7)), cancel_check=cancel_check)
    assert calls["n"] == 3, "it is checked once per candidate, before the candidate runs"


def test_the_module_never_mentions_a_lifecycle_or_a_cancellation_type():
    """`cancel_check` is a predicate-shaped callable, for the same reason
    `qwen_progress.stream_worker_process` takes one: the pure module stays deterministic and
    testable on a bare interpreter."""
    source = _executable_source(_AUTO)
    for forbidden in ("RenderLifecycle", "RenderCancelled", "raise_if_cancelled",
                      "cancel_requested"):
        assert forbidden not in source, forbidden


def test_an_exception_from_the_planner_is_never_caught_and_never_retried():
    """There is no `try` around the planner call, which is what makes this structural: a malformed
    config or a programming error keeps its own classification and cannot read as "try 2x"."""
    calls = {"n": 0}

    def explode(*args):
        calls["n"] += 1
        raise ValueError("the planner blew up")

    with pytest.raises(ValueError):
        resolve(voices(8.0), plan=explode)
    assert calls["n"] == 1, "it must not have tried another count"

    # ...and structurally: the resolve body contains no Try at all
    node = _func(os.path.join(_SRC, "beatsync_fork", "auto_repeat.py"), "resolve")
    assert not [n for n in ast.walk(node) if isinstance(n, ast.Try)]


@pytest.mark.parametrize("answer", [None, "a plan", 7, (), object()])
def test_an_unrecognised_planner_answer_raises_rather_than_reading_as_a_refusal(answer):
    """"I do not understand this answer" must not read as "that count did not fit"."""
    with pytest.raises(A.AutoRepeatError) as caught:
        resolve(voices(8.0), plan=lambda *a: answer)
    assert "cannot interpret" in str(caught.value)


def test_the_two_error_types_are_their_own_and_not_an_audio_layers_or_repeat_one():
    """The existing handlers in the render body must keep meaning exactly what they mean today."""
    assert A.AutoRepeatError.__bases__ == (Exception,)
    assert A.AutoRepeatInfeasible.__bases__ == (Exception,)
    source = _executable_source(_AUTO)
    for forbidden in ("AudioMixError", "MusicRepeatError", "PlaylistError"):
        assert forbidden not in source, forbidden


def test_the_probe_config_forces_strict_and_preserves_every_other_field():
    """`dataclasses.replace`, so a field a future milestone appends is carried over rather than
    silently defaulted back."""
    cfg = config(start_delay_seconds=2.5, min_gap_seconds=3.0, avoid_drops=False,
                 music_under_voice_percent=12, auto_balance=True, voice_overflow="skip")
    seen = {}

    def spy(duration, beats, sections, selection, probe_config):
        seen["config"] = probe_config
        return fork_audio_mix.plan_voice_placements(duration, beats, sections, selection,
                                                    probe_config)

    resolve(voices(4.0), cfg, plan=spy)
    used = seen["config"]
    assert used.voice_overflow == "strict"
    for field in ("start_delay_seconds", "min_gap_seconds", "avoid_drops",
                  "music_under_voice_percent", "auto_balance", "music_return_seconds"):
        assert getattr(used, field) == getattr(cfg, field), field


def test_the_pure_module_runs_no_io_and_mints_nothing():
    """It decides a NUMBER. No filesystem, no subprocess, no clock, no randomness."""
    source = _executable_source(_AUTO)
    for forbidden in ("subprocess", "os.", "open(", "shutil", "time.", "random", "uuid",
                      "hashlib", "glob", "listdir"):
        assert forbidden not in source, forbidden
    imported = {alias.name for n in ast.walk(_tree(_AUTO))
                if isinstance(n, ast.Import) for alias in n.names}
    assert imported == {"dataclasses"}


# ===========================================================================
# 6. CAPACITY: ONE CALCULATOR, THIS FEATURE'S PEAK SHAPE AND PROSE
# ===========================================================================


def _resolution(repeat, cycle, supplied=1):
    return A.Resolution(
        repeat=repeat, attempts=(A.Attempt(repeat, True, repeat * cycle, supplied, supplied),),
        supplied=supplied, base_seconds=cycle, effective_seconds=repeat * cycle,
        cycle_seconds=cycle, max_repeat=A.MAX_SEARCH_REPEAT)


def test_r16s_own_capacity_messages_are_byte_identical():
    """The wording defaults are R16's text, character for character, so every pre-existing caller
    produces the identical message. Pinned against the literals rather than against each other."""
    assert fork_playlist.capacity_verdict(1200.0, 30, free_bytes=None, guaranteed=True).message == (
        "Repeat Playlist 30x of a 20:00 playlist is 10:00:00 of audio (10.4 GB), which is more "
        "than one WAV soundtrack file can hold (3.9 GB). Lower the repeat count to 11x or less, "
        "or shorten the playlist.")
    assert fork_playlist.capacity_verdict(
        60.0, 10, free_bytes=1000, guaranteed=True, min_free_bytes=100).message == (
        "Not enough temporary space for Repeat Playlist 10x: it needs 207 MB while the playlist "
        "master, the repeat's own copy of it and the repeated master all exist at once, and 0 MB "
        "is free. Lower the repeat count, shorten the playlist, or free some space.")


def test_the_generalised_peak_reproduces_r16s_answer_exactly():
    """`repeat_peak_bytes` is now a named CASE of the generalised function, not its own arithmetic.
    One peak formula in the application."""
    for cycle in (0.5, 12.0, 1200.0):
        for count in (1, 2, 7, 30):
            assert fork_playlist.repeat_peak_bytes(cycle, count) == \
                fork_playlist.repeat_render_peak_bytes(cycle, count, source_master=True,
                                                       mixed_master=False)
            expected = 0 if count <= 1 else fork_playlist.master_bytes(cycle) * (count + 2)
            assert fork_playlist.repeat_peak_bytes(cycle, count) == expected


@pytest.mark.parametrize("source_master,mixed_master,multiple", [
    # the four shapes, as multiples of one cycle at N = 5
    (True, False, 7),     # R16's own: playlist master + cycle copy + 5x repeated
    (False, False, 6),    # single track, no voice: cycle copy + 5x repeated
    (False, True, 10),    # single track + voice: 5x repeated + 5x mixed  <- the automatic path
    (True, True, 11),     # playlist + voice: + the playlist master
])
def test_the_mixdown_moment_is_the_binding_one_above_1x(source_master, mixed_master, multiple):
    """Counting only the concatenate moment is how a check passes and the write then fails — the
    same mistake R16's own `(N + 2)` was introduced to correct, one artifact further along.

    Automatic mode ALWAYS has voice clips, so a full-length mixed master always coexists with the
    repeated one it is mixed from. At N = 5 that is 10 cycles against the concatenate moment's 6.
    """
    one = fork_playlist.master_bytes(60.0)
    assert fork_playlist.repeat_render_peak_bytes(
        60.0, 5, source_master=source_master, mixed_master=mixed_master) == one * multiple


def test_one_x_has_no_repeat_stage_peak_in_any_shape():
    for source_master in (True, False):
        for mixed_master in (True, False):
            assert fork_playlist.repeat_render_peak_bytes(
                60.0, 1, source_master=source_master, mixed_master=mixed_master) == 0


def test_a_1x_resolution_IS_checked_and_the_figure_is_the_mixed_master():
    """[FORK] Auto Repeat to Fit R2 / F2. V1 passed 1x unconditionally, on the grounds that no
    repeated master is built. True, and beside the point: by the time this is asked, automatic mode
    has already decoded a cycle and will still mix a full-length voice master. One cycle of scratch
    is therefore still required, and so it is now checked.

    This is the before/after for the second half of the reported F2 gap — the identical call that
    returned `ok` with a zero figure in V1 now refuses, because the reserve alone exceeds the free
    space.
    """
    resolution = _resolution(1, 1200.0)
    verdict = A.capacity_for(resolution, free_bytes=0, min_free_bytes=10 ** 12)
    assert not verdict.ok
    assert verdict.reason == fork_playlist.REFUSAL_SPACE
    assert verdict.peak_bytes == fork_playlist.master_bytes(1200.0)
    assert "written alongside the music it is mixed from" in verdict.message

    # ...and with room it passes, so the refusal is about the measurement rather than about 1x.
    assert A.capacity_for(resolution, free_bytes=10 ** 12, min_free_bytes=0).ok

    # No voice at all means no mixdown and nothing to check: the one genuinely vacuous case.
    assert fork_playlist.repeat_stage_requirement(
        1200.0, 1, cycle_written=True, mixed_master=False).bytes_needed == 0


def test_the_format_ceiling_refuses_a_resolved_count_that_cannot_be_written():
    verdict = A.capacity_for(_resolution(30, 1200.0), free_bytes=None)
    assert verdict.reason == fork_playlist.REFUSAL_FORMAT
    assert "Repeat Music to Fit chose 30x" in verdict.message
    # the remedy is actionable for someone who did NOT choose the count
    assert "fewer or shorter clips" in verdict.message
    assert "When voice clips do not fit modes" in verdict.message


def test_the_space_refusal_names_both_figures_and_the_right_artifacts():
    verdict = A.capacity_for(_resolution(10, 1200.0), free_bytes=10 ** 9,
                            min_free_bytes=256 * 1024 * 1024, ceiling_bytes=10 ** 13)
    assert verdict.reason == fork_playlist.REFUSAL_SPACE
    assert "Repeat Music to Fit at 10x" in verdict.message
    # [FORK] Auto Repeat to Fit R2 / F1: "have to be written", not "exist at once". The figure is
    # now the REQUIREMENT — what is still unwritten — because the free space it is compared against
    # already excludes the decoded cycle, which is on disk by this point. The sentence names what
    # the figure counted, which is the whole contract of `stage_wording`.
    assert "the repeated master and the mixed voice master both have to be written" in \
        verdict.message
    assert "1.0 GB is free" in verdict.message
    assert verdict.peak_bytes == 2 * 10 * fork_playlist.master_bytes(1200.0)


def test_the_playlist_master_is_NOT_double_counted_any_more():
    """[FORK] Auto Repeat to Fit R2 / F1 — the first half of the reported F2 gap.

    V1 asked for `repeat_render_peak_bytes(..., source_master=True)`: **occupancy**, which includes
    the joined playlist master. But that master is already on disk whenever a playlist render
    reaches here, so it is already absent from the free space the figure is compared against.
    Counting it demanded one whole cycle more than the write needs, and so could refuse a render
    that would have fitted.

    The `playlist` parameter is gone with it, because once the figure stopped counting that
    artifact the flag changed nothing at all — and a parameter that provably does nothing is worse
    than no parameter. A playlist render still gets playlist-named prose at the gate for the
    playlist's own write.
    """
    verdict = A.capacity_for(_resolution(10, 1200.0), free_bytes=10 ** 9,
                             min_free_bytes=256 * 1024 * 1024, ceiling_bytes=10 ** 13)
    assert verdict.reason == fork_playlist.REFUSAL_SPACE
    assert verdict.peak_bytes == 2 * 10 * fork_playlist.master_bytes(1200.0)
    assert verdict.peak_bytes < fork_playlist.repeat_render_peak_bytes(
        1200.0, 10, source_master=True, mixed_master=True), "V1 counted one cycle too many"
    assert "playlist" not in verdict.message
    with pytest.raises(TypeError):
        A.capacity_for(_resolution(10, 1200.0), playlist=True)


def test_unmeasured_free_space_is_never_a_refusal():
    """The format check is arithmetic and still runs; an instrument that could not read must not
    become a verdict."""
    assert A.capacity_for(_resolution(2, 60.0), free_bytes=None).ok
    assert A.capacity_for(_resolution(2, 60.0), free_bytes=-1).ok


def test_capacity_never_silently_lowers_the_count_or_truncates_the_soundtrack():
    """A refusal is a refusal. A smaller count was already proven not to fit the voice clips, so
    reducing it would discard speech the operator was promised."""
    resolution = _resolution(30, 1200.0)
    verdict = A.capacity_for(resolution, free_bytes=None)
    assert not verdict.ok
    assert verdict.repeat == 30, "the verdict reports what was ASKED, not a smaller fallback"
    assert resolution.repeat == 30, "and the resolution itself is immutable"


# ===========================================================================
# 7. THE LEGACY PATHS ARE STRUCTURALLY UNCHANGED
# ===========================================================================


def test_every_auto_repeat_statement_in_the_render_body_is_behind_an_auto_guard():
    """**The most important test in this feature.**

    "Strict / Skip / Trim change nothing" must be a property of the code's shape, not of the values
    flowing through it. Every reference to the new module inside `_process_video_impl` sits inside
    an `if` whose condition is an auto-repeat guard, so a render in any of the three shipped modes
    does not resolve it, decode a cycle, consult the planner or execute one added statement.

    This is also what keeps the established exec-based harnesses valid: several suites run the real
    `_process_video_impl` against a synthesised namespace that contains no fork module, and they
    pass precisely because `auto_repeat` defaults to `False`.
    """
    impl = _func(_GUI, "_process_video_impl")
    allowed = {"auto_repeat", "auto_repeat_resolution is not None",
               "auto_repeat_resolution is not None and prepared_voices",
               "auto_repeat_cycle is not None", "not auto_repeat_capacity.ok",
               "not auto_repeat_confirmed.feasible"}
    guarded: set[int] = set()
    for node in ast.walk(impl):
        if isinstance(node, ast.If) and ast.unparse(node.test) in allowed:
            for inner in ast.walk(node):
                guarded.add(id(inner))

    found = 0
    for node in ast.walk(impl):
        if isinstance(node, ast.Name) and node.id == "fork_auto_repeat":
            found += 1
            assert id(node) in guarded, (
                f"fork_auto_repeat is referenced outside an auto-repeat guard "
                f"at line {node.lineno}")
    assert found >= 5, "the auto-repeat block was not found at all"


def test_the_only_unguarded_statements_are_the_two_bare_declarations():
    """Being exact about this matters more than the rounder claim. "No added statement runs" would
    be false: two bare `= None` declarations sit before the `try` so the `finally` can always run,
    exactly as `repeated_master_path` and `playlist_master_path` do. Neither resolves anything."""
    impl = _func(_GUI, "_process_video_impl")
    bare = [ast.unparse(n) for n in impl.body
            if isinstance(n, ast.Assign) and "auto_repeat" in ast.unparse(n)]
    assert bare == ["auto_repeat_cycle = None", "auto_repeat_resolution = None"]


def test_the_declaration_is_a_plain_bool_defaulted_false_and_appended_before_lifecycle():
    """Appended, never inserted, so no pre-existing positional index moved — and before
    `lifecycle`, which the C3-R1A cancellation seam requires to stay last."""
    for handler in ("_process_video_impl", "process_video"):
        node = _func(_GUI, handler)
        args = [a.arg for a in node.args.args]
        assert "auto_repeat" in args, handler
        assert args[-1] == "lifecycle", handler
        assert args.index("auto_repeat") < args.index("lifecycle"), handler
        default = node.args.defaults[len(node.args.defaults) - (len(args) - args.index(
            "auto_repeat"))]
        assert isinstance(default, ast.Constant) and default.value is False, handler


def test_the_boundary_pre_check_is_a_literal_that_cannot_drift():
    """`_process_video_guarded_unlocked` is AST-extracted and executed by several suites against
    namespaces where no fork module exists, so asking `fork_auto_repeat.is_auto(...)`
    unconditionally would raise at call time on every legacy render. The same measured discipline
    `repeat_music`'s integer literal and `voice_overflow`'s `'strict'` literal already record."""
    body = _body(_GUI, "_process_video_guarded_unlocked")
    assert "if voice_overflow == 'auto_repeat':" in body
    assert A.OVERFLOW_AUTO_REPEAT == "auto_repeat"


def test_the_boundary_neutralises_the_manual_slider_and_rebinds_the_policy():
    """In automatic mode the submitted slider value must influence NOTHING: the playlist's own
    pre-analysis repeat-capacity gate, the playlist builder's pre-admission estimate and R10's
    whole block all read that one int, and the resolver — not the widget — decides the count.

    Forcing it to 1 is what makes "the manual value survives in the session while provably
    influencing nothing" structural. Order is asserted too: both rebinds happen before any read.
    """
    node = _func(_GUI, "_process_video_guarded_unlocked")
    stores = {}
    loads: dict = {}
    for inner in ast.walk(node):
        if isinstance(inner, ast.Name) and inner.id in ("repeat_music", "voice_overflow"):
            bucket = stores if isinstance(inner.ctx, ast.Store) else loads
            bucket.setdefault(inner.id, []).append(inner.lineno)
    body = _body(_GUI, "_process_video_guarded_unlocked")
    assert "repeat_music = 1" in body
    assert "voice_overflow = fork_auto_repeat.placement_policy(voice_overflow)" in body
    # the only read of `voice_overflow` before its rebind is the literal pre-check itself
    assert min(loads["voice_overflow"]) == min(stores["voice_overflow"]) - 2
    # `repeat_music` is never read before it is neutralised
    assert min(loads["repeat_music"]) > max(stores["repeat_music"])


def test_the_three_shipped_policies_reach_the_planner_completely_unchanged():
    """"Changing this setting cannot change a render that never used it" — for the fourth mode too.
    Driven through the real `AudioMixConfig` and the real planner."""
    selection = voices(8.0, 17.9, 3.0)
    geometry = A.geometry_for(1, base_duration=CYCLE, base_times=BEATS,
                              base_sections=CLOSED_SECTIONS, cycle_seconds=CYCLE)
    plans = {}
    for policy in ("strict", "skip", "trim"):
        cfg = fork_audio_mix.AudioMixConfig(start_delay_seconds=0.0, min_gap_seconds=1.0,
                                            avoid_drops=True, voice_overflow=policy)
        plans[policy] = fork_audio_mix.plan_voice_placements(
            geometry.music_duration, geometry.beat_times, geometry.sections, selection, cfg)
    # strict refuses, skip drops, trim shortens -- exactly as R7.3 shipped them
    assert isinstance(plans["strict"], fork_audio_mix.PlacementFailure)
    assert plans["skip"].skipped_count >= 1 and plans["skip"].trimmed_count == 0
    assert plans["trim"].trimmed_count == 1


def test_a_strict_render_resolves_the_same_count_it_always_did():
    """The manual path is untouched: `normalize_repeat` is still the one interpretation of a repeat
    count, and automatic mode adds no second one."""
    body = _body(_GUI, "_process_video_guarded_unlocked")
    assert body.count("fork_music_repeat.normalize_repeat(") == 1
    with open(_GUI, "r", encoding="utf-8") as handle:
        assert handle.read().count("normalize_repeat(") == 1


def test_the_decoded_cycle_is_discarded_on_every_path():
    """Invocation-owned scratch in `session_dir`, discarded on success, failure and cancellation —
    the same lifetime and the same reasoning as the mixed and repeated masters."""
    impl = _func(_GUI, "_process_video_impl")
    finals = [t for t in ast.walk(impl) if isinstance(t, ast.Try) and t.finalbody]
    text = "\n".join(ast.unparse(s) for t in finals for s in t.finalbody)
    assert "music_repeater.discard_repeated_master(auto_repeat_cycle.path)" in text
    assert "if auto_repeat_cycle is not None" in text


def test_the_master_is_concatenated_from_the_cycle_the_resolver_measured():
    """One decode for the whole search, and `repeated.cycle_seconds` is literally the float the
    resolver stamped its geometry with rather than a second measurement of it."""
    body = _body(_GUI, "_process_video_impl")
    assert "music_repeater.repeat_prepared_cycle(" in body
    assert "music_repeater.prepare_cycle(" in body
    assert body.index("prepare_cycle(") < body.index("repeat_prepared_cycle(")
    # ...and the resolver is handed that measured cycle, not a container duration
    assert "cycle_seconds=auto_repeat_cycle.cycle_seconds" in body


def test_the_resolution_happens_after_the_one_analysis_and_before_the_render():
    """The earliest safe point. The beat grid and the sections the planner needs are produced by
    Stages 1-3, which run inside the SAME `analyze_beats_auto` call as Stage 5, so there is no seam
    between them that does not mean a second analysis pass — which is precisely what "use a single
    analysis of the base soundtrack" forbids."""
    body = _body(_GUI, "_process_video_impl")
    assert body.count("analyze_beats_auto(") == 1
    assert body.index("analyze_beats_auto(") < body.index("fork_auto_repeat.resolve(")
    assert body.index("fork_auto_repeat.resolve(") < body.index("create_music_video(")
    # the resolution also precedes the repeat, because it DECIDES the repeat
    assert body.index("fork_auto_repeat.resolve(") < body.index("repeat_prepared_cycle(")


def test_the_analysis_is_still_handed_the_original_music_with_no_auto_argument():
    impl = _func(_GUI, "_process_video_impl")
    for node in ast.walk(impl):
        if isinstance(node, ast.Call) and ast.unparse(node.func) == "analyze_beats_auto":
            rendered = ast.unparse(node)
            assert ast.unparse(node.args[0]) == "local_audio_path"
            for forbidden in ("auto_repeat", "fork_auto_repeat", "music_repeat"):
                assert forbidden not in rendered, rendered
            break
    else:
        raise AssertionError("analyze_beats_auto is not called")


# ===========================================================================
# 8. ISOLATION
# ===========================================================================


def test_no_auto_repeat_name_reaches_stage_5_or_its_cache():
    """The resolved count does not exist as a value in the render body until after Stage 5 has
    returned, so there is no ROUTE for it to key a record through. Asserted as absence in the files
    that own identity."""
    for relative in (("video_analysis.py",), ("auto_mode", "stage5_qwen_scene_worker.py"),
                     ("auto_mode", "__init__.py"), ("auto_mode", "stage4_select.py"),
                     ("auto_mode", "stage6_av_planner.py"),
                     ("beatsync_fork", "stage_cache.py"),
                     ("beatsync_fork", "analysis_cache.py"),
                     ("beatsync_fork", "library_prep.py")):
        path = os.path.join(_SRC, *relative)
        with open(path, "r", encoding="utf-8") as handle:
            source = handle.read()
        for forbidden in ("auto_repeat", "AutoRepeat", "Repeat Music to Fit"):
            assert forbidden not in source, f"{relative[-1]} mentions {forbidden}"


def test_the_cache_contract_constants_are_untouched():
    with open(os.path.join(_SRC, "video_analysis.py"), "r", encoding="utf-8") as handle:
        source = handle.read()
    assert 'CACHE_CONTRACT_VERSION = "stage5_cache_v3"' in source
    assert 'ANALYSIS_VERSION = "auto_av_analysis_v8_llama_vulkan_batched"' in source


def test_nothing_about_automatic_mode_reaches_creative_state():
    """The length of the video is not a creative value, and Variant Lab must never vary it."""
    for module in ("creative.py", "creative_recipe.py", "variant_lab.py", "variant_batch.py",
                   "presets.py", "director.py", "freestyle.py", "render_batch.py",
                   "variation.py"):
        path = os.path.join(_SRC, "beatsync_fork", module)
        with open(path, "r", encoding="utf-8") as handle:
            source = handle.read()
        for forbidden in ("auto_repeat", "AutoRepeat"):
            assert forbidden not in source, f"{module} mentions {forbidden}"


def test_the_renderer_itself_needed_no_awareness_of_this_feature():
    """`create_music_video` renders whatever audio file and whatever beat array it is handed, which
    is why this feature needed no second render engine — exactly as R10 and R16 needed none."""
    for module in ("video_processor.py", "ffmpeg_processing.py", "audio_mixdown.py"):
        path = os.path.join(_SRC, module)
        with open(path, "r", encoding="utf-8") as handle:
            source = handle.read()
        for forbidden in ("auto_repeat", "AutoRepeat", "Repeat Music to Fit"):
            assert forbidden not in source, f"{module} mentions {forbidden}"


def test_the_overflow_radio_is_still_a_zero_writer_configuration_widget():
    """It is the operator's decision about whether their speech may be dropped, shortened — or now
    whether the video may get longer. Nothing in the app may set it programmatically, and Variant
    Lab must never vary it."""
    tree = _tree(_GUI)
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr in ("click", "change", "input", "select", "submit")):
            outputs = next((kw.value for kw in node.keywords if kw.arg == "outputs"), None)
            if outputs is None:
                continue
            names = {getattr(inner, "id", None) for inner in ast.walk(outputs)
                     if isinstance(inner, ast.Name)}
            assert "voice_overflow" not in names, (
                f"{getattr(node.func.value, 'id', '?')}.{node.func.attr} writes voice_overflow")


# ===========================================================================
# 9. VARIANT LAB
# ===========================================================================


def test_the_declaration_is_frozen_once_for_the_whole_batch_by_r7_3s_own_freeze():
    """It rides on `voice_overflow`, which `render_selected_variants_guarded` already freezes from
    its OWN submitted arguments before the candidate loop — exactly as it freezes the audio file,
    the source set, the encoder, the repeat count and the playlist.

    So the batch needed **no code change at all**, and this test is what makes that a verified
    claim rather than an assumption: inside the batch wrapper, `voice_overflow` appears exactly
    twice — as the frozen parameter and as the keyword passed to each candidate — and is never
    assigned. One candidate therefore cannot mutate another candidate's frozen request.
    """
    node = _func(_GUI, "render_selected_variants_guarded")
    stores = [n for n in ast.walk(node) if isinstance(n, ast.Name)
              and n.id == "voice_overflow" and isinstance(n.ctx, ast.Store)]
    assert stores == [], "the batch must never rebind its own frozen declaration"
    loads = [n for n in ast.walk(node) if isinstance(n, ast.Name)
             and n.id == "voice_overflow" and isinstance(n.ctx, ast.Load)]
    assert len(loads) == 1, "read exactly once, to hand to the candidate"
    params = [a.arg for a in node.args.args]
    assert "voice_overflow" in params
    assert "auto_repeat" not in params, (
        "the batch must not take a second declaration -- that would be a route for one candidate's"
        " request to disagree with the radio the batch was launched from")


def test_each_candidate_resolves_independently_against_its_own_effective_settings():
    """No resolved count is carried between candidates, and no cross-candidate state exists.

    Reuse "only when their placement-relevant inputs are demonstrably identical" is satisfied by
    not reusing at all: the resolution is pure arithmetic over an analysis each candidate already
    pays for, so repeating it costs nothing, while a carried count would be shared mutable state in
    a path whose entire design is that each candidate's request is frozen and independent.
    """
    node = _func(_GUI, "render_selected_variants_guarded")
    text = ast.unparse(node)
    for forbidden in ("fork_auto_repeat", "auto_repeat_resolution", "auto_repeat_cycle",
                      "AutoRepeat"):
        assert forbidden not in text, forbidden
    # the candidate call reaches the shared core, which does its own boundary resolution
    assert "_process_video_guarded_unlocked(" in text
    assert "voice_overflow=voice_overflow" in text


def test_the_batch_keeps_one_lifecycle_and_one_repeat_count_for_every_candidate():
    """Comparing candidates is only meaningful when the thing that differs between them is their
    creative settings."""
    node = _func(_GUI, "render_selected_variants_guarded")
    text = ast.unparse(node)
    assert "repeat_music=repeat_music" in text
    assert text.count("RenderLifecycle(") <= 1
    assert "lifecycle=lifecycle" in text


# ===========================================================================
# 10. REPORTING
# ===========================================================================


def test_the_report_states_every_fact_the_feature_is_required_to_report():
    result = resolve(voices(*([8.0] * 7)))
    lines = result.report_lines()
    text = "\n".join(lines)
    assert "Automatically selected repeat count: 3x" in text
    assert "Base soundtrack: 00:30" in text
    assert "Effective soundtrack: 01:30" in text
    assert "7 supplied, 7 placed in full" in text
    assert "0 trimmed, 0 skipped" in text
    # the minimality claim is VISIBLE, not merely true
    assert "Smaller counts tried and refused by the placement planner: 1x, 2x" in text


def test_the_report_says_so_when_1x_already_fitted():
    text = "\n".join(resolve(voices(8.0)).report_lines())
    assert "Every clip fits at 1x, so the music was not repeated." in text
    assert "Smaller counts tried" not in text


def test_the_report_says_so_when_there_were_no_voice_clips():
    text = "\n".join(resolve(()).report_lines())
    assert "No voice clips were supplied, so the music was not extended." in text


def test_a_refusal_reports_the_refusal_rather_than_a_count():
    with pytest.raises(A.AutoRepeatInfeasible) as caught:
        resolve(voices(20.0), sections=CLOSED_SECTIONS)
    text = "\n".join(caught.value.resolution.report_lines())
    assert "NOTHING FITS" in text
    assert "refused after trying 30 repeat counts" in text
    assert "Automatically selected" not in text


def test_the_success_panel_line_is_read_off_the_bus_by_one_reader():
    """One reader for one key, exactly as `music_repeat.bus_record` is the one reader of
    `"music_repeat"`, so the resolution's facts cannot fork into two independently-parsed views."""
    result = resolve(voices(*([8.0] * 7)))
    bus = {"auto_repeat": result.bus_record()}
    line = A.summary_line(bus)
    assert line == result.summary_line()
    assert line.startswith("🧩 REPEAT TO FIT: 3x chosen")
    assert "00:30 -> 01:30" in line
    assert "7 of 7 voice clips placed in full" in line


@pytest.mark.parametrize("bus", [
    None, {}, {"auto_repeat": None}, {"auto_repeat": "nonsense"},
    {"auto_repeat": {}}, {"auto_repeat": {"repeat": 3}},
    {"auto_repeat": {"repeat": 3, "supplied": 0}},
    {"auto_repeat": {"repeat": 3, "supplied": True}},
])
def test_the_bus_reader_answers_empty_for_every_shape_it_does_not_recognise(bus):
    """Including a bus with no record at all, which is what every pre-feature render has."""
    assert A.summary_line(bus) == ""
    if not isinstance(bus, dict) or not isinstance(bus.get("auto_repeat"), dict):
        assert A.bus_record(bus) is None


def test_the_bus_record_is_diagnostics_only_and_carries_the_fact_r10s_cannot():
    """The repeat count appears in R10's record too, and that is not one fact with two views:
    R10's says how many repetitions this render PLAYED — the same number a manual 3x render records
    — while this one says the number was chosen automatically, out of which range, after how many
    counts were refused. The second fact is the one the operator cannot get anywhere else."""
    record = resolve(voices(*([8.0] * 7))).bus_record()
    assert record["repeat"] == 3
    assert record["counts_tried"] == 3
    assert record["max_repeat"] == 30
    assert record["supplied"] == 7 and record["placed"] == 7
    assert A.BUS_KEY == "auto_repeat" != fork_music_repeat.BUS_KEY


def test_the_resolution_block_is_prefixed_to_the_plans_lines_and_never_merged():
    """The plan's own `When voice does not fit:` line truthfully reads `Strict / Error`, because
    that IS the policy the planner ran under — nothing was dropped or shortened. Rewriting it would
    make the report lie about the planner to make it agree with the control's label."""
    body = _body(_GUI, "_process_video_impl")
    assert "list(auto_repeat_resolution.report_lines()) + ['']" in body
    assert "_layers_report = list(audio_plan.report_lines())" in body
    # `gui.py` formats neither block
    assert "When voice does not fit:" not in body
    assert "Automatically selected repeat count" not in body


def test_the_pre_render_read_out_shows_no_fabricated_estimate():
    """"Do not display a fabricated duration estimate before feasibility is known." The function
    takes NO ARGUMENTS, which is the entire point rather than an omission: there is no number to
    show yet, and every figure that could be composed would be invented."""
    node = _func(os.path.join(_SRC, "beatsync_fork", "auto_repeat.py"), "estimate_markdown")
    assert [a.arg for a in node.args.args] == []
    text = A.estimate_markdown()
    assert "automatic" in text
    assert "30x" in text and "smallest" in text
    assert "refused" in text
    # no clock, no multiplication, no total
    for forbidden in (" = ", "00:", "of finished video"):
        assert forbidden not in text, forbidden


def test_the_read_out_handler_suppresses_the_estimate_in_automatic_mode_in_both_music_modes():
    """Checked FIRST, before the mode branch, because automatic mode applies to Single Track and
    Playlist alike: the resolver repeats whatever one audio file it is handed."""
    body = _body(_GUI, "_on_repeat_music_change")
    auto = body.index("fork_auto_repeat.is_auto(voice_overflow)")
    playlist = body.index("fork_playlist.is_playlist(music_source)")
    assert auto < playlist
    assert "fork_auto_repeat.estimate_markdown()" in body


def test_the_overflow_value_is_threaded_into_every_writer_of_the_read_out():
    """Without it, editing the playlist queue while automatic mode was armed would repaint exactly
    the fabricated estimate the branch above exists to suppress — so the parameter goes to all of
    them, matched positionally by NAME against each handler's own trailing defaulted parameter."""
    tree = _tree(_GUI)
    writers = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr in ("click", "change")):
            continue
        kwargs = {kw.arg: kw.value for kw in node.keywords}
        outputs = kwargs.get("outputs")
        if outputs is None:
            continue
        names = {getattr(inner, "id", None) for inner in ast.walk(outputs)}
        if "repeat_music_estimate" not in names and "playlist_outputs" not in names:
            continue
        inputs = [getattr(e, "id", None) for e in kwargs["inputs"].elts]
        writers.append((getattr(node.func.value, "id", "?"), inputs))
    assert writers, "no read-out writers found at all"
    for owner, inputs in writers:
        assert "voice_overflow" in inputs, owner


# ===========================================================================
# 11. R2 — THE WRITE BOUNDARIES, IN ORDER, IN THE REAL RENDER BODY
# ===========================================================================
#
# V1's own ordering defect is the thing these pin: `prepare_cycle` was called BEFORE the capacity
# verdict, so the first full-length PCM write happened whatever the volume said. The guard now
# travels with the call rather than following it, and that is a property of the render body's
# statement order — so it is asserted over the real AST.


def _impl_body() -> str:
    return _body(_GUI, "_process_video_impl")


def test_r2_the_first_pcm_write_is_handed_an_estimate_so_its_guard_can_run():
    """`estimated_seconds` is what arms `prepare_cycle`'s gate. Omitting it would leave the write
    exactly as unguarded as V1 left it, and nothing would fail."""
    body = _impl_body()
    call = body.split("music_repeater.prepare_cycle(")[1].split("except")[0]
    assert "estimated_seconds=" in call
    assert "beat_info.get('audio_duration')" in call


def test_r2_the_decode_estimate_comes_from_the_file_about_to_be_decoded():
    """It is the ANALYSED duration of `local_audio_path` — the same object handed to
    `prepare_cycle` — and not a container's metadata, a widget value or a repeat arithmetic. For a
    playlist render that is the joined master, which is what will actually be decoded."""
    body = _impl_body()
    prepare = body.split("music_repeater.prepare_cycle(")[1].split("except")[0]
    assert "local_audio_path" in prepare
    assert "music_repeat" not in prepare, "the count does not exist yet, and must not be read here"


def test_r2_a_format_refusal_on_the_decode_is_classified_shared_and_ordered_first():
    """`MusicRepeatRequestError` is a SUBCLASS of `MusicRepeatError`, so a handler ordered after
    the base clause would never run. Both the classification and the order are asserted, because
    either one alone would pass on a broken tree."""
    for function in ("_process_video_impl",):
        node = _func(_GUI, function)
        handlers = [ast.unparse(h.type) for h in ast.walk(node)
                    if isinstance(h, ast.ExceptHandler) and h.type is not None]
        request = "music_repeater.MusicRepeatRequestError"
        base = "music_repeater.MusicRepeatError"
        assert request in handlers and base in handlers
        assert handlers.index(request) < handlers.index(base), \
            "the subclass handler is unreachable behind the base clause"
    body = _impl_body()
    block = body.split("music_repeater.prepare_cycle(")[1]
    first = block.split("except music_repeater.MusicRepeatRequestError")[1]
    assert "SHARED_FATAL" in first.split("except")[0]


def test_r2_the_concatenation_is_told_whether_a_mixdown_follows():
    """A repeat followed by a mixdown holds a second full-length master. Read from
    `prepared_voices`, which is decided by this point."""
    body = _impl_body()
    assert "_repeat_shape = dict(mixed_master=bool(prepared_voices))" in body
    for call in ("music_repeater.repeat_prepared_cycle(", "music_repeater.build_repeated_music("):
        assert "**_repeat_shape" in body.split(call)[1].split("except")[0], call


def test_r2_the_automatic_branch_passes_the_automatic_wording():
    """Manual and automatic refusals must not read alike: the automatic operator did not choose
    the count, so "lower the repeat count" is advice they cannot act on. The manual branch passes
    no wording at all and so takes the manual default."""
    body = _impl_body()
    automatic = body.split("music_repeater.repeat_prepared_cycle(")[1].split("music_repeater.discard")[0]
    manual = body.split("music_repeater.build_repeated_music(")[1].split("except")[0]
    assert "wording=fork_auto_repeat.AUTO_REPEAT_WORDING" in automatic
    assert "wording=" not in manual
    # ...and the refusal names the control the operator actually used
    assert "_repeat_label = 'Repeat Music to Fit' if auto_repeat_cycle is not None" in body


def test_r2_the_decoded_cycle_is_released_as_soon_as_the_master_exists():
    """[R2 / F2] "Release invocation-owned intermediates as soon as they are no longer needed."

    V1 held the cycle to the `finally`, so it coexisted with the mixdown — a full-length PCM file
    nothing reads, occupying scratch the requirement arithmetic deliberately does not reserve. The
    release now follows the concatenation immediately, and the `finally` keeps its own discard as
    an idempotent backstop.
    """
    body = _impl_body()
    assert "music_repeater.discard_repeated_master(auto_repeat_cycle.path)" in body
    assert "auto_repeat_cycle = None" in body
    # the release is after the concatenation and before the mixdown
    assert body.index("music_repeater.repeat_prepared_cycle(") < \
        body.index("music_repeater.discard_repeated_master(auto_repeat_cycle.path)")
    assert body.index("music_repeater.discard_repeated_master(auto_repeat_cycle.path)") < \
        body.index("audio_mixdown.build_mixed_master(")
    # and the backstop survives, so a failure between the two still cleans up
    assert body.count("discard_repeated_master(auto_repeat_cycle.path)") == 2


def test_r2_the_capacity_verdict_no_longer_claims_a_playlist_shape():
    """`capacity_for` lost its `playlist` parameter when the figure stopped counting the joined
    master. The call site must have lost it too, or it would be a TypeError at render time."""
    body = _impl_body()
    call = body.split("fork_auto_repeat.capacity_for(")[1].split("if not auto_repeat_capacity")[0]
    assert "playlist=" not in call
    assert "free_bytes=" in call and "min_free_bytes=" in call


def test_r2_the_capacity_gate_still_precedes_the_chosen_count_being_adopted():
    """Unchanged from V1 and worth keeping pinned: the verdict is taken before `music_repeat` is
    assigned, so a refused render never adopts the count it was refused for."""
    body = _impl_body()
    assert body.index("fork_auto_repeat.capacity_for(") < \
        body.index("music_repeat = auto_repeat_resolution.repeat")
