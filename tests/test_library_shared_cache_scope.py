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
from beatsync_fork import library_cache_report as a5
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
#: The shipped A5 module, for the structural assertion in `test_u3`.
_SRC_A5 = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "src", "beatsync_fork", "library_cache_report.py")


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


# [R14 shared-cache R2 / F1] `test_s13` and `test_s14` were here. They asserted that a withheld
# join on a shared cache EXPLAINED itself as a scope split -- a note V1 added because such a join
# was withheld at all. R2 removed the cause: a window of only out-of-scope records is a
# positively established empty population and now contributes an exact zero, so the join is
# available and there is nothing to explain. The tests are deleted rather than loosened, because
# a test that asserts the shape of an excuse for a fixed defect is worse than no test: it would
# fail the moment the defect was fixed, which is exactly what happened.
# Group U below asserts the behaviour that replaced them.

# =============================================================================================
# GROUP U -- R2: the aggregation correction, the whole-inspection scope summary, and identity
#
# V1 shipped the scope selection and it worked. What it could not do was report a shared cache
# usefully: a window holding only records from another library was treated as an UNRESOLVED
# in-scope assessment, A5 withheld axis D for it, and one such window withheld the whole join.
# Measured on the 1 860-record acceptance fixture -- windows 1 and 10 found 37 and 2 candidates,
# windows 2-9 held only foreign records, and the published whole-folder figure was
# `not assessed`, hiding 39 candidates and 8 152 bytes that a single unbounded pass over the
# same folder reports without difficulty.
#
# R2 corrects the distinction in A5 rather than papering over it in the panel.
# =============================================================================================


def _unbounded(ns, cache, roots, contract):
    """One A3 pass over the WHOLE folder, so the population is the folder and not a window."""
    return a3.read_records(
        str(cache), is_record_name=ac.is_record_name, contract=contract,
        inspection_roots=roots, max_entries=50_000, max_records=50_000,
        max_record_bytes=1_000_000, max_total_bytes=500_000_000, max_reported_names=50_000)


def test_u1_a_foreign_only_window_is_an_established_zero_not_an_unknown(world, contract_module):
    """F1, at the A5 level: the distinction itself.

    A window whose every record resolves OUTSIDE the verified roots has no eligible candidate
    population. That is evidence of an absence, not an absence of evidence, and A5 already
    treats its mirror image this way -- a window whose every source A1 saw reports 0 EXACT.
    """
    ns = _ns(world)
    roots = ns["_f3_media_inventory"](world["lib"])[1]
    only_foreign = world["tmp"] / "ForeignOnlyCache"
    only_foreign.mkdir()
    for i in range(10):
        _write(only_foreign, 4000 + i, world["tmp"] / "OtherLibrary" / f"f_{i}.mp4")
    inv = _unbounded(ns, only_foreign, roots, contract_module)
    # `sources_requested=True` is REQUIRED from the final increment onward, and supplying it is
    # the point rather than an accommodation: the operator asking for the source half is what
    # makes "no source is missing here" a finding this pass is allowed to publish. Group V's
    # `test_v1` is the control -- the identical observation with the opt-in withheld.
    buckets = a5.estimate_reclaimable(a5.bind_observation(
        inventory=inv, source_verdicts=(), library_roots=roots, record_identity_now={},
        sources_requested=True))

    assert inv.scope_assessed and inv.scope_counts.get(a3.SCOPE_IN, 0) == 0
    assert inv.scope_counts.get(a3.SCOPE_OUT, 0) == 10
    assert buckets.confirmed_missing.value == 0, buckets.confirmed_missing
    assert buckets.confirmed_missing.exactness == a5.EXACT
    assert buckets.candidate_count.value == 0, "D' must follow axis D, not re-derive it"
    assert buckets.candidate_count.exactness == a5.EXACT
    assert "scope_counts" in (buckets.confirmed_missing.population or ""), (
        "the zero must cite the structured observation it rests on")


@pytest.mark.parametrize("case", ["no-root", "unknown-scope", "unjoinable", "unstable",
                                  "scope-not-assessed"])
