# Claude instruction set — map

Three layers, by how often Claude needs them:

| Layer | Location | Loaded |
|---|---|---|
| Constitution | root `CLAUDE.md` | always |
| Operating policies | `.claude/rules/operating-policies.md` | always (deliberately unscoped) |
| Subsystem rules | `.claude/rules/*.md` with `paths:` frontmatter | conditionally — see below |
| Reference / history | `docs/claude/*.md` | on demand, never injected |

**What "conditionally" means.** A `paths:` rule enters context when Claude works with a matching file
through the file operations that trigger rule matching — currently documented as **Read, Write and
Edit**. Reaching a path some other way does not activate its rule: a `grep`, a `git show`, a build
command or a shell script that merely mentions a matching path loads nothing. The root `CLAUDE.md`
therefore instructs that a file about to be changed through Bash, a script or `git apply` is Read
first (or its rule Read explicitly), so the contract is in context before the mutation.

## Subsystem rules

| Rule | Scoped to (abridged) |
|---|---|
| `pipeline-core.md` | `src/video_processor.py`, `src/ffmpeg_processing.py`, `src/auto_mode/stage{1,2,3,4,6}*.py`, `src/auto_mode/__init__.py`, `src/logger.py`, `src/paths.py`, `src/gpu_cpu_utils.py`, `src/beatsync_fork/ffmpeg_diagnostics.py` + their tests |
| `l2-stage-cache.md` | `src/beatsync_fork/stage_cache.py`, `src/auto_mode/__init__.py`, `tests/test_stage_cache.py`, `tests/test_l2_stage3_cache_identity.py` |
| `stage5-worker.md` | `src/video_analysis.py`, `src/auto_mode/stage5_qwen_scene_worker.py`, `src/beatsync_fork/qwen_progress.py`, `tests/test_qwen_*.py`, `tests/test_media_neutral_semantics.py` |
| `stage5-cache-identity.md` | `src/video_analysis.py`, `tests/test_stage5_cache_identity.py`, `tests/test_fingerprint.py` |
| `stage5-cache-durability.md` | `src/video_analysis.py`, `tests/test_stage5_cache_{durability,completion}.py` |
| `stage5-reporting.md` | `src/video_analysis.py`, `tests/test_stage5_reporting_truth.py`, `tests/test_qwen_scalar_boundary.py` |
| `creative-controls.md` | `src/beatsync_fork/{creative,variation,deterministic_view}.py`, `src/auto_mode/stage{4,6}*.py` + their tests |
| `creative-presets.md` | `src/beatsync_fork/presets.py`, `tests/test_creative_presets.py` |
| `freestyle.md` | `src/beatsync_fork/freestyle.py`, `tests/test_freestyle.py` |
| `director.md` | `src/beatsync_fork/director.py`, `tests/test_director.py` |
| `variant-lab.md` | `src/beatsync_fork/{variant_lab,creative_recipe}.py` + their tests |
| `render-worker.md` | `src/beatsync_fork/render_worker.py`, `tests/test_render_{worker,cancellation}.py`, `tests/test_stage5_cancellation.py` |
| `raw-cutter-storage.md` | `src/beatsync_fork/disk_guard.py`, `src/raw_cutter_export.py`, `src/beatsync_fork/raw_cutter_batch.py`, `tests/test_raw_cutter_disk_full.py` — what a full output volume means (R4-D): the classification, the one floor, the stop, the outcome and terminal vocabulary, and the bounded manifest checkpoint |
| `shared-analysis-cache.md` | `src/beatsync_fork/analysis_cache.py`, `tests/test_analysis_cache_sharing.py` |
| `library-maintenance-preview.md` | `src/beatsync_fork/library_{inventory,cache_records,cache_report}.py`, `tests/test_library_{maintenance_preview,missing_sample,source_preview}.py` |
| `audio-mixdown.md` | `src/audio_mixdown.py`, `src/beatsync_fork/{audio_mix,smart_mix}.py` + their tests |
| `music-repeat.md` | `src/music_repeater.py`, `src/beatsync_fork/music_repeat.py`, `tests/test_music_repeat.py` |
| `music-playlist.md` | `src/music_playlist_builder.py`, `src/beatsync_fork/music_playlist.py`, `tests/test_music_playlist.py` |
| `auto-repeat.md` | `src/beatsync_fork/auto_repeat.py`, `tests/test_auto_repeat.py` — R7.3's **fourth** overflow mode (item 7a): the smallest repeat count in 1…30 that places every voice clip in full, decided by the shipped planner under `strict` and never by summing durations. Deliberately **not** part of R10 or R16. **R2** added the write-boundary gates and removed the `playlist` flag from `capacity_for` |
| `audio-capacity.md` | `src/beatsync_fork/audio_master.py` — the canonical audio master's format, byte arithmetic, RIFF geometry and the application's **one** capacity calculator, shared by four write boundaries in three runtime modules. Carries the **occupancy vs requirement** distinction a gate turns on, why a gate *predicts* while `decode_write_bound` *bounds* (and why `-fs` exiting 0 means the bound must be checked by size), the two-instrument geometry rule, and why the module is not named `music_playlist` |
| `progress-events.md` | `src/beatsync_fork/{progress,progress_view,qwen_progress}.py`, `tests/test_progress_*.py`, `tests/test_gui_progress_seam.py` |
| `input-gate.md` | `src/beatsync_fork/{input_manager,input_report,input_confirmation,input_session}.py`, `tests/test_input_*.py`, `tests/test_gui_guard_seam.py` |
| `library-preparation.md` | `src/beatsync_fork/library_prep.py`, **`src/video_analysis.py`** (where `classify_library_sources` and the cache seams live), `tests/test_library_preparation.py` |
| `source-verification.md` | `src/beatsync_fork/media_verify.py`, `src/ffmpeg_processing.py` (the FFprobe metadata probe), `tests/test_media_verify.py` |
| `prep-activity.md` | `src/beatsync_fork/prep_activity.py`, `tests/test_prep_activity.py` — the in-flight activity for Scan / Analyze / Verify / Sample; the two diagnostics' mutex gate lives in their frames generators in `src/gui.py` |
| `render-activity.md` | `src/beatsync_fork/render_activity.py`, `tests/test_render_activity.py` — the Render tab's live activity panel and the render control interlocks; the two clocks, the reporter and both interlock handlers live in `src/gui.py`, and the browser tick is the Raw Cutter's `CUT_ACTIVITY_JS` with one broadened selector. **Also the authority on render ADMISSION since R2**: neither render event declares a shared `concurrency_id`, because the lane postponed a competing render instead of refusing one (14 admissions, zero refusals, measured in the real app) |
| `desktop-notifications.md` | `src/beatsync_fork/desktop_notify.py`, `tests/test_desktop_notifications.py` — what a finished-job desktop notification may say; the per-session ledger, the seven terminal points and the five client scripts live in `src/gui.py` |
| `scale-diagnostics.md` | `src/beatsync_fork/input_report.py`, `src/video_processor.py`, `src/video_analysis.py`, `tests/test_scale_diagnostics.py` |
| `fork-package.md` | `src/beatsync_fork/**/*.py`, `tests/test_no_runtime_dependency.py`, `tests/test_fork_identity.py` |
| `clips-preview.md` | `src/beatsync_fork/clips_review.py`, `src/clips_media_server.py`, `tests/test_clips_{review,media_server}.py`, `docs/claude/clips-preview-selector-v1.md` |
| `video-review-transfer.md` | `src/beatsync_fork/transfer_guard.py`, `tests/test_transfer_guard.py`, `tests/test_clips_transfer_overlay.py` |
| `audio-review.md` | `src/beatsync_fork/{audio_review,audio_cutter,audio_library}.py`, `src/audio_media_server.py`, `tests/test_audio_{review,media_server,cutter,preview_tab}.py` |
| `audio-batch.md` | `src/beatsync_fork/{audio_batch,audio_batch_activity}.py`, `src/audio_batch_export.py`, `tests/test_audio_batch{,_loop,_ffmpeg}.py` — R15-B's Folder Batch: the outcome vocabulary, the collision-safe layout, the staged-and-validated publication, the narrow admission mutex, the real child termination, and the three testing tiers |
| `gui-integration.md` | `src/gui.py`, `src/ui_content.py` |
| `test-harness.md` | `tests/**/*.py`, `pytest.ini`, `requirements-dev.txt` |
| `platform-and-packaging.md` | `install.bat`, `run.bat`, `scripts/install.ps1`, `src/logger.py`, `src/paths.py`, `README.md`, `CHANGELOG-FORK.md` |

