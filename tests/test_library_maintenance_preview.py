"""R14-B S3 — the measured maintenance candidate preview.

What this increment adds, stated against what was already there, because the difference is the
whole subject:

* **S1** handed A5 finalised source verdicts, so axis D could stop answering "not assessed".
* **S2** printed a bounded sample of confirmed-missing source **paths** — pure display, no sizes,
  and explicitly "not deletable".
* **S3** measures. A candidate is a **record**, not a path, and the preview reports how many and
  how many bytes they are — with A5's existing exactness model deciding whether either number may
  be read as a total.

The four properties that keep it honest, and which this suite exists to pin:

1. **the admission test is axis D's own.** `_source_state_figure` hands out the very records it
   counted, at its single `_finalised_confirmed` site, so the preview cannot admit a record D did
   not. A second "which sources are missing?" rule is exactly what would drift;
2. **identity is re-observed, with a stat and never a second read.** A candidate must still
   carry the stat identity it was measured with -- which is *not* a content comparison, a
   distinction S4/F3 corrected in the panel's own wording. A3 carries the `(size, inode, device)`
   it already computed at the size gate, and the panel re-observes it with one `lstat` — rung 4
   answers the same question but re-opens every file, which a read-out must not pay for;
3. **a bounded display never becomes a count.** The list is capped; the figure is not; and an
   inexact figure is labelled a FLOOR on the same line as its number;
4. **nothing is modified, and no directory is created** — including by resolving a cache location.

Stdlib-only, like every suite here: `gui.py` cannot be imported on a bare interpreter, so the real
handler is executed through `test_library_inventory_panel`'s loader. That is deliberate — these
assertions are about the shipped composition, not about a reimplementation of it.
"""

from __future__ import annotations

import json
import os

import pytest

from beatsync_fork import library_cache_records as a3
from beatsync_fork import library_cache_report as a5
from beatsync_fork import library_inventory as a1

from test_library_inventory_panel import (  # noqa: E402  (harness reuse is the point)
    HANDLER,
    cfg,
    contract_module,  # noqa: F401  (imported so pytest collects it as a fixture here too)
    load_f3,
)


def _record(folder, name, source, *, contract="stage5_cache_v3", extra=None):
    payload = {"cache_contract": contract, "video_file": str(source)}
    payload.update(extra or {})
    with open(os.path.join(folder, name), "w", encoding="utf-8") as fh:
        json.dump(payload, fh)


def _name(i: int) -> str:
    return f"{i:08x}_{i:024x}.json"


@pytest.fixture
def lib(tmp_path):
    """Two present sources, three missing, one record on a volume this machine does not have."""
    media = tmp_path / "Library"
    local = tmp_path / "input" / "video_analysis_cache"
    shared = tmp_path / "SharedCache" / "VideoAnalysis"
    for p in (media, local, shared):
        p.mkdir(parents=True)
    (media / "present_a.mp4").write_bytes(b"\0" * 2048)
    (media / "present_b.mkv").write_bytes(b"\0" * 4096)
    missing = [str(media / "gone_1.mp4"), str(media / "gone_2.mkv"), str(media / "gone_3.webm")]
    _record(str(local), _name(1), media / "present_a.mp4")
    _record(str(local), _name(2), media / "present_b.mkv")
    _record(str(local), _name(3), missing[0])
    _record(str(local), _name(4), missing[1])
    _record(str(local), _name(5), missing[2])
    _record(str(local), _name(8), r"Z:\disconnected-drive\clip.mp4")
    return {"media": str(media), "input": str(tmp_path / "input"), "local": str(local),
            "shared": str(shared), "root": tmp_path, "missing": missing}


def ns_for(lib, **kw):
    return load_f3(shared_config=cfg(lib["shared"], True), local_default=lib["input"], **kw)


def run(lib, *, records=True, sources=True, ns=None):
    ns = ns or ns_for(lib)
    return ns[HANDLER](lib["media"], records, sources), ns


