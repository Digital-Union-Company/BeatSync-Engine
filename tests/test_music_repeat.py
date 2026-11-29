"""FUN R10 — Repeat Music 1x..30x.

The owner asked for one thing: play the song up to thirty times and render a full-length music
video whose later repetitions contain **newly planned shots**. Concatenating thirty copies of one
render is explicitly not acceptable.

So this suite is organised around the claims that make that true rather than around the files that
implement it:

1.  the control normalises like every other control in this repository;
2.  the repeated geometry is exact and deterministic at 30x, not merely close;
3.  the timeline extension preserves **index alignment** with the beat grid, closes every cycle
    boundary, and leaves alone everything it has no business touching;
4.  the extended bus still satisfies the two **real** pure consumers — `smart_mix.project_structure`
    and `audio_mix.project_sections`/`project_beat_times` — so Audio Layers and Smart Mix place
    against the full timeline rather than the first repetition;
5.  the **real** `build_frame_aligned_cut_timeline` quantises the extended timeline with no
    accumulated drift across cycles;
6.  the **real** Stage 6 planner, run over an extended timeline, gives cycle 2 a different visual
    sequence from cycle 1 while staying deterministic for the same seed;
7.  **1x is structurally the legacy render** — every statement the feature adds to `gui.py` sits
    behind a repeat guard, which is asserted over the real AST rather than reasoned about;
8.  the repeat count reaches no cache identity, no Qwen request, no creative recipe and no source
    identity.

Loading techniques are the established ones: the pure fork module imports normally; the Stage 6
planner is loaded by path (numpy, no relative imports); `video_processor`'s frame-lock function and
`ffmpeg_processing`'s frame helper are AST-extracted from the real sources, never reimplemented; and
`music_repeater` — which imports `ffmpeg_processing` and therefore the portable runtime — is reached
by AST inspection plus execution of its dependency-free argv builders.
"""

from __future__ import annotations

import ast
import importlib.util
import os
import struct

import pytest

# [FORK] R17-A: one shared definition of "Gradio injects this parameter" (see `tests/conftest.py`).
from conftest import submitted_parameters

from beatsync_fork import audio_mix as fork_audio_mix
from beatsync_fork import music_repeat as M
from beatsync_fork import smart_mix as fork_smart_mix

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SRC = os.path.join(_REPO_ROOT, "src")
_GUI = os.path.join(_SRC, "gui.py")
_PROCESSOR = os.path.join(_SRC, "video_processor.py")
_FFMPEG = os.path.join(_SRC, "ffmpeg_processing.py")
_REPEATER = os.path.join(_SRC, "music_repeater.py")
_PLANNER_PATH = os.path.join(_SRC, "auto_mode", "stage6_av_planner.py")


def _tree(path: str) -> ast.Module:
    with open(path, "r", encoding="utf-8") as handle:
        return ast.parse(handle.read(), filename=path)


def _func(path: str, name: str) -> ast.FunctionDef:
    return next(node for node in ast.walk(_tree(path))
                if isinstance(node, ast.FunctionDef) and node.name == name)


def _body(path: str, name: str) -> str:
    return "\n".join(ast.unparse(statement) for statement in _func(path, name).body)


def _click_kwargs(path: str, button: str) -> dict:
    call = next(node for node in ast.walk(_tree(path))
                if isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute) and node.func.attr == "click"
                # [UX-RENDER-ACTIVITY V1] the RENDER registration, not the interlock's
                # presentation-only one, which is declared first on both render buttons.
                and "fn=_render_interlock_lock" not in ast.unparse(node)
                and isinstance(node.func.value, ast.Name) and node.func.value.id == button)
    return {kw.arg: kw.value for kw in call.keywords}


def _click_inputs(path: str, button: str) -> list:
    return [getattr(node, "id", None) for node in _click_kwargs(path, button)["inputs"].elts]


# ===========================================================================
# 1. THE CONTROL
# ===========================================================================


def test_the_range_is_the_owners_range():
    assert (M.MIN_REPEAT, M.MAX_REPEAT, M.DEFAULT_REPEAT) == (1, 30, 1)


@pytest.mark.parametrize("value,expected", [
    (1, 1), (2, 2), (5, 5), (30, 30),
    # clamped, because the range has meaningful ends
    (31, 30), (1000, 30), (0, 1), (-7, 1),
    # whole floats are a slider's natural output
    (5.0, 5), (30.0, 30),
    # fractional is different in kind: not a request for 4
    (4.5, 1), (0.5, 1), (29.9, 1),
    # non-numbers
    (None, 1), ("", 1), ("abc", 1), ([], 1), ({}, 1), (object(), 1),
    # plain decimal strings, including a negative one, mirror `normalize_control`
    ("7", 7), ("40", 30), ("-3", 1), ("  12  ", 12), ("12.0", 1),
    # NaN and both infinities: `is_integer()` is False for all three
    (float("nan"), 1), (float("inf"), 1), (float("-inf"), 1),
])
def test_normalize_repeat_is_total(value, expected):
    assert M.normalize_repeat(value) == expected


def test_bool_is_rejected_before_int():
    """`True` would otherwise read as 1x (harmlessly) and `False` as 0x, which is not a render."""
    assert M.normalize_repeat(True) == M.DEFAULT_REPEAT
    assert M.normalize_repeat(False) == M.DEFAULT_REPEAT


@pytest.mark.parametrize("value,repeated", [
    (1, False), (1.0, False), (True, False), (None, False), ("nonsense", False),
    (2, True), (30, True), (31, True), ("5", True),
])
def test_is_repeated_answers_only_for_a_genuine_repeat(value, repeated):
    assert M.is_repeated(value) is repeated


# ===========================================================================
# 2. GEOMETRY — exact at 30x, not merely close
# ===========================================================================


def test_cycle_offsets_are_multiples_never_accumulated_sums():
    """A 30x render's last cycle must start at exactly 29 * D, with one rounding step, not 29."""
    duration = 0.1  # deliberately not representable in binary
    offsets = M.cycle_offsets(30, duration)

    assert len(offsets) == 30
    assert offsets[0] == 0.0
    for index, value in enumerate(offsets):
        assert value == index * duration

    # The accumulated alternative really does differ, so this is a measurement rather than taste.
    accumulated = 0.0
    for _ in range(29):
        accumulated += duration
    assert accumulated != offsets[29]


def test_offsets_and_total_degrade_honestly_on_an_unusable_cycle():
    for bad in (None, 0.0, -3.0, float("nan"), float("inf"), "x"):
        assert M.cycle_offsets(5, bad) == (0.0,)
        assert M.total_seconds(5, bad) == 0.0


def test_total_seconds_is_the_repeat_times_the_cycle():
    assert M.total_seconds(5, 210.0) == pytest.approx(1050.0)
    assert M.total_seconds(1, 210.0) == pytest.approx(210.0)
    assert M.total_seconds(30, 180.0) == pytest.approx(5400.0)
    # a malformed count still produces a usable length rather than raising
    assert M.total_seconds("nonsense", 180.0) == pytest.approx(180.0)


def test_temp_audio_bytes_matches_the_documented_master_format():
    """48 kHz x stereo x 24-bit = 288000 B/s, which is what the read-out's warning quotes."""
    assert M.TEMP_AUDIO_BYTES_PER_SECOND == 48_000 * 2 * 3
    assert M.temp_audio_bytes(1.0) == 288_000
    assert M.temp_audio_bytes(5400.0) == 1_555_200_000
    for bad in (None, 0, -1, float("nan"), "x"):
        assert M.temp_audio_bytes(bad) == 0


def test_format_bytes_is_decimal_and_total():
    assert M.format_bytes(1_555_200_000) == "1.6 GB"
    assert M.format_bytes(52_000_000) == "52 MB"
    for bad in (None, "x", float("nan"), -1):
        assert M.format_bytes(bad) == "--"


# ===========================================================================
# 3. THE PRE-RENDER READ-OUT
# ===========================================================================


def test_the_estimate_shows_the_owners_arithmetic():
    """The example from the request: 03:30 x 5 = 17:30."""
    text = M.estimate_markdown(210.0, 5)
    assert "03:30" in text
    assert "x 5" in text
    assert "17:30" in text


def test_the_estimate_says_so_when_the_music_length_is_unknown():
    for unknown in (None, 0.0, -1.0, float("nan"), "x"):
        text = M.estimate_markdown(unknown, 5)
        assert "load a music track" in text
        # and invents no output figure at all
        assert "=" not in text


def test_the_estimate_describes_1x_as_playing_once():
    text = M.estimate_markdown(210.0, 1)
    assert "x 1" in text and "no repeat" in text
    assert "⚠️" not in text


def test_a_long_render_warns_about_length_and_temporary_disk():
    quiet = M.estimate_markdown(210.0, 2)          # 07:00 — under the threshold
    loud = M.estimate_markdown(210.0, 30)          # 1:45:00 — well over it
    assert "⚠️" not in quiet
    assert "⚠️" in loud
    assert "GB" in loud
    assert "1:45:00" in loud


def test_the_warning_threshold_is_the_published_constant():
    assert M.LONG_OUTPUT_WARNING_SECONDS == 15 * 60
    below = M.estimate_markdown(M.LONG_OUTPUT_WARNING_SECONDS / 2.0 - 1.0, 2)
    at = M.estimate_markdown(M.LONG_OUTPUT_WARNING_SECONDS / 2.0, 2)
    assert "⚠️" not in below
    assert "⚠️" in at


def test_the_read_out_never_raises_on_anything():
    for duration in (None, "x", -5, float("inf"), 210.0):
        for count in (None, "x", True, 0, 1, 7, 99, 4.5):
            assert isinstance(M.estimate_markdown(duration, count), str)


# ===========================================================================
# 4. TILING THE TIME-DEPENDENT DATA
# ===========================================================================


def test_extend_times_restamps_each_cycle():
    times = (0.5, 1.0, 1.5)
    extended = M.extend_times(times, 3, 2.0)
    assert extended == (0.5, 1.0, 1.5, 2.5, 3.0, 3.5, 4.5, 5.0, 5.5)


def test_extend_times_is_ascending_for_every_count_up_to_the_maximum():
    times = tuple(index * 0.5 for index in range(1, 9))     # 0.5 .. 4.0, cycle length 4.25
    for count in range(1, M.MAX_REPEAT + 1):
        extended = M.extend_times(times, count, 4.25)
        assert len(extended) == len(times) * count
        assert list(extended) == sorted(extended)


def test_extend_times_degrades_to_empty_rather_than_guessing():
    for bad in (None, "", 5, object()):
        assert M.extend_times(bad, 4, 2.0) == ()


def test_extend_series_tiles_only_what_is_already_beat_aligned():
    aligned = [0.1, 0.2, 0.3]
    assert M.extend_series(aligned, 2, 3) == (0.1, 0.2, 0.3, 0.1, 0.2, 0.3)
    # a frame-rate curve is NOT tiled -- it is handed back as the same object
    curve = [0.0] * 97
    assert M.extend_series(curve, 2, 3) is curve


def test_extend_series_preserves_value_types_exactly():
    flags = [True, False, True]
    tiled = M.extend_series(flags, 2, 3)
    assert tiled == (True, False, True, True, False, True)
    assert all(isinstance(value, bool) for value in tiled)

    labels = ["peak", "low", "medium"]
    assert M.extend_series(labels, 2, 3) == ("peak", "low", "medium", "peak", "low", "medium")


def test_extend_series_at_1x_returns_the_caller_s_own_object():
    """1x must not rebuild an equal container: the legacy path hands on what it was given."""
    values = [1.0, 2.0]
    assert M.extend_series(values, 1, 2) is values


def test_extend_sections_shifts_reindexes_and_closes_every_cycle():
    sections = [
        {"index": 0, "start": 0.0, "end": 4.0, "duration": 4.0, "type": "intro"},
        # Stage 3's last section ends at the ANALYSIS window, a hair short of the rendered cycle.
        {"index": 1, "start": 4.0, "end": 9.998, "duration": 5.998, "type": "outro",
         "dominant_pattern": "sparse"},
    ]
    extended = M.extend_sections(sections, 3, 10.0)

    assert [s["index"] for s in extended] == [0, 1, 2, 3, 4, 5]
    assert [s["type"] for s in extended] == ["intro", "outro"] * 3
    # cycle c spans exactly [c*10, (c+1)*10) -- no hole at a boundary for `_section_at` to fall
    # through, which would otherwise resolve to the FINAL cycle's final section.
    assert extended[0]["start"] == 0.0
    assert extended[1]["end"] == 10.0
    assert extended[2]["start"] == 10.0
    assert extended[3]["end"] == 20.0
    assert extended[4]["start"] == 20.0
    assert extended[5]["end"] == 30.0
    for section in extended:
        assert section["duration"] == pytest.approx(section["end"] - section["start"])
    # interior boundaries are not moved
    assert extended[2]["end"] == pytest.approx(14.0)
    # payload the extension has no business touching rides along
    assert extended[5]["dominant_pattern"] == "sparse"


def test_extend_sections_leaves_no_gap_between_consecutive_sections():
    sections = [
        {"index": 0, "start": 0.0, "end": 3.0, "type": "intro"},
        {"index": 1, "start": 3.0, "end": 7.0, "type": "verse"},
        {"index": 2, "start": 7.0, "end": 9.97, "type": "outro"},
    ]
    extended = M.extend_sections(sections, 5, 10.0)
    assert len(extended) == 15
    for previous, following in zip(extended, extended[1:]):
        assert following["start"] == pytest.approx(previous["end"])
    assert extended[-1]["end"] == pytest.approx(50.0)


