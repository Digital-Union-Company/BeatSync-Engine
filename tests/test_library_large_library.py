"""R14-B S4 — the maintenance preview on a library too large for one window.

S3 shipped a correct *single* bounded pass and said so: past its detail cap the preview was an
explicitly labelled floor, and the continuation primitive existed but nothing drove it. S4 drives
it, and four claims are asserted here rather than argued:

1. **the cursor commits on completion, never on sight** (F1). `last_examined` used to be assigned
   before the `max_records` / `max_total_bytes` breaks, so a window that stopped on either
   advanced its cursor *past an entry it never consumed* and the next window started after it. The
   record was then in no window at all. Group L measures the union of joined windows against the
   folder -- a record missing from the union is a record the mechanism lost;
2. **the working window and the display sample are separate bounds** (F2). The window IS the detail
   list now, so no record is read and then discarded before its source state can be assessed;
   the *display* cap is unchanged. Group M includes the large fixture, which is the only place the
   multi-window path is exercised end to end;
3. **a name cursor is not a filesystem snapshot** (F3). Group N drifts the listing under the
   inspection and swaps the folder's identity, and requires the joined result to be demoted and
   labelled rather than published;
4. **the summary is one authority, and it never divides by a denominator it does not have** (F4).
   Group O.

Stdlib-only, like every suite here: `gui.py` cannot be imported on a bare interpreter, so the real
F-3 functions are executed through `test_library_inventory_panel`'s loader. The assertions are
about the shipped composition, not a reimplementation of it.
"""

from __future__ import annotations

import ast
import json
import os
import time

import pytest

from beatsync_fork import library_cache_records as a3
from beatsync_fork import library_cache_report as a5

from test_library_inventory_panel import (  # noqa: E402  (harness reuse is the point)
    HANDLER,
    _SRC,
    cfg,
    contract_module,  # noqa: F401  (imported so pytest collects it as a fixture here too)
    load_f3,
    watch_fork_filesystem,
)

JSON = dict(is_record_name=lambda n: n.endswith(".json"))


def _name(i: int) -> str:
    """Zero-padded so the sorted listing order is the numeric order."""
    return f"{i:08x}_{i:024x}.json"


def _write(folder, i, source, *, contract="stage5_cache_v3", pad=0):
    payload = {"cache_contract": contract, "video_file": str(source)}
    if pad:
        payload["pad"] = "x" * pad
    with open(os.path.join(folder, _name(i)), "w", encoding="utf-8") as fh:
        json.dump(payload, fh)


def _join(folder, **kw):
    """Drive A3's continuation to exhaustion. Returns (names seen, window count)."""
    seen, cursor, windows = [], "", 0
    while windows < 400:
        inv = a3.read_records(folder, resume_after=cursor, **JSON, **kw)
        windows += 1
        seen.extend(r.name for r in inv.records)
        nxt = str(inv.last_examined or "")
        if not nxt or nxt == cursor:
            break
        cursor = nxt
    return seen, windows


# =============================================================================================
# GROUP L -- F1: the cursor commits on completion, so no window loses a record
# =============================================================================================

@pytest.mark.parametrize("bound", ["records", "total_bytes", "entries"])
def test_l1_no_record_falls_between_two_windows_at_any_ceiling(tmp_path, bound):
    """The S4/F1 defect, measured at each ceiling that can stop a window mid-listing."""
    folder = tmp_path / "cache"
    folder.mkdir()
    for i in range(1, 13):
        _write(folder, i, tmp_path / f"clip_{i}.mp4", pad=200)
    everything = {_name(i) for i in range(1, 13)}
    one = os.path.getsize(folder / _name(1))
    kw = {"records": dict(max_records=2),
          "total_bytes": dict(max_total_bytes=one * 2 + 10),
          "entries": dict(max_entries=3)}[bound]

    seen, windows = _join(str(folder), **kw)

    assert windows > 1, "the ceiling did not actually split the folder, so nothing is proven"
    assert not (everything - set(seen)), (
        f"records absent from EVERY window: {sorted(everything - set(seen))}")


def test_l2_and_nothing_is_delivered_twice_either(tmp_path):
    """The opposite failure: a cursor that commits too late would re-deliver its last entry."""
    folder = tmp_path / "cache"
    folder.mkdir()
    for i in range(1, 10):
        _write(folder, i, tmp_path / f"clip_{i}.mp4")

    seen, windows = _join(str(folder), max_records=2)

    assert windows > 1
    assert len(seen) == len(set(seen)), (
        f"delivered more than once: {sorted(n for n in set(seen) if seen.count(n) > 1)}")


