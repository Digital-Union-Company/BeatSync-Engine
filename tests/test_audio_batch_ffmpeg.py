"""R15-B Audio Cutter Folder Batch V1 -- the REAL FFmpeg tier.

Opt-in, and skipped when no binary is available, so the suite still runs on a bare interpreter per
CLAUDE.md. Set ``BEATSYNC_TEST_FFMPEG`` to the portable build, or have ``ffmpeg`` on ``PATH``, or
have ``bin/ffmpeg/ffmpeg.exe`` present -- the same three-step resolution
``tests/test_audio_mixdown.py`` already uses.

What this tier adds that tiers 1 and 2 structurally cannot
----------------------------------------------------------
Tier 2 replaces the FFmpeg child, so it proves the *loop* is right and proves nothing about the
audio. This tier encodes real clips from real synthetic media and then **measures them**:

* **FFprobe** for the published format -- codec, sample rate, channel count and duration;
* **a full decode to null**, requiring a clean exit, because ``rc=0`` plus a non-empty file is
  explicitly not proof in this repository (FUN R10 Final Frame Fix) and all three audio formats
  patch a header *after* the last packet;
* **the channel count as the discriminator for "only the first audio stream"** -- a source whose
  first track is MONO and whose second is STEREO must produce mono clips. Channel layout is
  preserved by omission (there is no ``-ac`` in any branch of ``build_extract_command``), so the
  published channel count *is* the answer to which stream was taken. That is a measurement, not an
  argv inspection, and it is the one claim R15-A's cancellation makes load-bearing.

**No drive is ever filled**, and none needs to be: the storage condition is injected at the seam
that classifies it -- the module-level floor the between-clip gate resolves at call time. Filling a
volume would be slow, machine-specific and would prove nothing the injection does not.

Every fixture is synthetic, lives under ``tmp_path``, and is a few hundred kilobytes.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import threading
import time

import pytest

from beatsync_fork import audio_batch as batch
from beatsync_fork import audio_cutter as cutter
from beatsync_fork import disk_guard as guard

from test_audio_batch import _media, _run_batch, _shared_runtime, harness  # noqa: F401

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _sibling_ffprobe(ffmpeg_path: str) -> str:
    """ffprobe beside ffmpeg. Only the BASENAME is rewritten -- replacing "ffmpeg" everywhere would
    also rename the containing `bin/ffmpeg` directory and point at a path that does not exist."""
    folder, name = os.path.split(ffmpeg_path)
    return os.path.join(folder, name.replace("ffmpeg", "ffprobe", 1))


def _ffmpeg_pair():
    explicit = os.environ.get("BEATSYNC_TEST_FFMPEG")
    if explicit and os.path.isfile(explicit):
        return explicit, _sibling_ffprobe(explicit)
    found = shutil.which("ffmpeg")
    if found:
        probe = shutil.which("ffprobe")
        if probe:
            return found, probe
    bundled = os.path.join(_REPO_ROOT, "bin", "ffmpeg", "ffmpeg.exe")
    if os.path.isfile(bundled):
        return bundled, os.path.join(_REPO_ROOT, "bin", "ffmpeg", "ffprobe.exe")
    return None, None


FFMPEG, FFPROBE = _ffmpeg_pair()

pytestmark = pytest.mark.skipif(
    not FFMPEG or not FFPROBE or not os.path.isfile(FFPROBE),
    reason="real FFmpeg/FFprobe not available; set BEATSYNC_TEST_FFMPEG")


# =============================================================================================
# Fixtures, built with real FFmpeg
# =============================================================================================

def _run(argv, timeout=180):
    completed = subprocess.run(list(argv), capture_output=True, text=True, timeout=timeout,
                               stdin=subprocess.DEVNULL)
    assert completed.returncode == 0, (argv, completed.stderr[-2000:])
    return completed


#: Three 1 s tone bursts separated by 1 s of digital silence, so `silencedetect` at the DEFAULT
#: settings finds two gaps and the planner yields exactly three clips. Deliberately built from the
#: product's own defaults rather than tuned numbers: a fixture that only works at special settings
#: would not be evidence about what the operator gets.
_BURSTS = ("sine=frequency=440:duration=1,"
           "atrim=0:1[a];"
           "anullsrc=r=48000:cl=mono,atrim=0:1[s];"
           "[a][s]concat=n=2:v=0:a=1")


def _tone_file(path, *, seconds_tone=1.0, gap=1.0, bursts=3, frequency=440,
               channels=1, rate=48000, codec=None):
    """A mono/stereo file of `bursts` tone bursts separated by `gap` seconds of silence."""
    layout = "mono" if channels == 1 else "stereo"
    pieces, labels = [], []
    for index in range(bursts):
        pieces.append(f"sine=frequency={frequency}:duration={seconds_tone}:"
                      f"sample_rate={rate}[t{index}]")
        labels.append(f"[t{index}]")
        if index < bursts - 1:
            pieces.append(f"anullsrc=r={rate}:cl={layout},atrim=0:{gap}[g{index}]")
            labels.append(f"[g{index}]")
    chain = ";".join(pieces) + ";" + "".join(labels) + \
        f"concat=n={len(labels)}:v=0:a=1[out]"
    argv = [FFMPEG, "-hide_banner", "-v", "error", "-y",
            "-filter_complex", chain, "-map", "[out]"]
    if channels != 1:
        argv += ["-ac", str(channels)]
    if codec:
        argv += ["-c:a", codec]
    argv += [str(path)]
    _run(argv)
    return str(path)


def _video_with_audio(path, *, seconds=5.0, with_audio=True, channels=1):
    argv = [FFMPEG, "-hide_banner", "-v", "error", "-y",
            "-f", "lavfi", "-i", f"color=c=navy:s=160x120:r=10:d={seconds}"]
    if with_audio:
        layout = "mono" if channels == 1 else "stereo"
        argv += ["-f", "lavfi", "-i",
                 f"sine=frequency=440:duration={seconds}:sample_rate=48000"]
        argv += ["-ac", str(channels)]
    argv += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "ultrafast"]
    if with_audio:
        argv += ["-c:a", "aac", "-shortest"]
    else:
        argv += ["-an"]
    argv += [str(path)]
    _run(argv)
    return str(path)


def _two_track_video(path, seconds=5.0):
    """Track 0 MONO, track 1 STEREO.

    The channel count is the discriminator: `build_extract_command` carries no `-ac` in any branch,
    so channel layout is preserved by omission and a published MONO clip proves `a:0` was the stream
    that was decoded. A frequency difference would need a spectral measurement; this needs one
    FFprobe field.
    """
    _run([FFMPEG, "-hide_banner", "-v", "error", "-y",
          "-f", "lavfi", "-i", f"color=c=black:s=160x120:r=10:d={seconds}",
          "-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}:sample_rate=48000",
          "-f", "lavfi", "-i", f"sine=frequency=1000:duration={seconds}:sample_rate=48000",
          "-map", "0:v", "-map", "1:a", "-map", "2:a",
          "-ac:a:0", "1", "-ac:a:1", "2",
          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "ultrafast",
          "-c:a", "aac", "-shortest", str(path)])
    return str(path)


def _probe(path):
    """Every field the published clip is measured on, as FFprobe reports it."""
    completed = _run([FFPROBE, "-v", "error",
                      "-select_streams", "a:0",
                      "-show_entries",
                      "stream=codec_name,sample_rate,channels,sample_fmt,bit_rate:"
                      "format=duration,nb_streams",
                      "-of", "json", str(path)])
    payload = json.loads(completed.stdout)
    stream = (payload.get("streams") or [{}])[0]
    return {
        "codec": stream.get("codec_name"),
        "sample_rate": int(stream.get("sample_rate") or 0),
        "channels": int(stream.get("channels") or 0),
        "sample_fmt": stream.get("sample_fmt"),
        "duration": float((payload.get("format") or {}).get("duration") or 0.0),
        "streams": int((payload.get("format") or {}).get("nb_streams") or 0),
    }


def _decodes_cleanly(path) -> str:
    """Decode the whole file to null. Returns FFmpeg's stderr, which must be empty.

    This is the half a size check cannot do: a clip whose encoder died between the last packet and
    the header patch exists, has non-zero size, and fails here.
    """
    completed = subprocess.run(
        [FFMPEG, "-hide_banner", "-v", "error", "-nostdin", "-i", str(path),
         "-f", "null", "-"],
        capture_output=True, text=True, timeout=180, stdin=subprocess.DEVNULL)
    assert completed.returncode == 0, completed.stderr[-2000:]
    return completed.stderr.strip()


@pytest.fixture
def real(harness):
    """The harness with NO fakes: the real cancellable runner and the real probe command."""
    return harness(runner=None, probe=cutter.run_probe_command)


def _real_batch(harness_factory, folder, output, **kwargs):
    namespace = harness_factory(runner=None, probe=cutter.run_probe_command)
    namespace["_audio_tools"] = lambda: (FFMPEG, FFPROBE)
    # Re-exec nothing: the handler reads `_audio_tools` out of its own globals at call time, so
    # replacing it after extraction is enough and the shipped body is untouched.
    return _run_batch(namespace, folder, output, **kwargs) + (namespace,)


# =============================================================================================
# The mixed-folder end-to-end run
# =============================================================================================

def test_a_real_mixed_folder_batch_publishes_decodable_clips(tmp_path, harness):
    """The accepted scope's end-to-end case, measured rather than asserted.

    A folder of real audio files and real audio-bearing videos, cut in one press, every published
    clip probed for its format and fully decoded.
    """
    source_root = tmp_path / "rec"
    os.makedirs(source_root / "nested")
    _tone_file(source_root / "voice.wav")
    _tone_file(source_root / "take.mp3", codec="libmp3lame")
    _tone_file(source_root / "lossless.flac", codec="flac")
    _video_with_audio(source_root / "clip.mp4")
    _tone_file(source_root / "nested" / "deep.wav")

    frames, sink, _namespace = _real_batch(harness, source_root, tmp_path / "out")

    assert sink["terminal"] == batch.TERMINAL_COMPLETED, frames[-1][1]
    assert sink["completed"] == 5, frames[-1][1]
    # Three tone bursts separated by two silences -> three clips per tone source. The 5 s video is
    # one continuous tone, so it is one clip.
    assert sink["clips"] == 3 * 4 + 1, frames[-1][1]

    published = []
    for root, _dirs, files in os.walk(sink["directory"]):
        published += [os.path.join(root, name) for name in files if name.endswith(".wav")]
    assert len(published) == 13, published

    for clip in published:
        measured = _probe(clip)
        assert measured["codec"] == "pcm_s16le", (clip, measured)
        assert measured["sample_rate"] == cutter.OUTPUT_SAMPLE_RATE, (clip, measured)
        assert measured["sample_fmt"] == "s16", (clip, measured)
        assert measured["duration"] > 0.5, (clip, measured)
        assert measured["streams"] == 1, "a clip must carry audio and nothing else"
        assert _decodes_cleanly(clip) == "", clip

    # The nested source's clips are nested in the output too.
    assert os.path.isdir(os.path.join(sink["directory"], "nested", "deep"))


def test_only_the_first_audio_stream_is_decoded_measured_by_channel_count(tmp_path, harness):
    """**The measurement R15-A's cancellation makes load-bearing.**

    Track 0 is mono, track 1 is stereo, and `build_extract_command` carries no `-ac` in any branch
    -- so channel layout is preserved by omission and a published MONO clip is proof that `a:0` was
    the stream decoded. One result per source, no per-track fan-out.
    """
    source_root = tmp_path / "rec"
    os.makedirs(source_root)
    path = _two_track_video(source_root / "two_tracks.mkv")
    # The fixture really does have two audio streams with different channel counts.
    listing = _run([FFPROBE, "-v", "error", "-select_streams", "a",
                    "-show_entries", "stream=index,channels", "-of", "json", path])
    tracks = json.loads(listing.stdout)["streams"]
    assert len(tracks) == 2, tracks
    assert int(tracks[0]["channels"]) == 1 and int(tracks[1]["channels"]) == 2, tracks

    _frames, sink, _namespace = _real_batch(harness, source_root, tmp_path / "out")

    folder = os.path.join(sink["directory"], "two_tracks")
    clips = sorted(os.listdir(folder))
    assert clips, "no clip was published"
    for name in clips:
        measured = _probe(os.path.join(folder, name))
        assert measured["channels"] == 1, (name, measured)
        assert _decodes_cleanly(os.path.join(folder, name)) == ""

    # ONE result for the source: no second folder, no per-track suffix, no doubled clip count.
    assert len([name for name in os.listdir(sink["directory"])
                if os.path.isdir(os.path.join(sink["directory"], name))]) == 1
    manifest = json.load(io.open(
        os.path.join(sink["directory"], batch.MANIFEST_FILENAME), encoding="utf-8"))
    assert len(manifest["sources"]) == 1
    assert manifest["audio_stream"] == "a:0"
    assert manifest["sources"][0]["source_audio"]["channels"] == 1


def test_a_stereo_source_stays_stereo(tmp_path, harness):
    """The other half of the same property: layout is PRESERVED, not forced either way."""
    source_root = tmp_path / "rec"
    os.makedirs(source_root)
    _tone_file(source_root / "stereo.wav", channels=2)
    _frames, sink, _namespace = _real_batch(harness, source_root, tmp_path / "out")
    folder = os.path.join(sink["directory"], "stereo")
    for name in os.listdir(folder):
        assert _probe(os.path.join(folder, name))["channels"] == 2, name


@pytest.mark.parametrize("fmt,codec,extension", [
    ("wav", "pcm_s16le", ".wav"),
    ("flac", "flac", ".flac"),
    ("mp3", "mp3", ".mp3"),
])
def test_each_output_format_is_really_written_and_really_decodes(tmp_path, harness, fmt, codec,
                                                                 extension):
    source_root = tmp_path / f"rec_{fmt}"
    os.makedirs(source_root)
    _tone_file(source_root / "voice.wav")
    _frames, sink, _namespace = _real_batch(harness, source_root, tmp_path / f"out_{fmt}",
                                            fmt=fmt)
    assert sink["terminal"] == batch.TERMINAL_COMPLETED
    folder = os.path.join(sink["directory"], "voice")
    clips = sorted(os.listdir(folder))
    assert clips and all(name.endswith(extension) for name in clips), clips
    for name in clips:
        measured = _probe(os.path.join(folder, name))
        assert measured["codec"] == codec, (name, measured)
        assert measured["sample_rate"] == cutter.OUTPUT_SAMPLE_RATE, (name, measured)
        assert _decodes_cleanly(os.path.join(folder, name)) == "", name
    manifest = json.load(io.open(
        os.path.join(sink["directory"], batch.MANIFEST_FILENAME), encoding="utf-8"))
    assert manifest["encoding"]["format"] == fmt
    assert manifest["encoding"]["lossy"] is (fmt == "mp3")


def test_the_published_clip_duration_matches_the_plan(tmp_path, harness):
    """The manifest records each segment's planned length; the file on disk must agree with it.

    MP3 is excluded from the tight bound on purpose: a frame is 1152 samples, so the encoder cannot
    end on an arbitrary sample, and the Xing/LAME header is as close as the format permits. WAV is
    where sample-accuracy is claimed, so WAV is where it is checked.
    """
    source_root = tmp_path / "rec"
    os.makedirs(source_root)
    _tone_file(source_root / "voice.wav")
    _frames, sink, _namespace = _real_batch(harness, source_root, tmp_path / "out")

    manifest = json.load(io.open(
        os.path.join(sink["directory"], batch.MANIFEST_FILENAME), encoding="utf-8"))
    row = manifest["sources"][0]
    folder = row["output_directory"]
    assert row["segments"], row
    for segment in row["segments"]:
        assert segment["written"] is True, segment
        measured = _probe(os.path.join(folder, segment["output"]))
        assert abs(measured["duration"] - segment["duration"]) < 0.02, (segment, measured)


# =============================================================================================
# The honest per-source outcomes, against real media
# =============================================================================================

def test_a_real_silent_video_is_skipped_and_a_real_corrupt_file_fails(tmp_path, harness):
    """Both measured against real FFprobe behaviour rather than a stubbed answer, because the whole
    distinction rests on what FFprobe actually does with each: a silent MP4 probes cleanly and
    reports no audio stream, while a file of text bytes makes it exit non-zero."""
    source_root = tmp_path / "rec"
    os.makedirs(source_root)
    _tone_file(source_root / "good.wav")
    _video_with_audio(source_root / "silent.mp4", with_audio=False)
    with io.open(source_root / "corrupt.wav", "wb") as handle:
        handle.write(b"this is not audio, it is a text file with a misleading extension\n" * 50)

    _frames, sink, _namespace = _real_batch(harness, source_root, tmp_path / "out")

    manifest = json.load(io.open(
        os.path.join(sink["directory"], batch.MANIFEST_FILENAME), encoding="utf-8"))
    rows = {os.path.basename(row["source"]): row for row in manifest["sources"]}
    assert rows["silent.mp4"]["outcome"] == batch.OUTCOME_NO_AUDIO
    assert rows["corrupt.wav"]["outcome"] == batch.OUTCOME_UNREADABLE
    assert rows["good.wav"]["outcome"] == batch.OUTCOME_COMPLETED
    assert sink["skipped"] == 1 and sink["failed"] == 1 and sink["completed"] == 1
    # The good source still produced real, decodable clips -- an ordinary failure did not abort it.
    folder = os.path.join(sink["directory"], "good")
    assert len(os.listdir(folder)) == 3
    for name in os.listdir(folder):
        assert _decodes_cleanly(os.path.join(folder, name)) == ""


def test_an_all_silence_source_really_yields_no_clips(tmp_path, harness):
    source_root = tmp_path / "rec"
    os.makedirs(source_root)
    _run([FFMPEG, "-hide_banner", "-v", "error", "-y",
          "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
          "-t", "4", str(source_root / "quiet.wav")])
    _frames, sink, _namespace = _real_batch(harness, source_root, tmp_path / "out")
    assert sink["no_clips"] == 1 and sink["failed"] == 0 and sink["clips"] == 0
    assert sink["terminal"] == batch.TERMINAL_COMPLETED
    assert os.listdir(sink["directory"]) == [batch.MANIFEST_FILENAME]


def test_a_continuous_source_really_stays_one_clip(tmp_path, harness):
    source_root = tmp_path / "rec"
    os.makedirs(source_root)
    _tone_file(source_root / "solid.wav", seconds_tone=4.0, bursts=1)
    _frames, sink, _namespace = _real_batch(harness, source_root, tmp_path / "out")
    folder = os.path.join(sink["directory"], "solid")
    assert sorted(os.listdir(folder)) == ["solid_part_001.wav"]
    measured = _probe(os.path.join(folder, "solid_part_001.wav"))
    assert 3.8 < measured["duration"] <= 4.05, measured


def test_duplicate_stems_and_a_case_only_collision_both_get_their_own_real_folders(tmp_path,
                                                                                   harness):
    """A real Windows collision on a real filesystem: `Take.wav` and `take.WAV` cannot both become
    a folder called `take`, and the output must still contain every source's clips."""
    source_root = tmp_path / "rec"
    os.makedirs(source_root / "camA")
    os.makedirs(source_root / "camB")
    _tone_file(source_root / "camA" / "take.wav")
    _tone_file(source_root / "camB" / "take.wav")
    _tone_file(source_root / "Take.wav")
    _frames, sink, _namespace = _real_batch(harness, source_root, tmp_path / "out")

    assert sink["completed"] == 3
    assert sink["clips"] == 9
    found = []
    for root, _dirs, files in os.walk(sink["directory"]):
        found += [name for name in files if name.endswith(".wav")]
    assert len(found) == 9, found
    # Three distinct leaf folders, however the filesystem spells them.
    leaves = {root for root, _dirs, files in os.walk(sink["directory"])
              if any(name.endswith(".wav") for name in files)}
    assert len(leaves) == 3, leaves