def test_extend_sections_skips_malformed_entries_like_the_existing_projections():
    sections = [
        {"index": 0, "start": 0.0, "end": 5.0, "type": "intro"},
        "not a section",
        {"index": 1, "start": 5.0},                       # no end
        {"index": 2, "start": 7.0, "end": 7.0},            # empty
        {"index": 3, "start": 5.0, "end": 10.0, "type": "outro"},
    ]
    extended = M.extend_sections(sections, 2, 10.0)
    assert [s["type"] for s in extended] == ["intro", "outro", "intro", "outro"]


def test_extend_sections_degrades_without_a_cycle_length():
    sections = [{"index": 0, "start": 0.0, "end": 5.0, "type": "intro"}]
    assert M.extend_sections(sections, 4, None) == sections
    assert M.extend_sections(None, 4, 10.0) == []


def test_extend_selection_info_is_tiled_and_repointed():
    sections = M.extend_sections(
        [{"index": 0, "start": 0.0, "end": 5.0, "type": "intro"},
         {"index": 1, "start": 5.0, "end": 10.0, "type": "outro"}], 2, 10.0)
    info = [{"section": {"index": 0}, "selected_count": 3, "beat_count": 9},
            {"section": {"index": 1}, "selected_count": 4, "beat_count": 10}]

    extended = M.extend_selection_info(info, 2, sections)
    assert len(extended) == 4
    assert [entry["section"]["index"] for entry in extended] == [0, 1, 2, 3]
    assert [entry["selected_count"] for entry in extended] == [3, 4, 3, 4]
    # the originals are untouched
    assert info[0]["section"] == {"index": 0}


def test_extend_selection_info_keeps_entries_it_cannot_repoint():
    extended = M.extend_selection_info(["odd", {"selected_count": 1}], 2, [])
    assert len(extended) == 4


def test_extend_selection_info_matches_by_recorded_index_not_by_position():
    """Stage 4 skips a section with no beats, so the two sequences need not line up — and a
    positional mapping would silently re-point an entry at a neighbouring section."""
    sections = M.extend_sections(
        [{"index": 0, "start": 0.0, "end": 4.0, "type": "intro"},
         {"index": 1, "start": 4.0, "end": 7.0, "type": "verse"},
         {"index": 2, "start": 7.0, "end": 10.0, "type": "outro"}], 2, 10.0)
    # Stage 4 produced no entry for the middle section, so entry 1 describes section INDEX 2
    info = [{"section": {"index": 0}, "selected_count": 3},
            {"section": {"index": 2}, "selected_count": 2}]

    extended = M.extend_selection_info(info, 2, sections)

    assert [entry["section"]["index"] for entry in extended] == [0, 2, 3, 5]
    assert [entry["section"]["type"] for entry in extended] == \
        ["intro", "outro", "intro", "outro"]


def test_extend_selection_info_falls_back_to_position_without_a_usable_index():
    sections = M.extend_sections(
        [{"index": 0, "start": 0.0, "end": 5.0, "type": "intro"},
         {"index": 1, "start": 5.0, "end": 10.0, "type": "outro"}], 2, 10.0)
    for bad in ({"index": True}, {"index": "1"}, {"index": -4}, {}, "not a mapping"):
        info = [{"section": bad, "selected_count": 1}, {"section": bad, "selected_count": 1}]
        extended = M.extend_selection_info(info, 2, sections)
        assert [entry["section"]["index"] for entry in extended] == [0, 1, 2, 3], bad


# ===========================================================================
# 5. THE WHOLE BUS
# ===========================================================================


def _bus(beats: int = 8, cycle: float = 8.0) -> tuple:
    """A realistically-shaped `beat_info` with every key the extension reads or must not touch."""
    times = [index * (cycle / beats) for index in range(beats)]
    selected = [times[0], times[3], times[6]]
    beat_series = [round(0.1 * index, 3) for index in range(beats)]
    flags = [index % 2 == 0 for index in range(beats)]
    beat_info = {
        "times": list(times),
        "selected_times": list(selected),
        "tempo": 123.4,
        "sections": [
            {"index": 0, "start": 0.0, "end": 4.0, "duration": 4.0, "type": "intro",
             "dominant_pattern": "sparse"},
            {"index": 1, "start": 4.0, "end": cycle - 0.002, "duration": cycle - 4.002,
             "type": "drop", "dominant_pattern": "kick"},
        ],
        "energy_profile": {
            "beat_energy": list(beat_series),
            "energy_levels": ["low"] * beats,
            "wave": list(beat_series),
            "arc": list(beat_series),
            # frame-rate curves: deliberately a different length
            "rms": [0.0] * 97,
            "spectral_centroid": [0.0] * 97,
            "zcr": [0.0] * 97,
        },
        "rhythm_data": {key: (list(flags) if key.startswith("is_") else list(beat_series))
                        for key in M.RHYTHM_BEAT_SERIES},
        "rhythm_patterns": {0: "sparse", 1: "kick"},
        "selection_info": [{"section": {"index": 0}, "selected_count": 2},
                           {"section": {"index": 1}, "selected_count": 1}],
        "audio_visual_profile": {"tempo": 123.4, "cut_count": 3, "beat_count": beats,
                                 "smart_preset": "rhythmic_flow_gmv_amv"},
        "video_analysis": {"candidates": [{"id": "c0", "video_file": "a.mp4"}]},
        "audio_duration": cycle - 0.002,
        "mode": "auto_v4_audio_visual_rhythmic_planner",
        "creative": {"seed": 0, "cut_density": 50},
        "freestyle": "a frozen declaration",
    }
    return selected, beat_info


def test_the_bus_extension_rewrites_exactly_the_time_dependent_keys():
    selected, beat_info = _bus()
    new_selected, extended = M.extend_beat_info(selected, beat_info, 4, 8.0)

    assert len(extended["times"]) == 8 * 4
    assert len(new_selected) == 3 * 4
    assert extended["selected_times"] == tuple(new_selected)
    assert extended["audio_duration"] == pytest.approx(32.0)
    assert len(extended["sections"]) == 8
    assert sorted(extended["rhythm_patterns"]) == list(range(8))

    for key in M.ENERGY_BEAT_SERIES:
        assert len(extended["energy_profile"][key]) == 8 * 4, key
    for key in M.RHYTHM_BEAT_SERIES:
        assert len(extended["rhythm_data"][key]) == 8 * 4, key
    for key in M.ENERGY_FRAME_SERIES:
        assert len(extended["energy_profile"][key]) == 97, key


def test_the_bus_extension_leaves_everything_else_alone():
    selected, beat_info = _bus()
    _, extended = M.extend_beat_info(selected, beat_info, 4, 8.0)

    for untouched in ("tempo", "audio_visual_profile", "video_analysis", "mode", "creative",
                     "freestyle"):
        assert extended[untouched] is beat_info[untouched], untouched


def test_the_bus_extension_mutates_nothing_it_was_handed():
    selected, beat_info = _bus()
    before_times = list(beat_info["times"])
    before_sections = [dict(section) for section in beat_info["sections"]]
    before_wave = list(beat_info["energy_profile"]["wave"])

    M.extend_beat_info(selected, beat_info, 7, 8.0)

    assert beat_info["times"] == before_times
    assert beat_info["sections"] == before_sections
    assert beat_info["energy_profile"]["wave"] == before_wave
    assert beat_info["audio_duration"] == pytest.approx(7.998)
    assert M.BUS_KEY not in beat_info


def test_the_bus_extension_is_a_no_op_at_1x_and_on_unusable_input():
    selected, beat_info = _bus()
    for count, cycle in ((1, 8.0), (1.0, 8.0), (True, 8.0), (5, None), (5, 0.0), (5, "x")):
        new_selected, extended = M.extend_beat_info(selected, beat_info, count, cycle)
        assert new_selected is selected
        assert extended is beat_info
    # a foreign bus shape is handed straight back rather than raising
    assert M.extend_beat_info(selected, "not a mapping", 5, 8.0) == (selected, "not a mapping")


def test_the_bus_record_states_what_the_render_did():
    selected, beat_info = _bus()
    _, extended = M.extend_beat_info(selected, beat_info, 5, 8.0)

    record = M.bus_record(extended)
    assert record == {
        "repeat": 5,
        "cycle_seconds": 8.0,
        "total_seconds": 40.0,
        "beats_per_cycle": 8,
        "cuts_per_cycle": 3,
    }
    assert M.bus_record(beat_info) is None
    assert M.bus_record(None) is None
    assert M.bus_record({M.BUS_KEY: "nonsense"}) is None


def test_the_summary_line_reports_only_a_real_repeat():
    selected, beat_info = _bus()
    _, extended = M.extend_beat_info(selected, beat_info, 5, 210.0 / 5)

    line = M.summary_line(extended)
    assert line.startswith("🔁 REPEAT MUSIC: 5x")
    assert "03:30" in line          # the 5x total
    assert M.summary_line(beat_info) == ""
    assert M.summary_line(None) == ""
    assert M.summary_line({M.BUS_KEY: {"repeat": 1, "cycle_seconds": 10.0}}) == ""


def test_the_extension_is_deterministic():
    selected, beat_info = _bus()
    first = M.extend_beat_info(selected, beat_info, 9, 8.0)
    second = M.extend_beat_info(selected, beat_info, 9, 8.0)
    assert first[0] == second[0]
    assert first[1]["times"] == second[1]["times"]
    assert first[1]["sections"] == second[1]["sections"]
    assert first[1]["rhythm_data"] == second[1]["rhythm_data"]


def test_the_extension_holds_at_the_maximum_repeat():
    """30x on a realistic grid: alignment, monotonicity and the closing boundary."""
    selected, beat_info = _bus(beats=400, cycle=180.0)
    new_selected, extended = M.extend_beat_info(selected, beat_info, 30, 180.0)

    assert len(extended["times"]) == 12_000
    assert list(extended["times"]) == sorted(extended["times"])
    assert len(new_selected) == len(selected) * 30
    assert extended["audio_duration"] == pytest.approx(5400.0)
    assert extended["sections"][-1]["end"] == pytest.approx(5400.0)
    for key in M.RHYTHM_BEAT_SERIES:
        assert len(extended["rhythm_data"][key]) == 12_000


# ===========================================================================
# 6. THE EXTENDED BUS STILL SATISFIES THE REAL PURE CONSUMERS
#
# Requirement 7: voice and SFX must be placed against the EXTENDED timeline. Both planners read the
# bus through their own projections, and `project_structure` RAISES on a misaligned array rather
# than zipping to the shorter one -- so these are the tests that prove the tiling preserved index
# alignment, using the production projections rather than a restatement of them.
# ===========================================================================


def test_smart_mix_reads_the_extended_structure_without_misalignment():
    selected, beat_info = _bus(beats=64, cycle=64.0)
    _, extended = M.extend_beat_info(selected, beat_info, 6, 64.0)

    structure = fork_smart_mix.project_structure(extended)

    assert len(structure.beat_times) == 64 * 6
    assert len(structure.impact_strength) == 64 * 6
    assert len(structure.is_bar_anchor) == 64 * 6
    assert len(structure.is_phrase_anchor) == 64 * 6
    assert structure.music_duration == pytest.approx(384.0)
    # the sections reach the end of the LAST repetition, not the end of the first
    assert max(section[1] for section in structure.sections) == pytest.approx(384.0)
    # and a lookup late in the music resolves to a real section rather than falling through
    assert structure.section_index_at(380.0) >= 0


def test_smart_mix_would_have_raised_on_a_half_extended_bus():
    """Proves the test above is not vacuous: misalignment really is detected by the production code."""
    selected, beat_info = _bus(beats=64, cycle=64.0)
    _, extended = M.extend_beat_info(selected, beat_info, 6, 64.0)
    broken = dict(extended)
    broken["rhythm_data"] = dict(extended["rhythm_data"])
    broken["rhythm_data"]["impact_strength"] = beat_info["rhythm_data"]["impact_strength"]

    with pytest.raises(fork_smart_mix.SmartMixStructureError):
        fork_smart_mix.project_structure(broken)


def test_audio_layers_sees_the_whole_repeated_music():
    selected, beat_info = _bus(beats=64, cycle=64.0)
    _, extended = M.extend_beat_info(selected, beat_info, 3, 64.0)

    sections = fork_audio_mix.project_sections(extended["sections"])
    beats = fork_audio_mix.project_beat_times(extended["times"])

    assert len(sections) == 6
    assert sections[-1].end == pytest.approx(192.0)
    assert len(beats) == 64 * 3
    assert beats[-1] < 192.0


