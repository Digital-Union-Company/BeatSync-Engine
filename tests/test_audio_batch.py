"""R15-B Audio Cutter Folder Batch V1.

Three tiers, and keeping them apart is how a claim about this feature stays honest:

1. **Imported as ordinary code** -- `beatsync_fork/audio_batch.py` and
   `beatsync_fork/audio_batch_activity.py` are stdlib-only by rule, so the outcome vocabulary, the
   collision-safe layout, the totals fold, the manifest payload, every report sentence and every
   honesty rule in the activity panel are tested as plain Python.
2. **The real shipped bodies of the two un-importable modules, executed against a synthesised
   namespace.** `src/audio_batch_export.py` reaches the runtime through `raw_cutter_export` →
   `ffmpeg_processing` → `logger` → librosa, and `src/gui.py` cannot be imported at all. Both are
   therefore AST-extracted and executed -- which is the technique
   `.claude/rules/test-harness.md` documents and `tests/test_raw_cutter_disk_full.py` already uses.
   **REAL in these tests:** the staging writes, the no-replace `os.rename` publication, the
   containment check, `measure_free_space` and its `shutil.disk_usage`, `disk_guard` itself, the
   manifest and checkpoint writes, the per-source loop, the outcome ladder, the three storage
   clauses, the cancellation clauses, the terminal classification, the handoff record and the
   notification translator. **Replaced:** the FFmpeg/FFprobe children, and nothing else.
3. **Real FFmpeg, opt-in.** `BEATSYNC_TEST_FFMPEG` pointing at a real binary turns on a small
   mixed-folder batch that encodes, probes and decodes for real; it skips otherwise. That tier is
   what the end-to-end evidence in the task record rests on, and it is deliberately separate from
   tiers 1 and 2 rather than conflated with them.

Two traps this file is written around, both of which have bitten this repository before:

* **A re-exec'd exception class is a DIFFERENT class.** `CutterCancelled` and `StorageExhausted` are
  extracted **once** and the same class objects are injected into every namespace, because the whole
  correctness claim is that the handler names those classes before its generic clause -- and a
  look-alike would make a broken tree pass.
* **An AST call count proves nothing about the argument.** Where a property is about what a handler
  *passes*, the handler's real body is executed and the value is observed at the far end, not
  counted in the syntax tree.
"""

from __future__ import annotations

import ast
import errno
import io
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import types
import uuid
from dataclasses import dataclass, field

import pytest

from beatsync_fork import audio_batch as batch
from beatsync_fork import audio_batch_activity as panel
from beatsync_fork import audio_cutter as cutter
from beatsync_fork import cut_handoff as handoff
from beatsync_fork import desktop_notify as notify
from beatsync_fork import disk_guard as guard
from beatsync_fork import raw_cutter_batch as video_batch

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_GUI = os.path.join(_REPO_ROOT, "src", "gui.py")
_EXPORT = os.path.join(_REPO_ROOT, "src", "audio_batch_export.py")
_VIDEO_EXPORT = os.path.join(_REPO_ROOT, "src", "raw_cutter_export.py")


def _tree(path: str) -> ast.Module:
    with io.open(path, encoding="utf-8") as handle:
        return ast.parse(handle.read(), filename=path)


def _func(tree: ast.Module, name: str):
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            return node
    raise AssertionError(f"no function {name}")


def _assigned_name(node):
    """The name a top-level assignment binds, or `None`.

    **Both forms**, deliberately. `X = {}` is an `ast.Assign` and `X: Dict[str, Any] = {}` is an
    `ast.AnnAssign`, and a `_pick` that knew only the first reported a module as "no longer
    defining" a name that was plainly there the moment one of them grew a type annotation — which
    is exactly what happened here, and the failure says nothing about the feature under test.
    """
    if isinstance(node, ast.Assign) and len(node.targets) == 1:
        return getattr(node.targets[0], "id", None)
    if isinstance(node, ast.AnnAssign):
        return getattr(node.target, "id", None)
    return None


def _pick(tree: ast.Module, wanted):
    """The top-level defs/classes/assignments named in `wanted`, in source order."""
    nodes = [node for node in tree.body
             if (isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in wanted)
             or (_assigned_name(node) in wanted)]
    found = {getattr(node, "name", None) or _assigned_name(node) for node in nodes}
    missing = set(wanted) - found
    assert not missing, f"the module no longer defines {sorted(missing)}"
    return nodes


# =============================================================================================
# The shared runtime: ONE CutterCancelled, ONE StorageExhausted, the REAL measure_free_space
# =============================================================================================

_SHARED = {}


def _shared_runtime():
    """`raw_cutter_export`'s cancellation/storage contract and its one measurement, extracted once.

    **Extracted once and cached, and that is the whole point.** The claim R15-B rests on is that the
    batch handler names `CutterCancelled` and `StorageExhausted` *before* its generic `except
    Exception` -- and a second `exec` of those class statements produces different class objects, so
    a test raising its own copy would not be caught by the handler's clause and the handler would
    look broken while being right (or, worse, look right while being broken). One class object,
    shared by the adapter namespace, the gui namespace and the tests.
    """
    if _SHARED:
        return _SHARED
    tree = _tree(_VIDEO_EXPORT)
    # Executed into a REAL registered module's `__dict__`, not a bare dict. `@dataclass` resolves
    # string annotations through `sys.modules.get(cls.__module__)`, which is `None` for a namespace
    # that only *claims* a `__name__` -- and the `AttributeError` that produces says nothing about
    # the feature under test. Registering the module makes the shim behave like the module it is
    # standing in for, which is what the extraction is for.
    shim = types.ModuleType("_r15b_raw_cutter_export_shim")
    sys.modules[shim.__name__] = shim
    namespace = shim.__dict__
    namespace.update({
        "os": os, "shutil": shutil, "subprocess": subprocess, "threading": threading,
        "time": time, "uuid": uuid, "dataclass": dataclass, "field": field,
        "fork_disk": guard,
    })
    for node in _pick(tree, ("CutterCancelled", "StorageExhausted", "CutterJob",
                             "measure_free_space")):
        exec(compile(ast.Module(body=[node], type_ignores=[]), _VIDEO_EXPORT, "exec"), namespace)
    _SHARED.update({name: namespace[name] for name in
                    ("CutterCancelled", "StorageExhausted", "CutterJob", "measure_free_space")})
    return _SHARED


# =============================================================================================
# Tier 2a: the REAL audio_batch_export bodies
# =============================================================================================

_EXPORT_NAMES = (
    "CANCEL_POLL_SECONDS", "TERMINATE_GRACE_SECONDS", "DRAIN_JOIN_SECONDS",
    "MediaRun", "_drain", "_run_cancellable", "_terminate_and_reap",
    "AudioProbeResult", "probe_source",
    "SilenceResult", "detect_silence",
    "ClipResult", "ExportTally", "_validate_clip", "_discard_staging", "_staging_name",
    "export_clips",
    "_volume_label", "capacity_for_export",
    "DiscoveryResult", "discover_batch_sources", "resolve_batch_roots",
    "prepare_batch_directory", "prepare_item_directory",
    "write_batch_manifest", "write_batch_checkpoint", "discard_batch_checkpoint",
)


