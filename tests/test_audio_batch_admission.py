"""R15-B R2 -- Audio Cutter admission, job ownership and panel ownership.

Two findings, both **reproduced on the V1 tree (36b6ae4c) before anything was changed**, and every
test here was proved to fail on that tree first. They are split out of
`tests/test_audio_batch_loop.py` for the same reason that file is split from `test_audio_batch.py`:
a failure here is a statement about *who owns a job*, not about how a batch cuts, and mixing the two
makes it harder to read which of them broke.

**F1 -- cancellation and panel ownership.** V1's `_on_audio_batch_cancel` took no arguments and
reached the process-global token directly, so it was a stop aimed at whatever happened to be
installed when the click landed. Three measured consequences:

  * a delayed Cancel belonging to a batch that had **already finished** cancelled the NEXT batch;
  * a **second browser session** that had never started a batch cancelled the owner's batch *and
    received the owner's panel HTML* -- another operator's source names and counts -- in its own
    page;
  * a **refused** competing Start, which still drives `_on_audio_batch_run_ui`, published its own
    zeroed frame into the shared panel slot and then **cleared it**, after which the owner's Cancel
    could not render a `Cancelling` frame at all.

**F2 -- admission before slow preflight.** V1 ran the whole preflight *before* taking
`_AUDIO_CUT_LOCK` -- an `-encoders` child, an FFprobe of the operator's file, two `realpath`
resolutions and a full recursive folder scan. A competing press whose scan began during an active
job and finished after that job released the lock was therefore **admitted as a delayed second
job**: measured on the V1 tree, it created a batch directory and published three clips.

**REAL here:** the shipped bodies of `_on_audio_batch_run`, `_on_audio_batch_run_ui`,
`_on_audio_batch_cancel` and the four slot accessors, driving real directories on a real disk.
**Replaced:** the FFmpeg/FFprobe children, and nothing else.
"""

from __future__ import annotations

import ast
import os
import threading
import time

import pytest

from beatsync_fork import audio_cutter as cutter

from test_audio_batch import (            # the shared harness
    FakeFFmpeg,
    _GUI,
    _SkipSentinel,
    _THREE_CLIPS,
    _media,
    _tree,
    harness,                              # noqa: F401 - the fixture, imported to be collected
)


# =============================================================================================
# Helpers
# =============================================================================================

def _panel_facts(token, *, job_ago=7.0, phase_ago=0.25, source="take01.wav"):
    """A running frame's worth of facts, shaped exactly as `_audio_batch_activity` publishes them.

    The two private readings are what let a Cancel RECOMPUTE both clocks at press time -- the
    correction the browser measured when a `Cancelling` panel read `00:00` seven seconds into a
    run -- so a fixture that omitted them would quietly stop testing that property.
    """
    now = time.perf_counter()
    return {"job_token": token, "job_ms": int(job_ago * 1000), "phase_ms": int(phase_ago * 1000),
            "phase": "Analysing", "phase_token": f"{token}-p1", "source": source,
            "position": 1, "position_total": 3, "clip_done": None, "clip_total": None,
            "indeterminate": True, "completed": 0, "skipped": 0, "failed": 0, "no_clips": 0,
            "clips_published": 0, "ffmpeg": True, "encoding": "Format: WAV", "detail": "",
            "_job_started": now - job_ago, "_phase_started": now - phase_ago}


def _job(namespace):
    """A real `CutterJob` from the extracted adapter -- the shipped class, not a stand-in."""
    import audio_batch_export as audio_export
    return audio_export.CutterJob()


def _drive(namespace, folder, output, *, fmt="wav", sink=None, ui=False, recursive=True):
    args = (str(folder), recursive, str(output), cutter.DEFAULT_THRESHOLD_DB,
            cutter.DEFAULT_MIN_SILENCE, cutter.DEFAULT_PAD, cutter.DEFAULT_MIN_CLIP, fmt, False)
    if ui:
        return list(namespace["_on_audio_batch_run_ui"](*args))
    sink = {} if sink is None else sink
    return list(namespace["_on_audio_batch_run"](*args, sink=sink))


# =============================================================================================
# F1 -- the positive control FIRST. A fix that refuses everything is not a fix.
# =============================================================================================