def test_u2_everything_that_is_not_a_proof_still_withholds(world, contract_module, case):
    """The predicate must be hard to satisfy. Each case removes exactly one of its conditions.

    This is the control for `test_u1`: without it, "A5 reports zero" would be indistinguishable
    from "A5 reports zero whenever it has nothing to say", which is the defect inverted.
    """
    ns = _ns(world)
    roots = ns["_f3_media_inventory"](world["lib"])[1]
    folder = world["tmp"] / f"Case_{case}"
    folder.mkdir()
    for i in range(6):
        _write(folder, 5000 + i, world["tmp"] / "OtherLibrary" / f"f_{i}.mp4")

    if case == "no-root":
        inv = _unbounded(ns, folder, (), contract_module)
        supplied_roots = ()
    else:
        inv = _unbounded(ns, folder, roots, contract_module)
        supplied_roots = roots
        if case == "unknown-scope":
            inv.scope_counts[a3.SCOPE_UNKNOWN] = 1
        elif case == "unjoinable":
            # A record whose recorded path A5 cannot key: its source state is unknown HERE.
            object.__setattr__(inv.records[0], "source_path", "not-an-absolute-path")
        elif case == "unstable":
            # `unstable` is a derived property (`vanished or changed`), so the underlying
            # observation is set -- a test that assigned the property would be asserting
            # against a shape A3 cannot actually produce.
            object.__setattr__(inv, "changed", ("some_record.json",))
            assert inv.unstable, "the fixture did not actually make the pass unstable"
        elif case == "scope-not-assessed":
            object.__setattr__(inv, "scope_assessed", False)

    # The opt-in is granted in EVERY case here, so each case is withheld by the one condition it
    # actually removes. Omitting it would let condition 0 withhold all five, and the parametrised
    # control would then prove nothing about the conditions it names.
    buckets = a5.estimate_reclaimable(a5.bind_observation(
        inventory=inv, source_verdicts=(), library_roots=supplied_roots,
        record_identity_now={}, sources_requested=True))
    assert buckets.confirmed_missing.value is None, (
        f"{case}: a figure was published where nothing was established")
    assert buckets.candidate_count.value is None, case


def test_u3_the_predicate_reads_no_explanatory_string():
    """Structural: the gate is built from observations, never from prose.

    A figure that depended on a note could be changed by an editorial pass, which is precisely
    the kind of coupling this repository keeps finding and removing.
    """
    with open(_SRC_A5, encoding="utf-8") as fh:
        source = fh.read()
    start = source.index("def _positively_empty_eligible_population")
    body = source[start:source.index("\ndef ", start + 10)]
    code = "\n".join(line for line in body.splitlines()
                     if not line.strip().startswith(("#", '"""', "*", "1.", "2.", "3.", "4.",
                                                     "5.", "6.")))
    for forbidden in ("withheld_reason", "F3_SOURCES", ".notes", "detail"):
        assert forbidden not in code, f"the predicate inspects {forbidden!r}"
    for required in ("scope_assessed", "scope_counts", "_verified_root_keys", "SCOPE_IN",
                     "SCOPE_OUT", "unstable"):
        assert required in body, f"the predicate does not consult {required!r}"


def test_u4_the_full_fixture_publishes_its_established_candidates(world, contract_module):
    """F1's product requirement, on a many-window population.

    The expected figures are NOT trusted: they are re-derived from A3's own scope counts and
    A1's own finalised verdicts, and the windowed join is required to agree with a single
    unbounded pass over the same folder.
    """
    shared = world["tmp"] / "SharedCache" / "VideoAnalysis"
    for i in range(600):
        _write(shared, 6000 + i, world["tmp"] / "OtherLibrary" / f"bulk_{i:04d}.mp4")
    ns = _ns(world)
    roots = ns["_f3_media_inventory"](world["lib"])[1]

    whole = _unbounded(ns, world["shared"], roots, contract_module)
    verdicts, _notes = ns["_f3_source_verdicts"](whole.records, roots)
    single = a5.estimate_reclaimable(a5.bind_observation(
        inventory=whole, source_verdicts=verdicts, library_roots=roots,
        record_identity_now=ns["_f3_record_identities"](world["shared"], whole.records)))

    ns2 = _ns(world)
    ns2["F3_WINDOW_RECORDS"] = 50
    ns2["F3_WINDOW_ENTRIES"] = 50
    acc = ns2["_f3_windowed_inspection"](world["shared"], roots, contract_module, True)
    joined, joined_bytes, axis = ns2["_f3_joined_figures"](acc, world["shared"])

    assert acc["windows"] > 5, "the fixture must span many windows"
    assert acc["windows_with_no_in_scope_record"] >= 1, "and some must hold only foreign records"
    assert axis == "available", f"the join withheld what a single pass establishes: {axis}"
    assert joined.value == single.candidate_count.value, (
        f"windowed {joined.value} != single pass {single.candidate_count.value}")
    assert joined_bytes.value == single.candidate_bytes.value
    assert joined.value == world["shared_missing_in_lib"], joined.value
    # Multi-window results may remain labelled floors -- that is explicitly allowed.
    assert joined.exactness in (a5.EXACT, a5.LOWER_BOUND)


