"""R14 shared-cache inspection V1 — the explicitly selected, read-only shared-cache scope.

S4 shipped a maintenance preview that inspected exactly one folder: this installation's own
`input/video_analysis_cache`. The owner actively uses shared analysis storage, so that read-out
describes a folder their normal workflow barely writes to. This increment adds an **explicit**
choice of which cache the record half reads, and nothing else — no second inventory engine, no
sweep of unrelated shared libraries, and no control that modifies anything.

Three claims carry the whole feature, and each has its own group below:

* **GROUP Q — selection is not enumeration.** Choosing a scope resolves a path and reads a
  configuration snapshot. It lists no directory and opens no record. The two S4 opt-ins remain
  the only things that authorise work, remain independent, and remain default-off.
* **GROUP R — the shared scope never degrades into the local one.**
  `resolve_cache_location` is deliberately TOTAL: it always returns a usable path, falling back
  to the local folder on every failure. That is right for an analysis and catastrophic for a
  report, because the fallback is a real directory full of real records that are simply not the
  shared cache. Every way the shared scope can fail is a REFUSAL carrying its reason.
* **GROUP S — scope, ownership and concurrency.** A shared cache serves several installations and
  several libraries. A record outside the inspected library is OUT OF SCOPE, never obsolete; a
  disconnected drive is never proof of deletion; another installation may write at any moment.

Stdlib-only, like every suite here: `gui.py` cannot be imported on a bare interpreter, so the real
F-3 functions are executed through `test_library_inventory_panel`'s loader and the real
`video_analysis.resolve_cache_location` is AST-extracted and executed against the real
`analysis_cache`. The assertions are about the shipped composition, not a reimplementation.
"""

from __future__ import annotations

import ast
import json
import os
import subprocess

import pytest

from beatsync_fork import analysis_cache as ac
from beatsync_fork import library_cache_records as a3
from beatsync_fork import library_inventory as a1

from test_library_inventory_panel import (  # noqa: E402  (harness reuse is the point)
    HANDLER,
    SCOPE_TARGET_FN,
    _RecordReaderSpy,
    _code,
    _func,
    _junction,
    contract_module,  # noqa: F401  (imported so pytest collects it as a fixture here too)
    load_f3,
    watch_fork_filesystem,
)

LOCAL = "local"
SHARED = "shared"


def _name(i: int) -> str:
    return f"{i:08x}_{i:024x}.json"


def _write(folder, i, source, *, contract="stage5_cache_v3", extra=None):
    payload = {"cache_contract": contract, "video_file": str(source)}
    if extra:
        payload.update(extra)
    with open(os.path.join(str(folder), _name(i)), "w", encoding="utf-8") as fh:
        json.dump(payload, fh)