def test_the_owning_session_cancel_lands_and_keeps_its_clock(harness):
    """The whole point of the identity: the RIGHT Cancel must still work exactly as it did.

    Three properties, each of which the R15-B V1 browser measurement established and none of which
    the ownership check may cost: the stop lands, the job token is REUSED (a fresh one would reset
    the browser's interval anchor and make a stop look like a job that had just started), and the
    elapsed figure is RECOMPUTED at press time rather than carried over from a frame that may be
    seconds old.
    """
    namespace = harness()
    job = _job(namespace)
    namespace["_install_audio_job"]("inv-owner", job)
    namespace["_publish_audio_panel"]("inv-owner", _panel_facts("audiocut-owner", job_ago=7.0))

    status, panel = namespace["_on_audio_batch_cancel"]("inv-owner")

    assert job.cancelled is True
    assert status == namespace["AUDIO_BATCH_CANCEL_REQUESTED"]
    assert not isinstance(panel, _SkipSentinel)
    html = str(panel)
    assert 'data-job-token="audiocut-owner"' in html        # reused, never minted
    assert 'data-running="1"' in html                       # CANCELLING is a running state
    assert "00:07" in html                                  # the clock is preserved


def test_a_stale_cancel_from_a_finished_batch_cannot_reach_the_newer_one(harness):
    """F1's first finding. Measured on V1: `job_b.cancelled` was True after batch A's own press."""
    namespace = harness()
    job_a, job_b = _job(namespace), _job(namespace)

    namespace["_install_audio_job"]("inv-A", job_a)
    namespace["_publish_audio_panel"]("inv-A", _panel_facts("audiocut-A"))
    namespace["_clear_audio_job"]("inv-A")                  # batch A finishes and releases

    namespace["_install_audio_job"]("inv-B", job_b)         # a NEWER batch is now running
    namespace["_publish_audio_panel"]("inv-B", _panel_facts("audiocut-B", job_ago=0.01))

    status, panel = namespace["_on_audio_batch_cancel"]("inv-A")   # A's delayed press

    assert job_b.cancelled is False, "a stale Cancel reached the newer batch"
    assert status == namespace["AUDIO_BATCH_CANCEL_IDLE"]
    assert isinstance(panel, _SkipSentinel), "a stale Cancel exposed the newer batch's panel"


def test_a_session_that_never_ran_a_batch_cancels_nothing_and_sees_nothing(harness):
    """F1's second finding, and the worse half of it was the READ, not the stop.

    A non-owning session received the owner's rendered panel in its own page -- the owner's source
    filename, position and counts. The empty-string default is the entire mechanism: a page whose
    `gr.State` was never written submits `''`, which matches nothing.
    """
    namespace = harness()
    owner = _job(namespace)
    namespace["_install_audio_job"]("inv-owner", owner)
    namespace["_publish_audio_panel"]("inv-owner",
                                      _panel_facts("audiocut-owner", source="confidential.wav"))

    status, panel = namespace["_on_audio_batch_cancel"]('')

    assert owner.cancelled is False, "a second session cancelled a batch it does not own"
    assert status == namespace["AUDIO_BATCH_CANCEL_IDLE"]
    assert isinstance(panel, _SkipSentinel)
    assert "confidential.wav" not in str(panel)


@pytest.mark.parametrize("submitted", ['', "inv-somebody-else", "   ", None, 0])
def test_every_non_matching_identity_is_refused(harness, submitted):
    """Not only the empty default. A wrong id, a blank one, and the two falsy values a transport
    could plausibly deliver are all refused -- the check is a match, never a truthiness test on a
    value that happens to be present."""
    namespace = harness()
    owner = _job(namespace)
    namespace["_install_audio_job"]("inv-owner", owner)
    namespace["_publish_audio_panel"]("inv-owner", _panel_facts("audiocut-owner"))

    status, panel = namespace["_on_audio_batch_cancel"](submitted)

    assert owner.cancelled is False
    assert status == namespace["AUDIO_BATCH_CANCEL_IDLE"]
    assert isinstance(panel, _SkipSentinel)