def test_u5_an_entirely_foreign_cache_reports_zero_truthfully(world, contract_module):
    """Not withheld, and not silent: zero candidates, with the out-of-scope population stated."""
    foreign = world["tmp"] / "AllForeignCache"
    foreign.mkdir()
    for i in range(120):
        _write(foreign, 7000 + i, world["tmp"] / "OtherLibrary" / f"x_{i:03d}.mp4")
    ns = _ns(world)
    roots = ns["_f3_media_inventory"](world["lib"])[1]
    acc = ns["_f3_windowed_inspection"](str(foreign), roots, contract_module, True)
    joined, _bytes, axis = ns["_f3_joined_figures"](acc, str(foreign))
    summary = "\n".join(ns["_f3_summary_lines"](acc, world["lib"], str(foreign), 3, 4096,
                                                SHARED))

    assert axis == "available" and joined.value == 0
    assert "120" in summary, "the out-of-scope population must be reported, not merely implied"
    assert "OUTSIDE the inspected library" in summary


def test_u6_the_whole_inspection_scope_population_is_joined_not_the_last_window(world,
                                                                                contract_module):
    """F2. The detailed block is the last window; the SUMMARY must cover the inspection."""
    shared = world["tmp"] / "SharedCache" / "VideoAnalysis"
    for i in range(400):
        _write(shared, 8000 + i, world["tmp"] / "OtherLibrary" / f"g_{i:04d}.mp4")
    ns = _ns(world)
    ns["F3_WINDOW_RECORDS"] = 50
    ns["F3_WINDOW_ENTRIES"] = 50
    roots = ns["_f3_media_inventory"](world["lib"])[1]
    acc = ns["_f3_windowed_inspection"](world["shared"], roots, contract_module, True)
    summary = "\n".join(ns["_f3_summary_lines"](acc, world["lib"], world["shared"], 3, 4096,
                                                SHARED))

    whole = _unbounded(ns, world["shared"], roots, contract_module)
    expected_out = int(whole.scope_counts.get(a3.SCOPE_OUT, 0))
    last_window_out = int((acc["last_inventory"].scope_counts or {}).get(a3.SCOPE_OUT, 0))

    assert acc["windows"] > 5
    assert expected_out > last_window_out, "the fixture must make the two differ"
    assert f"{expected_out}" in summary, (
        f"the summary reports {last_window_out} (the last window) rather than {expected_out}")
    assert "OUTSIDE the inspected library" in summary
    # Records are assessed exactly once, so the joined population cannot double-count.
    assert acc["records_assessed"] == whole.records_recognised


def test_u7_the_detailed_block_is_still_labelled_the_last_window(world, contract_module):
    """F2 keeps the detailed block honest: it describes the LAST WINDOW, and says so."""
    shared = world["tmp"] / "SharedCache" / "VideoAnalysis"
    for i in range(300):
        _write(shared, 9900 + i, world["tmp"] / "OtherLibrary" / f"h_{i:04d}.mp4")
    ns = _ns(world)
    ns["F3_WINDOW_RECORDS"] = 50
    ns["F3_WINDOW_ENTRIES"] = 50
    out = ns[HANDLER](world["lib"], True, True, SHARED)
    assert ns["F3_DETAIL_LAST_WINDOW"] in out
    assert ns["F3_DETAIL_WHOLE_FOLDER"] not in out


# ------------------------------------------------- F3: identity and location wording

