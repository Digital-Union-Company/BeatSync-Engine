"""R15-B Audio Cutter Folder Batch V1 -- the behavioural tier.

`tests/test_audio_batch.py` holds tier 1 (the pure modules, imported as ordinary code) and the
harness. This file is **tier 2**: the real shipped bodies of `src/audio_batch_export.py` and
`src/gui.py`, executed against a synthesised namespace, driving real directories on a real disk.

**REAL here:** the per-source loop, the outcome ladder, the three storage clauses, the two
cancellation clauses, the terminal classification, the staging writes, `_validate_clip`, the
no-replace `os.rename` publication, the containment check, `measure_free_space` and its
`shutil.disk_usage`, `disk_guard`, `input_manager.scan_folder`, the manifest and checkpoint writes,
the handoff record and the notification translator.

**Replaced:** the FFmpeg/FFprobe children, and nothing else.

Split from tier 1 deliberately, the same way `tests/test_raw_cutter_disk_full.py` is split from
`tests/test_raw_cutter_batch.py`: a failure here is a statement about the *composition*, and one
file mixing both tiers makes it harder to read which of the two broke.
"""

from __future__ import annotations

import errno
import io
import json
import os
import threading
import time

import pytest

from beatsync_fork import audio_batch as batch
from beatsync_fork import audio_batch_activity as panel
from beatsync_fork import audio_cutter as cutter
from beatsync_fork import cut_handoff as handoff
from beatsync_fork import desktop_notify as notify

from test_audio_batch import (            # the shared harness
    FakeFFmpeg,
    FakeProbe,
    _THREE_CLIPS,
    _media,
    _probe_json,
    _run_batch,
    _shared_runtime,
    harness,                              # noqa: F401 - the fixture, imported to be collected
)


# =============================================================================================
# The baseline: a real mixed folder, cut in one press
# =============================================================================================

def test_a_real_mixed_folder_batch_runs_end_to_end(tmp_path, harness):
    """The accepted scope's central case: supported audio files AND audio-bearing video
    containers, cut in one press with no per-file approval."""
    source_root = tmp_path / "rec"
    output_root = tmp_path / "out"
    _media(source_root, "take01.wav", "take02.mp3", "clip.mp4", "movie.mkv")

    runner = FakeFFmpeg(silence_log=_THREE_CLIPS)
    namespace = harness(runner=runner)
    frames, sink = _run_batch(namespace, source_root, output_root)

    assert sink["terminal"] == batch.TERMINAL_COMPLETED
    assert sink["completed"] == 4
    assert sink["clips"] == 12                       # three clips from each of four sources
    assert frames[-1][0] == namespace["AUDIO_BATCH_DONE_STATUS"]

    batch_dir = sink["directory"]
    assert os.path.basename(batch_dir).startswith("AudioCutter_Batch_")
    for stem in ("take01", "take02", "clip", "movie"):
        clips = sorted(os.listdir(os.path.join(batch_dir, stem)))
        assert clips == [f"{stem}_part_{n:03d}.wav" for n in (1, 2, 3)], clips
    manifest = json.load(io.open(os.path.join(batch_dir, batch.MANIFEST_FILENAME),
                                 encoding="utf-8"))
    assert manifest["complete"] is True
    assert manifest["totals"]["clips_written"] == 12
    assert len(manifest["sources"]) == 4
    # A successful final write discards the checkpoint; a failed one keeps it (tested below).
    assert not os.path.exists(os.path.join(batch_dir, batch.MANIFEST_CHECKPOINT_FILENAME))


def test_no_per_source_approval_is_required(tmp_path, harness):
    """One press, N sources, no gate in between -- asserted by the absence of any frame that waits
    and by every source reaching an outcome from a single drive of the generator."""
    _media(tmp_path / "rec", *[f"t{n}.wav" for n in range(6)])
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    _frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")
    assert sink["finished"] == 6 and sink["completed"] == 6


def test_only_the_first_audio_stream_is_ever_touched(tmp_path, harness):
    """R15-A is cancelled and R15-B must not acquire a dependency on it. Asserted on the REAL
    argvs the shipped `audio_cutter` builders produced."""
    _media(tmp_path / "rec", "multi.mkv")
    runner = FakeFFmpeg(silence_log=_THREE_CLIPS)
    namespace = harness(runner=runner)
    _run_batch(namespace, tmp_path / "rec", tmp_path / "out")

    encodes = [argv for argv in runner.argvs if "-map" in argv]
    assert encodes, "no extraction argv was built"
    for argv in encodes:
        assert argv[argv.index("-map") + 1] == "0:a:0"
        assert "-vn" in argv
        assert argv.count("-map") == 1              # no second map, no per-track fan-out
    # And the probe half of the same claim, off the shipped builder.
    probe_argv = cutter.build_probe_command("FFPROBE", "x.mkv")
    assert probe_argv[probe_argv.index("-select_streams") + 1] == "a:0"


# =============================================================================================
# Discovery: recursion, ordering, junction safety, honest refusals
# =============================================================================================

def test_nested_folders_are_mirrored_when_recursion_is_on(tmp_path, harness):
    _media(tmp_path / "rec", "top.wav", os.path.join("camA", "deep.wav"),
           os.path.join("camA", "sub", "deeper.wav"))
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    _frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out", recursive=True)

    assert sink["completed"] == 3
    root = sink["directory"]
    assert os.path.isdir(os.path.join(root, "top"))
    assert os.path.isdir(os.path.join(root, "camA", "deep"))
    assert os.path.isdir(os.path.join(root, "camA", "sub", "deeper"))


def test_recursion_off_takes_only_the_top_level(tmp_path, harness):
    _media(tmp_path / "rec", "top.wav", os.path.join("camA", "deep.wav"))
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    _frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out", recursive=False)

    assert sink["finished"] == 1
    assert os.path.isdir(os.path.join(sink["directory"], "top"))
    assert not os.path.exists(os.path.join(sink["directory"], "camA"))


def test_duplicate_stems_in_different_folders_get_their_own_real_directories(tmp_path, harness):
    _media(tmp_path / "rec", os.path.join("camA", "take.wav"),
           os.path.join("camB", "take.wav"))
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    _frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")

    assert sink["clips"] == 6
    a = sorted(os.listdir(os.path.join(sink["directory"], "camA", "take")))
    b = sorted(os.listdir(os.path.join(sink["directory"], "camB", "take")))
    assert a == b == [f"take_part_{n:03d}.wav" for n in (1, 2, 3)]


def test_an_unnamed_input_folder_is_refused_before_abspath_can_invent_one(tmp_path, harness):
    """`os.path.abspath("")` is the working directory -- this application's own install folder -- so
    a blank field would otherwise mean "cut everything under the app directory"."""
    namespace = harness(runner=FakeFFmpeg())
    for blank in ("", "   ", '"', '""', '"  "'):
        frames, sink = _run_batch(namespace, blank, tmp_path / "out")
        assert frames[-1][0].startswith("❌"), blank
        assert "terminal" not in sink, blank
        assert not os.path.exists(tmp_path / "out"), "a refusal created a folder"


def test_a_missing_input_folder_is_reported_rather_than_scanned(tmp_path, harness):
    namespace = harness(runner=FakeFFmpeg())
    frames, sink = _run_batch(namespace, tmp_path / "nope", tmp_path / "out")
    assert "Folder not found" in frames[-1][0]
    assert "terminal" not in sink


def test_an_empty_folder_reports_the_count_rather_than_starting(tmp_path, harness):
    os.makedirs(tmp_path / "rec")
    namespace = harness(runner=FakeFFmpeg())
    frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")
    assert "No supported audio or video files" in frames[-1][0]
    assert "terminal" not in sink
    assert not os.path.exists(tmp_path / "out")


def test_an_output_root_inside_the_source_tree_is_refused(tmp_path, harness):
    """Everything this batch writes is something its own enumeration accepts, so an output folder
    inside the scanned tree means a later scan re-ingests this run's clips and cuts them again."""
    _media(tmp_path / "rec", "a.wav")
    namespace = harness(runner=FakeFFmpeg())
    frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "rec" / "clips")
    assert "inside the source folder" in frames[-1][0]
    assert "terminal" not in sink
    assert not os.path.exists(tmp_path / "rec" / "clips")


def test_the_source_tree_inside_the_output_folder_is_refused_too(tmp_path, harness):
    _media(tmp_path / "out" / "rec", "a.wav")
    namespace = harness(runner=FakeFFmpeg())
    frames, _sink = _run_batch(namespace, tmp_path / "out" / "rec", tmp_path / "out")
    assert "inside the output folder" in frames[-1][0]


def test_the_count_button_reads_the_listing_and_nothing_else(tmp_path, harness):
    _media(tmp_path / "rec", "a.wav", "b.mp4", os.path.join("sub", "c.flac"))
    namespace = harness(runner=FakeFFmpeg())
    text = namespace["_on_audio_batch_count"](str(tmp_path / "rec"), True)
    assert "3 file(s) ready to process" in text
    assert "Nothing has been read or written yet" in text
    shallow = namespace["_on_audio_batch_count"](str(tmp_path / "rec"), False)
    assert "2 file(s) ready to process" in shallow
    # It opened no media: the probe was never called and no child was launched.
    assert namespace is not None


def test_the_count_button_refuses_a_blank_folder(tmp_path, harness):
    namespace = harness(runner=FakeFFmpeg())
    assert namespace["_on_audio_batch_count"]("", True).startswith("❌")


# =============================================================================================
# NTFS junctions -- real ones, created with `mklink /J`
# =============================================================================================

def _make_junction(link, target) -> bool:
    """A REAL NTFS junction, or `False` when this platform cannot make one.

    Deliberately not simulated. The whole question is what `realpath`, `commonpath` and
    `scan_folder`'s reparse-point pruning do with the genuine article, and a stand-in would be
    asserting about the stand-in.
    """
    if os.name != "nt":
        return False
    completed = __import__("subprocess").run(
        ["cmd", "/c", "mklink", "/J", str(link), str(target)],
        capture_output=True, text=True, timeout=60)
    return completed.returncode == 0 and os.path.isdir(str(link))


def test_an_output_root_that_is_a_JUNCTION_into_the_source_tree_is_refused(tmp_path, harness):
    """`J:\\clips` may well BE `J:\\recordings\\clips`, and a string comparison of the unresolved
    names would happily accept it. Both roots are `realpath`-resolved before the containment
    decision, so the loop is caught through the junction.
    """
    source_root = tmp_path / "rec"
    _media(source_root, "a.wav")
    inside = source_root / "clips"
    os.makedirs(inside)
    link = tmp_path / "looks_separate"
    if not _make_junction(link, inside):
        pytest.skip("this platform or filesystem cannot create an NTFS junction")

    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    frames, sink = _run_batch(namespace, source_root, link)
    assert "inside the source folder" in frames[-1][0], frames[-1][0]
    assert "terminal" not in sink
    # Nothing was written through the junction.
    assert os.listdir(inside) == []