def test_a_voice_clip_can_be_placed_beyond_the_first_music_cycle():
    """Requirement 9D, at the level the pure planner owns: a clip that cannot fit inside one cycle
    is placed legally once the music is repeated, and the placement really is past the first cycle.
    """
    selected, beat_info = _bus(beats=64, cycle=64.0)
    _, extended = M.extend_beat_info(selected, beat_info, 5, 64.0)
    sections = fork_audio_mix.project_sections(extended["sections"])
    beats = fork_audio_mix.project_beat_times(extended["times"])
    config = fork_audio_mix.AudioMixConfig(start_delay_seconds=0.0, min_gap_seconds=1.0,
                                           avoid_drops=False)
    voices = tuple(
        fork_audio_mix.VoiceInput(index=index, path=f"{index:02d}.wav", duration=50.0)
        for index in range(5)
    )

    plan = fork_audio_mix.plan_voice_placements(
        music_duration=extended["audio_duration"], beat_times=beats, sections=sections,
        voices=voices, config=config)

    assert not isinstance(plan, fork_audio_mix.PlacementFailure)
    assert len(plan.placements) >= 4
    assert max(p.start for p in plan.placements) > 64.0, "no voice reached a later repetition"
    for placement in plan.placements:
        assert placement.start + placement.duration <= extended["audio_duration"] + 1e-9


# ===========================================================================
# 7. THE REAL FRAME-LOCK, OVER AN EXTENDED TIMELINE
#
# Requirement 6: quantise ABSOLUTE positions against the output FPS and accumulate no drift. The
# production function is AST-extracted rather than reimplemented, so this cannot pass against a
# paraphrase of it.
# ===========================================================================


@pytest.fixture(scope="module")
def frame_lock():
    pytest.importorskip("numpy", reason="the frame-locked timeline is numpy-based")
    import numpy

    namespace = {"np": numpy}
    wanted = {"seconds_to_frame_count": _func(_FFMPEG, "seconds_to_frame_count"),
              "build_frame_aligned_cut_timeline": _func(
                  _PROCESSOR, "build_frame_aligned_cut_timeline")}
    module = ast.Module(body=list(wanted.values()), type_ignores=[])
    exec(compile(module, _PROCESSOR, "exec"), namespace)  # noqa: S102
    return namespace["build_frame_aligned_cut_timeline"]


@pytest.mark.parametrize("fps", [25.0, 30.0, 23.976])
@pytest.mark.parametrize("repeat", [1, 2, 3, 5, 30])
def test_the_extended_timeline_quantises_without_accumulating_drift(frame_lock, fps, repeat):
    import numpy

    cycle = 7.3                                 # not frame-aligned at any of the three rates
    cuts = tuple(round(0.37 * index, 4) for index in range(1, 20) if 0.37 * index < cycle)
    extended = M.extend_times(cuts, repeat, cycle)
    total = M.total_seconds(repeat, cycle)

    cut_times, segment_frames, segment_durations, _dropped = frame_lock(
        numpy.asarray(extended, dtype=float), total, fps)

    # [FORK] Digital-Union (FUN R10 A/V End Alignment): AMENDED. This read `int(round(total * fps))`
    # and asserted the timeline ends exactly there -- which is the behaviour the milestone corrected,
    # not a property to preserve. `cycle = 7.3` is deliberately not frame-aligned at any of the three
    # rates, so `round` lands PAST the audio on many of these combinations, and final assembly's
    # `-shortest` then discarded the overhang. The timeline now stops at the last frame that still
    # ends within the audio, so the expectation is the clamped end rather than the rounded one.
    end_frame = int(round(total * fps))
    if end_frame > 1 and end_frame / fps > total + 1e-9:
        end_frame -= 1
    assert end_frame / fps <= total + 1e-9, "the timeline must never end past the audio"
    # every segment length is a FRAME DIFFERENCE, so the sum is the end frame exactly
    assert int(sum(segment_frames)) == end_frame
    assert len(segment_durations) == len(segment_frames) == len(cut_times) - 1
    # and the absolute positions are the quantised originals -- no cumulative error at cycle 30
    assert cut_times[0] == 0.0
    assert cut_times[-1] == pytest.approx(end_frame / fps)
    for value in cut_times[1:-1]:
        frame = round(value * fps)
        assert abs(value - frame / fps) < 1e-9
    assert list(cut_times) == sorted(cut_times)


def test_a_repeated_timeline_produces_proportionally_more_segments(frame_lock):
    import numpy

    cycle, fps = 7.3, 30.0
    cuts = tuple(round(0.37 * index, 4) for index in range(1, 20) if 0.37 * index < cycle)
    counts = {}
    for repeat in (1, 2, 5):
        extended = numpy.asarray(M.extend_times(cuts, repeat, cycle), dtype=float)
        _, frames, _, _ = frame_lock(extended, M.total_seconds(repeat, cycle), fps)
        counts[repeat] = len(frames)

    assert counts[2] > counts[1]
    assert counts[5] > counts[2]
    # roughly linear: a 5x render plans about five cycles' worth of cuts, never one cycle's
    assert counts[5] >= 4 * counts[1]


# ===========================================================================
# 8. THE REAL STAGE 6 PLANNER OVER AN EXTENDED TIMELINE
#
# Requirements 6 (new shots, not a repeat of cycle 1), I (same seed -> same plan) and J (cycle 2 is
# not a byte-for-byte duplicate of cycle 1 when the library offers enough choices).
# ===========================================================================