def block(text, ns):
    """The candidate section only, bounded at A5's report heading."""
    start = text.find(ns["F3_CANDIDATE_HEADING"])
    if start < 0:
        return ""
    end = text.find("Analysis cache report", start)
    return text[start:end if end > 0 else len(text)]


# =============================================================================================
# GROUP U -- the preview measures, and says what it measured
# =============================================================================================

def test_u1_the_preview_reports_candidate_records_and_their_measured_bytes(lib, contract_module):
    text, ns = run(lib)
    b = block(text, ns)
    assert "candidate records: 3" in b, b
    # the three missing-source records' own sizes, summed from what A3 observed
    expected = sum(os.path.getsize(os.path.join(lib["local"], _name(i))) for i in (3, 4, 5))
    assert f"measured logical record bytes: {expected:,}" in b, b


def test_u2_candidates_are_records_where_the_s2_sample_is_paths(lib, tmp_path, contract_module):
    """Two records naming ONE missing source are two candidates and one sampled path. Both
    numbers are right; each says which it counts, and neither is derived from the other."""
    _record(lib["local"], _name(9), lib["missing"][0])          # a second record, same source
    text, ns = run(lib)
    b = block(text, ns)
    assert "candidate records: 4" in b, b
    sample_start = text.find(ns["F3_SAMPLE_HEADING"])
    sample = text[sample_start:text.find(ns["F3_CANDIDATE_HEADING"], sample_start)]
    assert "3 DISTINCT source paths" in sample, sample


def test_u3_the_byte_figure_is_labelled_logical_and_never_reclaimable(lib, contract_module):
    text, ns = run(lib)
    b = block(text, ns)
    assert "NOT reclaimable storage" in b
    low = b.lower()
    # the line carrying the byte number must not also offer an action
    for line in b.splitlines():
        if "measured logical record bytes" in line:
            for word in ("delete", "reclaim", "obsolete", "safe to"):
                assert word not in line.lower(), line
    assert "no delete, clean, quarantine or rename control" in low


def test_u4_a_present_source_is_never_a_candidate(lib, contract_module):
    text, ns = run(lib)
    b = block(text, ns)
    assert "present_a.mp4" not in b and "present_b.mkv" not in b, b


def test_u5_a_record_on_a_disconnected_volume_is_never_probed_or_previewed(lib,
                                                                           contract_module):
    """The case R14-B names explicitly: Z: is not reachable, so its record is out of scope, is
    never probed, and cannot be called a candidate."""
    text, ns = run(lib)
    assert "disconnected-drive" not in block(text, ns)


# =============================================================================================
# GROUP V -- identity: still the record we measured, proven with a stat
# =============================================================================================

def test_v1_a3_carries_the_gate_identity_it_already_computed(tmp_path):
    folder = tmp_path / "cache"
    folder.mkdir()
    _record(str(folder), _name(1), tmp_path / "x.mp4")
    inv = a3.read_records(str(folder), is_record_name=lambda n: n.endswith(".json"))
    rec = inv.records[0]
    assert rec.identity, "the gate identity was not carried out of A3"
    assert rec.identity == a3.observe_identity(os.path.join(str(folder), rec.name))
    assert rec.identity[0] == rec.size, "the identity's size is the size A3 reported"


def test_v2_a_failed_observation_cannot_compare_equal_to_anything(tmp_path):
    absent = a3.observe_identity(str(tmp_path / "nope.json"))
    assert absent == a3.UNOBSERVED_IDENTITY
    assert absent != (0, 0, 0), "a failure must not look like a real zero-length file"


def test_v3_a_record_replaced_after_measurement_is_set_aside_not_listed(lib, contract_module):
    """The concurrently-replaced case. A5 is handed an identity that no longer matches, so the
    record drops out of the preview AND both figures become a floor."""
    inv_record = _name(3)
    identity_now = {inv_record: (999, 999, 999)}
    inv = a3.read_records(lib["local"], is_record_name=lambda n: n.endswith(".json"),
                          inspection_roots=(a1.probe_root(lib["media"]),),
                          contract="stage5_cache_v3")
    verdicts = _verdicts_for(lib, inv)
    buckets = a5.estimate_reclaimable(a5.bind_observation(
        inventory=inv, source_verdicts=verdicts, library_roots=(a1.probe_root(lib["media"]),),
        record_identity_now={**_identities(lib, inv), **identity_now}))
    names = {c.name for c in buckets.candidates}
    assert inv_record not in names
    assert buckets.candidate_count.exactness == a5.LOWER_BOUND
    assert any(reason == a5.CANDIDATE_IDENTITY_CHANGED
               for _n, reason in buckets.candidates_skipped)