def _config(path, folder, enabled=True):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"schema": "beatsync-shared-config-1",
                   ac.CACHE_FOLDER: str(folder),
                   ac.CACHE_ENABLED: bool(enabled)}, fh)
    return path


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A library, a LOCAL cache and a SHARED cache that genuinely differ.

    The two caches hold deliberately different populations, so a read-out that inspected the
    wrong one could not possibly produce the right figures by coincidence — which is what makes
    every "it read the shared folder" assertion below mean something.
    """
    lib = tmp_path / "Library"
    other = tmp_path / "OtherLibrary"
    local = tmp_path / "input" / "video_analysis_cache"
    shared = tmp_path / "SharedCache" / "VideoAnalysis"
    for folder in (lib, other, local, shared):
        folder.mkdir(parents=True, exist_ok=True)
    (lib / "present.mp4").write_bytes(b"\0" * 2048)
    (other / "present.mp4").write_bytes(b"\0" * 2048)

    # LOCAL: one present, one missing.
    _write(local, 1, lib / "present.mp4")
    _write(local, 2, lib / "local_only_gone.mp4")
    # SHARED: three missing IN the inspected library, one present, one belonging to a library
    # this pass never looks at.
    for i in (10, 11, 12):
        _write(shared, i, lib / f"shared_gone_{i}.mp4")
    _write(shared, 20, lib / "present.mp4")
    _write(shared, 21, other / "foreign_gone.mp4")

    cfg = _config(tmp_path / "shared-config.json", shared, True)
    monkeypatch.setenv("BEATSYNC_SHARED_CONFIG", str(cfg))
    return {"lib": str(lib), "other": str(other), "local": str(local), "shared": str(shared),
            "input": str(tmp_path / "input"), "config": str(cfg), "tmp": tmp_path,
            "shared_missing_in_lib": 3, "local_missing_in_lib": 1}


def _ns(world, *, folder=None, enabled=True):
    """A loaded namespace whose STARTUP SNAPSHOT and config FILE agree, as they do in production.

    Both matter and they are different mechanisms: the snapshot is the in-memory dict `gui.py`
    loads at import (and is all the local scope ever reads), the file is what the resolver opens
    when the shared scope is selected.
    """
    target = world["shared"] if folder is None else folder
    return load_f3(shared_config={ac.CACHE_FOLDER: str(target), ac.CACHE_ENABLED: enabled},
                   local_default=world["input"])


def _read_dirs(spy):
    return [os.path.normcase(os.path.abspath(d)) for d, _kw in spy.calls]


def _is(path):
    return os.path.normcase(os.path.abspath(str(path)))


def _obsolescence_claims(out):
    """Every line that AFFIRMS a record is obsolete. Denials do not count, and there are several.

    A5 prints `another generation, not obsolete: N records`, the panel marks a cross-generation
    candidate `[another cache generation - not obsolete, see F below]`, and the scope block says
    `a record outside this library is not evidence of an obsolete record`. All three deny the
    claim; a substring scan for the word reads every one of them as the claim itself, which is
    how a test ends up failing on the very sentence that proves it right.
    """
    return [line for line in out.lower().splitlines()
            if "obsolete" in line and "not " not in line]


# =============================================================================================
# GROUP Q -- selecting a scope is not enumerating it
# =============================================================================================

@pytest.mark.parametrize("scope", [LOCAL, SHARED])
@pytest.mark.parametrize("records,sources", [(False, False), (False, True), (True, False),
                                             (True, True)])
def test_q1_the_four_checkbox_states_are_unchanged_by_the_scope(world, scope, records, sources,
                                                                contract_module):
    """All four combinations, under BOTH scopes. The scope decides WHERE, never WHETHER.

    This is the matrix S4/F5 established, re-run against a second folder: the record box still
    authorises every directory listing, the source box still authorises every source probe, and
    neither becomes implied by choosing a cache.
    """
    ns = _ns(world)
    with _RecordReaderSpy() as spy:
        out = ns[HANDLER](world["lib"], records, sources, scope)
    if records is not True:
        assert spy.calls == [], (
            f"scope={scope} records={records}: a directory was listed with the record box off")
        assert ns["F3_RECORDS_OFF"] in out
    else:
        assert len(spy.calls) >= 1
        wanted = world["shared"] if scope == SHARED else world["local"]
        assert all(d == _is(wanted) for d in _read_dirs(spy)), (
            f"scope={scope} read {_read_dirs(spy)}, wanted {_is(wanted)}")
    # The candidate axis is still gated by the SECOND box alone, under either scope.
    if not (records and sources):
        assert "confirmed-missing candidate: not assessed" in out or ns["F3_RECORDS_OFF"] in out


def test_q2_selecting_shared_with_nothing_ticked_touches_no_directory(world, contract_module):
    """The headline claim, measured at the filesystem rather than at the text.

    `watch_fork_filesystem` sees what A1/A2/A3 actually do, including the record reader's own
    `open`. Selecting the shared cache must resolve a path and stop.
    """
    ns = _ns(world)
    with watch_fork_filesystem() as fw:
        out = ns[HANDLER](world["lib"], False, False, SHARED)
    assert fw.touching(world["shared"]) == [], fw.touching(world["shared"])
    assert fw.touching(world["local"]) == [], fw.touching(world["local"])
    # The CONFIGURATION is read -- that is the resolution, and `test_q7` asserts it positively.
    # What must not happen is a RECORD being opened, so the two are separated rather than the
    # whole `opened` list being demanded empty.
    records_opened = [p for p in fw.opened if not p.endswith("shared-config.json")]
    assert records_opened == [], records_opened
    # And it still tells the operator which folder they selected.
    assert ns["F3_RECORDS_HEADING_SHARED"] in out
    assert world["shared"] in out


def test_q3_the_scope_normaliser_fails_closed(world):
    """Only the exact shared sentinel selects the shared folder."""
    ns = _ns(world)
    assert ns["_f3_cache_scope"](SHARED) == SHARED
    for value in (None, "", "Shared", "SHARED", 1, True, 0, [], {}, "local", "nonsense",
                  ns["F3_SCOPE_LABEL_SHARED"]):
        assert ns["_f3_cache_scope"](value) == LOCAL, value


def test_q4_an_unrecognised_scope_reads_the_local_folder(world, contract_module):
    """The product consequence of fail-closed: a stray value cannot reach the shared cache."""
    ns = _ns(world)
    with _RecordReaderSpy() as spy:
        out = ns[HANDLER](world["lib"], True, True, "SHARED")   # wrong case
    assert _read_dirs(spy) == [_is(world["local"])]
    assert ns["F3_RECORDS_HEADING_LOCAL"] in out


def test_q5_the_default_is_local(world, contract_module):
    """Called without the argument at all -- a scripted caller, or an older wiring."""
    ns = _ns(world)
    with _RecordReaderSpy() as spy:
        out = ns[HANDLER](world["lib"], True, True)
    assert _read_dirs(spy) == [_is(world["local"])]
    assert ns["F3_RECORDS_HEADING_LOCAL"] in out
    assert ns["F3_SCOPE_ROLE_LOCAL"] in out


def test_q6_the_local_scope_reads_no_settings_file(world, contract_module):
    """S4's property, preserved. The local read-out must not open the machine's shared-cache
    configuration, whatever that configuration says."""
    ns = _ns(world)
    with watch_fork_filesystem() as fw:
        ns[HANDLER](world["lib"], True, True, LOCAL)
    opened = [p for p in fw.opened if p.endswith("shared-config.json")]
    assert opened == [], opened


def test_q7_the_shared_scope_may_read_the_settings_file_and_only_it(world, contract_module):
    """The exemption, stated as a positive: the shared scope DOES consult the configuration.

    Without this the structural ban in `test_e11` could be satisfied by a feature that never
    worked, and `test_q6` would be measuring the absence of a capability rather than its
    containment.
    """
    ns = _ns(world)
    with watch_fork_filesystem() as fw:
        ns[HANDLER](world["lib"], True, True, SHARED)
    opened = [p for p in fw.opened if p.endswith("shared-config.json")]
    assert opened, "the shared scope never consulted the configuration that names the folder"


# =============================================================================================
# GROUP R -- the shared scope never silently becomes the local one
# =============================================================================================

def test_r1_a_configured_and_reachable_shared_cache_is_inspected(world, contract_module):
    """The happy path, and the figures prove WHICH folder was read."""
    ns = _ns(world)
    with _RecordReaderSpy() as spy:
        out = ns[HANDLER](world["lib"], True, True, SHARED)

    assert _read_dirs(spy) == [_is(world["shared"])]
    assert ns["F3_RECORDS_HEADING_SHARED"] in out
    assert ns["F3_SCOPE_ROLE_SHARED"] in out
    # Three records in the shared cache name sources missing from the inspected library; the
    # local cache has a different number, so this figure could not come from the wrong folder.
    assert f"{world['shared_missing_in_lib']} records" in out
    assert "5" in out  # five records assessed
    assert ns["F3_SHARED_CANDIDATE_SCOPE_NOTE"] in out
    assert ns["F3_SHARED_SUMMARY_LIMITATION"] in out


def test_r2_sharing_switched_off_is_refused_and_nothing_is_read(world, contract_module):
    """`enabled=false` with a path still remembered: the operator kept the folder, not the switch."""
    _config(world["config"], world["shared"], enabled=False)
    ns = _ns(world, enabled=False)
    with _RecordReaderSpy() as spy:
        out = ns[HANDLER](world["lib"], True, True, SHARED)

    assert spy.calls == [], "a folder was read after the shared scope was refused"
    assert ns["F3_SHARED_NOT_REQUESTED"] in out
    assert ns["F3_RECORDS_HEADING_SHARED"] in out, "the refusal must still name the scope asked for"


def test_r3_no_shared_folder_configured_is_refused(world, contract_module):
    """An empty path is "not set up yet", never "use the local one and call it shared"."""
    _config(world["config"], "", enabled=True)
    ns = _ns(world, folder="", enabled=True)
    with _RecordReaderSpy() as spy:
        out = ns[HANDLER](world["lib"], True, True, SHARED)

    assert spy.calls == []
    assert ns["F3_SHARED_NOT_REQUESTED"] in out


def test_r4_a_configured_folder_whose_parent_is_gone_is_refused_not_created(world,
                                                                            contract_module):
    """The parent-folder rule, from the reporting side.

    A4's resolver creates a missing leaf on a live disk and REPORTS a missing ancestor. A read-out
    must do neither: it must not create, and it must not inspect the local fallback the resolver
    hands back. Both are asserted, and the folder's continued absence is the proof of the first.
    """
    gone = world["tmp"] / "NoSuchDisk" / "Cache"
    _config(world["config"], gone, enabled=True)
    ns = _ns(world, folder=str(gone))
    with _RecordReaderSpy() as spy:
        out = ns[HANDLER](world["lib"], True, True, SHARED)

    assert spy.calls == [], "the local fallback was read and would have been labelled shared"
    assert not gone.exists(), "describing a configured folder CREATED it"
    assert not gone.parent.exists()
    assert (ns["F3_SHARED_UNAVAILABLE"].split("{")[0] in out
            or ns["F3_SHARED_FELL_BACK"].split("{")[0] in out)


def test_r5_an_unreachable_unc_location_is_refused(world, contract_module):
    """A share that is down. The fallback is a real folder with real records, and reading it
    under a SHARED heading is the specific misreport this scope exists to prevent."""
    unc = r"\\no-such-host\no-such-share\VideoAnalysis"
    _config(world["config"], unc, enabled=True)
    ns = _ns(world, folder=unc)
    with _RecordReaderSpy() as spy:
        out = ns[HANDLER](world["lib"], True, True, SHARED)

    assert spy.calls == []
    assert _is(world["local"]) not in _read_dirs(spy)
    assert ns["F3_RECORDS_REFUSED_PREFIX"] in out


def test_r6_a_fallback_is_never_relabelled_as_the_shared_cache(world, contract_module):
    """The decisive case, forced directly on the resolver's own verdict.

    `resolve_cache_location` is total: it ALWAYS returns a usable path. Here it is made to return
    the local folder while still claiming the operator requested sharing — the exact shape of a
    silent degradation — and the scope must refuse rather than read it.
    """
    ns = _ns(world)
    real = ns["_analysis_cache_location_readonly"]

    def fell_back():
        got = real()
        return ac.CacheLocation(path=world["local"], source=ac.SOURCE_LOCAL,
                                configured=world["shared"], requested=True, available=True,
                                notice="the share did not answer")

    ns["_analysis_cache_location_readonly"] = fell_back
    with _RecordReaderSpy() as spy:
        out = ns[HANDLER](world["lib"], True, True, SHARED)

    assert spy.calls == [], "the LOCAL folder was read under a SHARED selection"
    assert ns["F3_SHARED_FELL_BACK"].split("{")[0] in out
    assert "the share did not answer" in out, "the resolver's own reason must be carried through"
    assert real is not None


def test_r7_a_shared_folder_that_is_this_installations_own_cache_is_refused(world,
                                                                            contract_module):
    """Configuring the local folder AS the shared one would publish local records under a shared
    heading. Refused by name, which is the same comparison the local direction uses."""
    _config(world["config"], world["local"], enabled=True)
    ns = _ns(world, folder=world["local"])
    with _RecordReaderSpy() as spy:
        out = ns[HANDLER](world["lib"], True, True, SHARED)

    assert spy.calls == []
    assert ns["F3_SHARED_IS_LOCAL"] in out


def test_r8_a_resolved_folder_that_is_not_the_configured_one_is_refused(world, contract_module):
    """The name gate in its SHARED direction, forced on its own.

    The resolver is made to answer `source=shared` for a directory that is not the configured
    shared folder. The gate must still refuse, because the read-out cannot show that what it read
    is the shared cache.
    """
    elsewhere = world["tmp"] / "Somewhere" / "Else"
    elsewhere.mkdir(parents=True)
    ns = _ns(world)
    ns["_analysis_cache_location_readonly"] = lambda: ac.CacheLocation(
        path=str(elsewhere), source=ac.SOURCE_SHARED, configured=world["shared"],
        requested=True, available=True)
    with _RecordReaderSpy() as spy:
        out = ns[HANDLER](world["lib"], True, True, SHARED)

    assert spy.calls == []
    assert ns["F3_SHARED_NOT_THE_CONFIGURED_ONE"] in out


def test_r9_a_resolver_that_raises_is_a_refusal_not_a_fallback(world, contract_module):
    ns = _ns(world)

    def boom():
        raise OSError("the configuration could not be read")

    ns["_analysis_cache_location_readonly"] = boom
    with _RecordReaderSpy() as spy:
        out = ns[HANDLER](world["lib"], True, True, SHARED)

    assert spy.calls == []
    assert ns["F3_SHARED_RESOLVER_FAILED"].split("{")[0] in out
    assert "the configuration could not be read" in out


def test_r10_every_shared_refusal_names_the_scope_and_reads_nothing(world, contract_module):
    """One sweep over every refusal: each is a positive statement, never an empty-looking result.

    A refusal that said nothing would read as "the shared cache is empty", which is the single
    most damaging thing this surface could imply about a folder several installations depend on.
    """
    cases = {
        "disabled": (world["shared"], False),
        "unset": ("", True),
        "absent-parent": (str(world["tmp"] / "NoSuchDisk" / "Cache"), True),
        "unc": (r"\\no-such-host\share\cache", True),
    }
    for label, (folder, enabled) in cases.items():
        _config(world["config"], folder, enabled=enabled)
        ns = _ns(world, folder=folder, enabled=enabled)
        with _RecordReaderSpy() as spy:
            out = ns[HANDLER](world["lib"], True, True, SHARED)
        assert spy.calls == [], f"{label}: a folder was read"
        assert ns["F3_RECORDS_REFUSED_PREFIX"] in out, label
        assert ns["F3_RECORDS_HEADING_SHARED"] in out, label
        for forbidden in ("no records", "cache is empty", "cache is clean", "nothing in it"):
            assert forbidden not in out.lower(), f"{label}: a refusal read as an empty cache"


# =============================================================================================
# GROUP S -- scope, ownership, concurrency
# =============================================================================================

def test_s1_a_record_from_another_library_is_out_of_scope_not_obsolete(world, contract_module):
    """The shared cache's defining property: it holds records this library knows nothing about."""
    ns = _ns(world)
    out = ns[HANDLER](world["lib"], True, True, SHARED)

    assert "foreign_gone.mp4" not in out, (
        "a source belonging to a library this pass never inspected was named as a candidate")
    assert f"{world['shared_missing_in_lib']} records" in out
    assert _obsolescence_claims(out) == [], _obsolescence_claims(out)
    for word in ("stale", "safe to delete", "can be deleted", "safe to remove"):
        assert word not in out.lower(), f"an out-of-scope record was described as {word!r}"