@pytest.fixture(scope="module")
def planner():
    pytest.importorskip("numpy", reason="the Stage 6 planner is numpy-based")
    spec = importlib.util.spec_from_file_location("stage6_planner_r10", _PLANNER_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _candidate_pool(count: int = 60) -> list:
    return [{
        "id": f"cand_{index:03d}",
        "video_file": f"C:/library/source_{index % 12:02d}.mp4",
        "source_name": f"source_{index % 12:02d}",
        "scene_index": index % 5,
        "duration": 4.0,
        "video_duration": 90.0,
        "start": 5.0 + index,
        "center": 6.0 + index,
        "peak_time": 6.5 + index,
        "quality_score": 0.50 + (index % 9) * 0.02,
        "action_score": 0.40 + (index % 7) * 0.03,
        "beauty_score": 0.35 + (index % 5) * 0.04,
        "tension_score": 0.30 + (index % 11) * 0.02,
        "soft_score": 0.25 + (index % 4) * 0.05,
        "motion": 0.20 + (index % 6) * 0.06,
        "brightness": 0.45 + (index % 3) * 0.05,
        "tags": ["action"] if index % 3 == 0 else ["soft"],
        "ai_analyzed": index % 2 == 0,
    } for index in range(count)]


def _plan_over_repeat(planner, frame_lock, repeat, seed=0, pool=None):
    import numpy

    cycle, fps = 24.0, 30.0
    selected, beat_info = _bus(beats=96, cycle=cycle)
    beat_info = dict(beat_info)
    beat_info["video_analysis"] = {"candidates": pool if pool is not None else _candidate_pool()}
    beat_info["creative"] = {"seed": seed}
    # a realistic cut grid: every fourth beat
    selected = [beat_info["times"][index] for index in range(0, 96, 4)]

    new_selected, extended = M.extend_beat_info(selected, beat_info, repeat, cycle)
    if repeat <= 1:
        new_selected, extended = selected, beat_info
    total = M.total_seconds(repeat, cycle) or (cycle - 0.002)

    cut_times, _frames, durations, _dropped = frame_lock(
        numpy.asarray(list(new_selected), dtype=float), total, fps)
    plan = planner.build_planned_clip_sequence(
        cut_times=cut_times, segment_durations=durations, beat_info=extended,
        video_files=[f"C:/library/source_{index:02d}.mp4" for index in range(12)])
    return plan, cut_times


def test_the_planner_covers_the_whole_extended_timeline(planner, frame_lock):
    """Requirement 6: Stage 6 plans across ALL of 0..N*D, not just the first cycle."""
    plan, cut_times = _plan_over_repeat(planner, frame_lock, 5)

    assert len(plan) == len(cut_times) - 1
    assert plan[-1]["audio_end"] == pytest.approx(cut_times[-1])
    assert plan[-1]["audio_start"] > 4 * 24.0, "the last planned cut is not in the last repetition"
    # and every segment has a real source moment
    assert all(item["video_file"] for item in plan)


def test_later_cycles_are_not_a_duplicate_of_the_first(planner, frame_lock):
    """Requirement J. The MUSICAL cut positions repeat; the visual sequence must not.

    The comparison is over the per-cut `(video_file, candidate_id)` pairs of cycle 1 against cycle 2,
    aligned cut for cut — so a reordering, a shift or a partial change all count as different, and
    only a genuinely identical re-selection would fail this.
    """
    plan, _cut_times = _plan_over_repeat(planner, frame_lock, 3)
    per_cycle = len(plan) // 3
    assert per_cycle >= 20, "the fixture must plan enough cuts for this to mean anything"

    def shots(cycle):
        return [(item["video_file"], item["candidate_id"])
                for item in plan[cycle * per_cycle:(cycle + 1) * per_cycle]]

    first, second, third = shots(0), shots(1), shots(2)
    assert second != first
    assert third != first
    assert third != second
    # and it is not a near-miss either: most of the second cycle's cuts differ
    differing = sum(1 for a, b in zip(first, second) if a != b)
    assert differing >= per_cycle // 2, (differing, per_cycle)


def test_the_same_seed_and_inputs_reproduce_the_same_extended_plan(planner, frame_lock):
    """Requirement I, at every seed branch: legacy argmax (0) and the seeded top-K draw."""
    for seed in (0, 381944):
        first, _ = _plan_over_repeat(planner, frame_lock, 4, seed=seed)
        second, _ = _plan_over_repeat(planner, frame_lock, 4, seed=seed)
        assert [(i["video_file"], i["candidate_id"], i["start_time"]) for i in first] == \
               [(i["video_file"], i["candidate_id"], i["start_time"]) for i in second]


def test_a_repeated_render_keeps_spreading_across_sources(planner, frame_lock):
    """Requirement 6: normal source diversity and repetition avoidance survive the longer timeline."""
    plan, _ = _plan_over_repeat(planner, frame_lock, 4)
    sources = {item["video_file"] for item in plan}
    assert len(sources) >= 8, sources
    # no two ADJACENT cuts come from the same candidate moment
    for previous, following in zip(plan, plan[1:]):
        assert previous["candidate_id"] != following["candidate_id"]


def test_a_one_shot_library_repeats_because_it_has_nothing_else_and_that_is_honest(planner,
                                                                                  frame_lock):
    """The J requirement is conditional — "when the source library offers enough choices".

    With a single candidate there is nothing to vary, so the cycles ARE identical. Pinning that
    explicitly stops the test above from being read as a promise the planner cannot keep, and proves
    the difference it measures comes from the library rather than from randomness.
    """
    pool = [dict(_candidate_pool(1)[0])]
    plan, _ = _plan_over_repeat(planner, frame_lock, 2, pool=pool)
    per_cycle = len(plan) // 2
    assert {item["candidate_id"] for item in plan} == {"cand_000"}
    assert [i["video_file"] for i in plan[:per_cycle]] == \
           [i["video_file"] for i in plan[per_cycle:per_cycle * 2]]


# ===========================================================================
# 9. THE RUNTIME MODULE — argv, structure, and loud failure
# ===========================================================================


@pytest.fixture(scope="module")
def repeater_builders():
    """The three dependency-free argv/list builders, executed out of the real source."""
    wanted = {name: _func(_REPEATER, name)
              for name in ("build_decode_command", "build_concat_command", "build_concat_list")}
    namespace = {
        "FFMPEG_PATH": r"C:\bin\ffmpeg.exe",
        "CYCLE_CODEC": "pcm_s24le",
        "CYCLE_SAMPLE_RATE": 48_000,
        "CYCLE_CHANNELS": 2,
    }
    module = ast.Module(body=list(wanted.values()), type_ignores=[])
    exec(compile(module, _REPEATER, "exec"), namespace)  # noqa: S102
    return namespace


def test_the_decode_argv_takes_the_music_stream_and_the_master_format(repeater_builders):
    argv = repeater_builders["build_decode_command"](r"C:\music\song.mp3", r"C:\tmp\cycle.wav")

    assert argv[0] == r"C:\bin\ffmpeg.exe"
    assert argv[-1] == r"C:\tmp\cycle.wav"
    assert "-nostdin" in argv and "-y" in argv
    # cover art in an MP3 presents a video stream, and an MKV may carry several audio tracks
    assert "-vn" in argv
    assert argv[argv.index("-map") + 1] == "0:a:0"
    assert argv[argv.index("-c:a") + 1] == "pcm_s24le"
    assert argv[argv.index("-ar") + 1] == "48000"
    assert argv[argv.index("-ac") + 1] == "2"
    # the input comes before the encoder options -- the V1-A preview defect, not repeated here
    assert argv.index("-i") < argv.index("-c:a")


def test_the_concat_argv_is_a_stream_copy_of_the_list(repeater_builders):
    argv = repeater_builders["build_concat_command"](r"C:\tmp\list.txt", r"C:\tmp\out.wav")
    assert argv[argv.index("-f") + 1] == "concat"
    assert argv[argv.index("-safe") + 1] == "0"
    assert argv[argv.index("-i") + 1] == r"C:\tmp\list.txt"
    assert argv[argv.index("-c") + 1] == "copy"
    assert argv[-1] == r"C:\tmp\out.wav"
    # a re-encode here would requantise every repetition and could introduce a boundary artefact
    for forbidden in ("-c:a", "pcm_s24le", "-ar", "-af"):
        assert forbidden not in argv, forbidden


def test_the_concat_list_names_the_cycle_exactly_once_per_repetition(repeater_builders):
    text = repeater_builders["build_concat_list"](r"C:\tmp\cycle.wav", 5)
    lines = text.splitlines()
    assert len(lines) == 5
    assert all(line == "file 'C:/tmp/cycle.wav'" for line in lines)


def test_the_concat_list_escapes_a_quote_in_the_path(repeater_builders):
    text = repeater_builders["build_concat_list"]("/tmp/o'brien/cycle.wav", 2)
    assert text.splitlines() == ["file '/tmp/o'\\''brien/cycle.wav'"] * 2


#: [FORK] Auto Repeat to Fit V1: `build_repeated_music` is now `prepare_cycle` +
#: `repeat_prepared_cycle`, because automatic mode needs the MEASURED cycle one decision earlier
#: than R10 needed it. The four contracts below are **unchanged in substance** and are re-expressed
#: over the composition rather than over one body: each is asserted where it now lives, and
#: `build_repeated_music` is separately held to still compose exactly these two in this order. That
#: is deliberately not the same as relaxing them to "somewhere in the module" — each assertion
#: still names the one function that owns it.
_REPEATER_PHASES = ("prepare_cycle", "repeat_prepared_cycle")


def _repeater_phase_bodies() -> str:
    return "\n".join(_body(_REPEATER, name) for name in _REPEATER_PHASES)


def test_build_repeated_music_still_composes_exactly_the_two_phases_in_order():
    """The split is an extraction, not a re-plumbing: the entry point is still one decode followed
    by one concatenate, and nothing else gained a decode."""
    body = _body(_REPEATER, "build_repeated_music")
    assert "prepare_cycle(" in body
    assert "repeat_prepared_cycle(" in body
    assert body.index("prepare_cycle(") < body.index("repeat_prepared_cycle(")
    # the cycle it decoded is its own to discard, and it discards it on every path
    node = _func(_REPEATER, "build_repeated_music")
    finals = [t for t in ast.walk(node) if isinstance(t, ast.Try) and t.finalbody]
    text = "\n".join(ast.unparse(s) for t in finals for s in t.finalbody)
    assert "discard_repeated_master(prepared.path)" in text
    # Exactly ONE call site each in the whole module, so there is still one answer to "how long is
    # one repetition?" and one to "how is the master built". Counted over calls rather than text,
    # because each name also appears once as its own `def`.
    calls = [ast.unparse(n.func) for n in ast.walk(_tree(_REPEATER)) if isinstance(n, ast.Call)]
    assert calls.count("build_decode_command") == 1
    assert calls.count("build_concat_command") == 1


def test_the_repeater_verifies_the_arithmetic_against_the_artifact():
    """A master that is not exactly N cycles long would shift every cut after the first repetition,
    so the drift check is a contract rather than a sanity check."""
    body = _body(_REPEATER, "repeat_prepared_cycle")
    assert "DURATION_TOLERANCE_SECONDS" in body
    assert "probe_duration(master_path" in body
    assert "total_seconds(count, cycle_seconds)" in body
    assert "ms drift" in body


@pytest.mark.parametrize("function", ("build_repeated_music", "repeat_prepared_cycle"))
def test_the_repeater_refuses_1x_rather_than_silently_doing_nothing(function):
    """Both halves refuse, and the ENTRY POINT refuses before it decodes anything.

    The second half is what a mis-wired caller actually reaches; the first is what keeps a 1x
    render from paying for a decode it will not use. `prepare_cycle` deliberately does NOT refuse —
    it takes no count at all, because automatic mode legitimately decodes a cycle and then resolves
    1x.
    """
    body = _body(_REPEATER, function)
    assert "MIN_REPEAT" in body
    marker = ("prepare_cycle(" if function == "build_repeated_music"
              else "started = time.perf_counter()")
    assert body.index("MIN_REPEAT") < body.index(marker)
    assert "MIN_REPEAT" not in _body(_REPEATER, "prepare_cycle")


@pytest.fixture(scope="module")
def repeater():
    """The whole of `music_repeater`'s module body, executed against stubbed runtime imports.

    [FORK] Auto Repeat to Fit R2. The module imports `ffmpeg_processing`, which pulls in the
    portable runtime, so it cannot be imported on a bare interpreter. Every module-level
    definition is extracted instead — functions, classes and constants alike — and the handful of
    names that came from `import` statements are supplied. Extracting *everything* rather than a
    named list is deliberate: a list is a contract that silently goes stale, and the one thing this
    fixture must never do is omit the very helper a guard under test calls (which is exactly how
    `audio_mixdown`'s harness hid a NameError in this same milestone).

    The real cancellation type, the real pure siblings and the real capacity calculator are used;
    only `subprocess`, the two binary paths and the clock are the test's.
    """
    import dataclasses                                       # noqa: PLC0415
    import shutil                                            # noqa: PLC0415
    import subprocess                                        # noqa: PLC0415
    import sys                                               # noqa: PLC0415
    import time                                              # noqa: PLC0415
    import types                                             # noqa: PLC0415
    import uuid                                              # noqa: PLC0415

    from beatsync_fork import audio_master as fork_audio_master   # noqa: PLC0415
    from beatsync_fork import render_worker as fork_render_worker  # noqa: PLC0415

    with open(_REPEATER, "r", encoding="utf-8") as handle:
        tree = ast.parse(handle.read(), filename=_REPEATER)
    body = [node for node in tree.body
            if not isinstance(node, (ast.Import, ast.ImportFrom))]

    # A real module object, registered under its own name: `@dataclass` resolves a class's string
    # annotations through `sys.modules[cls.__module__]`, so exec'ing into a bare dict makes
    # `PreparedCycle` fail to build at all. Measured, not anticipated.
    name = "music_repeater_under_test"
    module = types.ModuleType(name)
    module.__dict__.update({
        "os": os, "shutil": shutil, "subprocess": subprocess, "time": time, "uuid": uuid,
        "dataclass": dataclasses.dataclass,
        "FFMPEG_PATH": r"C:\bin\ffmpeg.exe",
        "FFPROBE_PATH": r"C:\bin\ffprobe.exe",
        "fork_music_repeat": M,
        "fork_capacity": fork_audio_master,
        "RenderCancelled": fork_render_worker.RenderCancelled,
    })
    sys.modules[name] = module
    try:
        exec(compile(ast.Module(body=body, type_ignores=[]), _REPEATER, "exec"),  # noqa: S102
             module.__dict__)
        # The extraction is only trustworthy if it actually produced the surface under test.
        for wanted in ("prepare_cycle", "repeat_prepared_cycle", "build_repeated_music",
                       "cycle_capacity", "repeat_capacity", "read_cycle_geometry",
                       "_verify_cycle_geometry", "_verify_repeated_frames",
                       "_refuse_for_capacity", "MusicRepeatError", "MusicRepeatRequestError",
                       "PreparedCycle"):
            assert hasattr(module, wanted), f"{wanted} is not at module level in music_repeater.py"
        yield module
    finally:
        sys.modules.pop(name, None)


def _canonical_wav(path: str, seconds: float = 1.0, *, declared_frames=None,
                   channels: int = 2, rate: int = 48_000, bits: int = 24,
                   payload_frames=None) -> str:
    """A real canonical-format WAV on disk, with header and payload independently controllable.

    `declared_frames` writes a `data` size that disagrees with the bytes actually present, which is
    how a **truncated** decode is reproduced without killing an FFmpeg mid-write.
    """
    width = bits // 8
    frames = int(round(seconds * rate)) if payload_frames is None else int(payload_frames)
    declared = frames if declared_frames is None else int(declared_frames)
    data = b"\x00" * (frames * channels * width)
    fmt = struct.pack("<HHIIHH", 1, channels, rate, rate * channels * width,
                      channels * width, bits)
    body = (b"fmt " + struct.pack("<I", len(fmt)) + fmt
            + b"data" + struct.pack("<I", declared * channels * width) + data)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as handle:
        handle.write(b"RIFF" + struct.pack("<I", 4 + len(body)) + b"WAVE" + body)
    return path


class _Cancelling:
    """A lifecycle whose token is already set, as `RenderLifecycle` would present it."""

    def cancel_requested(self):
        return True

    def raise_if_cancelled(self):
        from beatsync_fork.render_worker import RenderCancelled    # noqa: PLC0415
        raise RenderCancelled("stopped")


@pytest.mark.parametrize("function", _REPEATER_PHASES)
def test_a_cancellation_is_never_retyped_as_a_repeat_failure(repeater, tmp_path, function):
    """A user's Stop must not be reported as a problem with their repeat count.

    Asserted on BOTH phases, because both run a cancellable child and either can be the one a Stop
    lands in.

    [FORK] Auto Repeat to Fit R2 / F2. This was an AST assertion pinning the literal handler tuple
    `(MusicRepeatError, RenderCancelled)`, and R2 widened both handlers to `BaseException` so that
    an *unexpected* exception also discards its partial write. The pin would have failed on a
    change that makes the module strictly safer, which is the signature of a test that pinned the
    spelling rather than the property — so it is replaced by the property itself, driven for real:
    a cancellation propagates with its own type, and nothing partial is left behind.
    """
    from beatsync_fork.render_worker import RenderCancelled         # noqa: PLC0415

    session = tmp_path / "session"
    session.mkdir()
    music = _canonical_wav(str(tmp_path / "music.wav"), 1.0)

    if function == "prepare_cycle":
        call = lambda: repeater.prepare_cycle(                      # noqa: E731
            music, str(session), lifecycle=_Cancelling())
    else:
        cycle = repeater.PreparedCycle(path=music, cycle_seconds=1.0, prepare_seconds=0.0,
                                       frames=48_000)
        call = lambda: repeater.repeat_prepared_cycle(               # noqa: E731
            cycle, 3, str(session), lifecycle=_Cancelling())

    with pytest.raises(RenderCancelled):
        call()
    assert not isinstance(_caught(call), repeater.MusicRepeatError), \
        "a Stop was re-typed as a repeat failure"
    # ...and the frame that was interrupted left nothing behind in the session folder.
    assert sorted(p.name for p in session.iterdir()) == []


def _caught(call):
    try:
        call()
    except BaseException as exc:                                    # noqa: BLE001
        return exc
    raise AssertionError("expected an exception")


def test_the_repeater_cleans_up_its_own_intermediates_on_every_path():
    """Every intermediate is discarded by the frame that created it, and by no other.

    The ownership split is the point: the concat list belongs to `repeat_prepared_cycle`, the
    partial decode to `prepare_cycle`, and the decoded cycle to whoever asked for it --
    `build_repeated_music` for a manual repeat, `_process_video_impl` for an automatic one.
    `repeat_prepared_cycle` must NOT remove the cycle, because on the automatic path that same
    cycle may have answered thirty feasibility questions and is not its to retire.
    """
    for function, expected in (("repeat_prepared_cycle", "discard_repeated_master(list_path)"),
                               ("build_repeated_music",
                                "discard_repeated_master(prepared.path)")):
        node = _func(_REPEATER, function)
        finals = [t for t in ast.walk(node) if isinstance(t, ast.Try) and t.finalbody]
        assert finals, f"{function}: no try/finally"
        text = "\n".join(ast.unparse(s) for t in finals for s in t.finalbody)
        assert expected in text, function
    # the partial decode is discarded by the phase that wrote it
    assert "discard_repeated_master(cycle_path)" in _body(_REPEATER, "prepare_cycle")
    # and the concatenate phase never retires a cycle it did not decode
    assert "discard_repeated_master(cycle" not in _body(_REPEATER, "repeat_prepared_cycle")


def _executable_source(path: str) -> str:
    """The module's code with every docstring and comment removed.

    Needed because these modules deliberately *name* in prose the things they must never *do* —
    `music_repeater`'s docstring explains why the master is not in `get_processing_dir()` and why it
    does not import `audio_mixdown`'s runner — so a substring check over the raw file would be
    satisfied by the explanation itself. Unparsing the AST drops comments, and the docstrings are
    stripped explicitly.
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


def test_the_master_never_goes_into_the_processing_directory():
    """`create_music_video` clears `get_processing_dir()` at the start of every render."""
    code = _executable_source(_REPEATER)
    assert "get_processing_dir" not in code
    assert "PROCESSING_DIR" not in code
    assert "session_dir" in _body(_REPEATER, "repeated_master_path")


def test_the_repeat_error_is_its_own_type_not_an_audio_layers_one():
    """The three `except audio_mixdown.AudioMixError` handlers in the render body must keep meaning
    exactly what they mean today: a problem with the operator's voice clips or SFX library."""
    tree = _tree(_REPEATER)
    classes = {node.name: [ast.unparse(base) for base in node.bases]
               for node in ast.walk(tree) if isinstance(node, ast.ClassDef)}
    assert classes["MusicRepeatError"] == ["Exception"]
    code = _executable_source(_REPEATER)
    assert "audio_mixdown" not in code
    assert "AudioMixError" not in code


def test_the_repeater_owns_exactly_one_popen():
    """Each runtime module keeps its own small cancellable runner; a handle belongs to its frame."""
    code = _executable_source(_REPEATER)
    assert code.count("subprocess.Popen") == 1
    assert "_run_media_command" not in code
    imported = {alias.name for node in ast.walk(_tree(_REPEATER))
                if isinstance(node, ast.Import) for alias in node.names}
    imported |= {node.module for node in ast.walk(_tree(_REPEATER))
                 if isinstance(node, ast.ImportFrom) and node.module}
    assert "audio_mixdown" not in imported


def test_the_pure_module_imports_nothing_but_the_stdlib_and_one_sibling():
    """`beatsync_fork` is stdlib-only by rule; the one sibling is reused so there is a single clock
    formatter rather than two that can disagree. (The package-wide guard in
    `test_no_runtime_dependency.py` enforces the rule itself; this records the intent.)"""
    tree = _tree(os.path.join(_SRC, "beatsync_fork", "music_repeat.py"))
    modules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
    assert modules == {"__future__", "typing", "beatsync_fork.audio_mix"}, modules


def test_the_pure_module_performs_no_io_and_reads_no_clock():
    code = _executable_source(os.path.join(_SRC, "beatsync_fork", "music_repeat.py"))
    for forbidden in ("subprocess", "open(", "os.path", "os.makedirs", "numpy", "time.",
                      "random.", "Popen", "unlink", "remove("):
        assert forbidden not in code, forbidden


# ===========================================================================
# 10. THE GUI SEAM — 1x IS STRUCTURALLY THE LEGACY RENDER
# ===========================================================================


REPEAT_GLOBALS = ("music_repeater", "fork_music_repeat")


def test_every_repeat_statement_in_the_render_body_is_behind_a_repeat_guard():
    """**The most important test in R10.**

    "1x changes nothing" must be a property of the code's shape, not of the values flowing through
    it. Every reference to either new module inside `_process_video_impl` has to sit inside an `if`
    whose condition is a repeat guard — `music_repeat > 1` for the work, `repeated_master_path` for
    the cleanup and the panel line — so a 1x render does not resolve either module, build any file,
    rebuild any array or execute one added statement.

    This is also what keeps the established exec-based harnesses valid: several suites run the real
    `_process_video_impl` against a synthesised namespace that contains neither module, and they
    pass precisely because a 1x render never looks them up.

    [FORK] Auto Repeat to Fit V1 adds **two more guard conditions, by exact name**:
    `auto_repeat` (the operator's declaration) and `auto_repeat_cycle is not None` (the decoded
    cycle, which only automatic mode has). The property is unchanged and so is its purpose — a
    Strict / Skip / Trim render at any repeat count still resolves neither module from any added
    statement. It is widened by naming the new guards rather than by relaxing the check, which is
    the whole difference between extending this test and defeating it.
    """
    impl = _func(_GUI, "_process_video_impl")
    allowed_tests = {"music_repeat > 1", "repeated_master_path",
                     "auto_repeat", "auto_repeat_cycle is not None"}

    guarded: set[int] = set()
    for node in ast.walk(impl):
        if isinstance(node, ast.If) and ast.unparse(node.test) in allowed_tests:
            for inner in ast.walk(node):
                guarded.add(id(inner))

    found = 0
    for node in ast.walk(impl):
        if isinstance(node, ast.Name) and node.id in REPEAT_GLOBALS:
            found += 1
            assert id(node) in guarded, (
                f"{node.id} is referenced outside a repeat guard at line {node.lineno}")
    assert found >= 4, "the repeat block was not found at all"


def test_the_analysis_runs_before_the_repeat_and_is_handed_the_original_music():
    """Stages 1-5 see the operator's own file, once, whatever the repeat count is."""
    source = _body(_GUI, "_process_video_impl")
    analyse = source.index("analyze_beats_auto(")
    repeat = source.index("music_repeater.build_repeated_music(")
    render = source.index("create_music_video(")
    assert analyse < repeat < render

    impl = _func(_GUI, "_process_video_impl")
    for node in ast.walk(impl):
        if isinstance(node, ast.Call) and ast.unparse(node.func) == "analyze_beats_auto":
            rendered = ast.unparse(node)
            assert ast.unparse(node.args[0]) == "local_audio_path"
            for forbidden in ("music_repeat", "repeat", "repeated_master_path",
                              "music_repeater"):
                assert forbidden not in rendered, rendered
            break
    else:
        raise AssertionError("analyze_beats_auto is not called")


def test_the_repeated_master_is_written_into_the_session_dir_and_discarded_in_the_finally():
    impl = _func(_GUI, "_process_video_impl")
    for node in ast.walk(impl):
        if isinstance(node, ast.Call) and "build_repeated_music" in ast.unparse(node.func):
            kwargs = {kw.arg: ast.unparse(kw.value) for kw in node.keywords}
            assert kwargs["session_dir"] == "session_dir"
            assert kwargs["music_path"] == "local_audio_path"
            assert kwargs["lifecycle"] == "lifecycle"
            break
    else:
        raise AssertionError("build_repeated_music is not called")

    source = _body(_GUI, "_process_video_impl")
    assert source.index("repeated_master_path = None") < source.index("try:")
    finals = [t for t in ast.walk(impl) if isinstance(t, ast.Try) and t.finalbody]
    text = "\n".join(ast.unparse(statement) for t in finals for statement in t.finalbody)
    assert "music_repeater.discard_repeated_master(repeated_master_path)" in text


def test_a_repeat_failure_stops_the_render_and_never_falls_back_to_one_repetition():
    impl = _func(_GUI, "_process_video_impl")
    for handler in ast.walk(impl):
        if (isinstance(handler, ast.ExceptHandler) and handler.type is not None
                and ast.unparse(handler.type) == "music_repeater.MusicRepeatError"):
            block = "\n".join(ast.unparse(statement) for statement in handler.body)
            assert "RenderOutcomeKind.UNKNOWN_FATAL" in block
            assert "return (None," in block
            assert "Repeat Music" in block
            # no silent fallback: nothing here resumes with the original music
            assert "pass" not in block
            break
    else:
        raise AssertionError("no MusicRepeatError handler in the render body")


def test_the_mixdown_and_the_renderer_receive_the_repeated_master():
    """Requirement 7: voice and SFX are placed against the music that will actually play."""
    impl = _func(_GUI, "_process_video_impl")
    calls = {}
    for node in ast.walk(impl):
        if isinstance(node, ast.Call):
            name = ast.unparse(node.func)
            if name.endswith("build_mixed_master"):
                calls["mix"] = {kw.arg: ast.unparse(kw.value) for kw in node.keywords}
            elif name == "create_music_video":
                calls["render"] = ast.unparse(node.args[0])
    assert calls["mix"]["music_path"] == "render_audio_path"
    assert calls["mix"]["music_duration"] == "music_duration"
    assert calls["mix"]["beat_times"] == "beat_times"
    assert calls["render"] == "render_audio_path"

    source = _body(_GUI, "_process_video_impl")
    # `beat_times` is read off the bus AFTER the extension, so it is the extended grid
    assert source.index("music_repeater.build_repeated_music(") < \
        source.index("beat_times = beat_info.get('times', selected_beats)")


def test_the_extension_rebinds_both_the_cuts_and_the_bus():
    source = _body(_GUI, "_process_video_impl")
    assert ("selected_beats, beat_info = fork_music_repeat.extend_beat_info("
            in source.replace("\n", "").replace("    ", " ")) or \
        "fork_music_repeat.extend_beat_info(" in source
    impl = _func(_GUI, "_process_video_impl")
    for node in ast.walk(impl):
        if (isinstance(node, ast.Assign)
                and "extend_beat_info" in ast.unparse(node.value)):
            assert ast.unparse(node.targets[0]) == "(selected_beats, beat_info)"
            # and it is given the MEASURED cycle length, never the analysis window's duration
            assert "repeated.cycle_seconds" in ast.unparse(node.value)
            assert "audio_duration" not in ast.unparse(node.value)
            break
    else:
        raise AssertionError("extend_beat_info is not called")


# ===========================================================================
# 11. THE WIRING CONTRACT
# ===========================================================================


@pytest.mark.parametrize("button,handler", [
    ("process_btn", "process_video_guarded"),
    ("render_selected_variants_btn", "render_selected_variants_guarded"),
])
def test_both_render_events_pass_the_repeat_at_the_same_index_as_the_signature(button, handler):
    """Gradio matches positionally, so the click list and the signature are one contract."""
    inputs = _click_inputs(_GUI, button)
    # [FORK] R17-A: the SUBMITTED parameters. The notification layer appended a `gr.Request`
    # parameter that Gradio INJECTS, so it is deliberately absent from `inputs`; comparing it
    # against a widget would assert the opposite of this contract. See `tests/conftest.py`.
    args = submitted_parameters(_func(_GUI, handler))
    assert "repeat_music" in inputs, button
    assert inputs.index("repeat_music") == args.index("repeat_music"), (button, handler)
    # Appended in both at the same index, so no pre-existing positional index moved.
    #
    # [FORK] R16: it is no longer the LAST entry, and that is the discipline working rather than
    # breaking. Music Playlist Mode appended `music_source` and `playlist_state` after it, in the
    # click list and the signature together, so `repeat_music` keeps exactly the index it had at
    # R10 -- which is the property this assertion actually protects. (R7.3's `voice_overflow` went
    # through the same amendment when R10 itself appended; see `test_r7_3s_policy_did_not_move`.)
    assert inputs[-3] == "repeat_music"
    assert args[-3] == "repeat_music"
    assert inputs[-2:] == ["music_source", "playlist_state"], inputs[-3:]
    assert args[-2:] == ["music_source", "playlist_state"], args[-3:]
    # ...and the injected parameter is genuinely the only thing after it, so the exclusion above
    # cannot become a way to hide a widget argument this contract should have caught.
    all_args = [arg.arg for arg in _func(_GUI, handler).args.args]
    assert all_args == args + ["request"], (handler, all_args)


def test_r7_3s_policy_did_not_move():
    """The regression this ordering discipline exists to prevent, stated directly.

    The ordinal is amended by every later append and the *claim* never changes: R7.3's policy keeps
    the index it had when it was added, so nothing was inserted in front of it. It was second to
    last at R7.3, third to last once R10 appended `repeat_music`, and is fourth to last now that
    R16 appended `music_source` and `playlist_state`.
    """
    for button, handler in (("process_btn", "process_video_guarded"),
                            ("render_selected_variants_btn",
                             "render_selected_variants_guarded")):
        inputs = _click_inputs(_GUI, button)
        args = [arg.arg for arg in _func(_GUI, handler).args.args]
        assert inputs.index("voice_overflow") == args.index("voice_overflow")
        assert inputs.index("voice_overflow") == len(inputs) - 4
        assert inputs[-3:] == ["repeat_music", "music_source", "playlist_state"], inputs[-4:]


@pytest.mark.parametrize("handler", [
    "_process_video_guarded_unlocked", "process_video_guarded",
    "render_selected_variants_guarded",
])
def test_the_exec_safe_defaults_are_literals_that_cannot_drift(handler):
    """All three handlers are AST-extracted and exec'd against namespaces where the fork modules are
    stubs, so a default that dereferenced `fork_music_repeat` raises at def-time. Measured, not
    assumed: the first draft used the real constant in `process_video_guarded` and took the
    progress-seam suite down."""
    node = _func(_GUI, handler)
    args = [arg.arg for arg in node.args.args]
    index = args.index("repeat_music")
    default = node.args.defaults[len(node.args.defaults) - (len(args) - index)]
    assert isinstance(default, ast.Constant), (handler, ast.unparse(default))
    assert default.value == M.DEFAULT_REPEAT, (handler, default.value)


def test_the_widget_value_is_normalised_once_at_the_render_boundary():
    """The same seam the creative profile and both mix configs use, so nothing downstream ever sees
    an untrusted widget value — and `_process_video_impl` branches on a plain int."""
    body = _body(_GUI, "_process_video_guarded_unlocked")
    assert "fork_music_repeat.normalize_repeat(repeat_music)" in body
    assert "music_repeat = 1" in body
    assert "music_repeat=music_repeat" in body
    # exactly one normalisation, so there is no second interpretation of what a repeat means
    assert body.count("normalize_repeat(") == 1
    # and it is the only place in gui.py that normalises one
    with open(_GUI, "r", encoding="utf-8") as handle:
        assert handle.read().count("normalize_repeat(") == 1


def test_the_batch_freezes_the_repeat_from_its_own_arguments_never_from_a_recipe():
    """A batch whose candidates rendered different lengths would make the comparison meaningless."""
    body = ast.unparse(_func(_GUI, "render_selected_variants_guarded"))
    assert "repeat_music=repeat_music" in body
    for forbidden in ("recipe.repeat", "audio.repeat", "candidate.repeat",
                      "recipe.music_repeat", "audio.music_repeat"):
        assert forbidden not in body, forbidden


def test_the_count_is_threaded_through_without_reinterpretation():
    for handler in ("process_video", "_process_video_guarded_unlocked"):
        assert "music_repeat=music_repeat" in _body(_GUI, handler), handler


def test_the_estimate_handler_writes_only_its_own_read_out():
    """[FORK] R16: the handler is now mode-aware, so it reads two more values and writes the
    playlist's own queue table beside the estimate. The contract this test protects is unchanged:
    it writes **only read-only Markdown read-outs** -- no execution widget, no source widget, no
    confirmation widget and no state object -- so neither selecting a music file, moving the slider
    nor switching Music Source can clear a confirmed source set or change what a render would do."""
    tree = _tree(_GUI)
    registrations = [node for node in ast.walk(tree)
                     if isinstance(node, ast.Call)
                     and isinstance(node.func, ast.Attribute) and node.func.attr == "change"
                     and any(kw.arg == "fn"
                             and ast.unparse(kw.value) == "_on_repeat_music_change"
                             for kw in node.keywords)]
    assert len(registrations) == 2, "expected the slider and the audio file to drive the read-out"
    owners = sorted(getattr(node.func.value, "id", "?") for node in registrations)
    assert owners == ["audio_input", "repeat_music"]
    for node in registrations:
        kwargs = {kw.arg: kw.value for kw in node.keywords}
        # [FORK] Auto Repeat to Fit V1: `voice_overflow` appended LAST, matched positionally
        # against the handler's own trailing defaulted parameter. It is READ so the read-out can
        # suppress the estimate in automatic mode, where the slider's value is not what repeats;
        # `outputs` is unchanged, so this handler still writes only its two Markdowns.
        assert [getattr(e, "id", None) for e in kwargs["inputs"].elts] == \
            ["audio_input", "repeat_music", "music_source", "playlist_state", "voice_overflow"]
        assert [getattr(e, "id", None) for e in kwargs["outputs"].elts] == \
            ["repeat_music_estimate", "playlist_summary"]
        # not a render: it must never share the render lane
        assert "concurrency_id" not in kwargs
        assert ast.unparse(kwargs["concurrency_limit"]) == "None"


def test_the_estimate_handler_probes_rather_than_guessing():
    body = _body(_GUI, "_on_repeat_music_change")
    assert "music_repeater.probe_duration(" in body
    assert "fork_music_repeat.estimate_markdown(" in body
    # never `get_video_duration`, which answers 10.0 on failure
    assert "get_video_duration" not in body
    # and a failure is swallowed: a status line must not break the Render tab
    assert "duration = None" in body


# ===========================================================================
# 12. REPEAT IS A RENDER REQUEST — NOT SOURCE IDENTITY, NOT ANALYSIS INPUT
# ===========================================================================


def test_the_widget_is_absent_from_source_and_preparation_wiring():
    tree = _tree(_GUI)
    for listname in ("source_outputs", "prep_outputs"):
        assignment = next(node for node in ast.walk(tree) if isinstance(node, ast.Assign)
                          and getattr(node.targets[0], "id", None) == listname)
        names = {getattr(element, "id", None) for element in assignment.value.elts}
        assert "repeat_music" not in names, listname
        assert "repeat_music_estimate" not in names, listname

    for handler in ("_on_source_mode_change", "_on_folder_path_change", "_on_recursive_change",
                    "_on_scan_click", "_on_browser_files_change", "_on_confirm_click",
                    "live_declaration" if False else "_on_prep_folder_change"):
        node = _func(_GUI, handler)
        assert "repeat_music" not in [arg.arg for arg in node.args.args], handler
        assert "repeat_music" not in ast.unparse(node), handler


def test_the_live_declaration_knows_nothing_about_a_repeat():
    """Changing the repeat count must not clear a confirmed source set."""
    core = _body(_GUI, "_process_video_guarded_unlocked")
    declaration = core[core.index("live_declaration("):]
    assert "repeat_music" not in declaration.split(")")[0]


def test_nothing_about_a_repeat_reaches_the_variant_lab_or_the_presets():
    """Variant Lab must never vary it: a repeat count is the operator's decision about the length of
    the video, not a creative value to randomise."""
    for module in ("creative.py", "creative_recipe.py", "variant_lab.py", "variant_batch.py",
                   "presets.py", "director.py", "freestyle.py", "render_batch.py"):
        path = os.path.join(_SRC, "beatsync_fork", module)
        with open(path, "r", encoding="utf-8") as handle:
            source = handle.read()
        # Deliberately the two exact names rather than a bare "repeat": `freestyle.py` legitimately
        # owns `REPEATED_SECTION_POLICY`, which is about a section TYPE occurring more than once in
        # one track and has nothing to do with playing the song again.
        for forbidden in ("repeat_music", "music_repeat", "MusicRepeat", "MAX_REPEAT"):
            assert forbidden not in source, f"{module} mentions {forbidden}"


#: [FORK] Auto Repeat to Fit V1: the slider's writer list, pinned as an EXACT list.
#:
#: R10 asserted **zero** writers, on the grounds that the length of the video is the operator's
#: decision and not a value to generate — which is why R16 renamed the control with a sibling
#: Markdown heading rather than write `gr.update(label=…)` to it. Automatic mode is the operator
#: deliberately handing the length over, and a control that no longer applies has to say so, so the
#: guard is **extended by exactly one named entry** — the same discipline the three Variant Lab
#: audio writers and the six creative sliders' writer matrices follow. It has never been relaxed to
#: a containment check, which would wave through a writer nobody looked at.
#:
#: The accompanying `test_the_one_slider_writer_never_touches_its_value` is the half that actually
#: protects the operator: being in this list buys permission to change `interactive=`, not to
#: change the number.
REPEAT_SLIDER_WRITERS = ["voice_overflow.change"]


def test_the_slider_has_exactly_one_audited_writer():
    """One writer, named. Every other event in the app still writes nothing to it."""
    tree = _tree(_GUI)
    writers = []
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr in ("click", "change", "input", "select", "submit")):
            outputs = next((kw.value for kw in node.keywords if kw.arg == "outputs"), None)
            if outputs is None:
                continue
            names = {getattr(inner, "id", None) for inner in ast.walk(outputs)
                     if isinstance(inner, ast.Name)}
            if "repeat_music" in names:
                writers.append(f"{getattr(node.func.value, 'id', '?')}.{node.func.attr}")
    assert writers == REPEAT_SLIDER_WRITERS