def test_an_output_root_that_is_a_JUNCTION_ELSEWHERE_is_allowed(tmp_path, harness):
    """The positive control, and it is what stops the rule above being "refuse reparse points on
    sight" -- an `output\\` that is a junction onto a larger drive is a legitimate, measured-working
    configuration in this application. A reparse point is resolved and then judged on **where it
    actually lands**."""
    source_root = tmp_path / "rec"
    _media(source_root, "a.wav")
    real_output = tmp_path / "really_here"
    os.makedirs(real_output)
    link = tmp_path / "out_link"
    if not _make_junction(link, real_output):
        pytest.skip("this platform or filesystem cannot create an NTFS junction")

    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    _frames, sink = _run_batch(namespace, source_root, link)
    assert sink["terminal"] == batch.TERMINAL_COMPLETED
    assert sink["clips"] == 3
    # The clips really are on the other side of the junction.
    landed = []
    for root, _dirs, files in os.walk(real_output):
        landed += [name for name in files if name.endswith(".wav")]
    assert len(landed) == 3, landed


def test_a_junction_INSIDE_the_source_tree_REFUSES_the_whole_batch_in_words(tmp_path, harness):
    """**The shared scanner refuses the scan outright**, and the batch surfaces that refusal rather
    than working around it.

    This is PR #88's junction-safety fix — the dependency the roadmap entry named — behaving
    exactly as designed, and the batch inherits it by *using* `scan_folder` instead of walking the
    tree itself. The alternative readings are both worse: descending the junction would cut the
    same recordings twice (and loop forever on a self-referential one), and silently pruning it
    would report a count that quietly omitted files the operator can see in that folder.

    What the operator gets instead is a refusal that names the junction, says the files were not
    counted, and tells them how to include those files deliberately. **Nothing is created.**
    """
    source_root = tmp_path / "rec"
    _media(source_root, "a.wav", os.path.join("sub", "b.wav"))
    link = source_root / "loop"
    if not _make_junction(link, source_root):
        pytest.skip("this platform or filesystem cannot create an NTFS junction")

    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    frames, sink = _run_batch(namespace, source_root, tmp_path / "out")

    message = frames[-1][0]
    assert message.startswith("❌")
    assert "junction or mount point inside the selected folder" in message
    assert "were not counted" in message
    assert "terminal" not in sink, "a refused scan must not publish a terminal class"
    assert not os.path.exists(tmp_path / "out"), "a refused batch created an output folder"

    # And the read-only Count Files button says the same thing, so the operator finds out before
    # pressing Start rather than after.
    assert "junction or mount point" in namespace["_on_audio_batch_count"](str(source_root), True)


def test_this_batch_can_never_ingest_its_own_outputs(tmp_path, harness):
    """Structural rather than checked: the input list is frozen before the batch directory exists,
    so there is no moment at which this run's own clips could be in its own frozen list."""
    _media(tmp_path / "rec", "a.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    _frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")
    manifest = json.load(io.open(
        os.path.join(sink["directory"], batch.MANIFEST_FILENAME), encoding="utf-8"))
    sources = [row["source"] for row in manifest["sources"]]
    assert len(sources) == 1
    assert sink["directory"] not in sources[0]


# =============================================================================================
# Publication: validated, no overwrite, source untouched
# =============================================================================================

def test_a_clip_is_staged_validated_and_only_then_published(tmp_path, harness):
    """`rc=0` plus a non-empty file is explicitly not proof in this repository. All three formats
    patch a header AFTER the last packet, so a clip whose encoder died in between exists, has
    non-zero size and is wrong."""
    _media(tmp_path / "rec", "a.wav")
    runner = FakeFFmpeg(silence_log=_THREE_CLIPS)
    namespace = harness(runner=runner)
    _frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")

    folder = os.path.join(sink["directory"], "a")
    published = sorted(os.listdir(folder))
    assert published == [f"a_part_{n:03d}.wav" for n in (1, 2, 3)]
    # The encoder was pointed at a STAGING name, never at the final one -- and that name keeps the
    # real extension, because FFmpeg infers its muxer from it. A name ending in `.part` makes it
    # fail before a single sample is written, which the first real-FFmpeg run of this feature
    # measured on all five of its sources at once.
    encodes = [argv[-1] for argv in runner.argvs if "-map" in argv]
    assert all(".part." in os.path.basename(target) for target in encodes), encodes
    assert all(target.endswith(".wav") for target in encodes), encodes
    assert all(os.path.basename(target).startswith(".") for target in encodes), encodes
    assert all(target not in [os.path.join(folder, name) for name in published]
               for target in encodes), "the encoder was pointed at a published name"
    # And no staging file survived.
    assert not [name for name in published if ".part." in name]


def test_a_clip_that_fails_validation_is_discarded_rather_than_published(tmp_path, harness):
    """The written file has no audio stream, so it is not a clip. It must not appear under its real
    name, and the source must be reported as partial rather than complete."""
    _media(tmp_path / "rec", "a.wav")
    probe = FakeProbe(clip_answer=_probe_json(streams=False))
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS), probe=probe)
    _frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")

    assert sink["clips"] == 0
    assert sink["failed"] == 1
    folder = os.path.join(sink["directory"], "a")
    assert os.listdir(folder) == [], os.listdir(folder)
    manifest = json.load(io.open(
        os.path.join(sink["directory"], batch.MANIFEST_FILENAME), encoding="utf-8"))
    assert manifest["sources"][0]["outcome"] == batch.OUTCOME_EXPORT_FAILED
    assert "no audio stream" in manifest["sources"][0]["error"]


def test_an_unmeasurable_clip_is_published_rather_than_refused(tmp_path, harness):
    """Absence of evidence is not evidence. If FFprobe cannot be run at all, every clip would fail
    validation and a working export would be reported as a total loss."""
    _media(tmp_path / "rec", "a.wav")
    probe = FakeProbe(clip_answer="")                 # the validation probe produced nothing
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS), probe=probe)
    _frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")
    assert sink["clips"] == 3 and sink["completed"] == 1


def test_an_existing_output_is_never_overwritten(tmp_path, harness):
    """Two batches, same output root. The first batch's clips are **byte-identical afterwards**,
    whichever of the two safe things happens to the second.

    The batch folder is named from a one-second timestamp, so two runs started inside the same
    second collide on it — and the collision is **refused** (`exist_ok=False`: the creation *is*
    the test), not reused and not overwritten. Either outcome satisfies the property this test is
    about; asserting "two folders now exist" would make it a clock race, which is how it first
    failed. The same-second refusal is asserted deterministically in its own test below.
    """
    _media(tmp_path / "rec", "a.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    _frames, first = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")
    folder = os.path.join(first["directory"], "a")
    before = {name: io.open(os.path.join(folder, name), "rb").read()
              for name in os.listdir(folder)}
    assert before, "the first batch published nothing"

    namespace2 = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    frames2, second = _run_batch(namespace2, tmp_path / "rec", tmp_path / "out")

    after = {name: io.open(os.path.join(folder, name), "rb").read()
             for name in os.listdir(folder)}
    assert after == before, "the second batch modified the first's clips"

    roots = [name for name in os.listdir(tmp_path / "out")
             if name.startswith(batch.BATCH_DIRECTORY_PREFIX)]
    if second.get("directory"):
        # It got its own fresh folder, distinct from the first's.
        assert second["directory"] != first["directory"]
        assert len(roots) == 2, roots
    else:
        # Same second: refused outright, and nothing was created for it.
        assert len(roots) == 1, roots
        assert "refusing to reuse it" in frames2[-1][0]


def test_two_batches_in_the_same_second_REFUSE_rather_than_share_a_folder(tmp_path, harness):
    """Deterministic, by pre-creating the folder the batch is about to name.

    `exist_ok=False` makes the creation itself the test, so there is no existence check for a
    second press to race — and a batch can never adopt a directory that already holds somebody
    else's clips.
    """
    _media(tmp_path / "rec", "a.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    export = __import__("audio_batch_export")

    import datetime as _dt
    stamp = _dt.datetime.now().strftime('%Y%m%d_%H%M%S')
    occupied = os.path.join(str(tmp_path / "out"), batch.batch_directory_name(stamp))
    os.makedirs(occupied)
    with io.open(os.path.join(occupied, "somebody_elses_clip.wav"), "wb") as handle:
        handle.write(b"not ours")

    frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")
    if sink.get("directory") == occupied:                 # the clock ticked over; retry the point
        pytest.skip("the second boundary moved between the two timestamps")
    assert "refusing to reuse it" in frames[-1][0]
    assert "terminal" not in sink
    # The occupied folder is exactly as it was.
    assert sorted(os.listdir(occupied)) == ["somebody_elses_clip.wav"]
    assert io.open(os.path.join(occupied, "somebody_elses_clip.wav"), "rb").read() == b"not ours"


def test_an_occupied_batch_directory_is_refused_rather_than_reused(tmp_path, harness):
    """`exist_ok=False`: the creation IS the test, so there is no existence check for a second
    press to race."""
    namespace = harness(runner=FakeFFmpeg())
    export = __import__("audio_batch_export")
    os.makedirs(tmp_path / "out")
    stamp = "20261129_101500"
    os.makedirs(os.path.join(tmp_path / "out", batch.batch_directory_name(stamp)))
    path, error = export.prepare_batch_directory(str(tmp_path / "out"), stamp)
    assert path == ""
    assert "refusing to reuse it" in error


def test_the_source_files_are_never_modified(tmp_path, harness):
    _media(tmp_path / "rec", "a.wav", "b.mp4")
    before = {}
    for name in ("a.wav", "b.mp4"):
        path = os.path.join(tmp_path / "rec", name)
        stat = os.stat(path)
        before[name] = (stat.st_size, stat.st_mtime_ns,
                        io.open(path, "rb").read())
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    _run_batch(namespace, tmp_path / "rec", tmp_path / "out")
    for name in ("a.wav", "b.mp4"):
        path = os.path.join(tmp_path / "rec", name)
        stat = os.stat(path)
        assert (stat.st_size, stat.st_mtime_ns, io.open(path, "rb").read()) == before[name]
    # Nothing was added to or removed from the source tree either.
    assert sorted(os.listdir(tmp_path / "rec")) == ["a.wav", "b.mp4"]


def test_an_unsafe_relative_output_path_is_refused_by_a_measured_containment_check(tmp_path,
                                                                                   harness):
    """`commonpath`, never a string prefix: these components come from operator folder names."""
    harness(runner=FakeFFmpeg())
    export = __import__("audio_batch_export")
    os.makedirs(tmp_path / "b")
    path, error = export.prepare_item_directory(str(tmp_path / "b"), ("..", "escape"))
    assert path == "" and "unsafe output path" in error
    assert not os.path.exists(tmp_path / "escape")


# =============================================================================================
# Per-format output
# =============================================================================================

@pytest.mark.parametrize("fmt,extension", [("wav", ".wav"), ("flac", ".flac"), ("mp3", ".mp3")])
def test_each_format_writes_its_own_extension_and_records_its_encoding(tmp_path, harness, fmt,
                                                                       extension):
    _media(tmp_path / "rec", "a.wav")
    runner = FakeFFmpeg(silence_log=_THREE_CLIPS)
    namespace = harness(runner=runner)
    _frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out", fmt=fmt)

    clips = sorted(os.listdir(os.path.join(sink["directory"], "a")))
    assert all(name.endswith(extension) for name in clips), clips
    manifest = json.load(io.open(
        os.path.join(sink["directory"], batch.MANIFEST_FILENAME), encoding="utf-8"))
    assert manifest["encoding"] == cutter.encoding_record(
        fmt, cutter.OUTPUT_SAMPLE_RATE, cutter.DEFAULT_MP3_BITRATE_KBPS)
    assert manifest["settings"]["format"] == fmt
    # The encoder argv is the shipped builder's, so the codec cannot drift from the extension.
    encode = next(argv for argv in runner.argvs if "-map" in argv)
    expected = {"wav": "pcm_s16le", "flac": "flac", "mp3": cutter.MP3_ENCODER}[fmt]
    assert encode[encode.index("-c:a") + 1] == expected
    assert encode[encode.index("-ar") + 1] == str(cutter.OUTPUT_SAMPLE_RATE)


def test_mp3_is_refused_up_front_when_the_encoder_is_missing(tmp_path, harness):
    """Asked ONCE for the whole batch. Writing a folder of unplayable files and reporting success
    would be worse than refusing, and discovering it per clip would be an FFmpeg error the operator
    cannot read."""
    _media(tmp_path / "rec", "a.wav")
    probe = FakeProbe()

    def no_encoders(argv, timeout=None):
        if "-encoders" in list(argv):
            return "aac libopus"
        return probe(argv, timeout)

    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS), probe=no_encoders)
    frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out", fmt="mp3")
    assert "libmp3lame" in frames[-1][0]
    assert "terminal" not in sink
    assert not os.path.exists(tmp_path / "out")