def test_a_cancel_after_the_batch_finalised_revives_nothing(harness):
    """The token and the facts go out together, on the same guarded lines in `_clear_audio_job`.

    This is also what closes the late-frame hazard in the direction that matters: the inner
    generator's `finally` runs *before* the wrapper's terminal frame is composed, so by the time the
    real outcome is on screen there is nothing left for a late `Cancelling` frame to paint over it.
    """
    namespace = harness()
    job = _job(namespace)
    namespace["_install_audio_job"]("inv-done", job)
    namespace["_publish_audio_panel"]("inv-done", _panel_facts("audiocut-done"))
    namespace["_clear_audio_job"]("inv-done")

    assert namespace["_audio_panel_facts"]("inv-done") == {}
    status, panel = namespace["_on_audio_batch_cancel"]("inv-done")
    assert status == namespace["AUDIO_BATCH_CANCEL_IDLE"]
    assert isinstance(panel, _SkipSentinel)


def test_a_stale_finaliser_cannot_clear_a_newer_batchs_slot(harness):
    """`_clear_audio_job` is an identity comparison, the same property `_clear_active_render` has.

    An abandoned batch's delayed cleanup running after a newer batch has been admitted must not
    unregister the newer one -- which would leave the newer batch running with nothing able to
    cancel it.
    """
    namespace = harness()
    old, new = _job(namespace), _job(namespace)
    namespace["_install_audio_job"]("inv-old", old)
    namespace["_install_audio_job"]("inv-new", new)        # the newer batch replaces the slot
    namespace["_publish_audio_panel"]("inv-new", _panel_facts("audiocut-new"))

    namespace["_clear_audio_job"]("inv-old")              # the OLD batch's late finaliser

    assert namespace["_AUDIO_BATCH_JOB"] is not None, "a stale finaliser unregistered the new batch"
    assert namespace["_AUDIO_BATCH_JOB"][0] == "inv-new"
    assert namespace["_audio_panel_facts"]("inv-new"), "it also took the new batch's facts"
    status, _panel = namespace["_on_audio_batch_cancel"]("inv-new")
    assert new.cancelled is True and status == namespace["AUDIO_BATCH_CANCEL_REQUESTED"]