def test_s2_no_source_outside_the_verified_roots_is_ever_probed(world, contract_module):
    """Measured at A1's own entry points, not inferred from the text.

    The shared cache names a source in `OtherLibrary`. The source pass must never list that
    folder: scope is decided by A3's `SCOPE_IN` verdict against the roots A1 positively observed,
    and a record outside them is excluded upstream rather than filtered out of a result.
    """
    ns = _ns(world)
    with watch_fork_filesystem() as fw:
        ns[HANDLER](world["lib"], True, True, SHARED)
    touched = fw.touching(world["other"])
    # A3 RESOLVES a recorded path to decide containment -- that is how `SCOPE_IN` is answered at
    # all, it is pre-existing behaviour on both scopes, and it reads no directory and no file
    # status. What a source PROBE does is `listdir` the parent and read each entry's status, and
    # that is what must never happen outside a verified root. So the assertion names the
    # operations rather than demanding the path be untouched by anything.
    probing = [(op, path) for op, path in touched
               if op in ("listdir", "scandir", "lstat", "stat", "isdir", "isfile", "exists",
                         "getsize", "open", "walk")]
    assert probing == [], probing
    assert all(op == "realpath" for op, _ in touched), touched


def test_s3_the_same_basename_in_two_libraries_is_not_confused(world, contract_module):
    """Both libraries hold `present.mp4`. Containment is by resolved path, never by name."""
    shared = world["tmp"] / "SharedCache" / "VideoAnalysis"
    # A record naming the OTHER library's present.mp4 -- same basename, different library.
    _write(shared, 30, world["tmp"] / "OtherLibrary" / "present.mp4")
    ns = _ns(world)
    out = ns[HANDLER](world["lib"], True, True, SHARED)

    assert f"{world['shared_missing_in_lib']} records" in out, (
        "a same-named file in another library changed the candidate count")
    assert os.path.join("OtherLibrary", "present.mp4") not in out