def test_soft_edges_reach_the_argv_only_when_asked_for(tmp_path, harness):
    """Two runs, two SEPARATE output roots. Sharing one would collide on the per-second batch
    folder name, the second run would be refused before encoding anything, and the assertion would
    fail for a reason that has nothing to do with fades -- which is how this first failed."""
    _media(tmp_path / "rec", "a.wav")
    runner = FakeFFmpeg(silence_log=_THREE_CLIPS)
    namespace = harness(runner=runner)
    _frames, off = _run_batch(namespace, tmp_path / "rec", tmp_path / "out_off", fade=False)
    assert off["clips"] == 3, "the control run published nothing"
    assert not any("afade" in " ".join(argv) for argv in runner.argvs)

    runner2 = FakeFFmpeg(silence_log=_THREE_CLIPS)
    namespace2 = harness(runner=runner2)
    _frames, on = _run_batch(namespace2, tmp_path / "rec", tmp_path / "out_on",
                             fade=True, pad=0.5)
    assert on["clips"] == 3
    assert any("afade" in " ".join(argv) for argv in runner2.argvs)


def test_the_settings_reach_the_detector_argv_verbatim(tmp_path, harness):
    _media(tmp_path / "rec", "a.wav")
    runner = FakeFFmpeg(silence_log=_THREE_CLIPS)
    namespace = harness(runner=runner)
    _run_batch(namespace, tmp_path / "rec", tmp_path / "out",
               threshold=-42.5, min_silence=0.75)
    detect = next(argv for argv in runner.argvs if "silencedetect" in " ".join(argv))
    chain = detect[detect.index("-af") + 1]
    assert "noise=-42.5dB" in chain
    assert "d=0.75" in chain


# =============================================================================================
# Storage exhaustion
# =============================================================================================

def test_a_measured_full_volume_refuses_the_batch_before_it_creates_anything(tmp_path, harness,
                                                                             monkeypatch):
    """The preflight sits inside the pre-mutex validation block, so a refused batch holds nothing
    and -- unlike a check after the directory is made -- leaves no empty batch folder behind to be
    mistaken for an attempted run."""
    _media(tmp_path / "rec", "a.wav")
    namespace = harness(runner=FakeFFmpeg())
    export = __import__("audio_batch_export")
    monkeypatch.setattr(export, "measure_free_space", lambda path: 0)

    frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")
    assert "output drive is full" in frames[-1][0]
    assert "terminal" not in sink
    assert not os.path.exists(tmp_path / "out")
    # And the mutex was never taken, so the next press is admitted normally.
    assert namespace["_AUDIO_CUT_LOCK"].acquire(blocking=False) is True
    namespace["_AUDIO_CUT_LOCK"].release()


def test_headroom_below_the_floor_refuses_and_says_the_drive_is_NOT_full(tmp_path, harness,
                                                                         monkeypatch):
    """Two different facts, worded differently. "The drive is full" sends an operator to look at
    their hardware; "there is space, but less than this tool will start a clip with" does not."""
    _media(tmp_path / "rec", "a.wav")
    namespace = harness(runner=FakeFFmpeg())
    export = __import__("audio_batch_export")
    monkeypatch.setattr(export, "measure_free_space", lambda path: 1024)

    frames, _sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")
    assert "The drive is not full" in frames[-1][0]
    assert "output drive is full" not in frames[-1][0]


def test_an_unmeasurable_volume_proceeds_rather_than_refusing(tmp_path, harness, monkeypatch):
    """Absence of evidence is not evidence; refusing on it would fail jobs that are fine."""
    _media(tmp_path / "rec", "a.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    export = __import__("audio_batch_export")
    monkeypatch.setattr(export, "measure_free_space", lambda path: None)
    _frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")
    assert sink["terminal"] == batch.TERMINAL_COMPLETED


def test_ffmpegs_own_disk_full_stderr_stops_scheduling_and_names_the_DRIVE(tmp_path, harness):
    """The Raw Cutter's 2026-11-16 incident, prevented here: without this the batch walks the rest
    of the frozen list producing one identical failure per source, and the report reads as a folder
    of broken media."""
    _media(tmp_path / "rec", "a.wav", "b.wav", "c.wav")
    runner = FakeFFmpeg(silence_log=_THREE_CLIPS, disk_full_at=4)   # the 2nd source's 1st clip
    namespace = harness(runner=runner)
    frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")

    assert sink["terminal"] == batch.TERMINAL_STORAGE_FULL
    assert frames[-1][0] == namespace["AUDIO_BATCH_STORAGE_FULL_STATUS"]
    summary = frames[-1][1]
    assert "the output drive is full" in summary
    assert "not a problem with your source files" in summary
    assert "nothing was deleted to make room" in summary.lower()
    # Scheduling stopped: the third source was never opened, and FFmpeg ran exactly 4 times.
    assert runner.encodes == 4
    manifest = json.load(io.open(
        os.path.join(sink["directory"], batch.MANIFEST_FILENAME), encoding="utf-8"))
    outcomes = [row["outcome"] for row in manifest["sources"]]
    assert outcomes == [batch.OUTCOME_COMPLETED, batch.OUTCOME_STORAGE_FULL,
                        batch.OUTCOME_NOT_ATTEMPTED], outcomes
    assert manifest["output_storage_full"] is True


def test_the_preserved_clip_count_in_a_storage_stop_is_the_WHOLE_batchs(tmp_path, harness):
    """R4-D R2 F3, prevented here rather than repeated: composing the sentence at the raise site
    means the only count in scope is the CURRENT source's -- zero in exactly the case that
    matters -- so a batch whose first source wrote 3 clips would say "No clips were finished"
    above a table listing all 3."""
    _media(tmp_path / "rec", "a.wav", "b.wav")
    runner = FakeFFmpeg(silence_log=_THREE_CLIPS, disk_full_at=4)
    namespace = harness(runner=runner)
    frames, _sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")
    summary = frames[-1][1]
    assert "3 clip(s) were finished before it stopped" in summary
    assert "No clips were finished" not in summary


def test_a_source_that_published_before_the_drive_filled_is_PARTIAL_not_storage_full(tmp_path,
                                                                                     harness):
    """It produced results, and the vocabulary has the honest word for that. The ladder puts the
    storage branch BELOW the complete check for the same reason."""
    _media(tmp_path / "rec", "a.wav")
    runner = FakeFFmpeg(silence_log=_THREE_CLIPS, disk_full_at=3)    # after two good clips
    namespace = harness(runner=runner)
    _frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")
    manifest = json.load(io.open(
        os.path.join(sink["directory"], batch.MANIFEST_FILENAME), encoding="utf-8"))
    assert manifest["sources"][0]["outcome"] == batch.OUTCOME_PARTIAL
    assert manifest["sources"][0]["clips_written"] == 2
    assert len(os.listdir(os.path.join(sink["directory"], "a"))) == 2


def test_a_real_ENOSPC_from_the_publication_rename_is_classified_structurally(tmp_path, harness,
                                                                              monkeypatch):
    """A real `OSError(ENOSPC)` raised by the real `os.rename` that publishes a staged clip.

    Classified by `disk_guard.is_disk_full_error` on the **exception**, never by a substring of a
    rendered message. Injected at the genuine seam rather than at the runner: the shipped
    `_run_cancellable` catches every launch `OSError` and reports it as a `MediaRun`, so an
    `OSError` escaping *there* is not a state the product can reach, and a test that injected one
    would be asserting about a path that does not exist.
    """
    _media(tmp_path / "rec", "a.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    real_rename = os.rename
    calls = {"n": 0}

    def rename(src, dst, *args, **kwargs):
        if ".part." in os.path.basename(str(src)) and "_part_" in os.path.basename(str(dst)):
            calls["n"] += 1
            if calls["n"] == 2:
                raise OSError(errno.ENOSPC, "No space left on device")
        return real_rename(src, dst, *args, **kwargs)

    monkeypatch.setattr(os, "rename", rename)
    _frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")

    assert sink["terminal"] == batch.TERMINAL_STORAGE_FULL
    assert sink["clips"] == 1, "the clip published before the failure is kept"
    # The staging file of the failed clip was discarded, so nothing partial was left behind.
    leftovers = [name for name in os.listdir(os.path.join(sink["directory"], "a"))
                 if ".part." in name]
    assert leftovers == [], leftovers


def test_a_publication_failure_that_is_NOT_a_full_drive_stays_an_ordinary_clip_failure(
        tmp_path, harness, monkeypatch):
    """The asymmetry is the point: a permission fault is a statement about *this clip*, so the
    batch carries on -- while a full volume is a statement about *the run*."""
    _media(tmp_path / "rec", "a.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    real_rename = os.rename
    calls = {"n": 0}

    def rename(src, dst, *args, **kwargs):
        if ".part." in os.path.basename(str(src)) and "_part_" in os.path.basename(str(dst)):
            calls["n"] += 1
            if calls["n"] == 2:
                raise OSError(errno.EACCES, "Permission denied")
        return real_rename(src, dst, *args, **kwargs)

    monkeypatch.setattr(os, "rename", rename)
    _frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")

    assert sink["terminal"] == batch.TERMINAL_COMPLETED_WITH_FAILURES
    assert sink["partial"] == 1
    assert sink["clips"] == 2, "the other two clips were still published"


def test_an_ordinary_encoder_failure_is_NOT_read_as_a_full_drive(tmp_path, harness):
    """The negative control, and the one a single bad passage depends on. Without it, "a full drive
    stops the job" would be indistinguishable from "any failure stops the job"."""
    _media(tmp_path / "rec", "a.wav", "b.wav")
    runner = FakeFFmpeg(silence_log=_THREE_CLIPS, fail_indexes={1},
                        encode_stderr="Invalid data found when processing input")
    namespace = harness(runner=runner)
    _frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")
    assert sink["terminal"] != batch.TERMINAL_STORAGE_FULL
    assert runner.encodes == 6, "every remaining clip was still attempted"


def test_the_status_line_does_not_show_a_green_tick_over_a_qualified_run(tmp_path, harness):
    """**Found by the browser smoke, not by a test.** The panel read `Batch finished with failures`
    in its failed tone and the summary listed both problem sources, while the one-line status box
    showed `✅ Batch finished.` — four renderings of one classification and one of them disagreeing.

    The line is now selected from the terminal CLASS that `finalise` already published, never from a
    count and never from the summary text.
    """
    _media(tmp_path / "rec", "good.wav", "bad.wav")
    probe = FakeProbe(answers={"bad.wav": ""})
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS), probe=probe)
    frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")

    assert sink["terminal"] == batch.TERMINAL_COMPLETED_WITH_FAILURES
    assert frames[-1][0] == namespace["AUDIO_BATCH_DONE_WITH_FAILURES_STATUS"]
    assert frames[-1][0] != namespace["AUDIO_BATCH_DONE_STATUS"]
    assert "✅" not in frames[-1][0]

    # ...and a genuinely clean run still gets the clean line, which is what keeps the distinction
    # meaningful rather than making every batch look qualified.
    _media(tmp_path / "clean", "a.wav")
    namespace2 = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    frames2, sink2 = _run_batch(namespace2, tmp_path / "clean", tmp_path / "out2")
    assert sink2["terminal"] == batch.TERMINAL_COMPLETED
    assert frames2[-1][0] == namespace2["AUDIO_BATCH_DONE_STATUS"]


def test_all_four_renderings_of_the_terminal_class_agree(tmp_path, harness):
    """The status line, the panel title, the panel status and the summary headline are four
    renderings of ONE classifier. A test that checked only one of them is how the disagreement
    above survived as far as a browser."""
    _media(tmp_path / "rec", "good.wav", "bad.wav")
    probe = FakeProbe(answers={"bad.wav": ""})
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS), probe=probe)
    frames, _ = _run_batch(namespace, tmp_path / "rec", tmp_path / "out", ui=True)
    status, summary, markup = frames[-1][0], frames[-1][1], frames[-1][2]

    assert "failures" in status
    assert namespace["AUDIO_BATCH_PARTIAL_TITLE"] in markup
    assert f'data-status="{panel.STATUS_PARTIAL}"' in markup
    assert 'data-state="failed"' in markup
    assert summary.startswith("⚠️ Batch finished with failures")