def _export_module(**overrides):
    """A real module object carrying `audio_batch_export`'s shipped bodies.

    Returned as a `types.ModuleType` and registered in `sys.modules` so that the gui handler's own
    `import audio_batch_export as audio_export` statement resolves to *this* -- the shipped code,
    not a mock. `overrides` replaces individual names (in practice only the FFmpeg runner).
    """
    shared = _shared_runtime()
    # A real module, registered BEFORE the exec, so `@dataclass` annotation resolution and the
    # handler's own `import audio_batch_export as audio_export` both see the same object.
    module = types.ModuleType("audio_batch_export")
    sys.modules["audio_batch_export"] = module
    namespace = module.__dict__
    namespace.update({
        "os": os, "subprocess": subprocess, "threading": threading, "time": time, "uuid": uuid,
        "dataclass": dataclass, "field": field,
        "Any": object, "Callable": object, "Sequence": object,
        "fork_batch": batch, "fork_audio": cutter, "fork_disk": guard,
        "CutterCancelled": shared["CutterCancelled"],
        "CutterJob": shared["CutterJob"],
        "StorageExhausted": shared["StorageExhausted"],
        "measure_free_space": shared["measure_free_space"],
    })
    tree = _tree(_EXPORT)
    for node in _pick(tree, _EXPORT_NAMES):
        exec(compile(ast.Module(body=[node], type_ignores=[]), _EXPORT, "exec"), namespace)
    namespace.update(overrides)
    return module


# =============================================================================================
# A recording fake for the FFmpeg children
# =============================================================================================

class FakeFFmpeg:
    """Stands in for `_run_cancellable` only. Everything else in the adapter stays real.

    It records every argv it was handed, so a test can assert on the REAL argv the shipped
    `audio_cutter` builders produced -- which is how "only the first audio stream is used" is
    checked without a video file that has two.
    """

    def __init__(self, *, silence_log="", encode=True, encode_stderr="",
                 fail_indexes=(), disk_full_at=None, oserror_at=None,
                 silence_returncode=0, cancel_at=None, job=None):
        self.argvs = []
        self.silence_log = silence_log
        self.encode = encode
        self.encode_stderr = encode_stderr
        self.fail_indexes = set(fail_indexes)
        self.disk_full_at = disk_full_at
        self.oserror_at = oserror_at
        self.silence_returncode = silence_returncode
        self.cancel_at = cancel_at
        self.job = job
        self.encodes = 0
        self.detections = 0
        self.module = None            # set by the caller so MediaRun can be constructed

    def __call__(self, argv, *, job=None, timeout=None, poll_seconds=None, popen=None):
        argv = list(argv)
        self.argvs.append(argv)
        run = self.module.MediaRun
        # A detection pass writes nothing and reports on stderr.
        if "silencedetect" in " ".join(argv):
            self.detections += 1
            if self.cancel_at == ("detect", self.detections) and self.job is not None:
                self.job.cancel()
                raise _shared_runtime()["CutterCancelled"]()
            return run(returncode=self.silence_returncode, stderr=self.silence_log)
        # Otherwise it is an extraction: the destination is the last argument.
        self.encodes += 1
        if self.cancel_at == ("encode", self.encodes) and self.job is not None:
            self.job.cancel()
            raise _shared_runtime()["CutterCancelled"]()
        if self.oserror_at == self.encodes:
            raise OSError(errno.ENOSPC, "No space left on device")
        if self.disk_full_at == self.encodes:
            return run(returncode=1, stderr="av_interleaved_write_frame(): No space left on device")
        if self.encodes in self.fail_indexes:
            return run(returncode=1, stderr=self.encode_stderr or "Invalid data found")
        if self.encode:
            # A real, decodable-looking file: non-empty bytes at the staged path.
            with io.open(argv[-1], "wb") as handle:
                handle.write(b"RIFF\x00\x00\x00\x00WAVEfake-clip-bytes")
        return run(returncode=0, stderr="")


def _probe_json(*, duration=10.0, codec="pcm_s16le", rate=48000, channels=2, streams=True):
    payload = {"format": {"duration": str(duration)}}
    payload["streams"] = ([{"codec_name": codec, "sample_rate": str(rate),
                            "channels": channels}] if streams else [])
    return json.dumps(payload)


class FakeProbe:
    """Stands in for `audio_cutter.run_probe_command`. Keyed by the probed path's suffix/name."""

    def __init__(self, answers=None, default=None, clip_answer=None):
        self.answers = dict(answers or {})
        self.default = default if default is not None else _probe_json()
        self.clip_answer = clip_answer if clip_answer is not None else _probe_json(duration=1.0)
        self.calls = []

    def __call__(self, argv, timeout=None):
        argv = list(argv)
        self.calls.append(argv)
        target = argv[-1]
        if "-encoders" in argv:
            return "libmp3lame"
        name = os.path.basename(target)
        for key, value in self.answers.items():
            if key in target:
                return value
        # A staged clip under validation: its name carries the `.part` suffix this feature uses.
        if name.endswith(".part") or "_part_" in name:
            return self.clip_answer
        return self.default


# =============================================================================================
# Tier 2b: the REAL gui.py batch handler
# =============================================================================================

_GUI_NAMES = (
    "_AUDIO_CUT_LOCK", "_AUDIO_JOB_LOCK", "_AUDIO_BATCH_JOB", "_AUDIO_BATCH_PANEL",
    "_install_audio_job", "_clear_audio_job", "_audio_busy_message",
    "_publish_audio_panel", "_audio_panel_facts",
    "_audio_cancel_requested", "_audio_batch_buttons",
    "_audio_batch_activity", "_audio_batch_activity_final",
    "_AUDIO_BATCH_ACTIVITY", "_AUDIO_BATCH_HANDOFF",
    "_AUDIO_BATCH_RUN_OUTCOMES", "_AUDIO_BATCH_RAN_TO_END",
    "_notify_audio_batch", "_audio_settings", "_audio_mp3_problem", "_audio_format_line",
    "_cut_progress_html", "_CUT_TONES",
    "_on_audio_mode_change", "_on_audio_batch_count", "_on_audio_batch_run",
    "_on_audio_batch_run_ui", "_on_audio_batch_cancel",
)


class _SkipSentinel:
    """What `gr.skip()` answers. Deliberately NOT a string, so a test can tell "publish nothing"
    from "publish an empty string" -- which would blank a `gr.HTML`."""

    def __repr__(self):                                   # pragma: no cover - debugging aid
        return "<gr.skip()>"


class _FakeGradio:
    """`update` and `skip`, both returning plain values a test can read."""

    @staticmethod
    def update(**kwargs):
        return dict(kwargs)

    @staticmethod
    def skip():
        return _SkipSentinel()