def test_v4_an_unobservable_record_is_set_aside_rather_than_admitted(lib, contract_module):
    inv = a3.read_records(lib["local"], is_record_name=lambda n: n.endswith(".json"),
                          inspection_roots=(a1.probe_root(lib["media"]),),
                          contract="stage5_cache_v3")
    verdicts = _verdicts_for(lib, inv)
    identities = _identities(lib, inv)
    identities[_name(3)] = a3.UNOBSERVED_IDENTITY
    buckets = a5.estimate_reclaimable(a5.bind_observation(
        inventory=inv, source_verdicts=verdicts, library_roots=(a1.probe_root(lib["media"]),),
        record_identity_now=identities))
    assert _name(3) not in {c.name for c in buckets.candidates}
    assert any(reason == a5.CANDIDATE_IDENTITY_UNOBSERVED
               for _n, reason in buckets.candidates_skipped)


def test_v5_with_no_identities_supplied_nothing_is_a_candidate(lib, contract_module):
    """Fail closed. Not looking is never evidence that nothing changed."""
    inv = a3.read_records(lib["local"], is_record_name=lambda n: n.endswith(".json"),
                          inspection_roots=(a1.probe_root(lib["media"]),),
                          contract="stage5_cache_v3")
    buckets = a5.estimate_reclaimable(a5.bind_observation(
        inventory=inv, source_verdicts=_verdicts_for(lib, inv),
        library_roots=(a1.probe_root(lib["media"]),)))
    assert buckets.candidates == ()
    assert buckets.candidate_count.value == 0
    assert buckets.candidate_count.exactness == a5.LOWER_BOUND


def test_v6_the_panel_re_observes_with_a_stat_and_never_a_second_read(lib, contract_module):
    """The cost property, measured at the real handler: enabling the source tick must not make
    the panel open a single record a second time."""
    opened = []
    real_open = open

    def counting_open(path, *a, **k):
        if str(path).endswith(".json"):
            opened.append(str(path))
        return real_open(path, *a, **k)

    ns = ns_for(lib)
    ns["open"] = counting_open
    ns[HANDLER](lib["media"], True, True)
    assert len(opened) == len(set(opened)), (
        f"a record payload was read more than once: {sorted(opened)}")


# =============================================================================================
# GROUP W -- exactness: a bounded display is never a count
# =============================================================================================

def test_w1_a_truncated_detail_list_makes_both_figures_a_floor(lib, contract_module):
    inv = a3.read_records(lib["local"], is_record_name=lambda n: n.endswith(".json"),
                          inspection_roots=(a1.probe_root(lib["media"]),),
                          contract="stage5_cache_v3", max_reported_names=2)
    buckets = a5.estimate_reclaimable(a5.bind_observation(
        inventory=inv, source_verdicts=_verdicts_for(lib, inv),
        library_roots=(a1.probe_root(lib["media"]),),
        record_identity_now=_identities(lib, inv)))
    assert inv.records_truncated
    assert buckets.candidate_count.exactness == a5.LOWER_BOUND
    assert buckets.candidate_bytes.exactness == a5.LOWER_BOUND
    assert not buckets.candidate_count.publishable_as_total