def test_the_one_slider_writer_never_touches_its_value():
    """**The load-bearing half.** The interlock may disable the slider; it may not change it.

    "Disabled without destroying the saved value" is what makes switching back to Strict / Skip /
    Trim restore the operator's own number — there is nothing to restore because nothing was taken
    away. Asserted structurally over every `gr.update(` call in the handler, rather than trusted to
    a docstring, because a later `value=` added here would silently overwrite a setting the
    operator cannot get back.
    """
    node = _func(_GUI, "_on_voice_overflow_change")
    updates = [n for n in ast.walk(node)
               if isinstance(n, ast.Call) and ast.unparse(n.func) == "gr.update"]
    assert updates, "the handler builds no gr.update at all"
    for call in updates:
        keywords = {kw.arg for kw in call.keywords}
        assert keywords == {"interactive"}, ast.unparse(call)
        assert not call.args, ast.unparse(call)
    # And it ASSIGNS no other widget. Checked over the handler's assignment targets rather than
    # over its text, because the docstring deliberately NAMES every widget it must not write --
    # the same trap `_executable_source` exists for one level up.
    assigned = {target.id for n in ast.walk(node) if isinstance(n, ast.Assign)
                for target in n.targets if isinstance(target, ast.Name)}
    assert assigned == {"automatic"} or assigned == {"automatic", "estimate", "summary"}, assigned