def _gui_namespace(export_module, *, ffmpeg="FFMPEG", ffprobe="FFPROBE"):
    """`gui.py`'s shipped batch bodies against a synthesised namespace.

    `audio_batch_export` is registered in `sys.modules` so the handler's own deferred import -- the
    real statement in the real body -- resolves to the extracted shipped adapter.
    """
    import ui_content

    shared = _shared_runtime()
    published = []

    def _notify_publish(request, job_kind, outcome, **counts):
        published.append({"request": request, "job": job_kind, "outcome": outcome,
                          "counts": counts})

    shim = types.ModuleType("_r15b_gui_shim")
    sys.modules[shim.__name__] = shim
    namespace = shim.__dict__
    namespace.update({
        "os": os, "time": time, "threading": threading, "datetime": __import__("datetime"),
        "json": json, "html_lib": __import__("html"),
        # [FORK] R15-B R2/F1: the batch mints its invocation id with `uuid.uuid4()`, the same way
        # `RenderLifecycle` does. `gui.py` imports `uuid` at module level, so injecting the REAL
        # module here reflects the shipped file rather than papering over a missing import --
        # `test_every_name_gui_uses_at_module_level_is_actually_available_there` is what proves
        # that import exists, and this namespace only has to agree with it.
        "uuid": __import__("uuid"),
        "List": list, "Dict": dict, "Any": object,
        "gr": _FakeGradio,
        "fork_audio": cutter, "fork_audio_batch": batch, "fork_audio_activity": panel,
        "fork_disk": guard, "fork_handoff": handoff, "fork_notify": notify,
        "_notify_publish": _notify_publish,
        "_audio_tools": lambda: (ffmpeg, ffprobe),
    })
    for name in dir(ui_content):
        if name.isupper():
            namespace.setdefault(name, getattr(ui_content, name))

    tree = _tree(_GUI)
    for node in _pick(tree, _GUI_NAMES):
        exec(compile(ast.Module(body=[node], type_ignores=[]), _GUI, "exec"), namespace)

    namespace["_published"] = published
    namespace["_shared"] = shared
    sys.modules["audio_batch_export"] = export_module
    return namespace


@pytest.fixture
def harness(monkeypatch):
    """A factory: build the adapter + gui namespaces with one fake FFmpeg and one fake probe."""
    created = {}

    def build(*, runner=None, probe=None):
        probe = probe if probe is not None else FakeProbe()
        monkeypatch.setattr(cutter, "run_probe_command", probe)
        export = _export_module(**({"_run_cancellable": runner} if runner else {}))
        if runner is not None:
            runner.module = export
        namespace = _gui_namespace(export)
        created.update(export=export, gui=namespace, probe=probe, runner=runner)
        return namespace

    yield build
    sys.modules.pop("audio_batch_export", None)


def _run_batch(namespace, folder, output, *, recursive=True, threshold=None, min_silence=None,
               pad=None, min_clip=None, fmt="wav", fade=False, sink=None, ui=False):
    """Drive the REAL generator to exhaustion and return every frame it yielded."""
    sink = {} if sink is None else sink
    settings = (threshold if threshold is not None else cutter.DEFAULT_THRESHOLD_DB,
                min_silence if min_silence is not None else cutter.DEFAULT_MIN_SILENCE,
                pad if pad is not None else cutter.DEFAULT_PAD,
                min_clip if min_clip is not None else cutter.DEFAULT_MIN_CLIP)
    if ui:
        frames = list(namespace["_on_audio_batch_run_ui"](
            str(folder), recursive, str(output), *settings, fmt, fade))
        return frames, sink
    frames = list(namespace["_on_audio_batch_run"](
        str(folder), recursive, str(output), *settings, fmt, fade, sink=sink))
    return frames, sink


#: A silence log that splits a 10 s source into three clips.
_THREE_CLIPS = (
    "[silencedetect] silence_start: 2.0\n"
    "[silencedetect] silence_end: 3.0 | silence_duration: 1.0\n"
    "[silencedetect] silence_start: 6.0\n"
    "[silencedetect] silence_end: 7.0 | silence_duration: 1.0\n"
)