def test_w2_an_exact_pass_is_allowed_to_be_exact(tmp_path, contract_module):
    """Exactness is reachable, but only on evidence -- which took a fixture where EVERY eligible
    record has a supplied verdict.

    Worth recording, because the first version of this test asserted EXACT against the shared
    fixture and was wrong: that library holds a record whose source lives on a disconnected
    volume and two whose sources are present but unprobed, so three records had no verdict and
    axis D correctly published a floor. A count cannot be a total while a record it would have
    counted was never asked about. The lesson is the design working, not a gap in it.
    """
    media = tmp_path / "Library"
    local = tmp_path / "input" / "video_analysis_cache"
    for p in (media, local, tmp_path / "SharedCache"):
        p.mkdir(parents=True)
    (media / "here.mp4").write_bytes(b"\0" * 1024)
    gone = str(media / "gone.mp4")
    _record(str(local), _name(1), media / "here.mp4")
    _record(str(local), _name(2), gone)

    root = a1.probe_root(str(media))
    listing = a1.list_directory(str(media), root=root)
    pending = (a1.classify_leaf(str(media / "here.mp4"), listing),
               a1.classify_leaf(gone, listing))
    verdicts = a1.retract_subtree(pending, root)

    inv = a3.read_records(str(local), is_record_name=lambda n: n.endswith(".json"),
                          inspection_roots=(root,), contract="stage5_cache_v3")
    identities = {r.name: a3.observe_identity(os.path.join(str(local), r.name))
                  for r in inv.records}
    buckets = a5.estimate_reclaimable(a5.bind_observation(
        inventory=inv, source_verdicts=verdicts, library_roots=(root,),
        record_identity_now=identities))
    assert buckets.candidate_count.exactness == a5.EXACT, buckets.candidate_count.population
    assert buckets.candidate_count.publishable_as_total
    assert buckets.candidate_count.value == 1
    assert buckets.candidate_bytes.value == os.path.getsize(os.path.join(str(local), _name(2)))


def test_w3_the_displayed_list_is_bounded_and_says_the_count_is_not_read_off_it(tmp_path,
                                                                                contract_module):
    """A large synthetic library: more candidates than the display shows. The count must come
    from the figure, and the report must say the list is not where it came from."""
    media = tmp_path / "Library"
    local = tmp_path / "input" / "video_analysis_cache"
    for p in (media, local, tmp_path / "SharedCache"):
        p.mkdir(parents=True)
    for i in range(1, 61):
        _record(str(local), _name(i), media / f"gone_{i}.mp4")
    lib = {"media": str(media), "input": str(tmp_path / "input"), "local": str(local),
           "shared": str(tmp_path / "SharedCache")}
    text, ns = run(lib)
    b = block(text, ns)
    assert "candidate records: 60" in b, b
    shown = sum(1 for line in b.splitlines() if "source confirmed missing:" in line)
    assert shown == ns["F3_CANDIDATE_MAX_SHOWN"], shown
    assert "is not read off this list" in b, b
    assert f"{60 - shown} further candidate records are not listed" in b, b


def test_w4_an_out_of_scope_record_is_not_a_candidate(lib, contract_module):
    inv = a3.read_records(lib["local"], is_record_name=lambda n: n.endswith(".json"),
                          inspection_roots=(a1.probe_root(lib["media"]),),
                          contract="stage5_cache_v3")
    out = [r for r in inv.records if r.scope == a3.SCOPE_OUT]
    assert out, "the fixture must contain an out-of-scope record for this to prove anything"
    buckets = a5.estimate_reclaimable(a5.bind_observation(
        inventory=inv, source_verdicts=_verdicts_for(lib, inv),
        library_roots=(a1.probe_root(lib["media"]),),
        record_identity_now=_identities(lib, inv)))
    assert not ({r.name for r in out} & {c.name for c in buckets.candidates})


def test_w5_a_different_contract_generation_is_not_obsolete_and_not_a_candidate_for_that(
        lib, contract_module):
    """A record from another cache contract is NOT a candidate on that ground. Only a confirmed
    missing source admits one, and F stays a separate axis."""
    _record(lib["local"], _name(20), lib["media"] + r"\present_a.mp4",
            contract="stage5_cache_v2")
    text, ns = run(lib)
    b = block(text, ns)
    assert _name(20) not in b, b
    assert "candidate records: 3" in b, b