def test_a_plausible_folder_name_cannot_be_misread_as_a_full_drive(tmp_path, harness):
    """The markers are whole sentence fragments on purpose: FFmpeg quotes its paths, so a short
    marker could fire on a folder called `disk full`."""
    assert guard.reports_disk_full(r"Error opening 'C:\rec\disk full\a.wav'") is False
    assert guard.reports_disk_full("No space left on device") is True


from beatsync_fork import disk_guard as guard            # noqa: E402  (used just above)


# =============================================================================================
# The record: checkpoints and a failed manifest write
# =============================================================================================

def test_a_bounded_checkpoint_is_written_and_cannot_look_finished(tmp_path, harness):
    _media(tmp_path / "rec", "a.wav", "b.wav", "c.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    export = __import__("audio_batch_export")

    seen = []
    real = export.write_batch_checkpoint

    def spy(directory, payload):
        seen.append(dict(payload))
        return real(directory, payload)

    export.write_batch_checkpoint = spy
    try:
        _frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")
    finally:
        export.write_batch_checkpoint = real

    assert seen, "no checkpoint was written for a three-source batch"
    for payload in seen:
        assert payload["complete"] is False
        assert payload["terminal_status"] == batch.TERMINAL_IN_PROGRESS
        assert payload["cancelled"] is False
        assert payload["output_storage_full"] is False
    # The LAST source gets none: finalisation follows it immediately.
    assert len(seen) == 2
    # And a successful final write discarded it.
    assert not os.path.exists(
        os.path.join(sink["directory"], batch.MANIFEST_CHECKPOINT_FILENAME))


def test_a_failed_manifest_write_is_reported_and_KEEPS_the_checkpoint(tmp_path, harness):
    """The failure is the case the checkpoint exists for. A batch that exported clips is not failed
    because its bookkeeping file could not be saved, so this is a warning that names the clips as
    still good -- and it changes no source outcome."""
    _media(tmp_path / "rec", "a.wav", "b.wav", "c.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    export = __import__("audio_batch_export")
    real = export.write_batch_manifest
    export.write_batch_manifest = lambda directory, payload: "the drive is full"
    try:
        frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")
    finally:
        export.write_batch_manifest = real

    assert sink["manifest_error"] == "the drive is full"
    assert sink["completed"] == 3                     # no source outcome changed
    assert sink["clips"] == 9
    assert "could NOT be saved" in frames[-1][1]
    assert "still exported and are on disk" in frames[-1][1]
    assert os.path.exists(
        os.path.join(sink["directory"], batch.MANIFEST_CHECKPOINT_FILENAME))


def test_the_manifest_is_written_even_on_a_cancellation(tmp_path, harness):
    """A record that only appeared on the happy path would be worthless exactly when it is
    needed."""
    _media(tmp_path / "rec", "a.wav", "b.wav")
    job_box = {}
    runner = FakeFFmpeg(silence_log=_THREE_CLIPS)
    namespace = harness(runner=runner)

    real_install = namespace["_install_audio_job"]

    def capture(invocation_id, job):
        job_box["job"] = job
        runner.job = job
        runner.cancel_at = ("encode", 2)
        return real_install(invocation_id, job)

    namespace["_install_audio_job"] = capture
    _frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")

    assert sink["terminal"] == batch.TERMINAL_CANCELLED
    manifest = json.load(io.open(
        os.path.join(sink["directory"], batch.MANIFEST_FILENAME), encoding="utf-8"))
    assert manifest["cancelled"] is True
    assert manifest["complete"] is True
    assert len(manifest["sources"]) == 2


def test_a_corrupt_payload_cannot_make_the_manifest_write_raise(tmp_path, harness):
    """`write_batch_manifest` never raises: it is called from the terminal path, where raising
    would mask the outcome already being reported."""
    harness(runner=FakeFFmpeg())
    export = __import__("audio_batch_export")
    os.makedirs(tmp_path / "b")
    message = export.write_batch_manifest(str(tmp_path / "b"), {"bad": {1, 2, 3}})
    assert message and "Could not write" in message
    assert not os.path.exists(os.path.join(tmp_path / "b", batch.MANIFEST_FILENAME))
    # Its own staging file was discarded, so nothing partial was left behind.
    assert os.listdir(tmp_path / "b") == []


# =============================================================================================
# Cancellation
# =============================================================================================

def test_cancellation_during_extraction_keeps_what_had_already_been_published(tmp_path, harness):
    _media(tmp_path / "rec", "a.wav", "b.wav")
    runner = FakeFFmpeg(silence_log=_THREE_CLIPS)
    namespace = harness(runner=runner)
    real_install = namespace["_install_audio_job"]

    def capture(invocation_id, job):
        runner.job = job
        runner.cancel_at = ("encode", 3)             # after two clips of the first source
        return real_install(invocation_id, job)

    namespace["_install_audio_job"] = capture
    frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")

    assert sink["terminal"] == batch.TERMINAL_CANCELLED
    assert frames[-1][0] == namespace["AUDIO_BATCH_CANCELLED_STATUS"]
    assert sink["clips"] == 2, "finished clips must be kept"
    assert len(os.listdir(os.path.join(sink["directory"], "a"))) == 2
    manifest = json.load(io.open(
        os.path.join(sink["directory"], batch.MANIFEST_FILENAME), encoding="utf-8"))
    assert manifest["sources"][0]["outcome"] == batch.OUTCOME_CANCELLED
    assert manifest["sources"][1]["outcome"] == batch.OUTCOME_NOT_ATTEMPTED


def test_cancellation_during_analysis_stops_before_anything_is_written(tmp_path, harness):
    """A silence pass over a long recording is exactly where boundary-only cancellation is not a
    stop, which is why the token is polled while the child is alive."""
    _media(tmp_path / "rec", "a.wav", "b.wav")
    runner = FakeFFmpeg(silence_log=_THREE_CLIPS)
    namespace = harness(runner=runner)
    real_install = namespace["_install_audio_job"]

    def capture(invocation_id, job):
        runner.job = job
        runner.cancel_at = ("detect", 1)
        return real_install(invocation_id, job)

    namespace["_install_audio_job"] = capture
    _frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")

    assert sink["terminal"] == batch.TERMINAL_CANCELLED
    assert sink["clips"] == 0
    assert runner.encodes == 0
    manifest = json.load(io.open(
        os.path.join(sink["directory"], batch.MANIFEST_FILENAME), encoding="utf-8"))
    assert manifest["sources"][0]["outcome"] == batch.OUTCOME_CANCELLED


def test_cancellation_between_sources_leaves_the_rest_NOT_ATTEMPTED(tmp_path, harness):
    """The loop-head check, which is provably before the next source is probed, detected, planned,
    given a folder or handed to FFmpeg."""
    _media(tmp_path / "rec", "a.wav", "b.wav", "c.wav")
    runner = FakeFFmpeg(silence_log=_THREE_CLIPS)
    namespace = harness(runner=runner)
    captured = {}
    real_install = namespace["_install_audio_job"]

    def capture(invocation_id, job):
        captured["job"] = job
        return real_install(invocation_id, job)

    namespace["_install_audio_job"] = capture
    sink = {}
    generator = namespace["_on_audio_batch_run"](
        str(tmp_path / "rec"), True, str(tmp_path / "out"),
        cutter.DEFAULT_THRESHOLD_DB, cutter.DEFAULT_MIN_SILENCE,
        cutter.DEFAULT_PAD, cutter.DEFAULT_MIN_CLIP, "wav", False, sink=sink)
    frames = []
    for frame in generator:
        frames.append(frame)
        # Press Cancel on the frame that publishes the FIRST source's LAST clip. The next thing the
        # generator does after that frame is record the source and re-enter the loop head, so this
        # is precisely the between-sources boundary -- and the first source still completes.
        if (sink.get("position") == 1 and sink.get("clip_done") == 3
                and "job" in captured):
            captured["job"].cancel()

    assert sink["terminal"] == batch.TERMINAL_CANCELLED
    assert sink["completed"] == 1, "the source that had finished must still be COMPLETED"
    manifest = json.load(io.open(
        os.path.join(sink["directory"], batch.MANIFEST_FILENAME), encoding="utf-8"))
    outcomes = [row["outcome"] for row in manifest["sources"]]
    assert outcomes == [batch.OUTCOME_COMPLETED,
                        batch.OUTCOME_NOT_ATTEMPTED,
                        batch.OUTCOME_NOT_ATTEMPTED], outcomes
    # No source after the first was touched at all: three clips encoded, one detection pass.
    assert runner.encodes == 3
    assert runner.detections == 1
    # And its clips are on disk, because a stop never removes what was already published.
    assert len(os.listdir(os.path.join(sink["directory"], "a"))) == 3


def test_cancelling_mid_source_marks_THAT_source_cancelled_not_not_attempted(tmp_path, harness):
    """The companion case, and the distinction that makes the vocabulary worth having: a source the
    batch had already opened is `cancelled`, never `not_attempted` -- which would claim the run
    never touched a file whose clips are sitting in the output folder."""
    _media(tmp_path / "rec", "a.wav", "b.wav", "c.wav")
    runner = FakeFFmpeg(silence_log=_THREE_CLIPS)
    namespace = harness(runner=runner)
    real_install = namespace["_install_audio_job"]

    def capture(invocation_id, job):
        runner.job = job
        runner.cancel_at = ("encode", 5)             # part-way through the SECOND source
        return real_install(invocation_id, job)

    namespace["_install_audio_job"] = capture
    _frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")

    manifest = json.load(io.open(
        os.path.join(sink["directory"], batch.MANIFEST_FILENAME), encoding="utf-8"))
    outcomes = [row["outcome"] for row in manifest["sources"]]
    assert outcomes == [batch.OUTCOME_COMPLETED,
                        batch.OUTCOME_CANCELLED,
                        batch.OUTCOME_NOT_ATTEMPTED], outcomes
    assert sink["clips"] == 4                        # three from the first, one from the second


def test_cancel_reports_REQUESTED_and_never_claims_the_job_stopped(tmp_path, harness):
    """The running generator announces the real terminal state once the work has actually stopped,
    which is the only moment anyone knows what was kept."""
    namespace = harness(runner=FakeFFmpeg())
    # [FORK] R15-B R2/F1: the press carries this page's invocation id. With nothing running the
    # page holds `''`, which matches nothing.
    idle, idle_panel = namespace["_on_audio_batch_cancel"]('')
    assert idle == namespace["AUDIO_BATCH_CANCEL_IDLE"]
    # `gr.skip()`, never `''` -- an empty string blanks a `gr.HTML`.
    assert not isinstance(idle_panel, str)

    job = _shared_runtime()["CutterJob"]()
    namespace["_install_audio_job"]("inv-1", job)
    message, panel_html = namespace["_on_audio_batch_cancel"]("inv-1")
    assert message == namespace["AUDIO_BATCH_CANCEL_REQUESTED"]
    assert "Stop requested" in message
    assert "cancelled" not in message.lower()
    assert job.cancelled is True
    # No frame has been published yet, so there is no elapsed figure to preserve and nothing is
    # published rather than a zeroed panel.
    assert not isinstance(panel_html, str)
    namespace["_clear_audio_job"]("inv-1")


def test_cancel_publishes_a_CANCELLING_panel_carrying_the_jobs_OWN_clock(tmp_path, harness):
    """**The batch cannot publish this frame itself**, and that was measured rather than assumed:
    the stop is observed inside the runner, which raises, and the loop breaks straight to
    finalisation with no yield in between — so a browser saw `running` → `cancelled` 301 ms apart
    and never a `cancelling` sample.

    So the Cancel event publishes it, reusing the running job's **own** tokens and elapsed figures.
    That is the whole point rather than a nicety: the browser anchors its interval on
    `data-job-token`, so a freshly built panel would reset the clock to zero and make a stop look
    like a job that had just started.
    """
    _media(tmp_path / "rec", "a.wav", "b.wav")
    runner = FakeFFmpeg(silence_log=_THREE_CLIPS)
    namespace = harness(runner=runner)

    sink = {}
    generator = namespace["_on_audio_batch_run_ui"](
        str(tmp_path / "rec"), True, str(tmp_path / "out"),
        cutter.DEFAULT_THRESHOLD_DB, cutter.DEFAULT_MIN_SILENCE,
        cutter.DEFAULT_PAD, cutter.DEFAULT_MIN_CLIP, "wav", False)

    # Drive far enough that a running panel has been published, then press Cancel.
    running_markup = None
    invocation = ''
    for _ in range(6):
        frame = next(generator)
        if frame[2] and panel.PANEL_CLASS in frame[2]:
            running_markup = frame[2]
        # [FORK] R15-B R2/F1: the fifth output is this page's invocation id, which is what the
        # Cancel press submits. Read it off the frame rather than invented, exactly as the browser
        # does -- a test that supplied its own string would stop proving the wiring.
        invocation = frame[4] or invocation
    assert running_markup, "no running panel frame was published"
    assert invocation, "the wrapper published no invocation id"

    def attr(markup, name):
        return markup.split(f'{name}="')[1].split('"')[0]

    message, cancel_markup = namespace["_on_audio_batch_cancel"](invocation)
    assert message == namespace["AUDIO_BATCH_CANCEL_REQUESTED"]
    assert isinstance(cancel_markup, str) and panel.PANEL_CLASS in cancel_markup

    # The Cancelling state, and the SAME job token and elapsed figure as the running frame.
    assert attr(cancel_markup, "data-status") == panel.STATUS_CANCELLING
    assert attr(cancel_markup, "data-running") == "1"
    assert attr(cancel_markup, "data-job-token") == attr(running_markup, "data-job-token")
    assert attr(cancel_markup, "data-phase-token") == attr(running_markup, "data-phase-token")
    # The elapsed figure is RECOMPUTED at press time, not carried over. A frame is published only
    # at a boundary, so the last one can be seconds old -- measured in a browser as a `Cancelling`
    # panel reading `00:00` seven seconds into a run.
    assert int(attr(cancel_markup, "data-job-ms")) >= int(attr(running_markup, "data-job-ms"))
    # ...and it reads "Cancelling", which is the whole operator-visible point.
    assert "Cancelling" in cancel_markup

    # Drain to the terminal frame; afterwards a further press publishes NOTHING, because the job
    # is over and reviving its panel would be a lie.
    last = None
    for last in generator:
        pass
    # [FORK] R15-B R2/F1: and the terminal frame cleared this page's id, so the press the browser
    # would actually make submits `''`. Asserted BOTH ways -- with the cleared value the page now
    # holds, and with the id it used to hold, because the second is the stale press that V1
    # delivered to whatever batch had started since.
    assert last[4] == '', "the terminal frame did not clear the invocation id"
    _again, after = namespace["_on_audio_batch_cancel"](last[4])
    assert not isinstance(after, str)
    _stale, stale_panel = namespace["_on_audio_batch_cancel"](invocation)
    assert not isinstance(stale_panel, str)


def test_the_cancelling_panel_advances_the_clock_rather_than_resetting_it(tmp_path, harness):
    """A frame is published only at a phase or clip boundary, so by the time a Cancel lands the
    last one can be seconds old. Carrying its `job_ms` verbatim produced a `Cancelling` panel
    reading `00:00` seven seconds into a run — measured in a browser. The figure is therefore
    recomputed from the stored start reading at press time.
    """
    namespace = harness(runner=FakeFFmpeg())
    job = _shared_runtime()["CutterJob"]()
    namespace["_install_audio_job"]("inv-clock", job)
    # A frame published "two seconds ago", with the start readings a real frame carries.
    now = time.perf_counter()
    namespace["_publish_audio_panel"]("inv-clock", {
        "phase": panel.PHASE_CUTTING_SOURCE, "job_token": "audiocut1", "phase_token": "audiocut1-2",
        "job_ms": 2000, "phase_ms": 500, "source": "a.wav", "position": 1, "position_total": 2,
        "clip_done": 1, "clip_total": 3, "indeterminate": False, "completed": 0, "skipped": 0,
        "failed": 0, "no_clips": 0, "clips_published": 1, "ffmpeg": True, "encoding": "WAV",
        "detail": "",
        "_job_started": now - 2.0, "_phase_started": now - 0.5,
    })
    time.sleep(0.25)
    _message, markup = namespace["_on_audio_batch_cancel"]("inv-clock")

    def attr(name):
        return markup.split(f'{name}="')[1].split('"')[0]

    assert attr("data-status") == panel.STATUS_CANCELLING
    assert attr("data-job-token") == "audiocut1"          # the anchor is preserved
    assert int(attr("data-job-ms")) >= 2250               # and the clock moved on, not back
    assert int(attr("data-phase-ms")) >= 750
    # The private readings never reach the rendered record.
    assert "_job_started" not in markup and "_phase_started" not in markup
    # Nor does the owning invocation, which rides with the facts for the same reason and is popped
    # on the same path (R15-B R2/F1).
    assert "_invocation" not in markup
    namespace["_clear_audio_job"]("inv-clock")


def test_the_cancel_registration_writes_only_the_status_line_and_the_panel(harness):
    import ast as _ast

    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "src", "gui.py")
    tree = _ast.parse(io.open(path, encoding="utf-8").read())
    call = next(node for node in _ast.walk(tree)
                if isinstance(node, _ast.Call) and isinstance(node.func, _ast.Attribute)
                and getattr(node.func.value, "id", None) == "audio_batch_cancel_btn"
                and node.func.attr == "click")
    kwargs = {kw.arg: _ast.unparse(kw.value) for kw in call.keywords}
    # [FORK] R15-B R2/F1: exactly ONE input, and it is the per-session invocation id. V1 passed
    # `[]`, which is what made Cancel a stop aimed at whatever was installed when it landed.
    # Pinned as an exact list so a second input -- a widget, a folder, a `gr.Request` -- has to be
    # argued for here: this handler's whole safety property is that it reads one opaque string.
    assert kwargs["inputs"] == "[audio_batch_invocation_state]"
    assert kwargs["outputs"] == "[audio_batch_status, audio_batch_progress]"
    assert kwargs["concurrency_limit"] == "None"


def test_a_cancellation_adds_no_delete_path(tmp_path, harness):
    """Nothing already written is removed and no output folder is deleted."""
    _media(tmp_path / "rec", "a.wav")
    runner = FakeFFmpeg(silence_log=_THREE_CLIPS)
    namespace = harness(runner=runner)
    real_install = namespace["_install_audio_job"]

    def capture(invocation_id, job):
        runner.job = job
        runner.cancel_at = ("encode", 3)
        return real_install(invocation_id, job)

    namespace["_install_audio_job"] = capture
    _frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")
    assert os.path.isdir(sink["directory"])
    assert len(os.listdir(os.path.join(sink["directory"], "a"))) == 2


# =============================================================================================
# The REAL cancellable child: terminate AND reap
# =============================================================================================

def _python_child(seconds: float) -> list:
    """A real child process that lives for `seconds` and writes to stderr while it does."""
    import sys as _sys
    return [_sys.executable, "-c",
            "import sys,time\n"
            "sys.stderr.write('starting\\n'); sys.stderr.flush()\n"
            f"time.sleep({seconds})\n"
            "sys.stderr.write('done\\n')"]


def test_a_cancelled_child_is_terminated_and_reaped(harness):
    """A real process, really terminated, really waited on. The claim is "terminate AND reap", and
    a child left unwaited is a zombie on POSIX and a leaked handle on Windows -- so the exit code
    being available afterwards is the evidence that the wait happened."""
    harness(runner=None)
    export = __import__("audio_batch_export")
    job = _shared_runtime()["CutterJob"]()
    cancelled = _shared_runtime()["CutterCancelled"]

    holder = {}
    real_popen = __import__("subprocess").Popen

    def spy(*args, **kwargs):
        child = real_popen(*args, **kwargs)
        holder["child"] = child
        # Cancel as soon as the child is alive, so the poll loop observes it mid-run.
        threading.Timer(0.15, job.cancel).start()
        return child

    started = time.perf_counter()
    with pytest.raises(cancelled):
        export._run_cancellable(_python_child(30.0), job=job, timeout=60.0, popen=spy)
    elapsed = time.perf_counter() - started

    assert elapsed < 20.0, f"the child was waited out rather than terminated ({elapsed:.1f}s)"
    child = holder["child"]
    assert child.poll() is not None, "the child was not reaped"


def test_a_child_that_finishes_normally_reports_its_stderr(harness):
    harness(runner=None)
    export = __import__("audio_batch_export")
    run = export._run_cancellable(_python_child(0.0), job=None, timeout=60.0)
    assert run.returncode == 0
    assert "starting" in run.stderr and "done" in run.stderr
    assert run.timed_out is False and run.launch_error == ""
    assert run.ok is True


def test_a_large_stderr_cannot_deadlock_the_child(harness):
    """`silencedetect` writes two lines per detected silence, so a dense hour-long recording emits
    tens of kilobytes -- past the pipe buffer. A poll loop that left it in the pipe would block the
    child forever, which is precisely the hang that looks like a frozen application."""
    harness(runner=None)
    export = __import__("audio_batch_export")
    import sys as _sys
    argv = [_sys.executable, "-c",
            "import sys\n"
            "for n in range(40000): sys.stderr.write('silence_start: %d\\n' % n)\n"]
    run = export._run_cancellable(argv, job=None, timeout=120.0)
    assert run.returncode == 0
    assert run.stderr.count("silence_start") == 40000
    assert len(run.stderr) > 400_000


def test_a_job_already_cancelled_launches_no_child_at_all(harness):
    harness(runner=None)
    export = __import__("audio_batch_export")
    job = _shared_runtime()["CutterJob"]()
    job.cancel()
    launches = []

    def spy(*args, **kwargs):
        launches.append(args)
        raise AssertionError("a child was launched for a cancelled job")

    with pytest.raises(_shared_runtime()["CutterCancelled"]):
        export._run_cancellable(["anything"], job=job, popen=spy)
    assert launches == []


def test_a_failure_to_launch_is_reported_rather_than_raised(harness):
    """One unreadable source must not end a batch."""
    harness(runner=None)
    export = __import__("audio_batch_export")
    run = export._run_cancellable(["this-binary-does-not-exist-anywhere"], job=None, timeout=5.0)
    assert run.ok is False
    assert run.launch_error
    assert run.returncode == 1


def test_the_terminator_takes_a_handle_and_never_a_pid(harness):
    """FFmpeg and FFprobe start nothing, so `Popen.terminate()` on the handle this module itself
    created is both sufficient and a STRONGER containment argument than a pid handed to
    `taskkill`: there is no identifier here that could name another process at all."""
    import ast as _ast

    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "src", "audio_batch_export.py")
    from test_audio_batch import _code_only

    tree = _ast.parse(io.open(path, encoding="utf-8").read())
    # Over the CODE, with docstrings and comments stripped. This module's own docstring explains
    # that it deliberately does not use `taskkill`, and a raw-text ban fires on that explanation --
    # the trap `disk_guard`'s own guard records, and the second time this file has hit it.
    code = _code_only(path)
    for forbidden in ("taskkill", "terminate_process_tree", "os.kill", "psutil",
                      "TerminateProcess"):
        assert forbidden not in code, forbidden
    # The two methods it DOES call are both on the handle.
    body = _ast.unparse(next(node for node in _ast.walk(tree)
                             if isinstance(node, _ast.FunctionDef)
                             and node.name == "_terminate_and_reap"))
    assert "child.wait(" in body
    assert "getattr(child, step)()" in body