# =============================================================================================
# Storage exhaustion, injected at the classifying seam
# =============================================================================================

def test_a_raised_floor_stops_a_real_batch_and_names_the_drive(tmp_path, harness, monkeypatch):
    """**No drive is filled.** The floor is a module attribute the between-clip gate resolves at
    CALL time -- deliberately, so the preflight and the gate cannot be two readers that disagree --
    so raising it injects an unwritable volume at exactly the boundary that classifies one.
    """
    source_root = tmp_path / "rec"
    os.makedirs(source_root)
    _tone_file(source_root / "a.wav")
    _tone_file(source_root / "b.wav")
    # Larger than any volume this will run on, so the measurement is genuinely below the floor.
    monkeypatch.setattr(guard, "MIN_FREE_EXPORT_BYTES", 1 << 60)

    frames, sink, _namespace = _real_batch(harness, source_root, tmp_path / "out")
    # Refused by the PREFLIGHT, before anything was created.
    assert "terminal" not in sink
    assert "not enough free space" in frames[-1][0].lower()
    assert "the drive is not full" in frames[-1][0].lower()
    assert not os.path.exists(tmp_path / "out")


def test_a_floor_raised_MID_BATCH_stops_scheduling_and_keeps_what_was_published(tmp_path,
                                                                                harness,
                                                                                monkeypatch):
    """The in-export boundary, with real clips already on disk. This is the case the Raw Cutter's
    2026-11-16 incident consisted of: without the stop, the batch walks the rest of the frozen list
    producing one identical failure per source."""
    source_root = tmp_path / "rec"
    os.makedirs(source_root)
    for name in ("a.wav", "b.wav", "c.wav"):
        _tone_file(source_root / name)

    namespace = harness(runner=None, probe=cutter.run_probe_command)
    namespace["_audio_tools"] = lambda: (FFMPEG, FFPROBE)
    export = __import__("audio_batch_export")
    real_measure = export.measure_free_space
    seen = {"n": 0}

    def measure(path):
        seen["n"] += 1
        # The first four readings are the preflight plus the first source's three clip gates;
        # everything after that reports a volume that has just filled up.
        return real_measure(path) if seen["n"] <= 4 else 0

    monkeypatch.setattr(export, "measure_free_space", measure)
    frames, sink = _run_batch(namespace, source_root, tmp_path / "out")

    assert sink["terminal"] == batch.TERMINAL_STORAGE_FULL, frames[-1][1]
    summary = frames[-1][1]
    assert "the output drive is full" in summary
    assert "not a problem with your source files" in summary
    # The first source's real clips survived and still decode.
    folder = os.path.join(sink["directory"], "a")
    assert len(os.listdir(folder)) == 3
    for name in os.listdir(folder):
        assert _decodes_cleanly(os.path.join(folder, name)) == ""
    # And the whole batch's preserved count is reported, not just the stopped source's.
    assert "3 clip(s) were finished before it stopped" in summary
    manifest = json.load(io.open(
        os.path.join(sink["directory"], batch.MANIFEST_FILENAME), encoding="utf-8"))
    outcomes = [row["outcome"] for row in manifest["sources"]]
    assert outcomes[0] == batch.OUTCOME_COMPLETED
    assert outcomes[-1] == batch.OUTCOME_NOT_ATTEMPTED