def test_s4_another_cache_generation_is_preserved_and_never_called_obsolete(world,
                                                                            contract_module):
    """A record written by a different contract generation is not obsolete -- that is axis F, a
    separate question, and it never admits a candidate on its own."""
    shared = world["tmp"] / "SharedCache" / "VideoAnalysis"
    _write(shared, 40, world["tmp"] / "Library" / "old_generation_gone.mp4",
           contract="stage5_cache_v2")
    _write(shared, 41, world["tmp"] / "Library" / "other_model_gone.mp4",
           extra={"qwen_config": "some-other-model"})
    ns = _ns(world)
    out = ns[HANDLER](world["lib"], True, True, SHARED)

    assert _obsolescence_claims(out) == [], _obsolescence_claims(out)
    # The other-generation record may still be a candidate (its source is gone whichever
    # generation wrote it) and must then be MARKED rather than silently counted as current.
    if "old_generation_gone.mp4" in out:
        assert ns["F3_CANDIDATE_OTHER_CONTRACT"].strip() in out


def test_s5_a_disconnected_drive_is_never_proof_that_a_source_was_deleted(world,
                                                                          contract_module):
    """A record naming a root that cannot be observed yields NO confirmed-missing verdict."""
    shared = world["tmp"] / "SharedCache" / "VideoAnalysis"
    _write(shared, 50, r"Z:\disconnected\clip.mp4")
    ns = _ns(world)
    out = ns[HANDLER](world["lib"], True, True, SHARED)

    assert r"Z:\disconnected\clip.mp4" not in out, (
        "a record on an unobservable drive was named as a confirmed-missing candidate")
    assert f"{world['shared_missing_in_lib']} records" in out