def test_a_refused_press_never_writes_this_pages_invocation_state(tmp_path, harness):
    """R15-B **R3/F1**: a refusal must leave `audio_batch_invocation_state` ALONE.

    R2 made the id per-session, which was right, and then had the refusal write `''` into it.
    That is not harmless, because **a refusal is delivered to a session that may have its own
    batch running**: measured in a browser on build `60571ae4`, a rapid double-press on Start
    delivered the refusal's own frames -- the `already running` status line *and* its `not_run`
    panel -- into the very session whose batch was live. Blanking the id there disarms Cancel for
    a batch that is still running, until the owning generator's next running frame rewrites it.

    That gap is one frame: about a second across many small sources, but the **whole** of a long
    `detecting silence` pass on a single large recording -- exactly when an operator reaches for
    Cancel.

    This is the identical correction `UX-RENDER-ACTIVITY R2/F1` already made for
    `render_invocation_state`, whose refusals yield `gr.skip()` for the same reason. Pinned here
    so R15-B cannot lose it again.
    """
    _media(tmp_path / "rec", "take01.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))

    namespace["_AUDIO_CUT_LOCK"].acquire()
    try:
        frames = _drive(namespace, tmp_path / "rec", tmp_path / "out-refused", ui=True)
    finally:
        namespace["_AUDIO_CUT_LOCK"].release()

    assert namespace["AUDIO_BATCH_BUSY_MESSAGE"] in str(frames[0][0]), "it was not refused"
    assert frames, "the refusal yielded nothing"
    for index, frame in enumerate(frames):
        assert isinstance(frame[4], _SkipSentinel), (
            f"frame {index} of a REFUSED press wrote {frame[4]!r} into the page's invocation "
            f"state; it must be gr.skip()")


def test_an_admitted_batch_still_publishes_then_clears_its_own_id(tmp_path, harness):
    """The other half of R3/F1, because a fix that writes nothing at all would break Cancel.

    An admitted batch must still put its id on every running frame (so Cancel can reach it) and
    still clear it on the terminal frame (so a press afterwards is told nothing is running).
    """
    _media(tmp_path / "rec", "a.wav", "b.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    frames = _drive(namespace, tmp_path / "rec", tmp_path / "out", ui=True)

    running, terminal = frames[:-1], frames[-1]
    assert running, "no running frame"
    ids = {frame[4] for frame in running}
    assert len(ids) == 1, f"the id changed mid-run: {ids!r}"
    only = ids.pop()
    assert isinstance(only, str) and only, f"a running frame published {only!r}"
    assert not isinstance(terminal[4], _SkipSentinel), "the terminal frame must clear the id"
    assert terminal[4] == '', f"the terminal frame wrote {terminal[4]!r}, expected ''"


def test_a_refused_competing_start_leaves_the_owners_panel_facts_untouched(tmp_path, harness):
    """F1's third finding, and the one with two distinct halves on the V1 tree.

    `_on_audio_batch_run_ui` renders a frame for EVERY invocation it drives, including one the mutex
    refused. On V1 the refusal's own `Discovering files` frame landed in the shared slot carrying a
    fresh `job_token` and `job_ms: 0`, and its terminal frame then cleared the slot outright.

    Measured here across the whole refusal: the owner's facts are **byte-identical** before, during
    and after it, and the owner's Cancel still renders its own token afterwards.
    """
    source_root = tmp_path / "rec"
    _media(source_root, "take01.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))

    owner = _job(namespace)
    namespace["_install_audio_job"]("inv-owner", owner)
    namespace["_AUDIO_CUT_LOCK"].acquire()                # the owner holds admission
    try:
        namespace["_publish_audio_panel"]("inv-owner", _panel_facts("audiocut-owner", job_ago=7.0))
        before = namespace["_audio_panel_facts"]("inv-owner")
        assert before, "the fixture published nothing"

        generator = namespace["_on_audio_batch_run_ui"](
            str(source_root), True, str(tmp_path / "out"), cutter.DEFAULT_THRESHOLD_DB,
            cutter.DEFAULT_MIN_SILENCE, cutter.DEFAULT_PAD, cutter.DEFAULT_MIN_CLIP, "wav", False)
        first = next(generator)
        during = namespace["_audio_panel_facts"]("inv-owner")
        frames = [first] + list(generator)
        after = namespace["_audio_panel_facts"]("inv-owner")

        assert namespace["AUDIO_BATCH_BUSY_MESSAGE"] in str(first[0]), "it was not refused"
        assert during == before, "the refusal's own frame overwrote the owner's facts"
        assert after == before, "the refusal's terminal frame cleared the owner's facts"
        # And the refusal wrote NOTHING to its own page's invocation state -- the fifth output.
        # R2 had it publish `''` here; R3/F1 made that `gr.skip()`, because a refusal delivered
        # into a session whose own batch is running would otherwise disarm that session's Cancel.
        # See `test_a_refused_press_never_writes_this_pages_invocation_state`.
        assert all(isinstance(frame[4], _SkipSentinel) for frame in frames), \
            [frame[4] for frame in frames]

        status, panel = namespace["_on_audio_batch_cancel"]("inv-owner")
        assert owner.cancelled is True and status == namespace["AUDIO_BATCH_CANCEL_REQUESTED"]
        assert 'data-job-token="audiocut-owner"' in str(panel)
    finally:
        namespace["_AUDIO_CUT_LOCK"].release()


def test_a_refused_press_cannot_read_the_running_batchs_cancellation_flag(harness):
    """`_audio_cancel_requested` is scoped too, so a refused wrapper cannot label its own frame
    `Cancelling` because somebody else's batch was stopping."""
    namespace = harness()
    job = _job(namespace)
    namespace["_install_audio_job"]("inv-owner", job)
    job.cancel()

    assert namespace["_audio_cancel_requested"]("inv-owner") is True
    assert namespace["_audio_cancel_requested"]('') is False
    assert namespace["_audio_cancel_requested"]("inv-other") is False


def test_publication_is_rejected_outright_when_the_slot_names_another_invocation(harness):
    """The guard is on the JOB slot, which is the authority -- not on the panel's own contents.

    So an invocation that was never installed cannot seed the slot either, which is the case a
    refused press is: it holds no id at all, but a bug that minted one early would otherwise be
    able to publish before admission.
    """
    namespace = harness()
    namespace["_install_audio_job"]("inv-owner", _job(namespace))
    namespace["_publish_audio_panel"]("inv-owner", _panel_facts("audiocut-owner"))

    namespace["_publish_audio_panel"]("inv-intruder", _panel_facts("audiocut-intruder"))
    namespace["_publish_audio_panel"]('', _panel_facts("audiocut-nobody"))

    assert namespace["_audio_panel_facts"]("inv-owner")["job_token"] == "audiocut-owner"
    assert namespace["_audio_panel_facts"]("inv-intruder") == {}


def test_nothing_private_reaches_the_activity_state(harness):
    """`_invocation` rides with the facts, the way `_job_started` already does -- and like those
    two it must be popped before the mapping is splatted into `AudioBatchActivityState`, which
    takes no such keyword."""
    namespace = harness()
    namespace["_install_audio_job"]("inv-owner", _job(namespace))
    namespace["_publish_audio_panel"]("inv-owner", _panel_facts("audiocut-owner"))

    facts = namespace["_audio_panel_facts"]("inv-owner")
    assert "_invocation" not in facts
    # The Cancel path proves it for real: it builds the state from exactly this mapping.
    _status, panel = namespace["_on_audio_batch_cancel"]("inv-owner")
    assert not isinstance(panel, _SkipSentinel)


# =============================================================================================
# F2 -- admission before slow preflight
# =============================================================================================

def test_admission_precedes_every_probing_scanning_or_encoder_call(harness):
    """Asserted on the REAL AST of both entry points, because this is an ORDERING claim.

    `_on_audio_cut` is not in the executed namespace (it reaches the runtime through `_audio_probe`
    and `_audio_plan`), so its half of the finding is pinned structurally -- which is the right
    tool for "nothing slow may precede the acquire" in any case: a behavioural test can only ever
    sample the orderings it thought to try.
    """
    slow = {"_audio_mp3_problem", "_audio_probe", "audio_export.discover_batch_sources",
            "audio_export.resolve_batch_roots", "audio_export.capacity_for_export"}
    checked = {}
    for node in ast.walk(_tree(_GUI)):
        if not (isinstance(node, ast.FunctionDef)
                and node.name in ("_on_audio_cut", "_on_audio_batch_run")):
            continue
        acquire = [inner.lineno for inner in ast.walk(node)
                   if isinstance(inner, ast.Call)
                   and "_AUDIO_CUT_LOCK.acquire" in ast.unparse(inner.func)]
        preflight = [inner.lineno for inner in ast.walk(node)
                     if isinstance(inner, ast.Call) and ast.unparse(inner.func) in slow]
        assert len(acquire) == 1, f"{node.name} has {len(acquire)} acquire sites"
        assert preflight, f"{node.name} reached none of the preflight helpers"
        checked[node.name] = (acquire[0], min(preflight))

    assert set(checked) == {"_on_audio_cut", "_on_audio_batch_run"}, checked
    for name, (acquired_at, first_slow) in checked.items():
        assert acquired_at < first_slow, (
            f"{name} performs slow preflight at line {first_slow} BEFORE admission at "
            f"{acquired_at} -- the R15-B R2/F2 defect")


def test_a_competing_start_is_refused_before_it_ever_scans(tmp_path, harness):
    """F2's finding, driven as the real race it was.

    The competing request's discovery is blocked on an event, the active job then releases the
    mutex, and the blocked discovery is allowed to finish. On V1 the request was ADMITTED at that
    point and cut three clips. It must now never have reached discovery at all.
    """
    source_root = tmp_path / "rec"
    _media(source_root, "take01.wav")
    # The harness registers the EXTRACTED adapter in `sys.modules` under this name, so it has to
    # run before the import: importing `audio_batch_export` first would reach the real module and
    # its librosa dependency, which is exactly what tier 2 exists to avoid.
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    import audio_batch_export as audio_export

    entered_discovery = threading.Event()
    may_finish = threading.Event()
    real_discover = audio_export.discover_batch_sources

    def blocking_discover(folder, recursive):
        entered_discovery.set()
        may_finish.wait(10)
        return real_discover(folder, recursive)

    audio_export.discover_batch_sources = blocking_discover
    outcome = {}
    namespace["_AUDIO_CUT_LOCK"].acquire()               # an audio job is ACTIVE
    try:
        def competing():
            sink = {}
            outcome["frames"] = _drive(namespace, source_root, tmp_path / "out", sink=sink)
            outcome["sink"] = sink

        worker = threading.Thread(target=competing, daemon=True)
        worker.start()
        # It must be refused promptly rather than blocking in a scan. A generous wait that still
        # fails fast on the defect: on V1 this event was set in milliseconds.
        reached = entered_discovery.wait(2.0)
    finally:
        namespace["_AUDIO_CUT_LOCK"].release()
        may_finish.set()
        worker.join(30)
        audio_export.discover_batch_sources = real_discover

    assert reached is False, "the competing press began a folder scan before being admitted"
    sink = outcome["sink"]
    assert any(namespace["AUDIO_BATCH_BUSY_MESSAGE"] in str(frame[0])
               for frame in outcome["frames"]), "it was not refused"
    assert not sink.get("directory"), "a refused press created a batch directory"
    assert sink.get("terminal") is None, "a refused press published a terminal class"
    assert not sink.get("invocation"), "a refused press minted an invocation id"


def test_a_refused_press_starts_no_child_at_all(tmp_path, harness):
    """The same finding from the cost side, and it is why the ordering is not merely tidier.

    MP3 is chosen so the `-encoders` check is live. On V1 this launched one child for a press that
    was certain to be refused -- and on the Single File half it launched a full FFprobe of the
    operator's recording.
    """
    import test_audio_batch as shared
    source_root = tmp_path / "rec"
    _media(source_root, "take01.wav")

    calls = []

    class CountingProbe(shared.FakeProbe):
        def __call__(self, argv, timeout=None):
            calls.append(list(argv))
            return super().__call__(argv, timeout=timeout)

    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS), probe=CountingProbe())
    namespace["_AUDIO_CUT_LOCK"].acquire()
    try:
        frames = _drive(namespace, source_root, tmp_path / "out", fmt="mp3")
    finally:
        namespace["_AUDIO_CUT_LOCK"].release()

    assert any(namespace["AUDIO_BATCH_BUSY_MESSAGE"] in str(frame[0]) for frame in frames)
    assert calls == [], f"a refused press launched {len(calls)} child(ren): {calls}"


def test_the_mutex_is_released_on_every_preflight_refusal(tmp_path, harness):
    """Moving admission earlier added four new refusal paths that hold the lock. Each must give it
    back, or the operator is locked out of both Audio Cutter modes until the app restarts."""
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    lock = namespace["_AUDIO_CUT_LOCK"]
    empty = tmp_path / "empty"
    empty.mkdir()
    nested = tmp_path / "rec"
    _media(nested, "take01.wav")

    cases = {
        "no input folder": ('', tmp_path / "o1"),
        "nothing discovered": (empty, tmp_path / "o2"),
        # An output root INSIDE the source tree: the containment refusal.
        "output root inside the source tree": (nested, nested / "clips"),
    }
    for label, (folder, output) in cases.items():
        frames = _drive(namespace, folder, output)
        assert frames, f"{label}: yielded nothing"
        assert lock.locked() is False, f"{label}: the mutex was stranded"


def test_the_mutex_and_both_slots_are_released_after_a_successful_run(tmp_path, harness):
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    _media(tmp_path / "rec", "take01.wav")
    sink = {}
    _drive(namespace, tmp_path / "rec", tmp_path / "out", sink=sink)

    assert sink["terminal"] is not None
    assert sink["invocation"], "an admitted batch published no invocation id"
    assert namespace["_AUDIO_CUT_LOCK"].locked() is False
    assert namespace["_AUDIO_BATCH_JOB"] is None
    assert namespace["_audio_panel_facts"](sink["invocation"]) == {}


def test_an_abandoned_stream_releases_the_mutex_from_inside_the_preflight(tmp_path, harness):
    """The preflight's `finally` has to survive `GeneratorExit` too -- a browser that navigates
    away mid-scan is the ordinary way this path is reached, and it now holds the mutex where V1
    did not."""
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    _media(tmp_path / "rec", "take01.wav")

    generator = namespace["_on_audio_batch_run"](
        str(tmp_path / "rec"), True, str(tmp_path / "out"), cutter.DEFAULT_THRESHOLD_DB,
        cutter.DEFAULT_MIN_SILENCE, cutter.DEFAULT_PAD, cutter.DEFAULT_MIN_CLIP, "wav", False,
        sink={})
    next(generator, None)
    generator.close()

    assert namespace["_AUDIO_CUT_LOCK"].locked() is False
    assert namespace["_AUDIO_BATCH_JOB"] is None


def test_a_raise_in_the_post_admission_setup_strands_neither_the_mutex_nor_the_token(tmp_path,
                                                                                     harness):
    """The gap V1 also had, closed by the edit that moved admission.

    Between installing the token and entering the batch's own `try`, V1 ran
    `plan_item_directories` and `_audio_tools()` unprotected -- so a missing FFmpeg raised there,
    the mutex was never released, and the operator was locked out of BOTH Audio Cutter modes until
    the application was restarted. `_audio_tools` is the realistic trigger and is injected here.
    """
    _media(tmp_path / "rec", "take01.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))

    def exploding_tools():
        raise RuntimeError("FFmpeg is not available")

    namespace["_audio_tools"] = exploding_tools

    with pytest.raises(RuntimeError):
        _drive(namespace, tmp_path / "rec", tmp_path / "out")

    assert namespace["_AUDIO_CUT_LOCK"].locked() is False, "the mutex was stranded"
    assert namespace["_AUDIO_BATCH_JOB"] is None, "the job token outlived the failure"


def test_an_admitted_batch_still_runs_and_still_publishes_its_identity(tmp_path, harness):
    """The other positive control: nothing above refuses a press that should be admitted, and the
    identity reaches the wrapper's state output on every frame."""
    _media(tmp_path / "rec", "take01.wav", "take02.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    frames = _drive(namespace, tmp_path / "rec", tmp_path / "out", ui=True)

    ids = [frame[4] for frame in frames]
    running, terminal = ids[:-1], ids[-1]
    assert running and all(value == running[0] and value for value in running), ids
    assert terminal == '', "the terminal frame did not clear this page's invocation id"


def test_a_refused_press_announces_nothing_and_an_admitted_one_announces_exactly_once(tmp_path,
                                                                                      harness):
    """*"A refusal announces nothing"* survives moving admission, and the count stays one.

    This is worth its own test now rather than being inherited: a refused press still drives the
    whole wrapper, including `_notify_audio_batch`, and the only thing standing between it and a
    toast is that it carries no terminal class. The admitted run in the same namespace then has to
    produce exactly one -- so this also pins that the refusal did not consume or duplicate it.
    """
    _media(tmp_path / "rec", "take01.wav")
    namespace = harness(runner=FakeFFmpeg(silence_log=_THREE_CLIPS))
    published = namespace["_published"]

    namespace["_AUDIO_CUT_LOCK"].acquire()
    try:
        refused = _drive(namespace, tmp_path / "rec", tmp_path / "out-refused", ui=True)
    finally:
        namespace["_AUDIO_CUT_LOCK"].release()
    assert namespace["AUDIO_BATCH_BUSY_MESSAGE"] in str(refused[0][0])
    assert published == [], f"a refused press announced {published!r}"

    _drive(namespace, tmp_path / "rec", tmp_path / "out-admitted", ui=True)
    assert len(published) == 1, f"an admitted batch announced {len(published)} times"
    assert published[0]["outcome"], "the one notification carries no outcome"


def test_the_single_file_cut_keeps_every_one_of_its_refusal_messages(harness):
    """R2 was authorised to correct admission and nothing else, so the three Single File
    validations must keep their original ORDER and their original WORDING -- only their position
    relative to the mutex changed. Pinned on the real body's own `Return` nodes."""
    expected = ["❌ Nothing was written — ", "❌ Choose an output folder first."]
    for node in ast.walk(_tree(_GUI)):
        if isinstance(node, ast.FunctionDef) and node.name == "_on_audio_cut":
            body = ast.unparse(node)
            break
    else:                                                 # pragma: no cover - the file changed
        pytest.fail("_on_audio_cut was not found")
    for sentence in expected:
        assert sentence in body, sentence
    # And the order of the three checks inside the lock is mp3 -> probe -> folder, unchanged.
    assert body.index("_audio_mp3_problem") < body.index("_audio_probe") \
        < body.index("Choose an output folder first")