def test_w6_another_generation_whose_source_is_missing_IS_a_candidate_and_is_marked(
        lib, contract_module):
    """Found by the S3 GUI acceptance, which reported six candidates where the fixture predicted
    five. The sixth was a record from an older cache generation whose source is ALSO confirmed
    missing — and the fixture's expectation, not the code, was wrong.

    The source is gone whichever generation wrote the record, so excluding it would hide
    evidence. But an unmarked line would read as current-generation junk, which is exactly the
    "another configuration is not obsolete" confusion R14-B forbids. So it is listed, marked, and
    disclosed as an overlap with axis F.
    """
    _record(lib["local"], _name(21), lib["missing"][1], contract="stage5_cache_v2")
    text, ns = run(lib)
    b = block(text, ns)
    assert "candidate records: 4" in b, b
    line = next(l for l in b.splitlines() if _name(21) in l)
    assert ns["F3_CANDIDATE_OTHER_CONTRACT"].strip() in line, line
    assert "not obsolete" in line
    # and the current-generation candidates carry no such marker
    for other in (_name(3), _name(4)):
        marked = [l for l in b.splitlines()
                  if other in l and ns["F3_CANDIDATE_OTHER_CONTRACT"].strip() in l]
        assert not marked, marked
    assert "belonging to another generation is not what made it a candidate" in text


# =============================================================================================
# GROUP X -- unreachable, denied and unresolved sources are protected
# =============================================================================================

def test_x1_an_unresolved_source_verdict_never_becomes_a_candidate(lib, contract_module):
    """A provisional finding publishes as UNKNOWN, and UNKNOWN is not a candidate."""
    inv = a3.read_records(lib["local"], is_record_name=lambda n: n.endswith(".json"),
                          inspection_roots=(a1.probe_root(lib["media"]),),
                          contract="stage5_cache_v3")
    root = a1.probe_root(lib["media"])
    provisional = tuple(
        a1.LeafVerdict(path=p, verdict=a1.MISSING_PROVISIONAL, root_key=root.root_key)
        for p in lib["missing"])
    buckets = a5.estimate_reclaimable(a5.bind_observation(
        inventory=inv, source_verdicts=provisional, library_roots=(root,),
        record_identity_now=_identities(lib, inv)))
    assert buckets.candidates == ()


def test_x2_losing_the_root_mid_inspection_withdraws_every_candidate(lib, tmp_path,
                                                                     contract_module):
    """`retract_subtree` takes findings back when the root went away, so the preview empties
    rather than listing records whose library is no longer there."""
    inv = a3.read_records(lib["local"], is_record_name=lambda n: n.endswith(".json"),
                          inspection_roots=(a1.probe_root(lib["media"]),),
                          contract="stage5_cache_v3")
    root = a1.probe_root(lib["media"])
    pending = _pending(lib, root)
    lost = a1.RootState(typed=lib["media"], detail="the folder was gone when the pass ended")
    finalised = a1.retract_subtree(pending, lost)
    buckets = a5.estimate_reclaimable(a5.bind_observation(
        inventory=inv, source_verdicts=finalised, library_roots=(root,),
        record_identity_now=_identities(lib, inv)))
    assert buckets.candidates == (), buckets.candidates


def test_x3_no_directory_is_created_by_producing_the_preview(tmp_path, contract_module):
    """Including by resolving a cache location, which is the measured hazard A4 opens with."""
    media = tmp_path / "Library"
    media.mkdir()
    before = {str(p) for p in tmp_path.rglob("*")}
    ns = load_f3(shared_config=cfg(str(tmp_path / "NeverCreated"), True),
                 local_default=str(tmp_path / "AlsoNever"))
    ns[HANDLER](str(media), True, True)
    after = {str(p) for p in tmp_path.rglob("*")}
    assert before == after, sorted(after - before)
    assert not (tmp_path / "NeverCreated").exists()
    assert not (tmp_path / "AlsoNever").exists()