def test_s6_a_record_published_by_another_installation_mid_inspection_is_handled(world,
                                                                                 contract_module):
    """Concurrent publication. A shared folder may gain a record between windows, and the join
    must be demoted and labelled rather than published as a whole-folder total."""
    ns = _ns(world)
    ns["F3_WINDOW_RECORDS"] = 2
    ns["F3_WINDOW_ENTRIES"] = 2
    roots = ns["_f3_media_inventory"](world["lib"])[1]
    shared = world["tmp"] / "SharedCache" / "VideoAnalysis"

    pending = ns["_f3_windowed_inspection_iter"](world["shared"], roots, "stage5_cache_v3", True)
    added = {"done": False}
    while True:
        try:
            next(pending)
        except StopIteration as stop:
            acc = stop.value
            break
        if not added["done"]:
            _write(shared, 99, world["tmp"] / "Library" / "arrived_late.mp4")
            added["done"] = True

    assert acc["windows"] > 1
    assert not acc["listing_stable"], "a record appearing mid-inspection must be noticed"
    assert not acc["exact"]


def test_s7_a_record_replaced_mid_inspection_is_set_aside(world, contract_module):
    """Concurrent replacement. Stat identity moves under `os.replace`, and A5 excludes such a
    record rather than admitting it on a stale measurement."""
    ns = _ns(world)
    ns["F3_WINDOW_RECORDS"] = 2
    ns["F3_WINDOW_ENTRIES"] = 2
    real = ns["_f3_record_identities"]

    def moved(local_cache, records):
        seen = real(local_cache, records)
        return {k: ((v[0] + 1, v[1], v[2]) if isinstance(v, tuple) and len(v) == 3 else v)
                for k, v in seen.items()}

    ns["_f3_record_identities"] = moved
    roots = ns["_f3_media_inventory"](world["lib"])[1]
    acc = ns["_f3_windowed_inspection"](world["shared"], roots, "stage5_cache_v3", True)

    assert int(acc["candidate_count"] or 0) == 0
    assert acc["skipped_count"] >= 1, "a replaced record must be set aside with its reason"