def test_the_interlock_restores_interactivity_rather_than_a_remembered_value():
    """`interactive=not automatic` — one expression, both directions, no remembered state.

    A "previous value" stored anywhere would be a second authority on what the slider holds, and
    the first thing to go stale when another session moved it.
    """
    body = _body(_GUI, "_on_voice_overflow_change")
    assert "gr.update(interactive=not automatic)" in body
    assert "fork_auto_repeat.is_auto(" in body
    # the read-out is delegated, so this handler formats nothing
    assert "_on_repeat_music_change(" in body
    assert "estimate_markdown" not in body


def test_no_repeat_name_reaches_stage_5_or_its_cache():
    """The count does not exist as a value until after Stage 5 has returned, so there is no route
    for it to key a record through. Asserted as absence in the files that own identity."""
    for relative in (("video_analysis.py",), ("auto_mode", "stage5_qwen_scene_worker.py"),
                     ("auto_mode", "__init__.py"), ("auto_mode", "stage4_select.py"),
                     ("auto_mode", "stage6_av_planner.py"),
                     ("beatsync_fork", "stage_cache.py"),
                     ("beatsync_fork", "analysis_cache.py"),
                     ("beatsync_fork", "library_prep.py")):
        path = os.path.join(_SRC, *relative)
        with open(path, "r", encoding="utf-8") as handle:
            source = handle.read()
        for forbidden in ("repeat_music", "music_repeat", "RepeatedMusic", "repeated_master"):
            assert forbidden not in source, f"{relative[-1]} mentions {forbidden}"


def test_the_cache_contract_constants_are_untouched():
    with open(os.path.join(_SRC, "video_analysis.py"), "r", encoding="utf-8") as handle:
        source = handle.read()
    assert 'CACHE_CONTRACT_VERSION = "stage5_cache_v3"' in source
    assert 'ANALYSIS_VERSION = "auto_av_analysis_v8_llama_vulkan_batched"' in source


def test_the_renderer_itself_needed_no_repeat_awareness():
    """`create_music_video` renders whatever audio file and whatever beat array it is handed, which
    is exactly why R10 needed no second render engine. The ONLY mentions in `video_processor.py` are
    in the CLI parity path."""
    tree = _tree(_PROCESSOR)
    for name in ("create_music_video", "build_frame_aligned_cut_timeline",
                 "create_clip_parallel"):
        node = next(n for n in ast.walk(tree)
                    if isinstance(n, ast.FunctionDef) and n.name == name)
        rendered = ast.unparse(node)
        for forbidden in ("repeat_music", "music_repeat", "fork_music_repeat", "music_repeater"):
            assert forbidden not in rendered, f"{name} mentions {forbidden}"


# ===========================================================================
# 13. CLI PARITY
# ===========================================================================


def test_the_cli_exposes_the_repeat_with_no_argparse_type():
    """Same discipline as the six creative flags: the value goes through `normalize_repeat`, so a
    malformed one clamps or falls back instead of aborting the run inside argparse."""
    node = _func(_PROCESSOR, "parse_arguments")
    for call in ast.walk(node):
        if (isinstance(call, ast.Call) and ast.unparse(call.func).endswith("add_argument")
                and call.args and ast.unparse(call.args[0]) == "'--repeat-music'"):
            kwargs = {kw.arg: ast.unparse(kw.value) for kw in call.keywords}
            assert kwargs["default"] == "None"
            assert "type" not in kwargs
            break
    else:
        raise AssertionError("--repeat-music is not declared")


def test_the_cli_normalises_builds_extends_and_cleans_up():
    body = _body(_PROCESSOR, "main")
    assert "fork_music_repeat.normalize_repeat(args.repeat_music)" in body
    assert "music_repeater.build_repeated_music(" in body
    assert "fork_music_repeat.extend_beat_info(" in body
    assert "music_repeater.discard_repeated_master(" in body
    assert body.index("analyze_beats_auto(") < body.index("build_repeated_music(")
    # and the temporary directory is removed too
    assert "shutil.rmtree(repeat_dir, ignore_errors=True)" in body


def test_the_cli_refuses_a_repeat_combined_with_a_trim_window():
    """`-s`/`-e` trim the analysis window, and `create_music_video` would re-apply the same window
    to the repeated master and clamp it back to one excerpt. Refused loudly rather than given an
    invented meaning."""
    body = _body(_PROCESSOR, "main")
    assert "args.start_time or args.end_time" in body
    assert "SystemExit" in body
    assert body.index("args.start_time or args.end_time") < body.index("build_repeated_music(")


def test_the_cli_hands_the_renderer_the_repeated_master():
    body = _body(_PROCESSOR, "_main_render")
    assert "create_music_video(\n    render_audio_path," in body or \
        "create_music_video(render_audio_path," in body.replace("\n    ", "")
    assert "args.mp3_file" not in body.split("create_music_video(")[1].split(")")[0]


# ===========================================================================
# 12. AUTO REPEAT TO FIT R2 — F1 (one calculator, four shapes) and
#     F2 (the first PCM write, artifact geometry, artifact lifetimes)
# ===========================================================================
#
# Every assertion here is driven through the REAL module bodies against a stubbed FFmpeg, so each
# one is a statement about behaviour rather than about spelling. Free space and the format ceiling
# are injected: no multi-gigabyte fixture is generated and no physical drive is filled, which is
# the same discipline `music_playlist_builder`'s own capacity tests follow.


class _FakeRun:
    """A stand-in for `music_repeater._run`, recording argv and writing whatever it is told to.

    It is installed over the module's own `_run`, so the capacity gates above it are exercised at
    their real position: a refusal that lands before the write leaves `calls` empty, which is the
    only way to prove a guard is a PRE-write guard rather than a post-mortem.
    """

    def __init__(self, on_write=None, returncode: int = 0, stdout: str = "", stderr: str = ""):
        self.calls: list = []
        self._on_write = on_write
        self._result = (returncode, stdout, stderr)

    def __call__(self, command, timeout, lifecycle=None):
        import subprocess                                          # noqa: PLC0415
        self.calls.append(list(command))
        if self._on_write is not None:
            self._on_write(list(command))
        code, out, err = self._result
        return subprocess.CompletedProcess(command, code, out, err)


def _writing(seconds=1.0, **kwargs):
    """An `_on_write` that writes a canonical WAV at the argv's last element (the output path)."""
    def write(command):
        _canonical_wav(command[-1], seconds, **kwargs)
    return write