def test_u8_a_shared_folder_that_is_a_junction_onto_the_local_cache_is_refused(world,
                                                                               contract_module):
    """F3's directly relevant case, and the one a name comparison alone does not see.

    The configured shared folder is a real NTFS junction whose target is this installation's own
    cache. Its typed name differs from the local one, so V1's comparison -- which resolved only
    the LOCAL side -- passed it, and the local records would have been published under a SHARED
    heading. Both sides are resolved now.
    """
    link = world["tmp"] / "SharedViaJunction"
    _junction(link, world["local"])
    assert os.path.realpath(str(link)) == os.path.realpath(world["local"]), (
        "the junction does not actually point at the local cache; this test proves nothing")
    _config(world["config"], link, enabled=True)
    ns = _ns(world, folder=str(link))

    with _RecordReaderSpy() as spy:
        out = ns[HANDLER](world["lib"], True, True, SHARED)

    assert spy.calls == [], (
        "the LOCAL cache was read and would have been reported as the shared one")
    assert ns["F3_SHARED_IS_LOCAL"] in out
    assert "local_only_gone" not in out, "a local record surfaced under the shared scope"


def test_u9_a_genuinely_separate_junctioned_shared_folder_is_still_allowed(world,
                                                                           contract_module):
    """The control for u8. Reaching one shared folder through a junction is the whole feature;
    refusing every junction would break the supported setup instead of the dangerous one."""
    real = world["tmp"] / "RealSeparateShared"
    real.mkdir()
    for i in (10, 11):
        _write(real, i, world["tmp"] / "Library" / f"shared_gone_{i}.mp4")
    link = world["tmp"] / "SharedSeparateLink"
    _junction(link, real)
    _config(world["config"], link, enabled=True)
    ns = _ns(world, folder=str(link))

    with _RecordReaderSpy() as spy:
        out = ns[HANDLER](world["lib"], True, True, SHARED)

    assert len(spy.calls) >= 1, "a legitimately junctioned shared folder must still be readable"
    assert ns["F3_SHARED_IS_LOCAL"] not in out
    assert ns["F3_SCOPE_RESOLVED_ELSEWHERE"].split("{")[0] in out


def test_u10_the_resolver_answer_is_not_contradicted_by_a_generic_not_inspected(world,
                                                                                contract_module):
    """F3's wording defect: the shared read-out stated the folder a new analysis would select,
    and then a later generic line said that same fact was NOT INSPECTED."""
    ns = _ns(world)
    shared_out = ns[HANDLER](world["lib"], True, True, SHARED)
    local_out = ns[HANDLER](world["lib"], True, True, LOCAL)

    assert ns["F3_SCOPE_WOULD_SELECT"].split("{")[0] in shared_out
    assert ns["F3_LOCATION_SELECTED_NOT_INSPECTED"] not in shared_out, (
        "the resolver was consulted and its answer printed; the generic NOT INSPECTED line "
        "contradicts it")
    # The local scope still does not consult the resolver, so there the fact IS uninspected.
    assert ns["F3_LOCATION_SELECTED_NOT_INSPECTED"] in local_out
    assert ns["F3_SCOPE_WOULD_SELECT"].split("{")[0] not in local_out


def test_u11_the_panel_heading_does_not_claim_local_only_under_the_shared_scope(world,
                                                                                contract_module):
    ns = _ns(world)
    shared_out = ns[HANDLER](world["lib"], True, True, SHARED)
    assert "local only" not in shared_out.lower().split("where the analysis cache is")[0], (
        "the read-out still titles itself local-only while reporting the shared cache")
    assert ns["F3_RECORDS_HEADING_SHARED"] in shared_out


def test_u12_a_configuration_change_during_a_continuation_does_not_switch_folders(world,
                                                                                   contract_module
                                                                                   ):
    """The folder is bound ONCE. A Settings change mid-inspection must not silently redirect it,
    and must not cause observations from two folders to be published as one."""
    shared = world["tmp"] / "SharedCache" / "VideoAnalysis"
    for i in range(300):
        _write(shared, 9000 + i, world["tmp"] / "Library" / f"late_gone_{i:04d}.mp4")
    other = world["tmp"] / "OtherSharedCache"
    other.mkdir()
    for i in range(5):
        _write(other, 9500 + i, world["tmp"] / "Library" / f"other_cache_{i}.mp4")

    ns = _ns(world)
    ns["F3_WINDOW_RECORDS"] = 50
    ns["F3_WINDOW_ENTRIES"] = 50
    roots = ns["_f3_media_inventory"](world["lib"])[1]
    reader = a3.read_records
    seen = {"dirs": set(), "n": 0}

    def watched(cache_dir, **kw):
        seen["dirs"].add(os.path.normcase(os.path.abspath(str(cache_dir))))
        seen["n"] += 1
        if seen["n"] == 2:
            # The operator reconfigures the shared folder mid-inspection.
            _config(world["config"], other, enabled=True)
        return reader(cache_dir, **kw)

    a3.read_records = watched
    try:
        acc = ns["_f3_windowed_inspection"](world["shared"], roots, contract_module, True)
    finally:
        a3.read_records = reader

    assert acc["windows"] > 2
    assert seen["dirs"] == {os.path.normcase(os.path.abspath(world["shared"]))}, (
        f"the inspection switched folders mid-continuation: {seen['dirs']}")
    assert "other_cache_" not in "".join(
        str(getattr(c, "source_path", "")) for c in (acc.get("candidates") or ()))