def test_s8_the_shared_folder_changing_identity_mid_inspection_stops_it(world, contract_module):
    """A repointed junction or a remapped drive letter under a running inspection."""
    ns = _ns(world)
    ns["F3_WINDOW_RECORDS"] = 2
    ns["F3_WINDOW_ENTRIES"] = 2
    real = ns["_f3_folder_identity"]
    state = {"n": 0}
    ns["_f3_folder_identity"] = lambda p: (
        real(p) if state.__setitem__("n", state["n"] + 1) or state["n"] <= 1
        else (real(p)[0], real(p)[1] + 1, real(p)[2]))
    roots = ns["_f3_media_inventory"](world["lib"])[1]
    acc = ns["_f3_windowed_inspection"](world["shared"], roots, "stage5_cache_v3", True)

    assert not acc["folder_identity_stable"]
    assert acc["stopped"]


def test_s9_a_large_shared_cache_is_covered_by_continuation_with_progress(world,
                                                                          contract_module):
    """S4's windowed continuation, bound to the shared folder rather than the local one."""
    shared = world["tmp"] / "SharedCache" / "VideoAnalysis"
    for i in range(100, 700):
        _write(shared, i, world["tmp"] / "Library" / f"bulk_gone_{i}.mp4")
    ns = _ns(world)
    frames = [f for f in ns[HANDLER + "_stream"](world["lib"], True, True, SHARED)
              if f.startswith("Inspecting... window")]

    assert len(frames) > 1, "a 605-record shared folder was not split across windows"
    checked = 0
    for frame in frames:
        found = __import__("re").search(r"(\d+) of (\d+) folder entries \((\d+)%\)", frame)
        if found:
            checked += 1
            num, den, pct = (int(found.group(1)), int(found.group(2)), int(found.group(3)))
            assert round(100.0 * num / den) == pct, frame
    assert checked, "no progress frame carried a percentage"