def _media(root, *names, content=b"\x00" * 4096):
    """Create placeholder source files. Their bytes never matter in tiers 1 and 2."""
    made = []
    for name in names:
        path = os.path.join(str(root), name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with io.open(path, "wb") as handle:
            handle.write(content)
        made.append(path)
    return made


# =============================================================================================
# TIER 1 -- the pure outcome vocabulary and totals
# =============================================================================================

def test_the_outcome_vocabulary_has_a_label_for_every_outcome_it_can_record():
    """A keyed display table must PARTITION what the classifier produces, not list the names
    somebody remembered. `OUTCOMES` is derived from the label table, so this also pins that no
    outcome constant exists without a label."""
    constants = {value for name, value in vars(batch).items()
                 if name.startswith("OUTCOME_") and isinstance(value, str)}
    assert constants == set(batch.OUTCOMES) == set(batch.OUTCOME_LABELS)


def test_a_silent_video_is_SKIPPED_and_is_never_counted_as_a_failure():
    """The single most important distinction in this vocabulary, and the one a folder of screen
    recordings depends on. A silent MP4 is a perfectly good file with nothing to cut."""
    items = [batch.BatchItem(index=1, source_path="a.mp4",
                             outcome=batch.OUTCOME_NO_AUDIO)]
    totals = batch.summarise(items, 1)
    assert totals.skipped == 1
    assert totals.failed == 0
    assert totals.completed == 0
    assert totals.no_clips == 0
    assert totals.attempted == 1
    # And its label names the FILE's property, never a fault.
    assert "no audio" in batch.OUTCOME_LABELS[batch.OUTCOME_NO_AUDIO]
    assert "fail" not in batch.OUTCOME_LABELS[batch.OUTCOME_NO_AUDIO].lower()


def test_no_usable_clips_is_a_real_answer_and_not_a_failure_either():
    totals = batch.summarise(
        [batch.BatchItem(index=1, source_path="a.wav", outcome=batch.OUTCOME_NO_CLIPS)], 1)
    assert (totals.no_clips, totals.failed, totals.skipped) == (1, 0, 0)


def test_a_partial_source_is_counted_in_BOTH_partial_and_failed():
    """It produced clips and it also lost some. Hiding either half would be the dishonest report
    this vocabulary is written to avoid."""
    totals = batch.summarise(
        [batch.BatchItem(index=1, source_path="a.wav", outcome=batch.OUTCOME_PARTIAL,
                         clips_planned=10, clips_written=7)], 1)
    assert totals.partial == 1 and totals.failed == 1
    assert totals.clips_written == 7 and totals.clips_planned == 10


def test_a_storage_stop_is_a_failure_for_counting_but_names_the_drive_in_words():
    totals = batch.summarise(
        [batch.BatchItem(index=1, source_path="a.wav", outcome=batch.OUTCOME_STORAGE_FULL)], 1)
    assert totals.failed == 1
    label = batch.OUTCOME_LABELS[batch.OUTCOME_STORAGE_FULL]
    assert "drive" in label
    for forbidden in ("recording", "audio file", "source"):
        assert forbidden not in label


def test_not_attempted_sources_are_never_counted_as_attempted():
    items = [batch.BatchItem(index=1, source_path="a.wav", outcome=batch.OUTCOME_COMPLETED),
             batch.BatchItem(index=2, source_path="b.wav",
                             outcome=batch.OUTCOME_NOT_ATTEMPTED)]
    totals = batch.summarise(items, 2)
    assert totals.attempted == 1 and totals.not_attempted == 1


@pytest.mark.parametrize("cancelled,fatal,storage,expected", [
    (False, "", False, batch.TERMINAL_COMPLETED),
    (True, "", False, batch.TERMINAL_CANCELLED),
    (False, "boom", False, batch.TERMINAL_FAILED),
    (False, "", True, batch.TERMINAL_STORAGE_FULL),
    # A crash after the drive filled still crashed.
    (False, "boom", True, batch.TERMINAL_FAILED),
    # A Cancel pressed while watching the run stop is the operator REACTING to the stop.
    (True, "", True, batch.TERMINAL_STORAGE_FULL),
    # A crash after a Cancel still crashed.
    (True, "boom", False, batch.TERMINAL_FAILED),
])
def test_the_terminal_classifier_orders_its_causes(cancelled, fatal, storage, expected):
    assert batch.terminal_status([], 0, cancelled, fatal, storage_full=storage) == expected


def test_terminal_in_progress_can_never_be_returned_by_the_classifier():
    """It is not a terminal class at all, which is what makes a keyed table row for it an
    unreachable branch. Measured by CALLING the classifier over every combination."""
    produced = {batch.terminal_status([], 0, c, f, storage_full=s)
                for c in (False, True) for f in ("", "x") for s in (False, True)}
    assert batch.TERMINAL_IN_PROGRESS not in produced
    assert produced <= set(batch.TERMINAL_STATUSES)
    # ...and a failure-bearing item set reaches the fifth class.
    failed = [batch.BatchItem(index=1, source_path="a", outcome=batch.OUTCOME_UNREADABLE)]
    assert (batch.terminal_status(failed, 1, False)
            == batch.TERMINAL_COMPLETED_WITH_FAILURES)


# =============================================================================================
# TIER 1 -- the collision-safe output layout
# =============================================================================================

def test_two_sources_with_the_same_stem_in_different_folders_do_not_collide():
    layout = batch.plan_item_directories(
        [r"R\camA\take01.wav", r"R\camB\take01.wav"], "R")
    assert layout == (("camA", "take01"), ("camB", "take01"))
    assert len(set(layout)) == 2


def test_a_case_only_difference_is_treated_as_a_COLLISION_because_windows_does():
    """`Take01.wav` and `take01.WAV` in one folder are two sources and one directory. The second
    gets a deterministic tag derived from its own path -- never a counter, which would depend on
    enumeration order, and never randomness, which would make two runs of the same folder produce
    two different layouts."""
    first = batch.plan_item_directories([r"R\Take01.wav", r"R\take01.wav"], "R")
    assert first[0] != first[1]
    assert len({part.casefold() for part, in first}) == 2
    # Deterministic: the same inputs give the same answer, every time.
    assert batch.plan_item_directories([r"R\Take01.wav", r"R\take01.wav"], "R") == first


def test_the_whole_frozen_list_decides_uniqueness_not_one_file_at_a_time():
    """A per-file check could not know that a LATER file is about to sanitise to the same name."""
    layout = batch.plan_item_directories(
        [r"R\a b.wav", r"R\a-b.wav", r"R\a_b.wav"], "R")
    assert len({tuple(p.casefold() for p in parts) for parts in layout}) == 3


def test_nested_input_directories_are_mirrored_and_sanitised():
    layout = batch.plan_item_directories([r"R\cam A\sub.dir\take.wav"], "R")
    assert layout == (("cam A", "sub.dir", "take"),)
    # A directory component keeps its dots -- `sub.dir` must not collapse to `sub`.
    assert layout[0][1] == "sub.dir"


def test_a_path_outside_the_scan_root_can_never_produce_a_dotdot_component():
    layout = batch.plan_item_directories([r"C:\elsewhere\take.wav"], r"C:\root")
    assert all(".." not in part for parts in layout for part in parts)
    assert layout[0][0].startswith("outside_")


def test_a_windows_reserved_device_name_cannot_become_a_folder():
    for reserved in ("con", "NUL", "com1", "LPT9"):
        layout = batch.plan_item_directories([f"R\\{reserved}\\take.wav"], "R")
        assert layout[0][0].lower() != reserved.lower(), reserved


def test_the_batch_directory_name_is_distinct_from_a_single_cut_run_directory():
    """A folder holding both kinds of run must be readable at a glance, and the two can never
    collide."""
    assert batch.batch_directory_name("20261129_101500").startswith("AudioCutter_Batch_")
    single = cutter.run_directory_name("take", "20261129_101500")
    assert not single.startswith(batch.BATCH_DIRECTORY_PREFIX)
    assert batch.batch_directory_name("x") != single


def test_the_batch_reads_no_clock_the_timestamp_is_an_argument():
    source = io.open(
        os.path.join(_REPO_ROOT, "src", "beatsync_fork", "audio_batch.py"),
        encoding="utf-8").read()
    tree = ast.parse(source)
    imported = {alias.name for node in ast.walk(tree)
                if isinstance(node, ast.Import) for alias in node.names}
    imported |= {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    for forbidden in ("time", "datetime", "random", "shutil", "subprocess", "glob"):
        assert forbidden not in imported, f"audio_batch imports {forbidden}"


def test_every_name_gui_uses_at_module_level_is_actually_available_there():
    """**`gui.py` cannot be imported on a bare interpreter, so nothing else checks that it would
    import at all** -- and this feature proved that the hard way.

    `_AUDIO_BATCH_PANEL: Dict[str, Any] = {}` was written at module level. A **module**-level
    annotation is evaluated at import time (PEP 526), unlike a local one, and `gui.py` imports
    `Dict` but not `Any`. Every test passed and the application refused to start with
    `NameError: name 'Any' is not defined`, because the AST harness executes these statements
    against a synthesised namespace in which `Any` had been injected -- the harness supplied for
    free the one thing that could not work.

    So this walks every **top-level** statement of the real file and requires each name it loads to
    be a builtin, an import, or something bound at module level. It is a general guard on the whole
    class, not a patch for the one instance: anything module-level that reaches for an unavailable
    name now fails here rather than at launch.
    """
    import builtins

    tree = ast.parse(io.open(_GUI, encoding="utf-8").read())
    bound = set(dir(builtins)) | {"__name__", "__file__", "__doc__", "__spec__", "__package__"}

    def bind(node):
        """Every name this top-level statement makes available afterwards."""
        names = set()
        for inner in ast.walk(node):
            if isinstance(inner, ast.Import):
                names |= {(a.asname or a.name.split(".")[0]) for a in inner.names}
            elif isinstance(inner, ast.ImportFrom):
                if any(a.name == "*" for a in inner.names):
                    # `from ui_content import *` really does bind every public name in that
                    # module, and `gui.py` relies on it for hundreds of UI strings. Modelled by
                    # importing the module -- it is stdlib-only and importable on a bare
                    # interpreter -- rather than by exempting star imports, which would blind this
                    # guard to anything they were supposed to provide and did not.
                    try:
                        starred = __import__(inner.module)
                    except Exception:                     # noqa: BLE001 - reported below
                        raise AssertionError(
                            f"gui.py does `from {inner.module} import *` but that module could "
                            f"not be imported, so this guard cannot model what it binds")
                    names |= {name for name in vars(starred) if not name.startswith("_")}
                names |= {(a.asname or a.name) for a in inner.names if a.name != "*"}
            elif isinstance(inner, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names.add(inner.name)
            elif isinstance(inner, (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.For,
                                    ast.withitem, ast.ExceptHandler)):
                targets = []
                if isinstance(inner, ast.Assign):
                    targets = inner.targets
                elif isinstance(inner, (ast.AnnAssign, ast.AugAssign)):
                    targets = [inner.target]
                elif isinstance(inner, ast.For):
                    targets = [inner.target]
                elif isinstance(inner, ast.withitem) and inner.optional_vars is not None:
                    targets = [inner.optional_vars]
                elif isinstance(inner, ast.ExceptHandler) and inner.name:
                    names.add(inner.name)
                for target in targets:
                    for leaf in ast.walk(target):
                        if isinstance(leaf, ast.Name):
                            names.add(leaf.id)
        return names

    problems = []
    for statement in tree.body:
        # Only the expressions a module-level statement EVALUATES at import time. A function or
        # class body is not evaluated then, so it is skipped -- which is exactly the distinction
        # the defect turned on.
        evaluated = []
        if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
            evaluated = ([d for d in statement.decorator_list]
                         + [a.annotation for a in statement.args.args if a.annotation]
                         + [d for d in statement.args.defaults if d]
                         + ([statement.returns] if statement.returns else []))
        elif isinstance(statement, ast.ClassDef):
            evaluated = list(statement.decorator_list) + list(statement.bases)
        elif isinstance(statement, ast.AnnAssign):
            evaluated = [statement.annotation] + ([statement.value] if statement.value else [])
        elif isinstance(statement, (ast.Import, ast.ImportFrom)):
            evaluated = []
        else:
            evaluated = [statement]

        # A compound top-level statement (`if`, `try`, `with`, `for`) binds names inside itself and
        # uses them inside itself, so its own bindings count as available to it. Checking loads
        # against `bound` alone flagged every such name -- `launch_port` in the `__main__` block
        # among them -- which is a false positive, not an import error.
        available = bound | bind(statement)
        for expression in evaluated:
            for leaf in ast.walk(expression):
                # A STRING annotation is never evaluated -- which is precisely why this repository
                # writes `request: "gr.Request" = None`. Skip them, as the interpreter does.
                if isinstance(leaf, ast.Constant):
                    continue
                if isinstance(leaf, ast.Name) and isinstance(leaf.ctx, ast.Load):
                    if leaf.id not in available:
                        problems.append((statement.lineno, leaf.id))
        bound = available

    # Comprehension and lambda variables are function-scoped and this walk cannot see their
    # binders, so they are filtered rather than chased -- they are never the defect this guards.
    scoped = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.comprehension,)):
            for leaf in ast.walk(node.target):
                if isinstance(leaf, ast.Name):
                    scoped.add(leaf.id)
        elif isinstance(node, ast.Lambda):
            scoped |= {a.arg for a in node.args.args}
    real = sorted({(line, name) for line, name in problems if name not in scoped})
    assert not real, (
        "gui.py evaluates these names at MODULE level but never binds them there, so importing "
        "it raises NameError: " + "; ".join(f"line {line}: {name}" for line, name in real))


def test_the_pure_module_imports_no_upstream_runtime():
    """CLAUDE.md's hard rule, asserted over the import table of both new fork modules."""
    for name in ("audio_batch.py", "audio_batch_activity.py"):
        path = os.path.join(_REPO_ROOT, "src", "beatsync_fork", name)
        tree = ast.parse(io.open(path, encoding="utf-8").read())
        modules = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules |= {alias.name.split(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules.add(node.module.split(".")[0])
        for forbidden in ("logger", "paths", "gradio", "cupy", "cv2", "librosa", "numpy"):
            assert forbidden not in modules, f"{name} imports {forbidden}"


# =============================================================================================
# TIER 1 -- settings are SHARED with Single File, not duplicated
# =============================================================================================

def test_the_batch_settings_resolve_to_exactly_the_single_cuts_own_settings_dict():
    """"One algorithm, two entry points" has to be structural. `BatchSettings.as_settings()` is
    what every per-source call into `audio_cutter` is handed, so if its key set ever diverged from
    `gui._audio_settings`' the two modes would be analysed differently."""
    produced = batch.BatchSettings().as_settings()
    resolver = _func(_tree(_GUI), "_audio_settings")
    returned = next(node for node in ast.walk(resolver) if isinstance(node, ast.Return))
    keys = {ast.literal_eval(key) for key in returned.value.keys}
    assert set(produced) == keys, (set(produced), keys)


def test_the_batch_defaults_are_the_audio_cutters_own_defaults():
    settings = batch.BatchSettings()
    assert settings.threshold_db == cutter.DEFAULT_THRESHOLD_DB
    assert settings.min_silence == cutter.DEFAULT_MIN_SILENCE
    assert settings.pad == cutter.DEFAULT_PAD
    assert settings.min_clip == cutter.DEFAULT_MIN_CLIP
    assert settings.fmt == cutter.FORMAT_WAV
    assert settings.fade_edges is False
    assert settings.sample_rate == cutter.OUTPUT_SAMPLE_RATE
    assert settings.mp3_bitrate_kbps == cutter.DEFAULT_MP3_BITRATE_KBPS


def test_the_supported_suffixes_are_the_single_file_modes_own_list():
    """A batch must accept exactly what Single File accepts. Imported, not restated, so there is
    no second list to fall out of step."""
    assert batch.supported_suffixes() == tuple(cutter.SOURCE_SUFFIXES)
    # Audio AND audio-bearing video containers, which is the accepted scope.
    assert ".wav" in batch.supported_suffixes() and ".mp4" in batch.supported_suffixes()


@pytest.mark.parametrize("fmt", cutter.FORMATS)
def test_every_format_the_cutter_can_write_is_describable_and_recordable_by_the_batch(fmt):
    settings = batch.BatchSettings(fmt=fmt)
    assert settings.encoding() == cutter.encoding_record(
        fmt, cutter.OUTPUT_SAMPLE_RATE, cutter.DEFAULT_MP3_BITRATE_KBPS)
    assert fmt.upper() in settings.describe()


def test_an_unknown_format_falls_back_to_wav_through_the_cutters_own_normaliser():
    assert batch.BatchSettings(fmt="ogg-ish").as_settings()["format"] == cutter.FORMAT_WAV


def test_soft_edges_are_absent_from_the_settings_line_when_they_are_off():
    """A default batch's settings line -- read by the report and the panel -- must not carry a
    clause about a feature that did nothing."""
    assert "soft edges" not in batch.BatchSettings().describe()
    assert "soft edges on" in batch.BatchSettings(fade_edges=True).describe()


# =============================================================================================
# TIER 1 -- the detection rule is shared, and the estimate can only warn
# =============================================================================================

def test_detection_failed_is_the_single_cuts_own_three_clause_rule():
    assert batch.detection_failed(1, [], []) is True
    # A non-zero exit ALONE is not a failure: real containers warn and still decode.
    assert batch.detection_failed(1, [(0.0, 1.0)], []) is False
    assert batch.detection_failed(1, [], [object()]) is False
    # A clean exit with no silence is a continuous recording, not a failure.
    assert batch.detection_failed(0, [], []) is False


def test_the_detection_rule_matches_the_single_cuts_shipped_condition():
    """Pinned against `gui._audio_plan`'s own expression, so the two cannot drift."""
    body = ast.unparse(_func(_tree(_GUI), "_audio_plan"))
    assert "if code != 0 and (not silences) and (not segments):" in body


@pytest.mark.parametrize("fmt,expected", [
    # 10 s, stereo, 48 kHz, 16-bit PCM: 10 * 48000 * 2 * 2 bytes. Exact, not a guess.
    ("wav", 10 * 48000 * 2 * 2),
    # 192 kbps CBR for 10 s, independent of the channel count by construction.
    ("mp3", int(10 * 192 * 1000 / 8)),
])
def test_the_output_size_estimate_is_computed_per_format(fmt, expected):
    assert batch.estimate_output_bytes(10.0, 2, batch.BatchSettings(fmt=fmt)) == expected


def test_an_mp3_estimate_ignores_the_channel_count_because_cbr_does():
    settings = batch.BatchSettings(fmt="mp3")
    assert (batch.estimate_output_bytes(10.0, 1, settings)
            == batch.estimate_output_bytes(10.0, 2, settings))


def test_an_estimate_nobody_can_compute_is_none_and_never_zero():
    """Zero would read as "this job needs no space", which is the one answer that could turn a
    refusal into an admission."""
    for bad in (None, 0, -1, "x", float("nan")):
        assert batch.estimate_output_bytes(bad, 2, batch.BatchSettings()) is None
    # An unreported channel count understates the size, so it is absent rather than guessed at 1.
    assert batch.estimate_output_bytes(10.0, 0, batch.BatchSettings()) is None


def test_the_estimate_can_only_ever_warn_never_refuse():
    """`disk_guard`'s R4-D R2 F1 rule, re-asserted at this feature's own seam: a huge estimate
    against ample measured space must still be `ok`."""
    verdict = guard.evaluate(10 * 1024 ** 3, 500 * 1024 ** 3, 400 * 1024 ** 3)
    assert verdict.ok is True
    assert verdict.note and verdict.refusal == ""


def test_only_a_measurement_below_the_floor_refuses():
    assert guard.evaluate(0).refusal_kind == guard.REFUSAL_VOLUME_FULL
    assert guard.evaluate(1024).refusal_kind == guard.REFUSAL_INSUFFICIENT_HEADROOM
    # Unreadable is UNKNOWN, and proceeds with a note.
    assert guard.evaluate(None).ok is True


# =============================================================================================
# TIER 1 -- the output-root conflict decision cannot drift from the video cutter's
# =============================================================================================

_ROOT_CASES = [
    (r"C:\rec", r"C:\rec"),
    (r"C:\rec", r"C:\rec\out"),
    (r"C:\rec\deep", r"C:\rec"),
    (r"C:\rec", r"C:\rec-old"),
    (r"C:\rec", r"D:\out"),
    (r"C:\rec", r"C:\other"),
]


@pytest.mark.parametrize("source,target", _ROOT_CASES)
def test_the_audio_and_video_batches_refuse_exactly_the_same_root_configurations(source, target):
    """The containment DECISION is identical; only the wording differs, because an audio operator
    is not looking at footage. Pinned as a pair so the two cannot drift apart."""
    assert bool(batch.output_root_conflict(source, target)) == \
        bool(video_batch.output_root_conflict(source, target))


def test_an_output_root_inside_the_source_tree_is_refused_in_audio_words():
    message = batch.output_root_conflict(r"C:\rec", r"C:\rec\out")
    assert message
    assert "footage" not in message
    assert "clips this batch writes" in message


def test_a_sibling_whose_name_is_a_prefix_is_not_inside():
    """`commonpath`, never a string prefix -- `rec-old` is not inside `rec`."""
    assert batch.output_root_conflict(r"C:\rec", r"C:\rec-old") == ""


def test_the_three_written_formats_are_all_re_ingestible_which_is_why_nesting_is_refused():
    """The reason the check exists at all: everything this batch writes is something its own
    enumeration accepts, so an output folder inside the scan root is a real re-ingestion loop."""
    for fmt in cutter.FORMATS:
        extension = "." + cutter.clip_filename("s", 1, fmt).rsplit(".", 1)[1]
        assert extension in cutter.SOURCE_SUFFIXES, extension


# =============================================================================================
# TIER 1 -- the manifest
# =============================================================================================

def _one_payload(**kwargs):
    item = batch.BatchItem(
        index=1, source_path=r"R\take.wav", relative_parts=("take",),
        outcome=batch.OUTCOME_COMPLETED, clips_planned=3, clips_written=3,
        exported_seconds=6.0, bytes_written=1234, output_directory=r"B\take",
        source_duration=10.0, source_codec="pcm_s16le", source_sample_rate=48000,
        source_channels=2, source_size=4096, source_mtime_ns=111, silences_found=2,
        segments=({"index": 1, "output": "take_part_001.wav", "written": True},))
    defaults = dict(items=[item], discovered=1, settings=batch.BatchSettings(),
                    batch_directory=r"B", input_root=r"R", started_at="s", finished_at="f",
                    elapsed_seconds=1.0, cancelled=False)
    defaults.update(kwargs)
    return batch.manifest_payload(**defaults)


def test_the_manifest_records_source_identity_settings_counts_paths_and_segments():
    """The accepted scope's own list, asserted field by field."""
    payload = _one_payload()
    row = payload["sources"][0]
    assert row["source"] == r"R\take.wav"
    assert row["source_identity"]["size"] == 4096
    assert row["source_identity"]["mtime_ns"] == 111
    assert row["source_audio"] == {"duration": 10.0, "codec": "pcm_s16le",
                                   "sample_rate": 48000, "channels": 2}
    assert row["output_directory"] == r"B\take"
    assert row["clips_planned"] == 3 and row["clips_written"] == 3
    assert row["outcome"] == batch.OUTCOME_COMPLETED
    assert row["segments"][0]["output"] == "take_part_001.wav"
    assert payload["settings"] == batch.BatchSettings().as_settings()
    assert payload["encoding"]["format"] == cutter.FORMAT_WAV
    # One result per source from its FIRST audio stream, recorded as a fact rather than inferred.
    assert payload["audio_stream"] == "a:0"
    assert payload["schema"] == "beatsync-audio-cutter-batch-1"


def test_the_manifest_has_one_row_per_DISCOVERED_source_including_unattempted_ones():
    payload = batch.manifest_payload(
        items=[batch.BatchItem(index=1, source_path="a.wav",
                               outcome=batch.OUTCOME_COMPLETED),
               batch.BatchItem(index=2, source_path="b.wav",
                               outcome=batch.OUTCOME_NOT_ATTEMPTED)],
        discovered=2, settings=batch.BatchSettings(), batch_directory="B", input_root="R",
        started_at="s", finished_at="f", elapsed_seconds=1.0, cancelled=True)
    assert len(payload["sources"]) == 2
    assert payload["totals"]["not_attempted"] == 1


def test_a_checkpoint_cannot_be_mistaken_for_a_finished_run():
    """`complete: false`, a non-terminal status, and every terminal cause forced empty -- a run that
    is still going has not been cancelled, has not crashed and has not met a full volume."""
    payload = _one_payload(in_progress=True, cancelled=True, fatal_error="boom",
                           storage_full=True)
    assert payload["complete"] is False
    assert payload["terminal_status"] == batch.TERMINAL_IN_PROGRESS
    assert payload["cancelled"] is False
    assert payload["fatal_error"] == ""
    assert payload["output_storage_full"] is False


def test_a_final_write_carries_the_terminal_cause_as_fields():
    payload = _one_payload(storage_full=True)
    assert payload["complete"] is True
    assert payload["terminal_status"] == batch.TERMINAL_STORAGE_FULL
    assert payload["output_storage_full"] is True


def test_the_checkpoint_cadence_is_bounded_and_reads_no_clock():
    assert batch.should_checkpoint(1, 2) is True
    # The LAST source never gets one: finalisation follows it immediately.
    assert batch.should_checkpoint(2, 2) is False
    assert batch.should_checkpoint(6000, 6000) is False
    writes = sum(1 for position in range(1, 6001)
                 if batch.should_checkpoint(position, 6000))
    assert writes <= batch.CHECKPOINT_MAX_WRITES


def test_the_checkpoint_filename_is_not_the_authoritative_one():
    """Two properties fall out of this and nothing else had to be written for them: the
    authoritative name never holds an incomplete document, and the final write's no-replace rename
    cannot collide with a checkpoint."""
    assert batch.MANIFEST_CHECKPOINT_FILENAME != batch.MANIFEST_FILENAME
    assert batch.MANIFEST_FILENAME == "audio_batch_manifest.json"


# =============================================================================================
# TIER 1 -- the report
# =============================================================================================

def test_the_report_keeps_completed_skipped_no_clips_and_failed_distinct():
    items = [
        batch.BatchItem(index=1, source_path="a.wav", outcome=batch.OUTCOME_COMPLETED,
                        clips_planned=2, clips_written=2),
        batch.BatchItem(index=2, source_path="b.mp4", outcome=batch.OUTCOME_NO_AUDIO),
        batch.BatchItem(index=3, source_path="c.wav", outcome=batch.OUTCOME_NO_CLIPS),
        batch.BatchItem(index=4, source_path="d.wav", outcome=batch.OUTCOME_UNREADABLE),
    ]
    text = batch.summary_text(items, 4, batch.BatchSettings(), "B", 1.0, False)
    assert "Completed        1" in text
    assert "Skipped          1" in text
    assert "No usable clips  1" in text
    assert "Failed / partial 1" in text


def test_the_report_never_claims_the_record_was_saved_when_it_was_not():
    text = batch.summary_text([], 0, batch.BatchSettings(), "B", 1.0, False,
                              manifest_error="disk is full")
    assert "could NOT be saved" in text
    assert "still exported and are on disk" in text
    assert "A full per-source record was written" not in text


def test_a_storage_stop_headline_blames_the_drive_and_suppresses_the_settings_advice():
    """A batch stopped by a full drive can easily end with sources reporting no usable clips, which
    is exactly the settings advice's trigger. The settings were fine; the volume was not."""
    items = [batch.BatchItem(index=1, source_path="a.wav", outcome=batch.OUTCOME_NO_CLIPS)]
    text = batch.summary_text(items, 1, batch.BatchSettings(), "B", 1.0, False,
                              storage_full=True, storage_detail="measured 0 B free")
    assert "the output drive is full" in text
    assert "not a problem with your source files" in text
    assert "measured 0 B free" in text
    assert "Try a lower (more negative) silence threshold" not in text


def test_a_crash_is_never_headlined_as_a_cancellation():
    text = batch.summary_text([], 0, batch.BatchSettings(), "B", 1.0, True, fatal_error="boom")
    assert "unexpected error" in text
    assert "Batch cancelled" not in text


def test_a_changed_source_is_reported_without_being_called_a_failure():
    items = [batch.BatchItem(index=1, source_path=r"R\a.wav",
                             outcome=batch.OUTCOME_COMPLETED, clips_written=2,
                             clips_planned=2, source_changed=True)]
    text = batch.summary_text(items, 1, batch.BatchSettings(), "B", 1.0, False)
    assert "changed on disk after the batch started" in text
    assert batch.summarise(items, 1).failed == 0


def test_the_discovery_text_says_a_silent_video_is_only_knowable_by_probing():
    text = batch.discovery_text(5, "R", True)
    assert "no audio track" in text
    assert "Nothing has been read or written yet" in text
    empty = batch.discovery_text(0, "R", False)
    assert "Include subfolders" in empty


# =============================================================================================
# TIER 1 -- the activity panel's honesty rules
# =============================================================================================

def test_a_percentage_requires_two_measured_integers():
    assert panel.completed_percent(3, 10) == 30.0
    for bad in (None, "3", 3.0, True, -1):
        assert panel.completed_percent(bad, 10) is None, bad
        assert panel.completed_percent(3, bad) is None, bad
    assert panel.completed_percent(0, 0) is None
    # A count larger than the list it is counted against is a bug, not 140 %.
    assert panel.completed_percent(14, 10) is None


def test_there_is_exactly_one_route_to_any_percentage_in_the_panel():
    source = io.open(
        os.path.join(_REPO_ROOT, "src", "beatsync_fork", "audio_batch_activity.py"),
        encoding="utf-8").read()
    code = "\n".join(line for line in source.splitlines()
                     if not line.strip().startswith("#"))
    assert code.count("* 100.0") == 1, "a second percentage would be a second authority"


def _code_only(path: str) -> str:
    """A module's CODE, with every docstring and comment removed.

    **A guard that reads prose is not a guard on behaviour**, and this file paid for that lesson on
    its first run exactly as `disk_guard`'s own suite did: the activity module's docstring explains
    that it computes no ETA, and a raw-text ban on "eta" duly fired on its own explanation. So the
    tree is stripped of docstrings and re-unparsed, which drops comments too.
    """
    tree = ast.parse(io.open(path, encoding="utf-8").read())
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = list(getattr(node, "body", []))
            if (body and isinstance(body[0], ast.Expr)
                    and isinstance(body[0].value, ast.Constant)
                    and isinstance(body[0].value.value, str)):
                node.body = body[1:] or [ast.Pass()]
    return ast.unparse(tree)


def test_the_panel_invents_no_eta_rate_or_throughput():
    path = os.path.join(_REPO_ROOT, "src", "beatsync_fork", "audio_batch_activity.py")
    tree = ast.parse(io.open(path, encoding="utf-8").read())
    # No division BY an elapsed figure anywhere -- that is what a rate or an ETA would need.
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            rendered = ast.unparse(node.right)
            assert "ms" not in rendered and "elapsed" not in rendered, rendered
    # Over IDENTIFIERS, not raw text. A three-letter substring ban is unsafe in either direction
    # and this test proved it twice on its first two runs: first the module's own docstring
    # explaining that it computes no ETA, then the word `detail`, which contains "eta".
    identifiers = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            identifiers.add(node.id)
        elif isinstance(node, ast.Attribute):
            identifiers.add(node.attr)
        elif isinstance(node, ast.arg):
            identifiers.add(node.arg)
        elif isinstance(node, ast.keyword) and node.arg:
            identifiers.add(node.arg)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            identifiers.add(node.name)
    lowered = {name.lower() for name in identifiers}
    for banned in ("eta", "rate", "speed", "throughput", "estimate", "estimated",
                   "remaining", "per_second", "predicted", "finish_at"):
        assert banned not in lowered, f"the panel defines or reads `{banned}`"
    # And nothing that merely CONTAINS one of the two that could hide inside a compound name.
    for name in lowered:
        assert not name.startswith("eta_") and not name.endswith("_eta"), name
        assert "throughput" not in name and "_rate" not in name, name


def test_an_uncounted_phase_renders_no_clip_fraction_at_all():
    """Silence detection is one opaque FFmpeg pass. `0 / 0` would be a measurement nobody took."""
    state = panel.AudioBatchActivityState(
        status=panel.STATUS_RUNNING, phase=panel.PHASE_ANALYZING_SOURCE,
        job_token="t", phase_token="t-1", job_ms=0, phase_ms=0, indeterminate=True)
    markup = panel.activity_html(state)
    assert "0 / 0" not in markup
    assert 'data-indeterminate="1"' in markup
    assert "not counted in this phase" in markup


def test_a_measured_clip_counter_is_rendered_when_one_exists():
    state = panel.AudioBatchActivityState(
        status=panel.STATUS_RUNNING, phase=panel.PHASE_CUTTING_SOURCE,
        job_token="t", phase_token="t-2", job_ms=0, phase_ms=0,
        clip_done=2, clip_total=5)
    markup = panel.activity_html(state)
    assert "2 / 5" in markup
    assert 'data-indeterminate="0"' in markup


def test_the_completed_count_and_its_percentage_are_one_row_so_they_cannot_disagree():
    state = panel.AudioBatchActivityState(
        status=panel.STATUS_RUNNING, phase=panel.PHASE_CUTTING_SOURCE,
        job_token="t", phase_token="t-1", job_ms=0, phase_ms=0,
        position=4, position_total=10, completed=3)
    markup = panel.activity_html(state)
    assert "3 / 10" in markup and "(30%)" in markup
    assert 'data-completed-pct="30"' in markup
    assert "4 / 10" in markup                      # the position row is separate and also measured


def test_a_terminal_panel_freezes_and_an_active_one_does_not():
    for status in panel.TERMINAL_STATUSES:
        state = panel.AudioBatchActivityState(
            status=status, phase=panel.PHASE_COMPLETED, job_token="t", phase_token="t-1",
            job_ms=61000, phase_ms=1000, running=False)
        assert 'data-running="0"' in panel.activity_html(state), status
    for status in panel.ACTIVE_STATUSES:
        state = panel.AudioBatchActivityState(
            status=status, phase=panel.PHASE_CUTTING_SOURCE, job_token="t", phase_token="t-1",
            job_ms=1000, phase_ms=1000, running=True)
        assert 'data-running="1"' in panel.activity_html(state), status


def test_cancelling_is_a_running_state_and_cancelled_is_terminal():
    """The accepted scope asks for a visible Cancelling state, which the Raw Cutter's panel has no
    token for -- hence two separate statuses rather than one past-tense label."""
    assert panel.STATUS_CANCELLING in panel.ACTIVE_STATUSES
    assert panel.STATUS_CANCELLED in panel.TERMINAL_STATUSES
    assert panel.STATUS_LABELS[panel.STATUS_CANCELLING] == "Cancelling"
    assert panel.STATUS_LABELS[panel.STATUS_CANCELLED] == "Cancelled"


def test_the_panel_carries_the_raw_cutters_browser_timer_contract_verbatim():
    """Reusing it is what makes this panel tick with no new installer, timer or anchor map."""
    clock = panel.ActivityClock(0.0, prefix="audiocut")
    clock.enter(panel.PHASE_CUTTING_SOURCE, 0.0)
    markup = panel.activity_html(panel.snapshot(clock, 5.0))
    for attribute in ("data-running", "data-job-token", "data-job-ms",
                      "data-phase-token", "data-phase-ms", "data-phase", "data-status"):
        assert f'{attribute}="' in markup, attribute
    assert "bs-cut-job-elapsed" in markup and "bs-cut-phase-elapsed" in markup
    assert panel.PANEL_CLASS == "bs-audio-activity"
    # ...and it does NOT masquerade as a Raw Cutter panel: the installer's selector names both.
    assert "bs-cut-activity" not in markup.split(">")[0]


def test_the_tones_are_the_same_four_the_other_panels_use():
    from beatsync_fork import raw_cutter_activity as cutter_panel

    shared = cutter_panel._STATUS_COLOURS
    assert panel.STATUS_COLOURS[panel.STATUS_RUNNING] == shared[cutter_panel.STATUS_WORKING]
    assert panel.STATUS_COLOURS[panel.STATUS_COMPLETED] == shared[cutter_panel.STATUS_DONE]
    assert panel.STATUS_COLOURS[panel.STATUS_FAILED] == shared[cutter_panel.STATUS_FAILED]
    assert panel.STATUS_COLOURS[panel.STATUS_CANCELLING] == shared[cutter_panel.STATUS_STOPPING]


def test_the_phase_label_table_covers_every_phase_the_batch_publishes():
    for phase in batch.PHASES:
        assert phase in panel.BATCH_PHASE_LABELS, phase
        assert phase in panel.BATCH_FFMPEG_ACTIVE, phase
    # An absent phase is the startup frame, the one moment there is no source yet.
    assert panel.batch_phase_label(None) == panel.PHASE_DISCOVERING
    assert panel.batch_ffmpeg_active(None) is False


def test_ffmpeg_activity_is_stated_from_what_the_batch_actually_does():
    assert panel.batch_ffmpeg_active(batch.PHASE_PROBE) is True
    assert panel.batch_ffmpeg_active(batch.PHASE_DETECT) is True
    assert panel.batch_ffmpeg_active(batch.PHASE_EXPORT) is True
    # Planning is pure arithmetic and the record is a JSON write.
    assert panel.batch_ffmpeg_active(batch.PHASE_PLAN) is False
    assert panel.batch_ffmpeg_active(batch.PHASE_MANIFEST) is False


def test_the_panel_names_qwen_and_the_gpu_honestly_rather_than_as_faults():
    assert "Not used" in panel.QWEN_TEXT
    assert "CPU" in panel.GPU_TEXT
    for text in (panel.QWEN_TEXT, panel.GPU_TEXT):
        assert "offline" not in text.lower() and "error" not in text.lower()


def test_a_filename_cannot_carry_markup_into_the_panel():
    state = panel.AudioBatchActivityState(
        status=panel.STATUS_RUNNING, phase=panel.PHASE_CUTTING_SOURCE,
        job_token="t", phase_token="t-1", job_ms=0, phase_ms=0,
        source='<script>alert("x")</script>')
    markup = panel.activity_html(state)
    assert "<script>" not in markup
    assert "&lt;script&gt;" in markup