# =============================================================================================
# Group V -- the final bounded correctness checks
#
# Two narrow edge cases in the R2 aggregation correction, both REPRODUCED against the committed
# R2 tree before anything was changed, plus the wording that correction made obsolete.
#
#   A. the predicate read A3's `inspection_roots` and `scope_counts`, neither of which is a
#      statement that the operator asked for the source half -- so a pass forbidden to look at a
#      single source file still published `0 records (exact)`;
#   B. A3 bumps `scope_counts` only inside the parsed-payload branch, so a positively classified
#      SUBSET passed as proof about the WHOLE consumed population;
#   C. the record checkbox still promised the pass "never targets the shared analysis-cache
#      folder", printed directly above the selector that offers it.
#
# `test_v4` is the one that matters most: it is the regression guard for the FIRST attempt at B,
# which used `records_recognised` as its denominator and so rebuilt the very defect R2 corrected.
# =============================================================================================


def test_v1_a_pass_that_was_never_allowed_to_look_publishes_no_measured_zero(world,
                                                                             contract_module):
    """A: consent is carried, never deduced from the evidence.

    The control for `test_u1`: the SAME observation over the SAME shape of entirely foreign
    folder, with the one difference that the operator did not tick the source box. Every one of
    conditions 1-7 is satisfied here -- verified roots, scope assessed, no in-scope record, no
    stray key, a stable joinable pass, a fully accounted parse ledger -- which is exactly why the
    opt-in has to be its own condition: the evidence cannot distinguish these two cases, and only
    the request can.
    """
    ns = _ns(world)
    roots = ns["_f3_media_inventory"](world["lib"])[1]
    folder = world["tmp"] / "ForeignNoOptIn"
    folder.mkdir()
    for i in range(10):
        _write(folder, 6000 + i, world["tmp"] / "OtherLibrary" / f"f_{i}.mp4")
    inv = _unbounded(ns, folder, roots, contract_module)

    granted = a5.estimate_reclaimable(a5.bind_observation(
        inventory=inv, source_verdicts=(), library_roots=roots, record_identity_now={},
        sources_requested=True))
    withheld = a5.estimate_reclaimable(a5.bind_observation(
        inventory=inv, source_verdicts=(), library_roots=roots, record_identity_now={}))

    assert granted.confirmed_missing.value == 0, "the opt-in case is test_u1 and must still hold"
    assert granted.confirmed_missing.exactness == a5.EXACT
    assert withheld.confirmed_missing.value is None, (
        "a measured zero was published for a source question nobody asked")
    assert withheld.confirmed_missing.exactness != a5.EXACT
    assert withheld.candidate_count.value is None, "D-prime must follow axis D here too"
    assert withheld.candidate_bytes.value is None, (
        "a byte total is a measurement and must be withheld with the count it belongs to")


@pytest.mark.parametrize("supplied", [False, None, 0, "", "yes", 1, "true"])
def test_v2_only_the_boolean_true_is_consent(supplied, world, contract_module):
    """A: `is True`, so nothing that merely looks true can stand in for a tick.

    `"yes"`, `1` and `"true"` are the cases that matter: all three are truthy, and a truthiness
    test would read any of them as permission. The record and source gates in `gui.py` have used
    `is not True` since S1 for this reason, and the figure must not be laxer than the probe.
    """
    ns = _ns(world)
    roots = ns["_f3_media_inventory"](world["lib"])[1]
    folder = world["tmp"] / f"Consent_{abs(hash(repr(supplied))):x}"
    folder.mkdir()
    for i in range(8):
        _write(folder, 6100 + i, world["tmp"] / "OtherLibrary" / f"f_{i}.mp4")
    inv = _unbounded(ns, folder, roots, contract_module)

    obs = a5.bind_observation(inventory=inv, source_verdicts=(), library_roots=roots,
                              record_identity_now={}, sources_requested=supplied)
    assert obs.sources_requested is False, (
        f"{supplied!r} was carried as consent; only the boolean True may be")
    assert a5.estimate_reclaimable(obs).confirmed_missing.value is None