def test_x4_the_preview_mutates_no_record_and_no_media(lib, contract_module):
    def snapshot():
        out = {}
        for folder in (lib["local"], lib["media"]):
            for name in sorted(os.listdir(folder)):
                full = os.path.join(folder, name)
                with open(full, "rb") as fh:
                    out[full] = fh.read()
        return out

    before = snapshot()
    run(lib)
    assert snapshot() == before


# =============================================================================================
# GROUP Y -- the bounded continuation, which is how a large cache reaches exactness
# =============================================================================================

def test_y1_resume_after_continues_and_re_reads_nothing(tmp_path):
    folder = tmp_path / "cache"
    folder.mkdir()
    for i in range(1, 11):
        _record(str(folder), _name(i), tmp_path / f"v{i}.mp4")

    opened = []
    real_open = open

    def counting_open(path, *a, **k):
        opened.append(os.path.basename(str(path)))
        return real_open(path, *a, **k)

    import builtins
    original = builtins.open
    builtins.open = counting_open
    try:
        first = a3.read_records(str(folder), is_record_name=lambda n: n.endswith(".json"),
                                max_entries=4)
        second = a3.read_records(str(folder), is_record_name=lambda n: n.endswith(".json"),
                                 resume_after=first.last_examined, max_entries=4)
    finally:
        builtins.open = original

    assert first.last_examined == _name(4)
    assert second.records[0].name == _name(5)
    names = [n for n in opened if n.endswith(".json")]
    assert len(names) == len(set(names)), f"a record was read twice across passes: {names}"


def test_y2_a_resumed_pass_never_claims_the_whole_folder(tmp_path):
    folder = tmp_path / "cache"
    folder.mkdir()
    for i in range(1, 6):
        _record(str(folder), _name(i), tmp_path / f"v{i}.mp4")
    tail = a3.read_records(str(folder), is_record_name=lambda n: n.endswith(".json"),
                           resume_after=_name(3))
    assert [r.name for r in tail.records] == [_name(4), _name(5)]
    # the listing is still the whole folder: a window is not a folder, and the counters say so
    assert tail.entries_listed == 5
    assert tail.entries_examined == 2


def test_y3_the_continuation_key_is_a_name_not_an_index(tmp_path):
    """A folder that gains an entry between passes must not skip or repeat one."""
    folder = tmp_path / "cache"
    folder.mkdir()
    for i in (1, 3, 5):
        _record(str(folder), _name(i), tmp_path / f"v{i}.mp4")
    first = a3.read_records(str(folder), is_record_name=lambda n: n.endswith(".json"),
                            max_entries=2)
    _record(str(folder), _name(2), tmp_path / "late.mp4")     # sorts BEFORE the resume point
    second = a3.read_records(str(folder), is_record_name=lambda n: n.endswith(".json"),
                             resume_after=first.last_examined)
    assert [r.name for r in second.records] == [_name(5)], (
        "an entry inserted before the resume point must not be re-read")


def test_y4_resume_after_defaults_to_the_pre_s3_behaviour(tmp_path):
    folder = tmp_path / "cache"
    folder.mkdir()
    for i in range(1, 4):
        _record(str(folder), _name(i), tmp_path / f"v{i}.mp4")
    whole = a3.read_records(str(folder), is_record_name=lambda n: n.endswith(".json"))
    explicit = a3.read_records(str(folder), is_record_name=lambda n: n.endswith(".json"),
                               resume_after="")
    assert [r.name for r in whole.records] == [r.name for r in explicit.records]
    assert whole.entries_examined == explicit.entries_examined == 3


# =============================================================================================
# GROUP Z -- the filesystem edges, each of which must withhold rather than admit
# =============================================================================================

def test_z1_a_missing_parent_directory_yields_no_candidate(tmp_path, contract_module):
    """The source's whole folder is gone, not just the file. A1 cannot list it, so no leaf
    beneath it is confirmed -- and an unconfirmed source is not a candidate."""
    media = tmp_path / "Library"
    local = tmp_path / "input" / "video_analysis_cache"
    for p in (media, local, tmp_path / "SharedCache"):
        p.mkdir(parents=True)
    _record(str(local), _name(1), media / "vanished_folder" / "clip.mp4")
    lib = {"media": str(media), "input": str(tmp_path / "input"), "local": str(local),
           "shared": str(tmp_path / "SharedCache")}
    text, ns = run(lib)
    b = block(text, ns)
    assert "vanished_folder" not in b, b