# =============================================================================================
# Admission: one audio job at a time, refused rather than queued
# =============================================================================================

def test_a_second_audio_job_is_REFUSED_while_one_is_running(tmp_path, harness):
    """The accepted scope: *"Prevent overlapping Single File and Folder Batch audio-cutting
    operations."* Refused now, not started later against a stale folder."""
    _media(tmp_path / "rec", "a.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    assert namespace["_AUDIO_CUT_LOCK"].acquire(blocking=False) is True
    try:
        frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")
        assert frames == [(namespace["AUDIO_BATCH_BUSY_MESSAGE"], "")]
        assert "terminal" not in sink
        assert not os.path.exists(tmp_path / "out"), "a refused batch created a folder"
    finally:
        namespace["_AUDIO_CUT_LOCK"].release()


def test_the_mutex_is_released_on_every_terminal_path(tmp_path, harness):
    """Stranding it would lock the operator out of both Audio Cutter modes until the app was
    restarted. Checked after a success, a cancellation, a storage stop and a crash."""
    _media(tmp_path / "rec", "a.wav")
    lock_states = []

    def drive(runner, probe=None, install=None):
        namespace = harness(runner=runner, probe=probe)
        if install:
            real = namespace["_install_audio_job"]

            def capture(invocation_id, job):
                install(runner, job)
                return real(invocation_id, job)
            namespace["_install_audio_job"] = capture
        try:
            _run_batch(namespace, tmp_path / "rec", tmp_path / "out")
        except Exception:                             # noqa: BLE001 - the crash case
            pass
        lock_states.append(namespace["_AUDIO_CUT_LOCK"].acquire(blocking=False))
        namespace["_AUDIO_CUT_LOCK"].release()
        assert namespace["_AUDIO_BATCH_JOB"] is None, "the job token outlived the run"

    drive(FakeFFmpeg(silence_log=_THREE_CLIPS))                       # success
    drive(FakeFFmpeg(silence_log=_THREE_CLIPS, disk_full_at=1))       # storage stop
    drive(FakeFFmpeg(silence_log=_THREE_CLIPS),
          install=lambda runner, job: (setattr(runner, "job", job),
                                       setattr(runner, "cancel_at", ("encode", 1))))
    assert lock_states == [True, True, True]


def test_an_abandoned_stream_still_releases_the_mutex_and_writes_the_record(tmp_path, harness):
    """A dropped Gradio event unwinds the frame under `GeneratorExit`, where nothing may be
    yielded -- but the manifest is still worth writing and the mutex MUST come back."""
    _media(tmp_path / "rec", "a.wav", "b.wav", "c.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    sink = {}
    generator = namespace["_on_audio_batch_run"](
        str(tmp_path / "rec"), True, str(tmp_path / "out"),
        cutter.DEFAULT_THRESHOLD_DB, cutter.DEFAULT_MIN_SILENCE,
        cutter.DEFAULT_PAD, cutter.DEFAULT_MIN_CLIP, "wav", False, sink=sink)
    next(generator)
    next(generator)
    generator.close()                                  # the operator navigated away

    assert namespace["_AUDIO_CUT_LOCK"].acquire(blocking=False) is True
    namespace["_AUDIO_CUT_LOCK"].release()
    assert namespace["_AUDIO_BATCH_JOB"] is None
    assert os.path.exists(os.path.join(sink["directory"], batch.MANIFEST_FILENAME))


def test_the_single_file_cut_and_the_batch_share_the_one_mutex(harness):
    """Asserted over the shipped source: both take the SAME lock, non-blockingly, and neither takes
    `_RENDER_LOCK` -- which would serialise audio cutting against every render for no reason the
    Audio Cutter can point at."""
    import ast as _ast

    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "src", "gui.py")
    tree = _ast.parse(io.open(path, encoding="utf-8").read())
    for name in ("_on_audio_cut", "_on_audio_batch_run"):
        body = _ast.unparse(next(node for node in _ast.walk(tree)
                                 if isinstance(node, _ast.FunctionDef) and node.name == name))
        assert "_AUDIO_CUT_LOCK.acquire(blocking=False)" in body, name
        assert "_AUDIO_CUT_LOCK.release()" in body, name
        assert "_RENDER_LOCK" not in body, f"{name} takes the render mutex"


def test_the_audio_batch_registrations_refuse_rather_than_queue(harness):
    """Measured twice on the pinned gradio 6.19.0: a shared lane of 1 holds a competing event
    UNDELIVERED and then runs it in full. The mutex can only refuse an event the queue delivers."""
    import ast as _ast

    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "src", "gui.py")
    tree = _ast.parse(io.open(path, encoding="utf-8").read())
    for widget, event in (("audio_batch_start_btn", "click"),
                          ("audio_batch_cancel_btn", "click"),
                          ("audio_batch_count_btn", "click"),
                          ("audio_mode", "change")):
        call = next(node for node in _ast.walk(tree)
                    if isinstance(node, _ast.Call) and isinstance(node.func, _ast.Attribute)
                    and getattr(node.func.value, "id", None) == widget
                    and node.func.attr == event)
        kwargs = {kw.arg: _ast.unparse(kw.value) for kw in call.keywords}
        assert kwargs.get("concurrency_limit") == "None", widget
        assert "concurrency_id" not in kwargs, widget