# =============================================================================================
# Cancellation, with a real FFmpeg child
# =============================================================================================

def test_cancelling_a_real_batch_TERMINATES_the_live_ffmpeg_child(tmp_path, harness):
    """The claim the accepted scope makes -- *"Terminate and reap only subprocesses owned by the
    cancelled audio job"* -- measured on a real FFmpeg child.

    **Deterministic by construction rather than by timing.** The cancellation is fired from inside
    a `Popen` spy, the instant the real detection child exists, so the poll loop is guaranteed to
    observe the token while that child is alive. Three things are then measured:

      * the child was **reaped** -- `poll()` is not `None` afterwards, which a child merely
        abandoned would fail;
      * it was **terminated**, not waited out -- its exit status is not the 0 a completed FFmpeg
        reports; and
      * it happened **promptly**, far inside the source's own natural decode time.

    This is the behaviour R15-B *adds* rather than inherits: `raw_cutter_export.detect_scenes`
    checks its token before a blocking `subprocess.run` and not during it.
    """
    source_root = tmp_path / "rec"
    os.makedirs(source_root)
    # Long enough that a boundary-only cancellation would have to wait a visible time.
    _tone_file(source_root / "long.wav", seconds_tone=30.0, gap=1.0, bursts=12)

    namespace = harness(runner=None, probe=cutter.run_probe_command)
    namespace["_audio_tools"] = lambda: (FFMPEG, FFPROBE)
    export = __import__("audio_batch_export")
    jobs, children = [], []
    real_install = namespace["_install_audio_job"]
    real_popen = subprocess.Popen

    def capture(invocation_id, job):
        jobs.append(job)
        return real_install(invocation_id, job)

    def spy(*args, **kwargs):
        child = real_popen(*args, **kwargs)
        argv = " ".join(args[0]) if args else ""
        if "silencedetect" in argv:
            children.append(child)
            # The child is alive right now; the poll loop has not run yet.
            if jobs:
                jobs[0].cancel()
        return child

    namespace["_install_audio_job"] = capture
    monkey = getattr(export, "subprocess")
    original = monkey.Popen
    monkey.Popen = spy
    started = time.perf_counter()
    try:
        _frames, sink = _run_batch(namespace, source_root, tmp_path / "out")
    finally:
        monkey.Popen = original
    elapsed = time.perf_counter() - started

    assert sink["terminal"] == batch.TERMINAL_CANCELLED
    assert children, "the real detection child was never launched"
    child = children[0]
    assert child.poll() is not None, "the FFmpeg child was not reaped"
    assert child.poll() != 0, f"the child ran to completion instead of being terminated " \
                              f"(exit {child.poll()})"
    assert elapsed < 30.0, f"the cancellation did not stop the child ({elapsed:.1f}s)"
    manifest = json.load(io.open(
        os.path.join(sink["directory"], batch.MANIFEST_FILENAME), encoding="utf-8"))
    assert manifest["sources"][0]["outcome"] == batch.OUTCOME_CANCELLED
    # Cancelled during ANALYSIS, so nothing was written for it -- and nothing partial was left.
    assert sink["clips"] == 0
    assert os.listdir(sink["directory"]) == [batch.MANIFEST_FILENAME]