def test_s10_nothing_is_created_moved_or_removed_under_either_cache(world, contract_module):
    """The whole-tree mutation check, over every scope and every checkbox combination."""
    def snapshot(root):
        out = {}
        for base, dirs, files in os.walk(root):
            for name in files:
                p = os.path.join(base, name)
                out[p] = os.path.getsize(p)
            for name in dirs:
                out[os.path.join(base, name)] = None
        return out

    before = snapshot(str(world["tmp"]))
    ns = _ns(world)
    for scope in (LOCAL, SHARED):
        for records in (False, True):
            for sources in (False, True):
                ns[HANDLER](world["lib"], records, sources, scope)
    after = snapshot(str(world["tmp"]))

    assert before == after, {
        "created": sorted(set(after) - set(before)),
        "removed": sorted(set(before) - set(after)),
        "resized": sorted(k for k in set(before) & set(after) if before[k] != after[k]),
    }


def test_s11_a_reparse_point_inside_the_shared_cache_is_an_alias_never_a_record(world,
                                                                                contract_module):
    """A3's reparse-point gate, exercised on the SHARED folder.

    A directory JUNCTION rather than a file symlink: `mklink /J` needs no elevation, so this
    actually runs on an ordinary machine instead of skipping -- and the question A3 answers is
    the same either way. An entry that is not positively an ordinary file is classified as an
    alias or as undecidable and is never opened as a record, which is what stops a shared cache
    from being a way to read somewhere else.
    """
    outside = world["tmp"] / "Outside"
    outside.mkdir()
    (outside / "evidence.txt").write_text("not a record", encoding="utf-8")
    link = os.path.join(world["shared"], _name(61))
    _junction(link, outside)

    before = sorted(os.listdir(world["shared"]))
    ns = _ns(world)
    out = ns[HANDLER](world["lib"], True, True, SHARED)

    # The alias is enumerated and set aside; it is never parsed, and the candidate figure is
    # unchanged by its presence.
    assert f"{world['shared_missing_in_lib']} records" in out
    assert "evidence.txt" not in out
    assert sorted(os.listdir(world["shared"])) == before, "the inspection changed the folder"
    inv = a3.read_records(world["shared"], is_record_name=ac.is_record_name)
    assert _name(61) not in [r.name for r in inv.records], (
        "a reparse point was read as a record")


def test_s12_the_shared_folder_itself_being_a_junction_is_disclosed_not_hidden(world,
                                                                               contract_module):
    """A shared cache reached through a junction is a supported setup -- several installations
    pointing at one folder is the whole feature -- so it is allowed and DISCLOSED, exactly as the
    local half discloses a junctioned local cache."""
    real = world["tmp"] / "RealSharedStorage"
    real.mkdir()
    for i in (10, 11, 12):
        _write(real, i, world["tmp"] / "Library" / f"shared_gone_{i}.mp4")
    link = world["tmp"] / "SharedLink"
    _junction(link, real)
    _config(world["config"], link, enabled=True)
    ns = _ns(world, folder=str(link))

    with _RecordReaderSpy() as spy:
        out = ns[HANDLER](world["lib"], True, True, SHARED)

    assert len(spy.calls) >= 1, "a junctioned shared folder must still be readable"
    assert ns["F3_SCOPE_RESOLVED_ELSEWHERE"].split("{")[0] in out, (
        "the resolved location must be disclosed rather than silently substituted")
    assert str(real) in out


# =============================================================================================
# GROUP T -- the shape, so a refactor cannot quietly undo any of the above
# =============================================================================================

def test_t1_the_shared_admission_requires_all_three_resolver_facts():
    """`requested`, `available` and `source == shared` are each checked, and each alone refuses.

    Behavioural tests cover the three states; this pins that all three checks exist, because a
    future edit that dropped one would still pass two of them and would silently admit a
    fallback in the third case.
    """
    body = _code(_func(SCOPE_TARGET_FN))
    assert "'requested'" in body or '"requested"' in body
    assert "'available'" in body or '"available"' in body
    assert "SOURCE_SHARED" in body
    assert body.count("out['refusal']") >= 5, (
        "the shared path must refuse on each distinct failure with its own reason")


def test_t2_the_scope_adds_no_mutating_control_and_no_new_engine():
    """Read-only, and still exactly the S4 engine."""
    body = _code(_func(SCOPE_TARGET_FN)) + _code(_func("_f3_scope_lines"))
    for forbidden in ("makedirs", "mkdir", "remove", "rmdir", "unlink", "rename", "replace(",
                      "shutil", "write", "save_config", "ScanCoordinator", "threading"):
        assert forbidden not in body, forbidden
    assert "RefuseDirectoryCreation" not in body, (
        "the refusal belongs to `_analysis_cache_location_readonly`; restating it here would be "
        "a second policy")