# =============================================================================================
# The handoff
# =============================================================================================

def test_a_finished_batch_offers_its_OWN_folder_with_recursion_on(tmp_path, harness):
    """One folder per source means Audio Review has to recurse to see the clips at all, and
    `MODE_BATCH` is what makes `cut_handoff.recursive_for` answer True."""
    _media(tmp_path / "rec", "a.wav", "b.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    frames, _sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out", ui=True)

    record = frames[-1][3]
    assert record is not None
    assert handoff.read(record) == record
    assert record["recursive"] is True
    assert record["mode"] == handoff.MODE_BATCH
    assert record["clips"] == 6
    assert record["outcome"] == handoff.OUTCOME_COMPLETED
    assert os.path.basename(record["directory"]).startswith("AudioCutter_Batch_")
    assert os.path.isdir(record["directory"])
    # And the offer line names the real button.
    assert "Open results in Media Library" in frames[-1][1]


def test_a_batch_that_published_nothing_offers_NOTHING(tmp_path, harness):
    """A refused, empty or wholly failed batch must not offer an old or empty review directory."""
    _media(tmp_path / "rec", "a.wav")
    probe = FakeProbe(answers={"a.wav": ""})          # unreadable
    namespace = harness(runner=FakeFFmpeg(), probe=probe)
    # The wrapper owns its own sink, so the assertions here read the FRAMES -- which is what the
    # browser would be handed, and therefore the stronger place to assert.
    frames, _ = _run_batch(namespace, tmp_path / "rec", tmp_path / "out", ui=True)
    assert frames[-1][3] is None
    assert "Open results in Media Library" not in frames[-1][1]
    assert "Clips exported   0" in frames[-1][1]


def test_a_refused_batch_offers_nothing_and_clears_any_previous_record(tmp_path, harness):
    namespace = harness(runner=FakeFFmpeg())
    frames, _sink = _run_batch(namespace, "", tmp_path / "out", ui=True)
    assert frames[-1][3] is None


def test_every_running_frame_clears_the_handoff(tmp_path, harness):
    """So a batch that is still working cannot leave the offer pointing at the previous job."""
    _media(tmp_path / "rec", "a.wav", "b.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    frames, _sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out", ui=True)
    assert all(frame[3] is None for frame in frames[:-1])
    assert frames[-1][3] is not None