def test_a_cancellation_between_real_sources_keeps_the_finished_ones(tmp_path, harness):
    """The other real shape, and the one the earlier draft of this file mistook for the first: a
    short source's silence pass finishes in well under a second, so a cancellation fired a moment
    later lands during EXTRACTION -- where keeping what was already published is the required
    behaviour, not a shortfall."""
    source_root = tmp_path / "rec"
    os.makedirs(source_root)
    _tone_file(source_root / "a.wav", seconds_tone=1.0, gap=1.0, bursts=8)
    _tone_file(source_root / "b.wav")

    namespace = harness(runner=None, probe=cutter.run_probe_command)
    namespace["_audio_tools"] = lambda: (FFMPEG, FFPROBE)
    sink = {}
    jobs = []
    real_install = namespace["_install_audio_job"]
    namespace["_install_audio_job"] = lambda inv, job: (jobs.append(job),
                                                        real_install(inv, job))[1]

    generator = namespace["_on_audio_batch_run"](
        str(source_root), True, str(tmp_path / "out"),
        cutter.DEFAULT_THRESHOLD_DB, cutter.DEFAULT_MIN_SILENCE,
        cutter.DEFAULT_PAD, cutter.DEFAULT_MIN_CLIP, "wav", False, sink=sink)
    for _frame in generator:
        if sink.get("clip_done") == 3 and jobs:
            jobs[0].cancel()

    assert sink["terminal"] == batch.TERMINAL_CANCELLED
    manifest = json.load(io.open(
        os.path.join(sink["directory"], batch.MANIFEST_FILENAME), encoding="utf-8"))
    outcomes = [row["outcome"] for row in manifest["sources"]]
    assert outcomes[0] == batch.OUTCOME_CANCELLED, outcomes
    assert outcomes[1] == batch.OUTCOME_NOT_ATTEMPTED, outcomes
    folder = os.path.join(sink["directory"], "a")
    published = sorted(os.listdir(folder))
    assert 3 <= len(published) < 8, published
    assert not [name for name in published if ".part." in name]
    for name in published:
        assert _decodes_cleanly(os.path.join(folder, name)) == "", name