def _probing(seconds=1.0, *, on_write=None, rate=48_000, channels=2, probe_rc=0):
    """[R3 / F2] An `_run` stand-in that answers a GEOMETRY probe in real ffprobe's own format.

    `probe_cycle_geometry` hands its stdout to the **shared** parser, which reads `duration_ts` in a
    `1/sample_rate` time base. Faking the parsed result would test nothing; emitting the text real
    ffprobe emits is what puts `audio_master.parse_probe_geometry` under test, including its
    time-base check.

    `probe_rc` non-zero is a probe that failed outright — the other half of "neither instrument
    could read it".
    """
    frames = int(round(seconds * rate))
    block = (f"duration_ts={frames}\ntime_base=1/{rate}\n"
             f"sample_rate={rate}\nchannels={channels}\n")

    def run(command, timeout, lifecycle=None):
        import subprocess                                          # noqa: PLC0415
        if "-show_entries" in command and "stream=duration_ts" in " ".join(command):
            return subprocess.CompletedProcess(command, probe_rc, block, "")
        if on_write is not None:
            on_write(list(command))
        return subprocess.CompletedProcess(command, 0, "", "")
    return run


def _wav_with_data_past_the_bounded_read(path: str, seconds: float = 1.0, *, rate: int = 48_000,
                                         channels: int = 2, bits: int = 24) -> str:
    """[R3 / F2] A COMPLETE canonical WAV whose `data` chunk sits past the bounded header read.

    The real shape R16 documented and measured: FFmpeg writes a `LIST INFO` chunk before `data`, and
    a long enough one pushes `data` beyond `WAV_HEADER_PROBE_BYTES`. The file is **not** truncated
    and **not** malformed — the first instrument simply cannot see far enough, which is precisely
    the case the ffprobe fallback exists for and the one a truncation check must not confuse with a
    short write.
    """
    width = bits // 8
    frames = int(round(seconds * rate))
    data = b"\x00" * (frames * channels * width)
    fmt = struct.pack("<HHIIHH", 1, channels, rate, rate * channels * width,
                      channels * width, bits)
    junk = b"\x20" * 9000                                  # > WAV_HEADER_PROBE_BYTES (8192)
    body = (b"fmt " + struct.pack("<I", len(fmt)) + fmt
            + b"LIST" + struct.pack("<I", len(junk)) + junk
            + b"data" + struct.pack("<I", len(data)) + data)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as handle:
        handle.write(b"RIFF" + struct.pack("<I", 4 + len(body)) + b"WAVE" + body)
    return path


@pytest.fixture
def session(tmp_path):
    folder = tmp_path / "session"
    folder.mkdir()
    return str(folder)


@pytest.fixture
def music(tmp_path):
    return _canonical_wav(str(tmp_path / "music.wav"), 1.0)


# --- F2: the first PCM write is guarded, and the guard is a PRE-write guard ----------------


def test_f2_the_first_pcm_write_is_refused_before_it_starts_when_space_is_short(
        repeater, monkeypatch, session, music):
    """[R2 / F2] THE reported gap: `prepare_cycle` wrote a full-length PCM master with no capacity
    or format check of any kind, on either path. V1 ran its `capacity_for` verdict *after* this
    call had already decoded.

    Driven at the real position: `_run` is recorded, and a correct guard means it was never
    reached at all.
    """
    fake = _FakeRun(on_write=_writing(600.0))
    monkeypatch.setattr(repeater, "_run", fake)

    with pytest.raises(repeater.MusicRepeatError) as caught:
        repeater.prepare_cycle(music, session, estimated_seconds=600.0,
                               free_bytes=1, min_free_bytes=0)
    assert "the decoded cycle has to be written" in str(caught.value)
    assert fake.calls == [], "the decode ran anyway, so the guard is not a pre-write guard"
    assert os.listdir(session) == []


def test_f1_r3_no_estimate_with_an_UNMEASURED_volume_still_proceeds(
        repeater, monkeypatch, session, music):
    """"Do not reject a valid input because an uncertain estimate is unavailable" — **preserved**.

    [R3 / F1] R2 skipped the gate whenever no estimate was supplied, which protected exactly this
    case and nothing else. R3 keeps the case intact: with no estimate *and* no usable free-space
    figure there is nothing measured to reason from, so the decode proceeds under the format ceiling
    alone. An instrument that could not read still never becomes a verdict.
    """
    monkeypatch.setattr(repeater, "_run", _FakeRun(on_write=_writing(1.0)))
    monkeypatch.setattr(repeater, "probe_duration", lambda path, lifecycle=None: 1.0)
    prepared = repeater.prepare_cycle(music, session, free_bytes=-1, min_free_bytes=0)
    assert prepared.cycle_seconds == 1.0
    assert prepared.frames == 48_000


def test_f1_r3_no_estimate_no_longer_means_no_protection(
        repeater, monkeypatch, session, music):
    """[R3 / F1] **THE closed gap.** R2 left the first PCM write entirely unguarded whenever no
    estimate reached it — and `gui.py` reaches it with `0.0` whenever `beat_info['audio_duration']`
    is missing, which is not None and so armed a gate that had reasoned about nothing.

    The refusal here is **not** "the estimate is missing". It is "the free space that WAS measured
    cannot hold this artifact" — a measured insufficiency, which is a different answer from an
    unavailable measurement and is the distinction the task asks for. A 600 s decode against ~5.6 s
    of room is refused after FFmpeg's own `-fs` stopped it, because `rc=0` cannot report that.

    [R4 / F1] The free figure moved from 2 MB to 10 MB, and the assertion is unchanged. R4 subtracts
    the `-fs` overshoot margin from the allowance, so 2 MB is now a volume with no room for a
    bounded decode *at all* and refuses one branch earlier, before any child is started — which
    `test_f1_r3_a_non_positive_allowance_refuses_BEFORE_any_ffmpeg_starts` already owns. 10 MB
    leaves a real bound (1 611 392 bytes) for a 600 s decode to be cut short by, which is the
    boundary THIS test is about.
    """
    monkeypatch.setattr(repeater, "_run", _FakeRun(on_write=_writing(600.0)))
    monkeypatch.setattr(repeater, "probe_duration", lambda path, lifecycle=None: 600.0)
    with pytest.raises(repeater.MusicRepeatError) as caught:
        repeater.prepare_cycle(music, session, free_bytes=10_000_000, min_free_bytes=0)
    assert "Not enough temporary space to decode the music" in str(caught.value)
    assert "stopped part-way" in str(caught.value)
    assert os.listdir(session) == [], "the part-written cycle was left for something to read"


def test_f1_r3_an_unusable_estimate_is_treated_as_an_ABSENT_one(repeater, session):
    """[R3 / F1] The vacuous gate, isolated. `master_bytes(0.0)` is 0, a zero requirement skips the
    space comparison, and the verdict comes back `ok` having compared nothing — so R2's
    `estimated_seconds is not None` test admitted the write it was meant to guard."""
    vacuous = repeater.cycle_capacity(0.0, session, free_bytes=1, min_free_bytes=0)
    assert vacuous.ok and vacuous.peak_bytes == 0           # a pass that reasoned about nothing
    # ...which is why the decision is now made on usability, not on `is not None`
    body = _body(_REPEATER, "prepare_cycle")
    assert "usable_seconds(estimated_seconds) is not None" in body
    assert "if estimated_seconds is not None:" not in body


def test_f1_r3_a_non_positive_allowance_refuses_BEFORE_any_ffmpeg_starts(
        repeater, monkeypatch, session, music):
    """A volume with no room at all cannot produce anything but a partial file, so no child is
    started. Proven at the real position: a correct refusal leaves `calls` empty."""
    fake = _FakeRun(on_write=_writing(1.0))
    monkeypatch.setattr(repeater, "_run", fake)
    with pytest.raises(repeater.MusicRepeatError) as caught:
        repeater.prepare_cycle(music, session, free_bytes=0, min_free_bytes=0)
    assert "keeps" in str(caught.value) and "in reserve" in str(caught.value)
    assert fake.calls == [], "an FFmpeg was started on a volume with no room at all"
    assert os.listdir(session) == []


def test_f1_r3_the_bound_rides_the_decode_argv_and_is_absent_without_one(repeater_builders):
    """`-fs` is an OUTPUT option, so it belongs with the output — and a caller that supplies no
    bound must get the pre-R3 argv byte for byte, which is what keeps every pinned argv true."""
    build = repeater_builders["build_decode_command"]
    unbounded = build(r"C:\music\song.mp3", r"C:\tmp\cycle.wav")
    assert "-fs" not in unbounded
    bounded = build(r"C:\music\song.mp3", r"C:\tmp\cycle.wav", 1_234_567)
    assert bounded[-3:] == ["-fs", "1234567", r"C:\tmp\cycle.wav"]
    assert bounded[:-3] == unbounded[:-1]                  # nothing else moved
    # a nonsense bound is no bound, never a crash in an argv builder
    assert "-fs" not in build("a", "b", None)
    assert "-fs" not in build("a", "b", float("inf"))


def test_f2_an_unmeasured_volume_is_never_a_refusal(repeater, monkeypatch, session, music):
    """An instrument that could not read must not become a verdict - the standing rule."""
    monkeypatch.setattr(repeater, "_run", _FakeRun(on_write=_writing(1.0)))
    monkeypatch.setattr(repeater, "probe_duration", lambda path, lifecycle=None: 1.0)
    assert repeater.prepare_cycle(music, session, estimated_seconds=600.0,
                                  free_bytes=-1, min_free_bytes=0).cycle_seconds == 1.0


def test_f2_a_cycle_past_the_wav_ceiling_is_a_REQUEST_refusal(
        repeater, monkeypatch, session, music):
    """One cycle can exceed what a WAV can hold: ~4.1 hours at the canonical rate. That is a fact
    about the music file, frozen for a whole batch, so it is the SHARED_FATAL type."""
    fake = _FakeRun(on_write=_writing(1.0))
    monkeypatch.setattr(repeater, "_run", fake)
    with pytest.raises(repeater.MusicRepeatRequestError) as caught:
        repeater.prepare_cycle(music, session, estimated_seconds=5 * 3600.0, free_bytes=None)
    assert "more than one WAV soundtrack file can hold" in str(caught.value)
    assert fake.calls == []
    # ...and it really is a subclass, so a caller that has not learned the split still catches it
    assert issubclass(repeater.MusicRepeatRequestError, repeater.MusicRepeatError)


# --- F2: truncated PCM is never accepted as a complete cycle -------------------------------


def test_f2_a_truncated_decode_is_refused_rather_than_measured(
        repeater, monkeypatch, session, music):
    """[R2 / F2] "Never accept truncated PCM as a complete cycle."

    Before R2 the only check was `getsize() > 0`, which a decode killed part-way passes happily:
    the header promises samples that are not in the file. Reproduced by declaring 48 000 frames
    and writing 1 000, so no FFmpeg has to be killed to produce the condition.
    """
    monkeypatch.setattr(repeater, "_run", _FakeRun(
        on_write=_writing(declared_frames=48_000, payload_frames=1_000)))
    monkeypatch.setattr(repeater, "probe_duration", lambda path, lifecycle=None: 1.0)

    with pytest.raises(repeater.MusicRepeatError) as caught:
        repeater.prepare_cycle(music, session)
    assert "truncated" in str(caught.value)
    assert os.listdir(session) == [], "the truncated cycle was left for something to read"


def test_f2_a_cycle_in_the_wrong_geometry_is_refused(repeater, monkeypatch, session, music):
    """A master in some other format would be stream-copied N times into a file every later stage
    measures with the canonical arithmetic."""
    monkeypatch.setattr(repeater, "_run", _FakeRun(on_write=_writing(1.0, channels=1)))
    monkeypatch.setattr(repeater, "probe_duration", lambda path, lifecycle=None: 1.0)
    with pytest.raises(repeater.MusicRepeatError) as caught:
        repeater.prepare_cycle(music, session)
    assert "1ch" in str(caught.value) and "expected 2ch" in str(caught.value)


def test_f2_two_instruments_that_disagree_about_the_cycle_are_refused(
        repeater, monkeypatch, session, music):
    """The header's own frames/rate against ffprobe's duration. Load-bearing because the pure
    module stamps every repetition at a multiple of `cycle_seconds`."""
    monkeypatch.setattr(repeater, "_run", _FakeRun(on_write=_writing(1.0)))
    monkeypatch.setattr(repeater, "probe_duration", lambda path, lifecycle=None: 1.5)
    with pytest.raises(repeater.MusicRepeatError) as caught:
        repeater.prepare_cycle(music, session)
    assert "by its header but" in str(caught.value)


def test_f2_r3_an_unreadable_header_falls_back_to_ffprobe_rather_than_giving_up(
        repeater, monkeypatch, session, music):
    """[R3 / F2] R2 treated an unreadable header as permission to skip the exact check. R16 already
    had a second instrument; R3 gives this module the same one.

    Driven on the **real** shape — a complete canonical WAV whose `data` chunk sits past the bounded
    header read — because that is the file this fallback exists for, and it must be told apart from
    a truncated write rather than lumped in with it.
    """
    def write_past_the_read(command):
        _wav_with_data_past_the_bounded_read(command[-1], 1.0)
    monkeypatch.setattr(repeater, "_run", _probing(1.0, on_write=write_past_the_read))
    monkeypatch.setattr(repeater, "probe_duration", lambda path, lifecycle=None: 1.0)

    prepared = repeater.prepare_cycle(music, session)
    assert repeater.read_cycle_geometry(prepared.path) is None   # the header really is unreadable
    assert prepared.frames == 48_000                             # ...and ffprobe measured it exactly
    geometry, instrument = repeater.measure_cycle_geometry(prepared.path)
    assert instrument == "probe" and geometry.frames == 48_000