def test_v3_a_subset_that_could_be_scoped_is_not_proof_about_the_whole_population(
        world, contract_module):
    """B: positively foreign records beside recognised records that never reached the classifier.

    The six unscopeable records are recognised, consumed and charged -- they are simply not
    parseable, so `_classify_scope` is never called for them and conditions 3, 4 and 5 cannot
    see them at all. Any one of them could name a source inside the inspected library, so the
    eligible population is not established as empty and the figure is withheld.
    """
    ns = _ns(world)
    roots = ns["_f3_media_inventory"](world["lib"])[1]
    folder = world["tmp"] / "ForeignPlusUnknown"
    folder.mkdir()
    for i in range(20):
        _write(folder, 6200 + i, world["tmp"] / "OtherLibrary" / f"f_{i}.mp4")
    for i in range(6300, 6304):          # malformed: truncated JSON
        (folder / _name(i)).write_text(
            '{"cache_contract": "stage5_cache_v3", "video_file": ', encoding="utf-8")
    for i in range(6400, 6402):          # valid JSON that is not an object
        (folder / _name(i)).write_text('["not", "an", "object"]', encoding="utf-8")
    inv = _unbounded(ns, folder, roots, contract_module)

    scoped = sum(inv.scope_counts.values())
    assert inv.scope_counts.get(a3.SCOPE_IN, 0) == 0, "nothing in scope -- conditions 3-5 pass"
    assert inv.scope_counts.get(a3.SCOPE_OUT, 0) == 20
    assert set(inv.scope_counts) == {a3.SCOPE_OUT}, "no stray scope key -- condition 4 passes"
    assert inv.records_attempted == 26, inv.records_attempted
    assert scoped == 20, "six consumed records never reached the scope question"
    assert sum(v for k, v in inv.parse_counts.items() if k != a3.PARSE_OK) == 6

    buckets = a5.estimate_reclaimable(a5.bind_observation(
        inventory=inv, source_verdicts=(), library_roots=roots, record_identity_now={},
        sources_requested=True))
    assert buckets.confirmed_missing.value is None, (
        "a classified subset was published as proof about the whole consumed population")
    assert buckets.candidate_count.value is None
    assert buckets.candidate_bytes.value is None
    # And axis G still reports what it genuinely established. Withholding D must not suppress
    # the scope finding, which is the useful half of a foreign-cache read-out.
    assert buckets.out_of_scope.value == 20, buckets.out_of_scope


def test_v4_the_accounting_check_does_not_withhold_an_ordinary_continuation_window(
        world, contract_module):
    """B, the regression guard -- and the reason this test exists at all.

    The first attempt at `test_v3`'s condition compared `sum(scope_counts.values())` against
    `records_recognised`, which looked obviously right and was measurably wrong: a window
    RECOGNISES the record past its ceiling in order to detect the ceiling, then commits its
    cursor before it and leaves that record to the next window. So every full window reports
    `records_recognised == max_records + 1` against `records_attempted == max_records`, the
    comparison failed on every window, and windows 2-9 of the 1 860-record fixture went straight
    back to `not assessed` with the joined figure `unresolved` -- the exact aggregation defect R2
    was raised to correct, rebuilt by a safety check meant to narrow it.

    So this asserts the ledger shape directly, on a real bounded window, and then asserts that
    such a window still qualifies. A whole-folder total per continuation window is precisely what
    condition 7 must NOT require.
    """
    ns = _ns(world)
    roots = ns["_f3_media_inventory"](world["lib"])[1]
    folder = world["tmp"] / "ManyForeign"
    folder.mkdir()
    for i in range(60):
        _write(folder, 6500 + i, world["tmp"] / "OtherLibrary" / f"f_{i}.mp4")

    window = a3.read_records(
        str(folder), is_record_name=ac.is_record_name, contract=contract_module,
        inspection_roots=roots, resume_after="", max_entries=1_000, max_records=25,
        max_record_bytes=1_000_000, max_total_bytes=50_000_000, max_reported_names=25)

    assert window.records_attempted == 25, window.records_attempted
    assert window.records_recognised == 26, (
        "the look-ahead that detects the ceiling is the whole point of this test")
    assert window.entries_consumed == 25, "the cursor commits BEFORE the look-ahead record"
    assert sum(window.scope_counts.values()) == 25
    assert window.records_recognised != sum(window.scope_counts.values()), (
        "recognition is not an accounting denominator, and this is why")

    buckets = a5.estimate_reclaimable(a5.bind_observation(
        inventory=window, source_verdicts=(), library_roots=roots, record_identity_now={},
        sources_requested=True))
    assert buckets.confirmed_missing.value == 0, (
        "an ordinary bounded continuation window was withheld; this rebuilds the R2 defect")
    assert buckets.confirmed_missing.exactness == a5.EXACT