def test_a_cancelled_real_batch_keeps_the_clips_it_had_already_published(tmp_path, harness):
    source_root = tmp_path / "rec"
    os.makedirs(source_root)
    _tone_file(source_root / "a.wav", seconds_tone=2.0, gap=1.0, bursts=6)

    namespace = harness(runner=None, probe=cutter.run_probe_command)
    namespace["_audio_tools"] = lambda: (FFMPEG, FFPROBE)
    sink = {}
    generator = namespace["_on_audio_batch_run"](
        str(source_root), True, str(tmp_path / "out"),
        cutter.DEFAULT_THRESHOLD_DB, cutter.DEFAULT_MIN_SILENCE,
        cutter.DEFAULT_PAD, cutter.DEFAULT_MIN_CLIP, "wav", False, sink=sink)
    job_holder = {}
    real_install = namespace["_install_audio_job"]
    namespace["_install_audio_job"] = lambda inv, job: (job_holder.setdefault("job", job),
                                                        real_install(inv, job))[1]

    frames = []
    for frame in generator:
        frames.append(frame)
        if sink.get("clip_done") == 2 and "job" in job_holder:
            job_holder["job"].cancel()

    assert sink["terminal"] == batch.TERMINAL_CANCELLED
    folder = os.path.join(sink["directory"], "a")
    published = sorted(os.listdir(folder))
    assert 2 <= len(published) < 6, published
    assert not [name for name in published if ".part." in name]
    for name in published:
        assert _decodes_cleanly(os.path.join(folder, name)) == "", name