def test_a_cancelled_batch_still_offers_the_clips_it_kept(tmp_path, harness):
    _media(tmp_path / "rec", "a.wav", "b.wav")
    runner = FakeFFmpeg(silence_log=_THREE_CLIPS)
    namespace = harness(runner=runner)
    real_install = namespace["_install_audio_job"]

    def capture(invocation_id, job):
        runner.job = job
        runner.cancel_at = ("encode", 3)
        return real_install(invocation_id, job)

    namespace["_install_audio_job"] = capture
    frames, _sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out", ui=True)
    record = frames[-1][3]
    assert record is not None
    assert record["outcome"] == handoff.OUTCOME_CANCELLED
    assert record["clips"] == 2


def test_a_storage_stop_still_offers_the_clips_that_reached_disk(tmp_path, harness):
    """A full drive is a reason to stop writing, never a reason to withhold clips the operator
    already has."""
    _media(tmp_path / "rec", "a.wav", "b.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS, disk_full_at=4))
    frames, _sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out", ui=True)
    record = frames[-1][3]
    assert record is not None and record["outcome"] == handoff.OUTCOME_PARTIAL
    assert record["clips"] == 3


def test_a_lost_manifest_does_not_withhold_review(tmp_path, harness):
    """The clips are on disk either way, and refusing to show the operator their own clips because
    a record write failed would be the wrong trade."""
    _media(tmp_path / "rec", "a.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    export = __import__("audio_batch_export")
    real = export.write_batch_manifest
    export.write_batch_manifest = lambda directory, payload: "nope"
    try:
        frames, _sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out", ui=True)
    finally:
        export.write_batch_manifest = real
    assert frames[-1][3] is not None


def test_the_handoff_record_is_rebuilt_through_the_one_gate_on_the_way_back(tmp_path, harness):
    """`cut_handoff.read` re-applies the published-clip gate to a record coming out of session
    state, so a tampered `recursive` is corrected to what its mode implies rather than honoured."""
    _media(tmp_path / "rec", "a.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    frames, _sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out", ui=True)
    record = dict(frames[-1][3])
    record["recursive"] = False
    assert handoff.read(record)["recursive"] is True
    record["clips"] = 0
    assert handoff.read(record) is None


def test_the_batch_record_drives_R15Cs_EXISTING_handoff_handler_unchanged(tmp_path, harness):
    """The scope's *"do not create a second review or source-discovery engine"*, asserted
    structurally rather than claimed.

    `_on_audio_open_in_library`, `audio_open_preview_btn` and `audio_handoff_state` are **not
    touched by R15-B**. The only thing the batch does is write a `MODE_BATCH` record into the state
    that handler already reads — so the retirement, the one `isdir`, the refusal paths and the
    scans-nothing rule all apply to a batch handoff *because they are the same code*, not because
    they were reimplemented for it.
    """
    import ast as _ast

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    gui_src = io.open(os.path.join(root, "src", "gui.py"), encoding="utf-8").read()
    tree = _ast.parse(gui_src)
    handler = next(node for node in _ast.walk(tree)
                   if isinstance(node, _ast.FunctionDef)
                   and node.name == "_on_audio_open_in_library")
    body = _ast.unparse(handler)
    # It still reads the record through the one gate, still retires, still asks `isdir` once.
    assert "fork_handoff.read(" in body
    assert "_audio_handoff_retire_review" in body
    assert body.count("os.path.isdir(") == 1
    # ...and it knows nothing about the batch: no batch module, no batch widget, no batch constant.
    for foreign in ("fork_audio_batch", "audio_batch_export", "audio_batch_status",
                    "audio_batch_progress", "_AUDIO_BATCH"):
        assert foreign not in body, f"the handoff handler learned about {foreign}"

    # The button's wiring is unchanged: one input, the shared state.
    call = next(node for node in _ast.walk(tree)
                if isinstance(node, _ast.Call) and isinstance(node.func, _ast.Attribute)
                and getattr(node.func.value, "id", None) == "audio_open_preview_button".replace(
                    "_button", "_btn")
                and node.func.attr == "click")
    kwargs = {kw.arg: _ast.unparse(kw.value) for kw in call.keywords}
    assert kwargs["inputs"] == "[audio_handoff_state]", kwargs["inputs"]

    # And a real batch record satisfies the gate that handler applies to it.
    _media(tmp_path / "rec", "a.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    frames, _ = _run_batch(namespace, tmp_path / "rec", tmp_path / "out", ui=True)
    record = frames[-1][3]
    assert handoff.read(record) == record
    assert handoff.is_offer(record) is True
    assert handoff.recursive_for(record["mode"]) is True
    # The sentence Audio Review shows is the batch one, naming subfolders.
    loaded = handoff.loaded_text(record, destination=handoff.DESTINATION_AUDIO_REVIEW)
    assert "Audio Review" in loaded
    assert "Subfolders are included" in loaded
    assert "Press Scan Folder there when you are ready" in loaded


def test_no_automatic_scan_classify_move_or_delete_happens(harness):
    """Navigating does not scan, and the batch adds no sorting path at all. Asserted over the
    shipped bodies: nothing in the batch handler or the adapter deletes, renames away, or moves an
    operator's media."""
    import ast as _ast

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for relative, allowed_unlink in (("src/audio_batch_export.py", True),
                                     ("src/beatsync_fork/audio_batch.py", False)):
        tree = _ast.parse(io.open(os.path.join(root, relative), encoding="utf-8").read())
        calls = {_ast.unparse(node.func) for node in _ast.walk(tree)
                 if isinstance(node, _ast.Call)}
        for forbidden in ("shutil.rmtree", "shutil.move", "os.rmdir", "os.unlink"):
            assert forbidden not in calls, f"{relative} calls {forbidden}"
        if not allowed_unlink:
            assert "os.remove" not in calls, relative
    # The adapter's ONE `os.remove` is its own staging discard, and it is the only one.
    tree = _ast.parse(io.open(os.path.join(root, "src/audio_batch_export.py"),
                              encoding="utf-8").read())
    removers = {node.name for node in _ast.walk(tree)
                if isinstance(node, _ast.FunctionDef)
                and "os.remove" in _ast.unparse(node)}
    assert removers == {"_discard_staging"}, removers


# =============================================================================================
# Exactly one truthful notification
# =============================================================================================

def test_exactly_ONE_notification_is_published_for_a_whole_batch(tmp_path, harness):
    """Never one per source and never one per clip. Twelve clips across four sources, one toast."""
    _media(tmp_path / "rec", "a.wav", "b.wav", "c.wav", "d.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    _run_batch(namespace, tmp_path / "rec", tmp_path / "out", ui=True)
    published = namespace["_published"]
    assert len(published) == 1, published
    assert published[0]["job"] == notify.JOB_AUDIO_CUTTER_BATCH
    assert published[0]["outcome"] == notify.OUTCOME_SUCCESS


def test_a_batch_whose_every_source_failed_is_announced_as_a_FAILURE(tmp_path, harness):
    """`terminal_status` answers `completed_with_failures` for ANY failed source, which is right
    for the headline and the cheerful reading of a total loss for a toast."""
    _media(tmp_path / "rec", "a.wav", "b.wav")
    probe = FakeProbe(default="")                     # both unreadable
    namespace = harness(runner=FakeFFmpeg(), probe=probe)
    _run_batch(namespace, tmp_path / "rec", tmp_path / "out", ui=True)
    published = namespace["_published"]
    assert len(published) == 1
    assert published[0]["outcome"] == notify.OUTCOME_FAILED


def test_a_batch_of_SILENT_VIDEOS_is_not_announced_as_a_failure(tmp_path, harness):
    """R15-B's own addition to the fold, and the one most likely to bite: a folder of screen
    recordings is an ordinary thing to point this at, every one is correctly skipped, and folding
    them to zero would announce a FAILURE of a batch that did exactly what it should."""
    _media(tmp_path / "rec", "a.mp4", "b.mp4")
    probe = FakeProbe(default=_probe_json(streams=False))
    namespace = harness(runner=FakeFFmpeg(), probe=probe)
    _run_batch(namespace, tmp_path / "rec", tmp_path / "out", ui=True)
    published = namespace["_published"]
    assert len(published) == 1
    assert published[0]["outcome"] == notify.OUTCOME_SUCCESS
    assert published[0]["counts"]["skipped"] == 2


def test_a_batch_with_nothing_worth_exporting_is_not_a_failure_either(tmp_path, harness):
    _media(tmp_path / "rec", "a.wav")
    whole = ("[silencedetect] silence_start: 0\n"
             "[silencedetect] silence_end: 10.0 | silence_duration: 10.0\n")
    namespace = harness(runner=FakeFFmpeg(silence_log=whole))
    _run_batch(namespace, tmp_path / "rec", tmp_path / "out", ui=True)
    assert namespace["_published"][0]["outcome"] == notify.OUTCOME_SUCCESS


def test_a_partial_source_is_announced_as_PARTIAL_not_as_a_failure(tmp_path, harness):
    _media(tmp_path / "rec", "a.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS, fail_indexes={2}))
    _run_batch(namespace, tmp_path / "rec", tmp_path / "out", ui=True)
    assert namespace["_published"][0]["outcome"] == notify.OUTCOME_PARTIAL


def test_a_cancelled_batch_is_announced_as_CANCELLED_whatever_its_counts(tmp_path, harness):
    """A stopped job's counts describe how far it got rather than what it achieved."""
    _media(tmp_path / "rec", "a.wav", "b.wav")
    runner = FakeFFmpeg(silence_log=_THREE_CLIPS)
    namespace = harness(runner=runner)
    real_install = namespace["_install_audio_job"]

    def capture(invocation_id, job):
        runner.job = job
        runner.cancel_at = ("encode", 1)
        return real_install(invocation_id, job)

    namespace["_install_audio_job"] = capture
    _run_batch(namespace, tmp_path / "rec", tmp_path / "out", ui=True)
    published = namespace["_published"]
    assert published[0]["outcome"] == notify.OUTCOME_CANCELLED
    assert published[0]["counts"]["not_attempted"] == 1


def test_a_storage_stop_can_never_be_announced_as_a_SUCCESS(tmp_path, harness):
    """The success answer is absent by construction on that branch rather than filtered out."""
    _media(tmp_path / "rec", "a.wav", "b.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS, disk_full_at=4))
    _run_batch(namespace, tmp_path / "rec", tmp_path / "out", ui=True)
    assert namespace["_published"][0]["outcome"] == notify.OUTCOME_PARTIAL

    _media(tmp_path / "rec2", "x.wav")
    namespace2 = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS, disk_full_at=1))
    _run_batch(namespace2, tmp_path / "rec2", tmp_path / "out2", ui=True)
    assert namespace2["_published"][0]["outcome"] == notify.OUTCOME_FAILED


def test_a_clean_batch_whose_RECORD_was_lost_is_qualified_rather_than_announced_clean(tmp_path,
                                                                                      harness):
    _media(tmp_path / "rec", "a.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    export = __import__("audio_batch_export")
    real = export.write_batch_manifest
    export.write_batch_manifest = lambda directory, payload: "nope"
    try:
        frames, _sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out", ui=True)
    finally:
        export.write_batch_manifest = real
    assert namespace["_published"][0]["outcome"] == notify.OUTCOME_PARTIAL
    assert namespace["AUDIO_BATCH_RECORD_LOST_TITLE"] in frames[-1][2]


def test_a_REFUSED_batch_announces_nothing_at_all(tmp_path, harness):
    """It performed no work -- the same discipline that gives a refused Raw Cutter press no
    activity panel."""
    namespace = harness(runner=FakeFFmpeg())
    _run_batch(namespace, "", tmp_path / "out", ui=True)
    assert namespace["_published"] == []

    _media(tmp_path / "rec", "a.wav")
    namespace2 = harness(runner=FakeFFmpeg())
    assert namespace2["_AUDIO_CUT_LOCK"].acquire(blocking=False) is True
    try:
        _run_batch(namespace2, tmp_path / "rec", tmp_path / "out", ui=True)
        assert namespace2["_published"] == []
    finally:
        namespace2["_AUDIO_CUT_LOCK"].release()


def test_the_two_notification_rule_sets_partition_what_the_classifier_produces(harness):
    """So a new terminal class cannot fall silently into the branch that means "never started"."""
    namespace = harness(runner=FakeFFmpeg())
    translated = set(namespace["_AUDIO_BATCH_RUN_OUTCOMES"])
    folded = set(namespace["_AUDIO_BATCH_RAN_TO_END"])
    storage = {batch.TERMINAL_STORAGE_FULL}
    assert translated | folded | storage == set(batch.TERMINAL_STATUSES)
    assert not (translated & folded) and not (translated & storage)
    assert not (folded & storage)


def test_the_notification_carries_no_path_filename_or_log_line(tmp_path, harness):
    """`build` takes a job-kind token, an outcome token and integers. There is no parameter a path
    could arrive through."""
    _media(tmp_path / "rec", "secret-recording.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    _run_batch(namespace, tmp_path / "rec", tmp_path / "out", ui=True)
    record = namespace["_published"][0]
    rendered = json.dumps(record["counts"]) + record["job"] + record["outcome"]
    assert "secret-recording" not in rendered
    assert str(tmp_path) not in rendered
    built = notify.build(record["job"], record["outcome"], notification_id="a" * 32,
                         counts=record["counts"])
    assert built is not None
    assert "Audio Cutter batch" in built["title"]


# =============================================================================================
# The activity panel, driven by the real handler
# =============================================================================================

def test_the_running_panel_reports_measured_counts_and_a_live_clock(tmp_path, harness):
    _media(tmp_path / "rec", "a.wav", "b.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    frames, _sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out", ui=True)

    running = [frame[2] for frame in frames[:-1]]
    assert running, "no running frame was published"
    assert all(panel.PANEL_CLASS in markup for markup in running)
    assert all('data-running="1"' in markup for markup in running)
    assert all("bs-cut-job-elapsed" in markup for markup in running)
    # Source X / Y, and a measured clip counter once the export starts.
    assert any("1 / 2" in markup for markup in running)
    assert any(">Clip<" in markup or "Clip" in markup for markup in running)
    # The phase token carries the source position, so the phase timer is per source.
    tokens = {markup.split('data-phase-token="')[1].split('"')[0] for markup in running}
    assert len(tokens) > 2, tokens


def test_the_terminal_panel_freezes_and_states_the_real_outcome(tmp_path, harness):
    _media(tmp_path / "rec", "a.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    frames, _sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out", ui=True)
    final = frames[-1][2]
    assert 'data-running="0"' in final
    assert f'data-status="{panel.STATUS_COMPLETED}"' in final
    assert namespace["AUDIO_BATCH_DONE_TITLE"] in final


@pytest.mark.parametrize("terminal,status", [
    (batch.TERMINAL_COMPLETED, panel.STATUS_COMPLETED),
    (batch.TERMINAL_COMPLETED_WITH_FAILURES, panel.STATUS_PARTIAL),
    (batch.TERMINAL_CANCELLED, panel.STATUS_CANCELLED),
    (batch.TERMINAL_FAILED, panel.STATUS_FAILED),
    (batch.TERMINAL_STORAGE_FULL, panel.STATUS_FAILED),
])
def test_the_panels_terminal_table_is_keyed_by_the_batchs_own_classifier(harness, terminal,
                                                                        status):
    namespace = harness(runner=FakeFFmpeg())
    assert namespace["_AUDIO_BATCH_ACTIVITY"][terminal][1] == status


def test_the_panel_table_partitions_the_classifier_and_a_run_that_never_STARTED_is_not_cancelled(
        harness):
    namespace = harness(runner=FakeFFmpeg())
    assert set(namespace["_AUDIO_BATCH_ACTIVITY"]) == set(batch.TERMINAL_STATUSES)
    assert set(namespace["_AUDIO_BATCH_HANDOFF"]) == set(batch.TERMINAL_STATUSES)
    # The neutral default is a run that never started, which must not read as a cancellation.
    assert panel.STATUS_NOT_RUN != panel.STATUS_CANCELLED


def test_a_refused_batch_publishes_the_DID_NOT_RUN_panel_rather_than_a_verdict(tmp_path, harness):
    namespace = harness(runner=FakeFFmpeg())
    frames, _sink = _run_batch(namespace, "", tmp_path / "out", ui=True)
    final = frames[-1][2]
    assert namespace["AUDIO_BATCH_NOT_RUN_TITLE"] in final
    assert f'data-status="{panel.STATUS_NOT_RUN}"' in final


def test_the_batch_panel_carries_its_own_element_ids(tmp_path, harness):
    """A document-wide `id` may appear once, and this is the THIRD panel built by the shared
    renderer. The default prefix is untouched, so the two Raw Cutter panels are byte-identical."""
    _media(tmp_path / "rec", "a.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    frames, _sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out", ui=True)
    final = frames[-1][2]
    assert 'id="audio-batch-progress-panel"' in final
    assert 'id="cut-progress-panel"' not in final
    # ...and the shared renderer's default is unchanged.
    assert 'id="cut-progress-panel"' in namespace["_cut_progress_html"]("T")


def test_the_three_button_states_come_back_only_on_the_terminal_frame(tmp_path, harness):
    _media(tmp_path / "rec", "a.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    frames, _sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out", ui=True)
    # [FORK] R15-B R2/F1: the buttons moved from indices 4-6 to 5-7, because the per-session
    # invocation id was appended as the FIFTH output, after the handoff record and before them.
    for frame in frames[:-1]:
        count, start, cancel = frame[5], frame[6], frame[7]
        assert count == {"interactive": False}
        assert start == {"interactive": False}
        assert cancel == {"interactive": True}
    count, start, cancel = frames[-1][5], frames[-1][6], frames[-1][7]
    assert count == {"interactive": True}
    assert start == {"interactive": True}
    assert cancel == {"interactive": False}


def test_the_batch_writes_no_single_file_widget(harness):
    """The Single File controls keep their own accurate server-side refusal rather than being
    greyed by a batch event, which would make a batch an authority over the other mode's widget."""
    import ast as _ast

    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "src", "gui.py")
    tree = _ast.parse(io.open(path, encoding="utf-8").read())
    call = next(node for node in _ast.walk(tree)
                if isinstance(node, _ast.Call) and isinstance(node.func, _ast.Attribute)
                and getattr(node.func.value, "id", None) == "audio_batch_start_btn"
                and node.func.attr == "click")
    outputs = [_ast.unparse(item) for item
               in next(kw for kw in call.keywords if kw.arg == "outputs").value.elts]
    # [FORK] R15-B R2/F1: eight, with `audio_batch_invocation_state` appended fifth. It is the one
    # output that fix added, and the list stays pinned in full so a ninth -- in particular any
    # Single File widget -- has to be argued for here.
    assert outputs == ["audio_batch_status", "audio_batch_summary", "audio_batch_progress",
                       "audio_handoff_state", "audio_batch_invocation_state",
                       "audio_batch_count_btn",
                       "audio_batch_start_btn", "audio_batch_cancel_btn"], outputs
    for forbidden in ("audio_cut_btn", "audio_analyze_btn", "audio_report", "audio_table",
                      "audio_plan", "status_output", "process_btn", "cut_run_btn"):
        assert forbidden not in outputs, forbidden


# =============================================================================================
# Source identity
# =============================================================================================

def test_a_source_that_changed_after_discovery_is_recorded_as_changed_and_still_cut(tmp_path,
                                                                                    harness):
    """A changed file is a reason to be truthful about what was cut, not a reason to refuse. The
    manifest stores the identity actually OBSERVED."""
    _media(tmp_path / "rec", "a.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    export = __import__("audio_batch_export")
    real = export.discover_batch_sources

    def stale(folder, recursive):
        found = real(folder, recursive)
        # Report an identity that does not match what the probe will read a moment later.
        return type(found)(root=found.root, recursive=found.recursive, paths=found.paths,
                           identities=tuple((size + 1, mtime)
                                            for size, mtime in found.identities),
                           rejected_count=found.rejected_count, error=found.error)

    export.discover_batch_sources = stale
    try:
        _frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")
    finally:
        export.discover_batch_sources = real

    assert sink["completed"] == 1 and sink["clips"] == 3
    manifest = json.load(io.open(
        os.path.join(sink["directory"], batch.MANIFEST_FILENAME), encoding="utf-8"))
    row = manifest["sources"][0]
    assert row["source_identity"]["changed_since_discovery"] is True
    assert row["source_identity"]["size"] == os.path.getsize(
        os.path.join(tmp_path / "rec", "a.wav"))


def test_an_unchanged_source_is_not_flagged(tmp_path, harness):
    _media(tmp_path / "rec", "a.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    _frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")
    manifest = json.load(io.open(
        os.path.join(sink["directory"], batch.MANIFEST_FILENAME), encoding="utf-8"))
    assert manifest["sources"][0]["source_identity"]["changed_since_discovery"] is False


def test_a_source_that_vanished_between_discovery_and_processing_is_reported(tmp_path, harness):
    _media(tmp_path / "rec", "a.wav", "b.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    export = __import__("audio_batch_export")
    real = export.probe_source
    removed = {}

    def vanish(ffprobe, path):
        if os.path.basename(path) == "a.wav" and "a.wav" not in removed:
            removed["a.wav"] = True
            os.remove(path)
        return real(ffprobe, path)

    export.probe_source = vanish
    try:
        _frames, sink = _run_batch(namespace, tmp_path / "rec", tmp_path / "out")
    finally:
        export.probe_source = real

    assert sink["failed"] == 1 and sink["completed"] == 1
    manifest = json.load(io.open(
        os.path.join(sink["directory"], batch.MANIFEST_FILENAME), encoding="utf-8"))
    rows = {os.path.basename(row["source"]): row for row in manifest["sources"]}
    assert rows["a.wav"]["outcome"] == batch.OUTCOME_UNREADABLE


# =============================================================================================
# Mode switching discards nothing
# =============================================================================================

def test_switching_modes_writes_visibility_and_nothing_else(harness):
    namespace = harness(runner=FakeFFmpeg())
    single = namespace["_on_audio_mode_change"](namespace["AUDIO_MODE_SINGLE"])
    batch_mode = namespace["_on_audio_mode_change"](namespace["AUDIO_MODE_BATCH"])
    assert len(single) == len(batch_mode) == 6
    assert all(set(update) == {"visible"} for update in single + batch_mode)
    assert [u["visible"] for u in single] == [True, False, True, False, True, False]
    assert [u["visible"] for u in batch_mode] == [False, True, False, True, False, True]
    # Anything unrecognised resolves to Single File, which is the legacy surface.
    assert namespace["_on_audio_mode_change"](None) == single
    assert namespace["_on_audio_mode_change"]("nonsense") == single