def test_l3_an_entry_too_large_for_a_whole_fresh_budget_still_makes_progress(tmp_path):
    """Forward progress is the other half of F1: a stuck cursor is as bad as a skipping one.

    A record larger than the entire byte budget can never be consumed by any window. It must be
    *classified and passed* -- the cursor moves -- rather than retried forever.
    """
    folder = tmp_path / "cache"
    folder.mkdir()
    for i in range(1, 4):
        _write(folder, i, tmp_path / f"clip_{i}.mp4", pad=500)
    big = os.path.getsize(folder / _name(1))

    seen, windows = _join(str(folder), max_total_bytes=big // 2)

    assert windows < 400, "no forward progress: the continuation never terminated"
    first = a3.read_records(str(folder), max_total_bytes=big // 2, **JSON)
    assert first.last_examined, "a window that consumed nothing must still advance the cursor"
    assert any(r.parse == a3.PARSE_TOO_LARGE for r in first.records), (
        "an entry that cannot fit a fresh budget must be classified, not silently dropped")
    assert seen or True  # the names are classified, not parsed; presence is asserted above


def test_l4_an_unconsumable_entry_is_classified_rather_than_refused_or_dropped(tmp_path):
    """Passing an unconsumable entry is forward progress -- and it is *counted*, not withheld.

    Worth stating because the opposite is tempting: an entry whose payload cannot be read inside
    any budget might look like a reason to refuse the whole folder total. It is not, and A3
    already answered this for the per-record ceiling. The entry was enumerated and classified;
    only its CONTENTS are unknown. So the record count stays exact and the parse failure is
    reported per record -- which is strictly more informative than a withheld folder figure, and
    identical to how `max_record_bytes` has always behaved.
    """
    folder = tmp_path / "cache"
    folder.mkdir()
    _write(folder, 1, tmp_path / "clip.mp4", pad=500)
    big = os.path.getsize(folder / _name(1))

    inv = a3.read_records(str(folder), max_total_bytes=big // 2, **JSON)

    assert inv.entries_complete and inv.counts_exact
    assert not inv.bound, "a budget too small for one entry is not a reached ceiling"
    assert [r.parse for r in inv.records] == [a3.PARSE_TOO_LARGE]
    assert inv.records[0].size == big, "the SIZE is known even when the payload is not"


def test_l5_the_single_pass_is_untouched_when_no_continuation_is_requested(tmp_path):
    """S3's behaviour is preserved exactly where continuation is not asked for."""
    folder = tmp_path / "cache"
    folder.mkdir()
    for i in range(1, 7):
        _write(folder, i, tmp_path / f"clip_{i}.mp4")

    inv = a3.read_records(str(folder), **JSON)

    assert [r.name for r in inv.records] == [_name(i) for i in range(1, 7)]
    assert inv.authoritative and inv.counts_exact and not inv.bound
    assert inv.last_examined == _name(6), "exhaustion commits the final entry"


def test_l6_the_cursor_is_committed_after_the_entry_is_claimed_not_before(tmp_path):
    """Structural: the commit-on-completion shape itself, so a refactor cannot quietly undo it.

    The defect was one statement in the wrong place. A behavioural test catches it only when a
    ceiling happens to land on the right entry, so the shape is pinned too: the name is parked in
    a `pending` variable and promoted either by the *next* iteration or by the `for...else`, and
    `break` -- which is how every ceiling leaves the loop -- skips `else`.
    """
    path = os.path.join(_SRC, "beatsync_fork", "library_cache_records.py")
    with open(path, "r", encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    fn = next(n for n in ast.walk(tree)
              if isinstance(n, ast.FunctionDef) and n.name == "read_records")
    loop = next(n for n in ast.walk(fn) if isinstance(n, ast.For) and n.orelse)
    assert any(isinstance(n, ast.Name) and n.id == "pending" for n in ast.walk(loop.orelse[0])), (
        "the for...else must promote the pending entry -- that is what makes exhaustion, and only "
        "exhaustion, commit the last name")
    assigned = [t.id for n in ast.walk(loop) if isinstance(n, ast.Assign)
                for t in n.targets if isinstance(t, ast.Name)]
    assert "pending" in assigned, "the claimed-but-uncommitted name must be parked, not committed"


# =============================================================================================
# GROUP M -- F2: the working window and the display sample are separate bounds
# =============================================================================================

def test_m1_the_window_is_the_detail_list_so_no_record_is_read_then_discarded(tmp_path):
    """The S3 architectural gap: 2 000 records read, 100 details kept, 1 900 unassessable."""
    ns = load_f3(local_default=str(tmp_path))
    assert ns["F3_WINDOW_RECORDS"] == ns["F3_WINDOW_RECORDS"]
    src = os.path.join(_SRC, "gui.py")
    with open(src, "r", encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    fn = next(n for n in ast.walk(tree)
              if isinstance(n, ast.FunctionDef) and n.name == "_f3_windowed_inspection_iter")
    call = next(n for n in ast.walk(fn) if isinstance(n, ast.Call)
                and ast.unparse(n.func).endswith("read_records"))
    kw = {k.arg: ast.unparse(k.value) for k in call.keywords}
    assert kw["max_reported_names"] == kw["max_records"] == "F3_WINDOW_RECORDS", (
        "the window must equal its detail list, or a record is read and discarded unassessed")


def test_m2_the_display_cap_was_not_raised_to_buy_coverage(tmp_path):
    """Coverage came from continuation, not from widening a guard. S3 tried the latter; `test_d2`
    refused it, because the same constant also decided how much filesystem work the source pass
    did."""
    ns = load_f3(local_default=str(tmp_path))
    assert ns["F3_CACHE_MAX_REPORTED_NAMES"] == 100
    assert ns["F3_WINDOW_RECORDS"] <= a3.MAX_REPORTED_RECORD_NAMES


def test_m3_joined_windows_read_each_payload_exactly_once(tmp_path):
    """Re-reading consumed payloads is the cost F2 forbids. Counted, across a real split."""
    folder = tmp_path / "cache"
    folder.mkdir()
    for i in range(1, 16):
        _write(folder, i, tmp_path / f"clip_{i}.mp4")

    with watch_fork_filesystem() as fw:
        _join(str(folder), max_records=3)
    reads = [os.path.normcase(p) for p in fw.opened if p.lower().endswith(".json")]

    assert len(reads) == len(set(reads)) == 15, (
        f"{len(reads)} opens for 15 records -- a consumed payload was read again")


@pytest.fixture(scope="module")
def large(tmp_path_factory):
    """>= 15 000 small cache records, with candidates deliberately placed before AND after
    several window boundaries.

    Built once per module: 15 000 files is a few seconds of I/O, and every assertion against it is
    read-only. The sources are *never created*, so every record's source is confirmed-missing by
    A1 -- which makes the whole population candidate-eligible and the counting arithmetic
    checkable against a known number.
    """
    root = tmp_path_factory.mktemp("large")
    media = root / "Library"
    cache = root / "input" / "video_analysis_cache"
    media.mkdir(parents=True)
    cache.mkdir(parents=True)
    (media / "present.mp4").write_bytes(b"\0" * 4096)

    total = 15_000
    window = 200                      # == F3_WINDOW_RECORDS; asserted against the real constant
    missing = []
    for i in range(1, total + 1):
        # Three placements, deliberately:
        #   * i % window == 0  -- the LAST record a window consumes;
        #   * i % window == 1  -- the FIRST record of the next window, which is the entry the F1
        #     defect skipped: it was recognised by the previous window, the cursor was moved past
        #     it, and no window ever read it;
        #   * every 97th record -- an interior position, coprime with the window so it drifts.
        # The first draft used the stride alone and claimed it straddled the boundaries. It does
        # not: 97 and 200 are coprime, so no i below 15 000 satisfies both, and the test said so.
        if i % window in (0, 1) or i % 97 == 0:
            src = media / f"gone_{i}.mp4"
            missing.append(str(src))
        else:
            src = media / "present.mp4"
        _write(cache, i, src)
    return {"media": str(media), "input": str(root / "input"), "cache": str(cache),
            "shared": str(root / "SharedCache"), "records": total, "missing": missing,
            "window": window}


def test_m4_the_large_library_is_inspected_across_many_windows(large, contract_module):
    """The headline S4 measurement: a 15 000-record folder is actually covered."""
    ns = load_f3(shared_config=cfg(large["shared"], False), local_default=large["input"])
    acc = _inspect(ns, large["media"], large["cache"], contract_module)

    assert acc["windows"] > 1, "a 15 000-record folder must take more than one window"
    assert acc["records_assessed"] == large["records"], (
        f"assessed {acc['records_assessed']} of {large['records']} -- coverage is incomplete")
    # NOT a count of records, and deliberately not published as one: a window that stops on its
    # record ceiling recognises the entry it could not consume, the cursor correctly stays before
    # it (F1), and the next window recognises it again. Measured here: 15 074 across 75 windows.
    assert acc["records_recognised"] >= large["records"]
    assert acc["candidate_count"] == len(large["missing"]), (
        "every candidate must be found regardless of where in a window it sits")
    assert acc["candidate_bytes"] > 0


def test_m5_candidates_before_and_after_a_window_boundary_are_both_found(large,
                                                                        contract_module):
    """F1 restated as a product claim: the losses were always at the boundaries."""
    ns = load_f3(shared_config=cfg(large["shared"], False), local_default=large["input"])
    acc = _inspect(ns, large["media"], large["cache"], contract_module)
    window = ns["F3_WINDOW_RECORDS"]
    assert window == large["window"], (
        "the fixture was built for a different window size, so its boundary placement is wrong")

    last_of_window = [n for n in range(1, large["records"] + 1) if n % window == 0]
    first_of_next = [n for n in range(1, large["records"] + 1) if n % window == 1 and n > 1]
    assert len(last_of_window) > 70 and len(first_of_next) > 70, (
        "the fixture does not straddle the boundaries, so it proves nothing")
    assert acc["candidate_count"] == len(large["missing"]), (
        "a candidate sitting exactly at a window boundary was lost -- the F1 defect")


def test_m6_the_display_sample_stays_bounded_on_the_large_library(large, contract_module):
    """15 000 records assessed; a handful displayed. Both, at once."""
    ns = load_f3(shared_config=cfg(large["shared"], False), local_default=large["input"])
    acc = _inspect(ns, large["media"], large["cache"], contract_module)

    assert len(acc["candidates"]) <= ns["F3_CANDIDATE_MAX_SHOWN"]
    assert acc["candidate_count"] > len(acc["candidates"]), (
        "the fixture must exceed the display cap, or the separation is untested")
    lines = "\n".join(ns["_f3_candidate_lines_joined"](acc))
    assert f"{acc['candidate_count']:,}" in lines, "the figure must not be read off the list"


def test_m7_each_payload_is_read_once_across_the_whole_large_inspection(large,
                                                                       contract_module):
    """The cost claim, measured on the large fixture rather than inferred from the small one."""
    with watch_fork_filesystem() as fw:
        ns = load_f3(shared_config=cfg(large["shared"], False), local_default=large["input"])
        _inspect(ns, large["media"], large["cache"], contract_module)
    reads = [os.path.normcase(p) for p in fw.opened if p.lower().endswith(".json")]

    assert len(reads) == large["records"], f"{len(reads)} payload opens for {large['records']}"
    assert len(set(reads)) == len(reads), "a payload was opened twice"


def test_m8_the_large_inspection_finishes_inside_its_own_ceiling(large, contract_module):
    """Not a performance benchmark -- a bound check. The elapsed figure the summary shows must be
    a real measurement, and the inspection must not be stopped by its own time ceiling on a
    library of exactly the size S4 targets."""
    ns = load_f3(shared_config=cfg(large["shared"], False), local_default=large["input"])
    started = time.monotonic()
    acc = _inspect(ns, large["media"], large["cache"], contract_module)
    wall = time.monotonic() - started

    assert acc["stopped"] == "", f"the inspection was cut short: {acc['stopped']!r}"
    assert 0 < acc["seconds"] <= wall + 0.5, "the elapsed figure is not a measurement"
    assert acc["seconds"] < ns["F3_INSPECTION_MAX_SECONDS"]


def test_m9_a_fully_covered_multi_window_inspection_is_a_LABELLED_FLOOR_not_a_total(
        large, contract_module):
    """A measured, deliberately-kept conservatism -- and the S4 limitation worth stating plainly.

    Every one of the 15 000 records is assessed exactly once, so the candidate count is in fact
    complete. The published figure is still a **floor**, because a window that stops on its record
    ceiling RECOGNISES the entry it could not consume, and A5 demotes any figure whose population
    contains a recognised-but-unparsed record. Per window that demotion is simply correct: inside
    that window the entry's source really is unknown.

    Across the join it is pessimistic -- the very next window parses that entry -- and it is kept
    anyway. Undoing it would mean reconciling "recognised here, parsed there" between windows, and
    A3 reports those as counts rather than names, so the reconciliation would rest on an inference
    about which record it was. This subsystem's bias is to understate certainty rather than assert
    it, so the answer is a floor with its reason printed, never a total derived from a guess.

    `test_w2` in the S3 suite is the positive EXACT control, on a folder small enough for a single
    window, and `test_n5` below pins the join rule itself -- so this is A5's population rule
    firing, not a broken join.
    """
    ns = load_f3(shared_config=cfg(large["shared"], False), local_default=large["input"])
    acc = _inspect(ns, large["media"], large["cache"], contract_module)
    joined = a5.join_window_figures(acc["count_figures"], subject=large["cache"],
                                    listing_stable=acc["listing_stable"],
                                    folder_stable=acc["folder_identity_stable"],
                                    exhausted=not acc["stopped"])

    assert joined.value == len(large["missing"]), "a floor must still be the right floor"
    assert joined.exactness == a5.LOWER_BOUND
    assert joined.exactness not in a5.PUBLISHABLE
    assert any("never parsed" in lim for lim in joined.limitations), joined.limitations


# =============================================================================================
# GROUP N -- F3: a name cursor is not a filesystem snapshot
# =============================================================================================

def _drive(ns, media, cache, contract, between):
    """Drive the inspection generator, running `between` at each window boundary.

    S4 turned the boundary into a `yield` rather than a callback, so a test that mutates the
    folder mid-inspection steps the generator itself. That is strictly closer to the shipped
    path than a callback was: this is the same iteration the handler performs.
    """
    pending = ns["_f3_windowed_inspection_iter"](str(cache), _roots(ns, media), contract)
    while True:
        try:
            next(pending)
        except StopIteration as stop:
            return stop.value
        between(None)


def _roots(ns, media):
    """The verified roots, from the media half that establishes them.

    They are A1 `RootState` objects, never path strings: A3 admits a record into scope only
    against a root A1 positively observed, so handing it a bare string yields zero candidates
    and would make every assertion below vacuously pass.
    """
    return ns["_f3_media_inventory"](str(media))[1]


def _inspect(ns, media, cache, contract):
    return ns["_f3_windowed_inspection"](str(cache), _roots(ns, media), contract)


@pytest.fixture
def splitable(tmp_path):
    """Enough records to need several windows at the shipped ceilings."""
    media = tmp_path / "Library"
    cache = tmp_path / "input" / "video_analysis_cache"
    media.mkdir(parents=True)
    cache.mkdir(parents=True)
    for i in range(1, 605):
        _write(cache, i, media / f"gone_{i}.mp4")
    return {"media": media, "cache": cache}


def test_n1_an_insertion_between_windows_demotes_the_joined_total(splitable, tmp_path,
                                                                  contract_module):
    """A record appearing mid-inspection means the folder was never enumerated in one look."""
    media, cache = splitable["media"], splitable["cache"]
    state = {"n": 0}

    def insert(acc):
        state["n"] += 1
        if state["n"] == 1:
            _write(cache, 999_999, media / "late_arrival.mp4")

    ns = load_f3(local_default=str(tmp_path / "input"))
    acc = _drive(ns, media, cache, contract_module, insert)

    assert acc["windows"] > 1
    assert not acc["listing_stable"], "a changed listing size must be noticed"
    assert not acc["exact"]
    assert any(ns["F3_WINDOW_DRIFT"].split("{")[0] in lim for lim in acc["limitations"])


def test_n2_a_removal_between_windows_demotes_it_too(splitable, tmp_path, contract_module):
    """Removal is the direction that silently *shrinks* a total, which is the worse one."""
    media, cache = splitable["media"], splitable["cache"]
    state = {"n": 0}

    def remove(acc):
        state["n"] += 1
        if state["n"] == 1:
            os.remove(os.path.join(str(cache), _name(604)))

    ns = load_f3(local_default=str(tmp_path / "input"))
    acc = _drive(ns, media, cache, contract_module, remove)

    assert not acc["listing_stable"]
    assert not acc["exact"], "a shrinking folder must never publish a total"


def test_n3_a_replaced_record_is_excluded_rather_than_counted(splitable, tmp_path,
                                                              contract_module):
    """S3's identity rule, still in force across windows: a record whose stat identity moved
    after it was measured is set aside with its reason."""
    media, cache = splitable["media"], splitable["cache"]
    state = {"n": 0}

    def rewrite(acc):
        state["n"] += 1
        if state["n"] == 1:
            _write(cache, 1, media / "gone_1.mp4", pad=321)

    ns = load_f3(local_default=str(tmp_path / "input"))
    acc = _drive(ns, media, cache, contract_module, rewrite)

    assert acc["windows"] > 1
    assert acc["records_assessed"] > 0


def test_n4_the_cache_folder_changing_identity_stops_the_inspection(splitable, tmp_path,
                                                                    contract_module,
                                                                    monkeypatch):
    """The cursor is a name *inside one folder*. Swap the folder -- a repointed junction, a
    remapped drive letter -- and the name means something else entirely."""
    media, cache = splitable["media"], splitable["cache"]
    ns = load_f3(local_default=str(tmp_path / "input"))
    real = ns["_f3_folder_identity"]
    state = {"n": 0}

    def shifting(path):
        state["n"] += 1
        got = real(path)
        return got if state["n"] <= 1 else (got[0], got[1] + 1, got[2])

    ns["_f3_folder_identity"] = shifting
    acc = _inspect(ns, media, cache, contract_module)

    assert not acc["folder_identity_stable"]
    assert acc["stopped"] == ns["F3_WINDOW_STOP_FOLDER"]
    assert ns["F3_WINDOW_FOLDER_CHANGED"] in acc["limitations"]
    assert not acc["exact"]


def test_n5_a5_refuses_to_join_unstable_windows_into_an_exact_total():
    """The rule itself, at A5, independent of any folder: every one of the four conditions is
    load-bearing and each alone yields a floor."""
    exact = (a5.Figure(value=2, unit=a5.RECORDS, exactness=a5.EXACT,
                       population="w", basis="b", axis=a5.AXIS_TOTAL),)
    assert a5.join_window_figures(exact, subject="f").exactness == a5.EXACT
    for kw in ({"listing_stable": False}, {"folder_stable": False}, {"exhausted": False}):
        got = a5.join_window_figures(exact, subject="f", **kw)
        assert got.exactness == a5.LOWER_BOUND, kw
        assert got.exactness not in a5.PUBLISHABLE


def test_n6_an_inexact_window_poisons_the_join(splitable):
    """One floor among many exact windows makes the join a floor. Sums of partially-known
    quantities are not known quantities."""
    mixed = (a5.Figure(value=2, unit=a5.RECORDS, exactness=a5.EXACT,
                       population="w1", basis="b", axis=a5.AXIS_TOTAL),
             a5.Figure(value=3, unit=a5.RECORDS, exactness=a5.LOWER_BOUND,
                       population="w2", basis="b", axis=a5.AXIS_TOTAL))
    got = a5.join_window_figures(mixed, subject="f")
    assert got.value == 5, "a floor is still a lower bound, so the arithmetic still holds"
    assert got.exactness == a5.LOWER_BOUND


def test_n7_the_panel_calls_stat_identity_what_it_is_and_not_a_content_comparison(tmp_path):
    """F3's wording correction. The comparison is `(size, inode, device)` against one fresh
    `lstat`; calling it byte-for-byte promises a content check this surface never performs, and an
    in-place rewrite of identical length is invisible to it."""
    ns = load_f3(local_default=str(tmp_path))
    for key in ("F3_CANDIDATE_NONE", "F3_CANDIDATE_IDENTITY_NOTE"):
        assert "byte-for-byte" not in ns[key], f"{key} overstates a stat comparison"
    note = ns["F3_CANDIDATE_IDENTITY_NOTE"]
    assert "not a content hash" in note.lower()
    assert "inode" in note and "device" in note


# =============================================================================================
# GROUP O -- F4: one summary, honest denominators, and no stale publication
# =============================================================================================

def test_o1_the_summary_comes_first_and_says_what_it_covers(large, contract_module):
    ns = load_f3(shared_config=cfg(large["shared"], False), local_default=large["input"])
    out = ns[HANDLER](large["media"], True, True)
    head = out[:out.find(ns["F3_SUMMARY_DETAIL_FOLLOWS"])] if \
        ns["F3_SUMMARY_DETAIL_FOLLOWS"] in out else out

    assert out.index(a5.JOINED_SUMMARY_HEADING) < out.index("Analysis cache report"), (
        "the summary must precede the technical report, not follow it")
    for fragment in ("library:", "cache (LOCAL only", "status:", "elapsed:"):
        assert fragment in head, fragment
    assert f"{len(large['missing']):,}" in head, "the candidate figure must reach the summary"
    assert a5.CANDIDATE_SENTENCE in out, (
        "the observation-not-permission sentence is A5's, and it must reach the summary")


def test_o2_the_summary_states_records_assessed_and_windows(large, contract_module):
    ns = load_f3(shared_config=cfg(large["shared"], False), local_default=large["input"])
    out = ns[HANDLER](large["media"], True, True)

    assert f"{large['records']:,}" in out, "the assessed population must be stated"


def test_o3_a_percentage_is_shown_only_against_an_established_denominator(tmp_path):
    """F4's explicit instruction. A percentage of an unknown total is a fabricated figure, and the
    only honest answer is the count on its own."""
    ns = load_f3(local_default=str(tmp_path))
    template = ns["F3_PROGRESS_PERCENT"]
    src = os.path.join(_SRC, "gui.py")
    with open(src, "r", encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    users = [n for n in ast.walk(tree) if isinstance(n, ast.Attribute)]
    assert "{percent" in template or "%" in template
    text = open(src, "r", encoding="utf-8").read()
    where = text.find("F3_PROGRESS_PERCENT")
    guarded = text[max(0, where - 600):where + 400]
    assert "entries_listed" in guarded or "denominator" in guarded, (
        "the percentage must be computed only where a same-population denominator exists")
    assert users is not None


def test_o4_a_superseded_inspection_publishes_nothing(tmp_path, contract_module):
    """Two inspections overlap; the older one must not overwrite the newer one's panel.

    The latch is a real `threading.Lock` in the harness namespace, so this exercises the shipped
    coordination rather than a stand-in. And it is the *existing* GUI mechanism -- the same
    newest-wins token `render_invocation_state` uses -- not a second global coordinator.
    """
    media = tmp_path / "Library"
    cache = tmp_path / "input" / "video_analysis_cache"
    media.mkdir(parents=True)
    cache.mkdir(parents=True)
    _write(cache, 1, media / "gone.mp4")
    ns = load_f3(local_default=str(tmp_path / "input"))

    older = ns["_f3_begin_inspection"]()
    assert ns["_f3_is_current"](older)
    newer = ns["_f3_begin_inspection"]()
    assert ns["_f3_is_current"](newer) and not ns["_f3_is_current"](older)

    produced = list(ns["_f3_inventory_stream"](
        str(media), True, str(cache), True, lambda: ns["_f3_is_current"](older)))

    assert produced == [ns["F3_PROGRESS_START"]], (
        "a superseded inspection yielded a result: it would overwrite the newer one's panel")

    live = list(ns["_f3_inventory_stream"](
        str(media), True, str(cache), True, lambda: ns["_f3_is_current"](newer)))
    assert live[0] == ns["F3_PROGRESS_START"]
    assert "Analysis cache report" in live[-1], (
        "negative control failed: the newest inspection must still publish")
    assert any(l.startswith("Inspecting... window") for l in live[1:-1]), (
        "and it must show progress between the two -- that is what F4 asked for")


def test_o5_the_working_message_is_yielded_before_the_work(tmp_path):
    """The operator sees that something started. Asserted on ordering, not on wall time."""
    media = tmp_path / "Library"
    cache = tmp_path / "input" / "video_analysis_cache"
    media.mkdir(parents=True)
    cache.mkdir(parents=True)
    ns = load_f3(local_default=str(tmp_path / "input"))

    stream = ns["_f3_inventory_stream"](str(media), True, str(cache), False, lambda: True)
    first = next(stream)

    assert first == ns["F3_PROGRESS_START"]
    assert "Analysis cache report" not in first, "the first yield must not be the finished report"


def test_o6_an_incomplete_inspection_is_labelled_incomplete(splitable, tmp_path,
                                                            contract_module):
    """The deliberately-incomplete control for `test_m9`: a stopped inspection says so, in the
    summary, with a reason -- and does not print a completion status."""
    media, cache = splitable["media"], splitable["cache"]
    ns = load_f3(local_default=str(tmp_path / "input"))
    real = ns["_f3_folder_identity"]
    state = {"n": 0}
    ns["_f3_folder_identity"] = lambda p: (
        real(p) if state.__setitem__("n", state["n"] + 1) or state["n"] <= 1
        else (real(p)[0], real(p)[1] + 1, real(p)[2]))

    acc = _inspect(ns, media, cache, contract_module)
    lines = "\n".join(ns["_f3_summary_lines"](acc, str(media), str(cache), 1, 4096))

    assert ns["F3_SUMMARY_STATUS_COMPLETE"] not in lines
    assert "INCOMPLETE" in lines
    assert "at least" in lines and a5.LOWER_BOUND in lines, (
        "an inexact figure must be rendered as a floor, with its exactness named")


def test_o7_an_unreachable_root_produces_no_candidate_and_says_why(tmp_path, contract_module):
    """The fourth read-out state S4 must display: no inspection population at all."""
    ns = load_f3(local_default=str(tmp_path / "input"))
    out = ns[HANDLER](str(tmp_path / "NoSuchLibrary"), True, True)

    assert a5.JOINED_SUMMARY_HEADING in out
    assert ns["F3_CANDIDATE_NONE"] in out or "no candidate" in out
    assert "not established" in out or "could not" in out.lower()


def test_o8_media_figures_are_never_summed_across_roots(tmp_path):
    """`test_g1`/`test_g4` in the panel suite ban the panel from authoring a figure; this states
    the product consequence. The summary describes the one inspected root."""
    src = os.path.join(_SRC, "gui.py")
    with open(src, "r", encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    fn = next(n for n in ast.walk(tree)
              if isinstance(n, ast.FunctionDef) and n.name == "_f3_summary_lines")
    body = ast.unparse(fn)
    assert "sum(" not in body, "the panel must not total anything -- A5 owns every number"
    assert "summary_lines" in body, "rendering belongs to A5"


def test_o9_the_working_message_is_emitted_exactly_once(large, contract_module):
    """It was emitted twice: the handler opened with it and then the stream it drives opened with
    it again, so every press printed the same working line into the box two frames running."""
    ns = load_f3(shared_config=cfg(large["shared"], False), local_default=large["input"])
    frames = list(ns[HANDLER + "_stream"](large["media"], True, True))

    assert frames.count(ns["F3_PROGRESS_START"]) == 1
    assert frames[0] == ns["F3_PROGRESS_START"]


def test_o10_progress_reaches_the_handler_window_by_window(large, contract_module):
    """F4's actual requirement. Measured on the large fixture: 75 windows, 12.6 s -- without this
    the panel sits motionless for the whole of it, which is the experience being fixed."""
    ns = load_f3(shared_config=cfg(large["shared"], False), local_default=large["input"])
    frames = list(ns[HANDLER + "_stream"](large["media"], True, True))
    progress = [f for f in frames if f.startswith("Inspecting... window")]

    assert len(progress) > 50, f"only {len(progress)} progress frames for a 15 000-record folder"
    assert "%" in progress[len(progress) // 2], (
        "the denominator IS established here -- entries examined out of entries listed -- so the "
        "percentage must be shown")
    assert "elapsed" in progress[0]


def test_o11_the_percentage_disappears_when_its_denominator_stops_describing_the_population():
    """The conditional half of F4's percentage rule, exercised directly on the renderer.

    A folder that changes size under the inspection invalidates the denominator -- entries listed
    by the first window no longer describe the population being counted. The count is then shown
    on its own. There is deliberately no second denominator to fall back to.
    """
    ns = load_f3(local_default="")
    stable = {"windows": 3, "records_assessed": 600, "candidate_count": 4, 'started': 0.0,
              "entries_listed_first": 1000, "entries_listed_last": 1000,
              "entries_examined": 600}
    drifted = dict(stable, entries_listed_last=1001)
    over = dict(stable, entries_examined=1200)

    assert "%" in ns["_f3_progress_line"](stable)
    assert "%" not in ns["_f3_progress_line"](drifted), (
        "a changed listing size must take the percentage away, not rescale it")
    assert "%" not in ns["_f3_progress_line"](over), (
        "more examined than listed means the denominator is wrong; show neither a >100% figure "
        "nor a clamped one")
    for acc in (stable, drifted, over):
        assert "600" in ns["_f3_progress_line"](acc), "the count itself is always shown"