def test_v5_the_accounting_reads_the_parse_ledger_and_not_recognition():
    """B, structurally: the denominator is pinned, from A5's own source.

    `test_v4` catches the regression on this repository's fixtures. This catches it on a fixture
    nobody has written yet, by asserting what the predicate is allowed to read -- the same
    discipline `test_u3` applies to explanatory strings.
    """
    # `_func` resolves names in `gui.py`; this predicate lives in A5, so the node is taken from
    # A5's own source. `_code` then strips the docstring and `ast.unparse` drops every comment,
    # so the prose above the predicate -- which names `records_recognised` at length, explaining
    # why it is wrong -- cannot satisfy or break a single assertion below.
    with open(_SRC_A5, encoding="utf-8") as handle:
        a5_tree = ast.parse(handle.read())
    node = next(n for n in ast.walk(a5_tree) if isinstance(n, ast.FunctionDef)
                and n.name == "_positively_empty_eligible_population")
    body = _code(node)
    assert "parse_counts" in body, "condition 7 must read A3's parse ledger"
    assert "PARSE_OK" in body
    assert "records_recognised" not in body, (
        "recognition includes the ceiling look-ahead and must not be an accounting denominator")


def test_v6_the_record_opt_in_no_longer_promises_a_local_only_pass():
    """C: the obsolete claims are gone, and the limit that is still true is still stated."""
    ns = load_f3()
    label = ns["LABEL_LIBRARY_INVENTORY_RECORDS"]
    info = ns["INFO_LIBRARY_INVENTORY"]

    assert "never targets the shared" not in label, (
        "the panel promised something the cache selector makes false")
    assert "OWN LOCAL" not in label
    assert "off by default" in label, "the default-off statement is load-bearing and stays"
    assert "NAMES" in label, "the alias limit is still true and still worth reading twice"

    assert "Only the record half is bound to this installation" not in info
    assert "it targets this installation's own local cache folder" not in info
    assert "optionally of this installation's own local analysis-cache records" not in info
    for kept in ("Nothing here deletes, moves, creates or changes any file or folder",
                 "**The Media Library half inspects the folder you supply, whichever folder "
                 "that is.**",
                 "**Record reading is off by default.**",
                 "they do not prove the two folders are different storage",
                 "The Discarded folder is not part of this read-out"):
        assert kept in info, f"an unrelated statement was lost from the panel copy: {kept!r}"


def test_v7_both_default_off_opt_ins_and_every_input_position_are_preserved():
    """C: wording only. The widget set and its order are asserted, not described.

    "No GUI redesign" is checked rather than promised: the Media Library accordion's inputs are
    read out of `create_ui`'s own AST, in source order, and pinned as an exact list -- so adding,
    removing, reordering or re-defaulting a control fails here even if every label still reads
    correctly.
    """
    gui_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "src", "gui.py")
    with open(gui_path, encoding="utf-8") as handle:
        tree = ast.parse(handle.read())
    create_ui = next(node for node in ast.walk(tree)
                     if isinstance(node, ast.FunctionDef) and node.name == "create_ui")

    found = []
    for node in ast.walk(create_ui):
        if not isinstance(node, ast.Assign) or not isinstance(node.value, ast.Call):
            continue
        target = node.targets[0]
        if not isinstance(target, ast.Name) or not target.id.startswith("library_inventory"):
            continue
        func = node.value.func
        kind = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "?")
        kwargs = {kw.arg: kw.value for kw in node.value.keywords}
        default = kwargs.get("value")
        found.append((target.id, kind,
                      default.value if isinstance(default, ast.Constant) else None))

    assert found == [
        ("library_inventory_folder", "Textbox", None),
        ("library_inventory_records", "Checkbox", False),
        ("library_inventory_sources", "Checkbox", False),
        ("library_inventory_scope", "Radio", None),
        ("library_inventory_btn", "Button", None),
        ("library_inventory_box", "Textbox", None),
    ], found