def test_f2_r3_an_unmeasurable_cycle_is_REFUSED_not_waved_through(
        repeater, monkeypatch, session, music):
    """[R3 / F2] "If neither instrument can establish the geometry, refuse truthfully."

    Both fail here: the file is not RIFF and the probe reports nothing usable. R2 proceeded with
    `frames=0`, which left the exact sample-count equality unperformed while the render continued as
    though it had passed — an unmeasured count reported as a successful verification, which is the
    one thing the task rules out.
    """
    def write_not_riff(command):
        with open(command[-1], "wb") as handle:
            handle.write(b"NOTAWAVEFILE" * 8)
    monkeypatch.setattr(repeater, "_run", _FakeRun(on_write=write_not_riff))
    monkeypatch.setattr(repeater, "probe_duration", lambda path, lifecycle=None: 1.0)

    with pytest.raises(repeater.MusicRepeatError) as caught:
        repeater.prepare_cycle(music, session)
    assert "Could not measure the decoded music cycle" in str(caught.value)
    assert "neither the WAV header nor ffprobe" in str(caught.value)
    assert os.listdir(session) == []


def test_f2_r3_a_wrong_time_base_is_unmeasured_rather_than_converted(
        repeater, monkeypatch, session, music):
    """The fallback is only exact because `duration_ts` is in a `1/sample_rate` time base. A
    millisecond base would make it a rounded duration, so it is reported as unmeasured — and with
    the header also unreadable that is a double failure, hence a refusal rather than a guess."""
    def write_past_the_read(command):
        _wav_with_data_past_the_bounded_read(command[-1], 1.0)

    def run(command, timeout, lifecycle=None):
        import subprocess                                          # noqa: PLC0415
        if "-show_entries" in command and "stream=duration_ts" in " ".join(command):
            return subprocess.CompletedProcess(
                command, 0, "duration_ts=1000\ntime_base=1/1000\n"
                            "sample_rate=48000\nchannels=2\n", "")
        write_past_the_read(list(command))
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(repeater, "_run", run)
    monkeypatch.setattr(repeater, "probe_duration", lambda path, lifecycle=None: 1.0)
    with pytest.raises(repeater.MusicRepeatError) as caught:
        repeater.prepare_cycle(music, session)
    assert "Could not measure" in str(caught.value)


# --- F2: cleanup on an UNEXPECTED exception ------------------------------------------------


@pytest.mark.parametrize("phase", _REPEATER_PHASES)
def test_f2_an_unexpected_exception_still_discards_the_partial_write(
        repeater, monkeypatch, session, music, phase):
    """[R2 / F2] "Verify cleanup on unexpected exceptions as well as ordinary failures."

    Both phases caught only `(MusicRepeatError, RenderCancelled)`, so anything else - an `OSError`
    from a `getsize`, a `MemoryError`, a future failure type - left a full-length partial PCM file
    in the session folder. Driven with a deliberately foreign exception, which must escape with its
    own type AND leave nothing behind.
    """
    class Foreign(Exception):
        pass

    def explode(path, lifecycle=None):
        raise Foreign("something nobody anticipated")

    monkeypatch.setattr(repeater, "_run", _FakeRun(on_write=_writing(1.0)))
    monkeypatch.setattr(repeater, "probe_duration", explode)

    if phase == "prepare_cycle":
        def call():
            return repeater.prepare_cycle(music, session)
    else:
        cycle = repeater.PreparedCycle(path=music, cycle_seconds=1.0, prepare_seconds=0.0,
                                       frames=48_000)

        def call():
            return repeater.repeat_prepared_cycle(cycle, 3, session, free_bytes=None)

    with pytest.raises(Foreign):
        call()
    assert os.listdir(session) == [], "a partial write survived an unexpected exception"


# --- F2: the repeated master is verified by EXACT sample count ------------------------------


def test_f2_the_repeated_master_is_verified_by_exact_sample_count(
        repeater, monkeypatch, session, music):
    """A stream copy of consecutive identical PCM runs either reproduced every sample or it did
    not. One dropped sample is 0.021 ms, which the existing 1 ms duration tolerance waves through;
    the exact check is what catches it. Same rule as R16's `_verify_sample_counts`."""
    cycle = repeater.PreparedCycle(path=music, cycle_seconds=1.0, prepare_seconds=0.0,
                                   frames=48_000)
    monkeypatch.setattr(repeater, "_run", _FakeRun(
        on_write=_writing(payload_frames=143_999, declared_frames=143_999)))
    monkeypatch.setattr(repeater, "probe_duration", lambda path, lifecycle=None: 3.0)

    with pytest.raises(repeater.MusicRepeatError) as caught:
        repeater.repeat_prepared_cycle(cycle, 3, session, free_bytes=None)
    assert "143999 audio frames but 3x 48000 is 144000 (-1)" in str(caught.value)
    assert os.listdir(session) == []


def test_f2_an_exact_repeated_master_passes_and_keeps_the_measured_cycle(
        repeater, monkeypatch, session, music):
    cycle = repeater.PreparedCycle(path=music, cycle_seconds=1.0, prepare_seconds=0.25,
                                   frames=48_000)
    monkeypatch.setattr(repeater, "_run", _FakeRun(on_write=_writing(3.0)))
    monkeypatch.setattr(repeater, "probe_duration", lambda path, lifecycle=None: 3.0)

    produced = repeater.repeat_prepared_cycle(cycle, 3, session, free_bytes=None)
    assert produced.repeat == 3
    assert produced.cycle_seconds == 1.0          # the resolver's own float, not a re-measurement
    assert produced.total_seconds == 3.0
    assert produced.prepare_seconds >= 0.25       # spans both FFmpeg runs, as it always did
    # the concat list is this frame's own and is gone; the cycle is NOT its to retire
    assert [os.path.basename(produced.path)] == os.listdir(session)
    assert os.path.isfile(music)


def test_f2_r3_an_unmeasured_cycle_frame_count_is_refused_not_skipped(
        repeater, monkeypatch, session, music):
    """[R3 / F2] `frames == 0` leaves the exact equality with only one side, which makes it
    **impossible** rather than unnecessary.

    R2 returned and let the render continue on the 1 ms duration tolerance alone — 48 samples wide
    at 48 kHz, so the one check able to catch a single dropped sample was exactly the one being
    skipped. `prepare_cycle` can no longer produce such a cycle at all (it refuses first), so
    reaching this is a caller that built the record by hand, and it is told so.
    """
    cycle = repeater.PreparedCycle(path=music, cycle_seconds=1.0, prepare_seconds=0.0, frames=0)
    monkeypatch.setattr(repeater, "_run", _FakeRun(on_write=_writing(3.0)))
    monkeypatch.setattr(repeater, "probe_duration", lambda path, lifecycle=None: 3.0)
    with pytest.raises(repeater.MusicRepeatError) as caught:
        repeater.repeat_prepared_cycle(cycle, 3, session, free_bytes=None)
    assert "could not be verified" in str(caught.value)
    assert os.listdir(session) == []


def test_f2_r3_an_unmeasurable_repeated_master_is_refused(
        repeater, monkeypatch, session, music):
    """The master's own side of the equality. Both instruments fail on an artifact this module just
    produced, so there is no exact verification to report and the render stops."""
    cycle = repeater.PreparedCycle(path=music, cycle_seconds=1.0, prepare_seconds=0.0,
                                   frames=48_000)

    def write_not_riff(command):
        with open(command[-1], "wb") as handle:
            handle.write(b"NOTAWAVEFILE" * 8)
    monkeypatch.setattr(repeater, "_run", _FakeRun(on_write=write_not_riff))
    monkeypatch.setattr(repeater, "probe_duration", lambda path, lifecycle=None: 3.0)
    with pytest.raises(repeater.MusicRepeatError) as caught:
        repeater.repeat_prepared_cycle(cycle, 3, session, free_bytes=None)
    assert "Could not measure the repeated music master" in str(caught.value)
    assert os.listdir(session) == []


# --- F1: the MANUAL single-track repeat finally has the protection ------------------------


def test_f1_the_manual_single_track_repeat_is_now_guarded_at_both_boundaries(
        repeater, monkeypatch, session, music):
    """[R2 / F1] The headline gap. R16 scoped its WAV-format and scratch-capacity gate to the
    playlist path and recorded the single-track exposure as a known limitation, because fixing it
    needed a task permitted to change `music_repeater.py`. This is that fix, and
    `build_repeated_music` - the manual entry point - now forwards to both gates.
    """
    fake = _FakeRun(on_write=_writing(1.0))
    monkeypatch.setattr(repeater, "_run", fake)

    # boundary 1: the decode
    with pytest.raises(repeater.MusicRepeatError):
        repeater.build_repeated_music(music, 4, session, estimated_seconds=600.0,
                                      free_bytes=1, min_free_bytes=0)
    assert fake.calls == []

    # boundary 2: the concatenation. The decode is allowed through (no estimate), and the
    # concatenation is then refused from the MEASURED cycle.
    #
    # [R3 / F1] The room allowed is now what ISOLATES this boundary. One 600 s cycle is 172.8 MB, so
    # 200 MB lets the decode finish within R3's write bound and leaves 4x (691.2 MB) impossible —
    # which is the shape this gate exists for. R2's figure of 1 MB no longer reaches here at all,
    # because a 600 s decode into 1 MB is now refused at boundary 1 rather than written in full and
    # judged afterwards. The assertion is unchanged; only the arithmetic that isolates it moved.
    monkeypatch.setattr(repeater, "probe_duration", lambda path, lifecycle=None: 600.0)
    monkeypatch.setattr(repeater, "_run", _FakeRun(on_write=_writing(600.0)))
    with pytest.raises(repeater.MusicRepeatError) as caught:
        repeater.build_repeated_music(music, 4, session, free_bytes=200_000_000,
                                      min_free_bytes=0)
    assert "Repeat Music 4x" in str(caught.value)
    assert "the repeated master has to be written" in str(caught.value)
    # nothing partial survives either refusal
    assert os.listdir(session) == []


def test_f1_the_manual_format_ceiling_names_a_track_and_an_actionable_remedy(repeater, session):
    """Manual wording: the operator DID choose this count, so "lower it" is advice they can act
    on - unlike in automatic mode, where they did not."""
    verdict = repeater.repeat_capacity(3600.0, 30, session, free_bytes=None)
    assert verdict.reason == "format_ceiling"
    assert "Repeat Music 30x of a 1:00:00 soundtrack" in verdict.message
    assert "Lower the repeat count to" in verdict.message
    assert "shorter soundtrack" in verdict.message


def test_f1_one_calculator_answers_all_four_shapes(repeater, session):
    """The four shapes the task enumerates reach ONE arithmetic, and each figure is exactly what
    `audio_master.repeat_stage_requirement` says it should be.

    The `mixed_master` column is the correction that matters: a repeat followed by an Audio Layers
    or Smart Mix mixdown holds a second full-length master, so the requirement is `2N`, not `N`.
    Counting only the concatenate moment is how a check passes and the write then fails.
    """
    from beatsync_fork import audio_master as AM                         # noqa: PLC0415
    one = AM.master_bytes(30.0)
    cases = {
        # (repeat, mixed) -> cycles still to be written
        (4, False): 4,          # manual or automatic, no voice: the repeated master alone
        (4, True): 8,           # ...plus the mixed master it is mixed into
        (1, False): 0,          # no repeated master and no mixdown: nothing to check
        (1, True): 1,           # the mixed master alone
    }
    for (repeat, mixed), cycles in cases.items():
        verdict = repeater.repeat_capacity(30.0, repeat, session, free_bytes=10 ** 12,
                                           min_free_bytes=0, mixed_master=mixed)
        assert verdict.peak_bytes == one * cycles, (repeat, mixed)
        assert verdict.peak_bytes == AM.repeat_stage_requirement(
            30.0, repeat, cycle_written=True, mixed_master=mixed).bytes_needed
        assert verdict.guaranteed, "the cycle is measured by this point"


def test_f1_the_concatenation_gate_does_not_double_count_the_cycle_on_disk(repeater, session):
    """The decoded cycle is already written when the concatenation is gated, so it is already
    absent from the free space the figure is compared against. Counting it would be the same
    double-count R16's playlist gate made."""
    from beatsync_fork import audio_master as AM                         # noqa: PLC0415
    pending = AM.repeat_stage_requirement(30.0, 4, cycle_written=False).bytes_needed
    written = AM.repeat_stage_requirement(30.0, 4, cycle_written=True).bytes_needed
    assert pending - written == AM.master_bytes(30.0)
    assert repeater.repeat_capacity(30.0, 4, session, free_bytes=10 ** 12,
                                    min_free_bytes=0).peak_bytes == written


def test_f1_a_capacity_refusal_never_silently_lowers_the_count(repeater, monkeypatch,
                                                               session, music):
    """"Do not silently lower the requested or automatically selected repeat count." The refusal is
    an exception, so there is no return value that could carry a smaller number."""
    monkeypatch.setattr(repeater, "_run", _FakeRun(on_write=_writing(1.0)))
    monkeypatch.setattr(repeater, "probe_duration", lambda path, lifecycle=None: 600.0)
    cycle = repeater.PreparedCycle(path=music, cycle_seconds=600.0, prepare_seconds=0.0,
                                   frames=48_000 * 600)
    with pytest.raises(repeater.MusicRepeatError):
        repeater.repeat_prepared_cycle(cycle, 20, session, free_bytes=10 ** 6, min_free_bytes=0)
    # and nothing was written at any smaller count either
    assert os.listdir(session) == []