def test_z2_a_reparse_escape_is_never_descended_so_never_a_candidate(tmp_path, contract_module):
    """A junction pointing outside the library is refused by `may_descend`, so a source behind
    one is never inspected and can never publish a confirmed-missing verdict."""
    media = tmp_path / "Library"
    outside = tmp_path / "Outside"
    local = tmp_path / "input" / "video_analysis_cache"
    for p in (media, outside, local, tmp_path / "SharedCache"):
        p.mkdir(parents=True)
    link = media / "escape"
    try:
        os.system(f'cmd /c mklink /J "{link}" "{outside}" >nul 2>&1')
    except Exception:                                            # pragma: no cover
        pytest.skip("junctions are not available here")
    if not link.exists():                                        # pragma: no cover
        pytest.skip("the junction was not created")
    assert a1.is_reparse_point(str(link)), "the fixture did not produce a reparse point"
    root = a1.probe_root(str(media))
    decision = a1.may_descend(root, str(link))
    assert decision.action == a1.SKIP_REPARSE_ESCAPES, decision

    _record(str(local), _name(1), link / "clip.mp4")
    lib = {"media": str(media), "input": str(tmp_path / "input"), "local": str(local),
           "shared": str(tmp_path / "SharedCache")}
    text, ns = run(lib)
    assert "escape" not in block(text, ns)


def test_z3_a_malformed_record_is_not_parsed_and_is_not_a_candidate(lib, contract_module):
    with open(os.path.join(lib["local"], _name(30)), "w", encoding="utf-8") as fh:
        fh.write("{ this is not json")
    text, ns = run(lib)
    b = block(text, ns)
    assert _name(30) not in b, b
    assert "candidate records: 3" in b, b


def test_z4_a_record_that_vanishes_between_passes_is_simply_absent(lib, contract_module):
    """No crash, no phantom candidate. The second pass sees a smaller folder and says so."""
    inv_before = a3.read_records(lib["local"], is_record_name=lambda n: n.endswith(".json"),
                                 inspection_roots=(a1.probe_root(lib["media"]),),
                                 contract="stage5_cache_v3")
    os.remove(os.path.join(lib["local"], _name(3)))
    inv_after = a3.read_records(lib["local"], is_record_name=lambda n: n.endswith(".json"),
                                inspection_roots=(a1.probe_root(lib["media"]),),
                                contract="stage5_cache_v3")
    assert inv_after.entries_listed == inv_before.entries_listed - 1
    buckets = a5.estimate_reclaimable(a5.bind_observation(
        inventory=inv_after, source_verdicts=_verdicts_for(lib, inv_after),
        library_roots=(a1.probe_root(lib["media"]),),
        record_identity_now=_identities(lib, inv_after)))
    assert _name(3) not in {c.name for c in buckets.candidates}


def test_z5_with_the_source_tick_off_the_preview_says_so_and_measures_nothing(lib,
                                                                              contract_module):
    text, ns = run(lib, sources=False)
    b = block(text, ns)
    assert ns["F3_CANDIDATE_OFF"] in b, b
    for path in lib["missing"]:
        assert path not in b


# ---------------------------------------------------------------------------------------------
# helpers that build real A1 evidence, so these tests drive the shipped join
# ---------------------------------------------------------------------------------------------

def _pending(lib, root):
    pending = []
    listing = a1.list_directory(lib["media"], root=root)
    for path in lib["missing"]:
        pending.append(a1.classify_leaf(path, listing))
    return tuple(pending)


def _verdicts_for(lib, inv):
    root = a1.probe_root(lib["media"])
    return a1.retract_subtree(_pending(lib, root), root)


def _identities(lib, inv):
    return {r.name: a3.observe_identity(os.path.join(lib["local"], r.name))
            for r in inv.records}