`src/gui.py` deliberately loads **only** `gui-integration.md`, which carries the cross-cutting GUI
invariants and a routing table to the subsystem rules. Each subsystem rule is scoped to its own
implementation **and its GUI seam test**, so editing `tests/test_gui_guard_seam.py`,
`tests/test_gui_progress_seam.py`, `tests/test_creative_controls_seam.py` or
`tests/test_audio_layers_seam.py` loads the right subsystem contract without attaching all of them to
`gui.py`.

## Reference documents

| Document | Contents |
|---|---|
| `instruction-architecture.md` | why this layout exists, the classification of every original section, and the old → new mapping |
| `stage5-cache-history.md` | the D1-era cache state the D2 identity transition superseded |
| `d0-cold-identity/` | committed raw evidence for the D0 cold cache-identity decision (`ACCEPTED_TRADE_OFF`, 16 workers retained): all 17 measurement slots, the frozen 1815-source manifest, identity-invariance proof, the pre-registration and the harness. `python docs/claude/d0-cold-identity/verify_d0.py` recomputes every median and both digests on bare CPython. |
| `r8-ux-refresh.md` | the R8 UX audit: what was observed in the running UI, the seven-tab restructure, and the two traps (indentation arithmetic, prose tripping a substring guard) it cost |
| `removed-and-superseded.md` | what was dropped rather than relocated, and why it is no longer authoritative |

`CHANGELOG-FORK.md` remains the AGPL-3.0 §5(a) modification record and the per-feature engineering
history; it is not part of the instruction set.