def test_v8_both_rendered_blocks_carry_the_opt_in(world, contract_module):
    """A, in the rendered read-out -- and at BOTH of the panel's `bind_observation` call sites.

    There are two, they produce different parts of one screen, and they failed together: the
    windowed inspection that feeds the SUMMARY, and the detailed block that re-binds the last
    window's own evidence. Fixing either alone would leave a read-out whose two halves disagree
    about whether a zero was measured, which is worse than the defect.

    Driven through `_f3_windowed_inspection` / `_f3_summary_lines` / `_f3_record_lines` rather
    than the whole handler, following `test_u5`: the handler's scope resolution needs a real
    filesystem, and this test is about the figures, not about path resolution.

    Read under the LOCAL scope deliberately. `sources_requested` is a statement about the
    REQUEST, so it is scope-independent, and the local scope needs no resolver -- which keeps
    this test about the opt-in rather than about path resolution. The shared scope's own figures
    are `test_u5` and `test_u6`. (Configuring this folder as the SHARED cache and then reading it
    locally is refused instead, by R2's alias check -- correctly, and measured while writing
    this.)
    """
    foreign = world["tmp"] / "ForeignBothBlocks"
    foreign.mkdir()
    for i in range(12):
        _write(foreign, 6600 + i, world["tmp"] / "OtherLibrary" / f"f_{i}.mp4")
    ns = _ns(world)
    roots = ns["_f3_media_inventory"](world["lib"])[1]

    for requested, measured_expected in ((False, False), (True, True)):
        acc = ns["_f3_windowed_inspection"](str(foreign), roots, contract_module, requested)
        summary = "\n".join(ns["_f3_summary_lines"](acc, world["lib"], str(foreign), 3, 4096,
                                                    LOCAL))
        # In windowed mode the record half returns `{'lines': [...], 'acc': ...}`, because the
        # caller needs the accumulation as well as the text. Joining the mapping itself would
        # silently join its KEYS and assert against `'lines\nacc'`.
        produced = ns["_f3_record_lines"](str(foreign), roots, requested, True)
        detail = "\n".join(produced["lines"] if isinstance(produced, dict) else produced)

        # Only the SOURCE axes, by their own printed labels. A blanket search for
        # "0 records (exact)" over either block is wrong and was measured wrong: the detailed
        # block legitimately carries other axes' established zeros -- axis F's
        # "obsolete: 0 records (exact)" over 12 fully covered records, axis E's resolvable-path
        # zero -- and none of those depends on the source opt-in.
        axes = {
            "summary": [ln for ln in summary.splitlines()
                        if "confirmed-missing candidate:" in ln
                        or "candidate record bytes:" in ln],
            "detailed block": [ln for ln in detail.splitlines()
                               if "D source confirmed missing:" in ln
                               or "D' candidates:" in ln
                               or "D' candidate record bytes:" in ln],
        }
        for block, lines in axes.items():
            assert lines, f"the {block} printed no source-axis line at all"
            joined = " | ".join(lines)
            if measured_expected:
                assert "(exact)" in joined, (
                    f"the {block} withheld a population the opt-in established -- that is R2")
                assert "0 records (exact)" in joined
            else:
                assert "(exact)" not in joined, (
                    f"the {block} published a measured source figure for an unasked question: "
                    f"{joined}")
                assert "not assessed" in joined, (
                    f"the {block} must SAY the question was not put, not merely omit a figure")

        # Axis G is unaffected in BOTH cases, and that is the point of the feature: which records
        # belong to the inspected library is a scope fact the operator may see without
        # authorising a single source probe.
        assert "12 records (exact)" in detail, (
            "withholding the source axis must not suppress the scope finding beside it")