def test_t3_local_and_shared_figures_are_never_added_together():
    """Two caches are two populations. Nothing in this panel may total them.

    One inspection reads one folder, so a combined total is not reachable by construction -- but
    the ban is stated anyway, because "unique media" or "unique analysis" across both caches is
    exactly the figure a later increment would be tempted to invent.
    """
    source = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                               "src", "gui.py"), encoding="utf-8").read()
    for forbidden in ("unique_media", "unique_analysis", "combined_total", "local_plus_shared",
                      "total_across_caches"):
        assert forbidden not in source, forbidden


def test_t4_the_last_run_cache_location_is_still_not_claimed(world, contract_module):
    """Unchanged by this increment, and worth re-asserting because the scope block now answers a
    neighbouring question ("where would a NEW analysis write?") that could be mistaken for it."""
    ns = _ns(world)
    for scope in (LOCAL, SHARED):
        out = ns[HANDLER](world["lib"], True, True, scope)
        assert ns["F3_LOCATION_LAST_RUN_UNAVAILABLE"] in out, scope
        assert "the last completed analysis actually used" not in out.replace(
            ns["F3_LOCATION_LAST_RUN_UNAVAILABLE"], ""), scope


def test_t5_the_would_select_fact_is_about_the_future_not_the_past(world, contract_module):
    """It is a conditional about the NEXT analysis, and it is stated only on the shared scope."""
    ns = _ns(world)
    shared_out = ns[HANDLER](world["lib"], True, True, SHARED)
    local_out = ns[HANDLER](world["lib"], True, True, LOCAL)

    assert ns["F3_SCOPE_WOULD_SELECT"].split("{")[0] in shared_out
    assert ns["F3_SCOPE_WOULD_SELECT"].split("{")[0] not in local_out, (
        "the local scope does not consult the resolver, so it must not answer this")
    assert ns["F3_LOCATION_SELECTED_NOT_INSPECTED"] in local_out


def test_s13_a_withheld_join_on_a_shared_cache_explains_the_scope_split(world, contract_module):
    """The measured limitation, made legible instead of left to be inferred.

    A shared cache normally holds records from several libraries. A window containing only
    out-of-scope records has no source verdict to contribute, A5 withholds axis D for it, and
    `join_window_figures` then withholds the whole join -- so an inspection that positively found
    candidates in some windows publishes NO whole-folder figure.

    That is conservative and it is RELEASED S4 behaviour: correcting it means changing either
    A5's axis-D rule or the join's withholding rule, both of which affect every existing local
    read-out, and this increment is not authorised to redesign S4. What it can do is stop the
    operator reading "not assessed" as a failed probe, so the reason is counted during the
    inspection and stated.
    """
    shared = world["tmp"] / "SharedCache" / "VideoAnalysis"
    # Enough foreign records that whole windows hold nothing in scope.
    for i in range(400):
        _write(shared, 2000 + i, world["tmp"] / "OtherLibrary" / f"foreign_{i:04d}.mp4")
    ns = _ns(world)
    ns["F3_WINDOW_RECORDS"] = 50
    ns["F3_WINDOW_ENTRIES"] = 50
    roots = ns["_f3_media_inventory"](world["lib"])[1]
    acc = ns["_f3_windowed_inspection"](world["shared"], roots, "stage5_cache_v3", True)
    joined, _bytes, axis = ns["_f3_joined_figures"](acc, world["shared"])
    block = "\n".join(ns["_f3_candidate_lines_joined"](acc, world["shared"]))

    assert acc["windows"] > 2
    assert acc["windows_with_no_in_scope_record"] >= 1, (
        "this fixture must produce at least one window with nothing in scope")
    assert axis == "unresolved" and not joined.available
    assert ns["F3_SHARED_SCOPE_WITHHELD_NOTE"].split("{")[0] in block, (
        "the operator is told the figure is not assessed and never told why")
    assert str(acc["windows_with_no_in_scope_record"]) in block
    assert ns["F3_CANDIDATE_NOT_AN_ACTION"] in block, (
        "the standing not-an-authorisation sentence must survive the extra note")


def test_s14_the_scope_split_note_is_absent_when_it_is_not_the_reason(world, contract_module):
    """Control. The note must not appear on an inspection where every window had scope.

    Without this the note would read as boilerplate attached to every withheld figure, which is
    exactly as uninformative as the bare "not assessed" it replaces.
    """
    ns = _ns(world)
    roots = ns["_f3_media_inventory"](world["lib"])[1]
    # A single window, every record in scope or present: nothing is withheld for scope reasons.
    acc = ns["_f3_windowed_inspection"](world["local"], roots, "stage5_cache_v3", True)
    block = "\n".join(ns["_f3_candidate_lines_joined"](acc, world["local"]))

    assert acc["windows_with_no_in_scope_record"] == 0
    assert ns["F3_SHARED_SCOPE_WITHHELD_NOTE"].split("{")[0] not in block
