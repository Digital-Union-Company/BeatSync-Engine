---
paths:
  - "src/gui.py"
  - "src/ui_content.py"
  - "tests/test_gui_guard_seam.py"
  - "tests/test_gui_progress_seam.py"
  - "tests/test_creative_controls_seam.py"
  - "tests/test_audio_layers_seam.py"
  - "tests/test_cut_handoff.py"
---
> Scoped rule. The always-loaded constitution is the root `CLAUDE.md`; operating policies are in
> `.claude/rules/operating-policies.md`.

# GUI integration seams

`src/gui.py` wires every subsystem together, so attaching all the subsystem rules to it would
reproduce the context explosion this layout exists to avoid. This file therefore carries **only the
cross-cutting GUI invariants** plus a routing table: when you touch a particular seam, open the named
subsystem rule. Each subsystem rule is scoped to its own implementation and **its seam test**, so
editing `tests/test_gui_guard_seam.py`, `tests/test_gui_progress_seam.py`,
`tests/test_creative_controls_seam.py` or `tests/test_audio_layers_seam.py` loads the right rule
automatically.

## Cross-cutting invariants

- **Preserve the import prologue.** `from logger import setup_environment; setup_environment()` runs
  before gradio/cupy/cv2 are imported, and the position of later imports is load-bearing. See
  `.claude/rules/pipeline-core.md`.
- **A plain `print()` inside the pipeline is invisible in the UI.** `gui.process_video` redirects
  stdout/stderr into `QuietConsole` (discarded). Emit a structured `ProgressEvent` instead.
- **Never touch a Gradio component from a worker thread.** `event_callback` only calls `queue.put`;
  the generator does all widget updates. A test asserts the callback's only method call is `put`.
- **Stage identity is `event.stage`, an integer.** The old
  `re.search(r"Stage (\d+) is processing", message)` recovery is gone from `gui.py` and must not come
  back; a test asserts its absence.
- **One render gate core, two mutex-owning wrappers, one render at a time (C3-R0 → C3-R1B-b).**
  `_process_video_guarded_unlocked()` is the single authoritative live-source-gate + render body;
  `process_video_guarded()` wraps it for a single render and `render_selected_variants_guarded()`
  for the **2–4-candidate** batch. (Two *wrappers* is a count of entry points and is unrelated to
  the candidate count, which is 2–4.) Both acquire the **process-global `_RENDER_LOCK`** non-blockingly
  and refuse cleanly when it is held — `create_music_video` clears one process-global processing
  dir per render, so two overlapping renders would delete each other's in-flight clips. Both
  events declare **no shared `concurrency_id`** and `concurrency_limit=None` (UX-RENDER-ACTIVITY
  R2/F1 — C3-R0's cooperative lane postponed a competing render instead of refusing one; see
  below). The lock is the sole authority, and it is provable without Gradio.

  **`_RENDER_LOCK` has a THIRD non-blocking acquirer since S2-A: `_on_verify_sources_click`.**
  Read-only source verification issues up to four concurrent FFprobe reads against the same drive a
  render extracts from, and D0 traced clip-extraction timeouts to exactly that contention, so the
  two are mutually exclusive. The mutex is *reused* rather than duplicated precisely because the
  render side then needs no new check — it already refuses when the lock is held and does not care
  who holds it — and because one `acquire(blocking=False)` is a test-and-set, whereas
  `if not lock.locked(): start()` is a check-then-act race. The refusal message now comes from
  `_busy_message()` so it names the real holder; `RENDER_BUSY_MESSAGE` remains the default.
  Verification holds no `RenderLifecycle`, is not cancellable, and is not a render. See
  `.claude/rules/source-verification.md`.

  **A mutex cannot refuse an event the queue never delivers (S2-A R3, and then R2/F1).** S2-A put
  the Verify event in the render group with `concurrency_limit=1`; measured on the pinned
  `gradio==6.19.0`, `Queue.get_events()` skips a group already at its limit and leaves the event
  queued, so the handler was not entered until the render finished — then it ran automatically
  against the folder captured at *click* time and overwrote the newer invalidation notice. The
  mutex was never reached and both busy messages were unreachable.

  **UX-RENDER-ACTIVITY R2 found the renders had the identical defect, and deleted the group.**
  Re-measured in the real application over HTTP on the same pinned version: a competing render
  click was held undelivered and then run in full — 14 admissions and zero refusals across seven
  overlap cases, the second render starting 69 ms to 9.2 s after the first released, and a
  same-session duplicate behaving exactly like a cross-session one. So `RENDER_CONCURRENCY_ID` no
  longer exists; **no event in this application joins a shared render lane, because there is none**,
  and both render registrations carry `concurrency_limit=None` exactly as `prep_verify_btn.click`
  has since R3 (a lane of 1 would queue a *second* click instead of letting the mutex refuse it).
  `CANCEL_CONCURRENCY_ID` and `CUTTER_CANCEL_CONCURRENCY_ID` are untouched: an unshared lane is
  what keeps a stop out of the way of the job it is stopping. **Before claiming any Gradio queuing
  behaviour in this repository, measure it against the pinned version — and measure it in THIS
  application.** That is now the third time a plausible reading of a `concurrency_*` parameter
  described something the operator could not observe, and the second time a standalone probe
  disagreed with the real app.

  **`gr.Request` is an injected per-request value, not a widget and not session state.**
  `_on_verify_sources_click(folder_path, recursive, request: gr.Request = None)` and
  `_on_verify_invalidate(request: gr.Request = None)` both take it; neither lists it in `inputs`,
  both default it to `None` so they stay callable without Gradio, and both read only
  `session_hash`. It keys a bounded `str -> int` map (`_verify_revisions`, cap 512, LRU eviction)
  that exists solely so a verification finishing after a folder change can withhold its now-stale
  report. Session-scoped deliberately: a process-global counter would let one browser session
  invalidate another's legitimate run. Nothing live — no lock, thread, handle or lifecycle — may
  enter that map, and it is not a persistence layer.

  **The running verification's own entry is exempt from that eviction (R5).** An absent key reads
  back as revision `0`, so evicting the entry of a verification that is still running made "I was
  invalidated" indistinguishable from "nothing changed" and published a stale report as current —
  reproduced by independent review at exactly 512 competing sessions. `_RENDER_LOCK` already
  permits only one verification, so `_verify_active_session` pins that one session for the span of
  its run and `_bump_verify_revision` skips it; the cap still holds including the pinned entry.
  `_begin_verify_session` pins and captures in one locked step **after** the mutex is taken, and
  `_end_verify_session` compares and unpins in one locked step from the `finally`, so a refused
  click pins nothing and no terminal path can leak a pin. The pin is a plain string and never
  reaches `gr.State`. Full contract: `.claude/rules/source-verification.md`.

  **Three holders share that one mutex, and the refusal may not guess (S2-B P2).** Sample Decode
  joined renders and verification on `_RENDER_LOCK`, which broke the two-holder boolean:
  `_verification_running == False` used to mean "a render" **by elimination**, so a render refused
  during a sample would have claimed another render was running. `_lock_holder_now()` replaces it
  and reports `render` / `verify` / `sample` / unknown from two **positive** sources — the explicit
  diagnostic token, and the **existing** `_active_render_slot` as evidence of a render. Reusing the
  slot is what keeps `process_video_guarded` and `render_selected_variants_guarded`
  **byte-identical** to the pre-S2-B implementation, so every render lifecycle, cancellation and
  generator-shape regression in `tests/test_gui_progress_seam.py`,
  `tests/test_render_failure_classification.py` and `tests/test_delivery_share.py` stays valid
  unchanged — adding holder marks to those wrappers instead was measured to break 62 tests across
  those harnesses. No token and no slot is reported as unknown with neutral text, never as a
  render; the two attribution locks are taken sequentially and never nested; and the lookup is
  diagnostic only, so `_RENDER_LOCK` remains the sole admission authority. The sample event has its
  own unlimited lane for the same R3 reason as Verify, writes only `sample_report`, and passes no
  frame/timeout/budget argument to the core at all. Full contract:
  `.claude/rules/source-verification.md`.

  **The mutex protects the render WORKER's lifetime, not the Gradio generator frame (R1).**
  `process_video` starts a daemon thread; if its generator is abandoned — `close()`, a dropped
  event, an exception while draining — the frame unwinds immediately. Without a finalizer the
  worker kept running, the wrapper's `finally: _RENDER_LOCK.release()` ran anyway, and a second
  render could clear the processing dir out from under the first. So the chain is explicit and
  ordered: closing a wrapper closes the nested stream it **owns**, which closes `process_video`,
  whose finalizer **joins** the worker — and only then does the mutex release. Both wrappers own
  their nested stream (`render_stream` / `candidate_stream`) and close it in a `finally` nested
  *inside* the lock-holding `try`, so the ordering is structural rather than incidental. No
  worker is ever terminated and there is no timeout: **abandoning a stream means waiting for the
  render in flight**, and that stays true under C3-R1A — abandonment is not an explicit Cancel, and
  a finalizer that cancelled would turn every dropped Gradio event into a Stop nobody pressed. The
  lock is a plain non-reentrant
  `Lock` on purpose — a batch that re-entered the single-render wrapper would refuse itself on its
  own first candidate, and an `RLock` would hide that instead of exposing it. Never wire an event
  directly to the core, and never let a wrapper rebuild the gate.

  **The wrappers also own the render lifecycle (C3-R1A).** Each constructs exactly **one**
  `RenderLifecycle` per top-level render event — the batch's one spans *both* candidates — installs
  it in the capacity-one active-render slot, publishes its `invocation_id` in a control-plane-only
  yield **before** the gate, and marks the lifecycle terminal exactly once after everything it ran.
  Terminal-marking never happens inside `process_video.worker()`, which the batch calls once per
  candidate against that shared lifecycle. Both wrappers' yields gained one trailing element, the
  invocation id, and `process_video` keeps its 3-value contract untouched. The Cancel button is a
  **third** event that is deliberately not a render: its own concurrency lane, no `_RENDER_LOCK`, no
  `session_state`, no report widget, and only a plain string in `gr.State`. Full contract:
  `.claude/rules/variant-lab.md` (C3-R1A section).
- **Diagnostics the batch reads rather than writes.** C3-R0 records each candidate's durable
  output in `session_state[LAST_OUTPUT_PATH_KEY]` — cleared before every attempt, set only after
  the promotion into `output/` succeeds, and never the delivery preview or the share file — and reads the two report
  keys after each candidate. It becomes a writer of **neither** report panel; the batch summary
  owns multi-render diagnostics so no panel can describe a candidate the user is not looking at.

  **Since C3-R1B-a the batch also reads the FULL typed class** off
  `session_state[RENDER_OUTCOME_KEY]` and passes it to `RenderCandidateOutcome.outcome_kind`
  **unchanged** — `outcome_kind=candidate_kind`, with no filter in between. R1A read that key only
  to spot `CANCELLED`, so `CANDIDATE_LOCAL` was produced and discarded and every other class
  collapsed to `None`. The class comes **only** from that key: never from the status text, the
  durable path, a message prefix or an emoji.

  **An explicit contradiction must be loud, and the batch must not sanitize it.** `durable` remains
  the sole success authority, and `RenderCandidateOutcome.__post_init__` raises `ValueError` when
  `success` and `outcome_kind` disagree. A draft of R1B-a wrapped the hand-off in an agreement test
  and substituted `None` on disagreement; that defeated the very invariant the model exists to
  enforce *and* then let the conservative derivation publish a different class than the producer
  named — laundering a broken producer contract into a plausible-looking outcome, and leaving
  C3-R1B-b to decide continuation on a class nobody verified. The filter is gone and a structural
  test forbids it returning. Conservative derivation is reserved for the one case that proves
  nothing: `candidate_kind is None`, a producer that never classified itself.

  **Since C3-R1B-b exactly one class continues.** The handler constructs the outcome, appends that
  exact object, and then reads the policy off `candidate_outcome.outcome_kind` — never the raw
  `candidate_kind`, so the *model* decides what an unclassified `None` means. `CANDIDATE_LOCAL`
  `continue`s; `SHARED_FATAL`, `UNKNOWN_FATAL` and `CANCELLED` reach `if not
  candidate_outcome.success:` and stop. The **loop-head cancellation check still comes first in
  every iteration**, so a `continue` cannot outrun a Stop: a Cancel landing after a local failure
  leaves the remaining candidates NOT ATTEMPTED. Tests pin exactly one `continue`, guarded by
  exactly that one class, plus measured call order for every scenario.
- **`_promote_output_no_replace()` returns `(message, outcome_kind)`** since C3-R1B-a — `('', None)`
  on success, otherwise the unchanged user-facing text plus the typed cause
  (`FileExistsError` → `CANDIDATE_LOCAL`, `errno.EXDEV` → `SHARED_FATAL`, any other `OSError` →
  `UNKNOWN_FATAL`). Those three branches were already structurally separate, so this added no logic:
  it only stops the caller recovering the cause by reading prose. Everything else about the helper is
  untouched — one atomic no-replace `os.rename`, no deletion, no copy fallback, no `exists()`
  pre-check — and the SUCCESS commit point did **not** move: it is still written only after the
  promotion returned success. The call site reads `promotion_kind or UNKNOWN_FATAL`, so a future
  branch that forgets to name a class still fails closed.
- **One universal durable-output policy: no GUI render may ever replace an existing file (H1).**
  There is exactly one promotion into `output/`, `_promote_output_no_replace()`, and it is a single
  no-replace `os.rename` — not `shutil.move`, not `os.replace`, and not an `os.path.exists` check
  followed by a move. The check *is* the operation, so nothing can appear in a window between
  them. Ordinary Create Music Video and the C3-R0 batch get the identical guarantee: C3-R0's
  keyword-only `refuse_existing_output` is **gone**, and no boolean may take its place — a
  per-caller overwrite policy is how the single render stayed destructive while the batch was
  safe. The exact final path is also checked once before `analyze_beats_auto`, purely so a doomed
  render costs no analysis; that check is a courtesy and the rename is the authority. Every
  failure is **fail-closed**: the destination is never deleted to make room, the new render stays
  in `session_dir` and is named in the message, `LAST_OUTPUT_PATH_KEY` stays empty, and a ProRes
  preview is not generated at all. A cross-volume destination (`errno.EXDEV`) refuses rather than
  copying — a copy is not an atomic promotion, and an interrupted one leaves a partial video
  looking like a finished render. See `.claude/rules/pipeline-core.md` for why this rests on
  Windows-specific `os.rename` semantics.
- **The gate validates the **live** source controls**
  (`source_mode`, `source_folder`, `source_recursive`, `video_input`), not just `gr.State`. Gradio
  delivers widget changes as separate queued events, so the state can lag the widgets at click time.
  **Never reduce this handler's inputs back to `source_state` alone.**
- **Gradio passes handler arguments positionally**, so every click `inputs` list must stay aligned
  with its handler's parameter order. `tests/test_gui_guard_seam.py` and
  `tests/test_creative_controls_seam.py` pin those alignments; a silent reordering fails the suite.
- **Source identity vs. render request.** Non-source settings — FPS, encoder, output filename, audio,
  the seven creative controls, the Variant Lab widgets, the audio/SFX controls — must never be wired
  into a source or preparation handler, into `source_outputs` or into `prep_outputs`, so changing one
  cannot clear a confirmation, disable Create Video or trigger a scan.
- **Media Library Preparation is strictly separate from the Create Video gate**: its own `gr.State`,
  its own `prep_outputs`, no overlap with `source_state` / `source_outputs` / `confirm_action` /
  `process_btn`.
- **Diagnostic read-out panels have exactly one writer, `process_btn.click`**, and are cleared at the
  start of every attempt and before the gate — so no voice, a refused render, a preflight failure and
  a mixdown failure all leave them blank rather than showing the previous render's result.
- **Configuration widgets are unwritable, with exactly three audited exceptions.** Since E2 V1,
  `music_under_voice`, `sfx_amount` and `sfx_level` may be written — and since C3 V1 the permitted
  writer list is `generate_variant_btn.click`, `new_variant_btn.click` and
  `apply_variant_btn.click`, and nothing else. The six creative sliders add `creative_preset.input`
  to those three. Every other audio/SFX configuration widget still has **zero** writers. Split seam
  guards pin the whole matrix by exact writer list; extend it under review, never relax one to make
  a new handler fit.
- **Generating is not applying.** `generate_variants_btn.click` (C3 V1) writes **no** execution
  widget — only the batch state, the comparison table, the selector, the status and the root master
  seed. That absence is load-bearing: it is what makes candidate chaining structurally impossible.
  Only `apply_variant_btn.click` writes execution widgets, and only after re-deriving the live
  declaration and requiring it to equal the one its batch was generated from.

  **The AI Director repeats that split exactly**, and the symmetry is deliberate rather than
  stylistic:

  ```
  generate_director_btn.click  ->  director_proposal_state, director_proposal, director_status
                                   and NOTHING else — no execution widget at all
  apply_director_btn.click     ->  variation_seed, the six sliders, creative_preset,
                                   director_status — and nothing else
  ```

  `generate_director_btn.click` is absent from every writer matrix (sliders, Variation Seed,
  `creative_preset`), exactly as `generate_variants_btn.click` is. `apply_director_btn.click` is
  the **one** Director execution-widget writer, and each of those three matrices was extended by
  precisely that one entry — by exact list, never relaxed to containment.

  **Director V2 widened Generate's `inputs`, and only its `inputs`.** They are now
  `[director_instruction, prep_folder, prep_recursive, prep_state]`, matched positionally against
  the handler's parameter order. The three preparation values are **read** so the eligibility gate
  can tell a current, live-declared, fully prepared scan from a stale or partial one — the same
  queued-widget hazard `prep_analyze_btn` already takes live values for. Generate's `outputs` are
  unchanged, so it is still a reader and never a preparation or source writer: intent cannot
  invalidate a scan or a confirmed source set. No creative state reaches Generate — not a slider,
  not the Variation Seed, not the preset, not a Variant Lab widget — so the instruction stays an
  absolute intention rather than a transform of the screen.
- **`director_proposal_state` has exactly one reader**, `apply_director_btn.click`, pinned as an
  exact list (the same contract `variant_batch_state` carries, which now has exactly two). It is
  absent from `process_btn.click`, `render_selected_variants_btn.click`, `source_outputs`,
  `prep_outputs`, `live_declaration`, `CreativeProfile` and both mix configs.
- **The Director does not render and cannot reach the source gate.** Neither handler's call graph
  may touch `process_video_guarded`, `_process_video_guarded_unlocked`, `process_video`,
  `_process_video_impl`, `analyze_beats_auto`, `create_music_video`,
  `render_selected_variants_guarded`, `_promote_output_no_replace`, `resolve_for_render` or
  `live_declaration` — walked structurally from both buttons, so a rename cannot evade it. Neither
  takes `_RENDER_LOCK`, declares a shared `concurrency_id` or touches the processing directory: a
  proposal is not a render. Director widgets are also absent from `source_outputs`, `prep_outputs`
  and every source/preparation handler, so generating or applying intent cannot invalidate a
  confirmed source set.
- **Unlike Variant Lab's Apply, Director Apply is deliberately NOT stale-gated.** Variant Lab has a
  live-declaration gate because a candidate describes a *base* the screen may have moved away from;
  a Director proposal is an absolute set of seven values, as valid now as when it was generated. So
  the proposal state survives an apply and may be re-applied. Do not conflate the two, and do not
  weaken Variant Lab's gate.
- **A successful render yields one guaranteed artifact and up to two best-effort ones (Deliverable
  Export V1-A + V1-B-S1).** Only the **master** is guaranteed: it is promoted exactly once, as
  above, and once that promotion returns success the render is SUCCESS no matter what follows. The
  other two are attempted after the commit point and either may be absent:

  ```
  HIGH-QUALITY MASTER   output/<stem>.<ext>              durable, authoritative, GUARANTEED
  SHAREABLE MP4         output/<stem>_share.mp4          durable, subordinate, best-effort
  PLAYABLE PREVIEW      <session_dir>/<stem>_preview.mp4  session-scoped, best-effort
  ```

  Do not restate this as "every render produces three artifacts". A preview failure skips the
  share file entirely (it is a copy of the preview), and a share failure leaves the preview
  working — the panel must say which of the three actually exist.

  The **delivery preview** is built by `ffmpeg_processing.build_delivery_preview_command` and
  handed to `gr.Video`; it is generated for **all four** processing modes, strictly after the
  SUCCESS commit point, and is **never** promoted into `output/`. It stays in `session_dir` under
  `GRADIO_TEMP_DIR` and that location is load-bearing: **measured against the running app, a path
  under `GRADIO_TEMP_DIR` is served `206` with `video/mp4` and range support, while a raw
  `output/` path is served `403`** (`route_utils.file_fetch` → `is_allowed_file`, whose
  `created_paths` is `[upload_dir, cache_folder]`). So moving the preview into `output/` and
  handing `gr.Video` that path is not a simplification, it is broken — and widening
  `allowed_paths` to make it work would expose the whole folder to every user of the app. Never do
  either.

  Why it exists: every master muxes `pcm_s24le`, which lands in MP4 as `ipcm` (ISO/IEC 23003-5) and
  is not decodable by an ordinary browser, so the pre-V1-A non-ProRes path previewed a finished
  render silently; ProRes and HEVC masters are not AVC at all. Measured on 18 real renders,
  stream-copying the `-crf 0` master and swapping only PCM→AAC saves 4.7 % — so the preview
  **re-encodes** (one CPU `libx264 -crf 21` + `aac 192k` profile for every mode, so it never depends
  on NVENC). Resolution and frame rate are preserved by omitting `-vf`/`-s`/`-r`, and no H.264 level
  is pinned.

  **The preview is selected only when FFmpeg exited 0 AND the file exists AND it is non-empty.**
  Assigning `preview_path` before the subprocess is exactly how the old block returned a path to a
  file that was never created. Any failure, timeout or cancellation is contained: the master stays
  SUCCESS, `LAST_OUTPUT_PATH_KEY` still names it, the display path falls back to it, and the panel
  says no shareable MP4 was produced — it must **never** claim the master is browser-playable. See
  `.claude/rules/render-worker.md` for the swallow exemption and why a `TimeoutExpired` is now
  caught.

- **H1-b: the subordinate durable publication (Deliverable Export V1-B-S1).** H1 still owns the
  **one authoritative** promotion. `_publish_share_no_replace()` adds **at most one subordinate**
  durable artifact per render, and subordinate is a contract, not a description:

  ```
  runs strictly after the SUCCESS commit point, and only from a VALIDATED preview
  writes neither RENDER_OUTCOME_KEY nor LAST_OUTPUT_PATH_KEY  -> invisible to batch continuation
  never reassigns preview_path                                -> gr.Video keeps the servable file
  never raises                                                -> an escape would downgrade SUCCESS
  failure is a delivery warning, never a render outcome class
  ```

  It is **a separate helper and must never be merged into `_promote_output_no_replace`**. That one
  carries authoritative semantics — its `CANDIDATE_LOCAL`/`SHARED_FATAL`/`UNKNOWN_FATAL` classes
  feed `RenderCandidateOutcome` and continuation — and a share failure must produce none of them.
  Routing both through one helper behind a policy flag is exactly the per-caller boolean that
  `refuse_existing_output` was deleted for.

  **No second transcode:** it copies the already-encoded preview (5.5–9.2 % of the master,
  measured). Staging lives **inside** `output/.beatsync-staging/`, so the final step is always a
  same-directory `os.rename` and `errno.EXDEV` is structurally impossible rather than merely
  unlikely — `EXDEV` is still handled fail-closed anyway. The staging file is **attempt-unique and
  exclusively created** (`O_CREAT | O_EXCL`), never a predictable `<name>.part`: a predictable
  name is a latent collision in which the second attempt truncates the first's in-flight copy.
  Containment is measured (`realpath` + `commonpath` plus an explicit same-volume check) rather
  than tested by string prefix, which would accept `output-evil/` for `output/`.

  **Reparse points are resolved and containment is measured on the resolved location — they are
  not refused on sight.** `realpath` runs before `_is_reparse`, so a junction or symlink is
  followed and the attribute check sees an already-resolved path; it fires only in the residual
  case where `realpath` could not resolve. Measured against real Windows junctions: one escaping
  `output/` is refused by `commonpath`, one on another volume by `splitdrive`, and one resolving
  back inside `output/` is allowed — containment holds in every case. **Never change this to
  inspect the unresolved paths:** an `output/` that is itself a junction to a larger drive is a
  legitimate, measured-working setup, and refusing reparse points on sight would break it.

  Verification **re-reads the staged bytes and compares them to the bytes read during the copy** —
  that is the exact scope. It detects a corrupt or short write, which trusting the write-time
  digest could not. It does **not** prove equality with the source at publication time: a
  same-size in-place mutation mid-copy stages a torn read that still matches (measured), while a
  size-changing one is caught by the pre-copy size comparison. Source stability comes from the
  runtime instead — `_RENDER_LOCK` serialises renders, `session_dir` is a per-session `mkdtemp`,
  and the preview's FFmpeg child is reaped before publication starts.

  **Retention:** an interrupted process may leave its own unique `*.part` in the staging folder.
  That is acceptable and must not block later attempts. Nothing may sweep that folder — not
  `cleanup_on_startup`, not housekeeping — because another invocation's `.part` may be in flight;
  each attempt discards only the file it exclusively created.

  `os.fsync` is called before the rename, but **atomicity here means final-path visibility, not
  power-loss durability**: a partial file never appears under the final name. Claiming crash
  consistency would need filesystem-level durability testing that has not been done.

  **A breach of "never raises" would cost the panel, not the outcome.** If the helper ever did
  raise, `_process_video_impl`'s generic `except Exception` leaves the already-written SUCCESS
  standing (its `is None` guard does not overwrite), so the committed outcome and batch
  continuation stay correct — but the function returns `(None, '❌ Error: …')`, clearing `gr.Video`
  and showing an error for a finished, promoted render. The generic handler protects the
  **outcome**, not the user-visible result; the helper's structural wrapper is what makes the
  breach unreachable. Do not describe the two as interchangeable.

  **Delivery progress is DEFERRED BY PRODUCT OWNER** for S1, and the deferral is deliberate rather
  than an oversight. `video_processor` emits Stage 6's END before the preview begins, and
  `EventKind.STATE` does not clear `finished` — only `START` does — so a "Delivery" STATE event on
  Stage 6 renders **nothing at all**. Do not emit one to look busy, do not restart Stage 6 (its
  closing `end()` would overwrite the planner summary carrying the P1/P2 shot diagnostics), and do
  not invent Stage 7 without separate authorization.
- **S2 is Open Output Folder, and a download control was REJECTED (Deliverable Export V1-B-S2).**
  The product owner replaced the planned `gr.DownloadButton` with one button that opens the local
  output folder. Do **not** reintroduce a download button, a download endpoint, a browser file
  transfer, a widened `allowed_paths`, a download cache, a duplicate video or a share-file state
  machine. The rejection rests on the same measurement as the preview's location: a raw `output/`
  path is served **403**, so a download control would need either a wider `allowed_paths` — which
  exposes the whole folder to every user — or a third copy of an artifact that is already durable
  on that disk.

  ```
  _on_open_output_folder_click()   zero parameters, returns None, writes no component
  path = get_output_dir()          the fixed process-global folder, never LAST_OUTPUT_PATH_KEY,
                                   never RENDER_OUTCOME_KEY, never the status text or the widget
  os.startfile                     stdlib Windows shell verb -- NOT a subprocess site
  gr.Info / gr.Warning             feedback is a toast, so `outputs` stays exactly []
  ```

  `inputs=[]` and `outputs=[]` are both exact and both load-bearing. Nothing on the screen decides
  which folder to open, so there is nothing to pass in, and no user-controlled text reaches the OS
  call — which is why there is no quoting or shell involvement to get wrong. **The folder button
  adds no new writer to `status_output`; feedback uses Gradio notifications.** That is the
  invariant — not "the panel has one writer", which it does not: `process_btn.click`,
  `render_selected_variants_btn.click` and `cancel_render_btn.click` all write it, and
  `tests/test_open_output_folder.py` pins exactly that set. Writing `status_output` from the folder
  button would make a **fourth** writer and let opening a folder overwrite a render's result panel;
  the toast exists precisely to avoid that. (An earlier version of this bullet said "a second
  writer, which the invariant above forbids" — wrong on both counts: the count, and the invariant,
  which at *Diagnostic read-out panels* above governs the diagnostic panels rather than
  `status_output`.)

  The button takes no `concurrency_id` (it is not a render and must not queue behind one), is
  always interactive, and is absent from `source_outputs` and `prep_outputs` — the folder is a
  fixed property of the installation, so no state makes pointing at it wrong, and it works before
  the first render of a session.

  Platform support is read with `getattr(os, 'startfile', None)` because that attribute is
  Windows-only and the suite runs on bare CPython anywhere; a missing directory is **reported, never
  created**, since a read-only user action must not write to disk. **The success message says the
  request was made, not that Explorer appeared** — `startfile` returns as soon as the shell accepts
  the path, so visual confirmation is a human step and must be recorded as one, never asserted.

- **One new subprocess, bounded and windowless.** `_run_director_model` is one
  `subprocess.run(..., timeout=60, creationflags=CREATE_NO_WINDOW)` with stdout and stderr captured
  separately — `run` rather than `Popen` precisely so a timeout kills and reaps the child. `gui.py`
  now has exactly two `subprocess.run` call sites (the delivery preview encode and this one),
  pinned by test. It uses `llama-completion.exe` rather than `llama-cli.exe` on measured grounds;
  see `.claude/rules/director.md` before touching the argv.
- **The Director owns its own read-outs.** `director_proposal` and `director_status` are written
  only by Director handlers, and no Director handler writes `variant_report`,
  `variant_batch_status`, `variant_batch_table`, `audio_layers_report`, `smart_mix_report`,
  `render_batch_summary` or `status_output`. Their existing writer sets are unchanged — and "set"
  is the accurate word: `status_output` has **three** writers (`process_btn.click`,
  `render_selected_variants_btn.click`, `cancel_render_btn.click`), not one. Corrected 2026-10-13
  under V1-B-S2-R2 (accepted review finding MINOR-B); no writer was added or removed.
- **Freestyle's eleven widgets are render-request inputs with exactly one read-out between them
  (Freestyle V1).** The checkbox and the ten section dropdowns each register one `.change()`, and
  all eleven write **only** the read-only `freestyle_summary` textbox — never a slider, the Variation
  Seed, `creative_preset`, the lab's master seed or an audio level. They are appended
  **explicitly** (not behind a list concatenation) and **last** to both `process_btn.click` and
  `render_selected_variants_btn.click`, so the positional seam tests can inspect them and every
  pre-existing parameter keeps its index.

  What crosses the boundary is a **plain inline frozen tuple** `(enabled, style × 10)` in
  `SECTION_TYPES` order, not the fork record — because the frozen preservation suites AST-extract
  these render bodies and execute them against a synthesised namespace, so the bodies must not name
  a fork module. `auto_mode._resolve_freestyle` is the one conversion to a `FreestyleDeclaration`,
  and the success line reads the resolved declaration back off `beat_info` **duck-typed** for the
  same reason. A C3 batch builds its tuple **once before the candidate loop**, so every selected
  candidate provably gets an equal declaration. See `.claude/rules/freestyle.md`.
- **The Raw Cutter's Activity & Performance read-out is a FRAGMENT of the existing progress panel,
  not a component (R12).** `_cut_progress_html` gained one keyword-only `activity: str = ''` which
  it appends as the last child of its own container; omitting it leaves the output byte-identical
  to the pre-R12 panel. That shape is load-bearing twice over: the three Raw Cutter handlers'
  emitted arities are pinned against their `outputs` lists by `tests/test_raw_cutter_seam.py`, so a
  second component would have widened `_on_cut_analyze`, `_on_cut_run` and `_on_cut_batch_run_ui`
  together; and `_cut_progress_html` is AST-extracted and executed against a **two-name** namespace
  (`html_lib` + `_CUT_TONES`), so it must stay dependency-free — which is why what crosses into it
  is a pre-rendered string rather than a record.

  All policy lives in the pure, **clock-injected** `beatsync_fork/raw_cutter_activity.py`; `gui.py`
  supplies `time.perf_counter()` readings and the facts, through `_cut_activity` (a running frame:
  declares the phase, then renders — one reading for both) and `_cut_activity_final` (a terminal
  frame: freezes both timers and does **not** restart the phase timer on the terminal label).

  Four rules that are easy to break by accident:

  * **A refusal carries no activity panel.** `refuse(...)` in `_on_cut_run` performed no work —
    no mutex, no directory, no clip — so a timer there would be counting a job that never began.
  * **The batch's terminal phase comes from `_CUT_BATCH_ACTIVITY`**, keyed by
    `fork_cutter_batch`'s own `TERMINAL_*` vocabulary, so the panel, the headline and the manifest
    are three renderings of one classification. Never derive it from the status text. The missing
    key is a run that never started and renders `PHASE_NOT_RUN`, which is deliberately not spelled
    as a cancellation.
  * **The browser tick is anchored, not incremented.** `CUT_ACTIVITY_JS` is a **third** authorised
    `app.load(js=…)` installer (`tests/test_open_output_folder.py` holds the identity allowlist),
    registers no server call, selects by **class** because both modes render the same markup into
    two components, and makes no network request of any kind. A Gradio update replaces the element
    and loses per-element state, so the anchor is keyed by the panel's `data-job-token` /
    `data-phase-token` and survives the re-render.
  * **Nothing new may probe the GPU.** `gui.py` has exactly two audited `subprocess.run` call
    sites; the panel reports `GPU usage: Unavailable` and names the encoder instead, and Qwen is
    reported as *not used* rather than as offline. Adding a sampler to fill in a percentage would
    break the pinned site count and buy a cosmetic number.
- **The Raw Cutter's "Review these clips" handoff is a RECORD, and the gate lives in the record
  (R11).** `cut_handoff_state` is session state holding a plain dict of primitives —
  `{directory, recursive, clips, mode, outcome}` — or `None`. All the policy is in the pure
  `beatsync_fork/cut_handoff.py`; `gui.py` supplies the facts.

  ```
  _cut_handoff(record)  ->  (record, gr.update(interactive=fork_handoff.is_offer(record)))
  ```

  Returned as one pair for exactly the reason `_cut_buttons` is: writing the state and the control
  that reads it separately is how a record outlives the button that offers it, or a button stays
  lit over a record that was just cleared. Six rules, each of which something used to get wrong:

  * **`build()` answers `None` unless a directory was named AND at least one clip reached disk.**
    That is the "never offer an empty folder" gate, and it is a property of the record rather than a
    check each of the eight emitting paths has to remember. `read()` re-applies it to a record
    coming back out of session state — untrusted input on the way in — by *rebuilding* through
    `build`, so a tampered `recursive` is corrected to what its mode implies rather than honoured.
  * **The count is PUBLISHED clips.** `done` / `written` / `completed` for a single run (the
    callback's list, because a cancellation discards `export_segments`' return value);
    `summarise(...).clips_written` for a batch, carried out through `publish()`. `plan.count` and
    `clips_planned` must stay unreachable from every `fork_handoff.build` call site.
  * **The exact directory is published by the handler that created it.** `sink['directory']` is
    written where `started = bool(batch_directory)` is already known, and popped when the run never
    obtained one. A wrapper that rebuilt it from the output-root text plus a timestamp would be
    guessing. There is **no fallback** — not the parent, not the output root, not `abspath('')`.
  * **Every non-terminal and every refused frame emits `_cut_handoff(None)`**, which is what makes
    "a new, failed or refused cut cannot present the previous job's folder" structural.
  * **The batch's outcome comes from `_CUT_BATCH_HANDOFF`**, keyed by `fork_cutter_batch`'s own
    `TERMINAL_*` vocabulary — a fourth rendering of the one classifier the headline, the manifest
    and the activity panel share. A missing key resolves to no outcome, which `build` refuses.
  * **Pressing it does exactly one `os.path.isdir`.** A single `stat`, asked *then* rather than
    cached, because a record describes a finished job and not a disk that stayed still. No walk, no
    probe, no FFmpeg, no move, no rename, no decision write. `inputs=[cut_handoff_state]` and
    **not** `cut_output`: with the widget as input, editing it after a job finished silently
    redirected that job's review.

  The two appended outputs sit **between the payload and the three button states** on both handlers
  (`_on_cut_run` 7, `_on_cut_batch_run_ui` 8) because the button set is the tail of every emitted
  expression — appending after it misaligns all three updates on every frame. `_on_cut_batch_run`
  keeps its name, signature, body and 2-tuple arity; it gained only sink writes.

  **And a successful handoff RETIRES the review page it is navigating away from (R11 / F-1).** The
  first implementation wrote only the folder box, the recursion flag, the two tab selections and the
  report — so the grid, the counters, Confirm, and a sweep the operator had already armed all went
  on describing the *previous* folder. Measured on the candidate with real media: scan A, keep its
  clips, finish a job into B, press Review, press Confirm → **A** was sorted into the Media Library
  while every visible label named B; with a sweep armed on A it was worse, one clip to the Library
  and two unmarked clips to Discarded. The gallery was never the problem:

  ```
  ScanCoordinator.invalidate(owner)   # one locked step: newest generation, no view stored
  _on_cut_open_in_library -> (5 original) + _cut_handoff_retire_review(request)   # 12 outputs
                          -> (5 original) + _cut_handoff_review_unchanged()       # on a refusal
  ```

  * **The server-side view is the authority, so that is what is retired.** Confirm, Proceed and the
    `/r5decide` endpoint all refuse because `_clips_view` is empty afterwards — **not** because a
    button went grey. A disabled widget is never the authorization boundary here, and the seven
    appended outputs are consequences of the retirement, not the mechanism.
  * **Reuse the coordinator; do not add a second notion of "the current page."** `invalidate` is
    deliberately the shape of a newest scan that failed (`begin` then `discard`) collapsed into one
    locked step, so there is no interval in which a stale view is still newest. A scan **already in
    flight** then cannot `publish` (it is no longer newest, so it cannot restore the retired page),
    and a scan started **afterwards** behaves entirely normally — pressing Scan Folder is still the
    one deliberate way to get a page.
  * **The empty state is the one `_on_clips_refresh` renders**, not a second set of constants — which
    is also why Refresh cannot resurrect the retired page. It reaches no disk: with the page retired,
    `_clips_render_current` returns before the durable store is opened.
  * **Durable decisions are never touched.** The coordinator holds pages, not decisions; A's kept and
    discarded marks survive the handoff and are still there when A is scanned again. Retiring a page
    is not a decision, a move or a write of any kind, and it is **per-owner**: another browser
    session keeps its own page and session id.
  * **A REFUSED handoff retires nothing.** Both refusal paths write `gr.update()` to all seven
    review outputs, so a mis-press cannot cost an operator the page they were working on — a handoff
    that was refused has not moved Video Review anywhere.
  * **`gr.Request` is injected, never an input.** The button still reads exactly one widget
    (`cut_handoff_state`), so the browser gains no new way to name an owner, and an unusable
    identity fails closed into "nothing to retire" rather than taking the handoff down.
- **Video Review's Confirm is a GENERATOR, and single-flight is a server lock (R13).**
  `_clips_confirm_frames` is what `clips_confirm_btn` and `clips_proceed_btn` are wired to;
  `_on_clips_confirm` is kept as the collected form that drains to the last frame, which is exactly
  the pre-R13 return value.

  ```
  any refusal, and the sweep gate   ->  exactly ONE frame, and NO slot claimed
  a real sort                       ->  Working, bounded progress, terminal
  _CLIPS_TRANSFERS.begin / .end     ->  one locked test-and-set; released in a finally
  ```

  * **No Working frame for a press that moves nothing.** The gate moves nothing, so announcing work
    there is the dead-button complaint inverted. The slot is claimed **after** every refusal that
    changes nothing — the discipline `ScanCoordinator` already follows.
  * **`concurrency_limit=None` is unchanged on both registrations and is load-bearing.** A lane of
    1 would leave the duplicate press **queued** rather than letting the server refuse it (the
    measured S2-A R3 trap), and a queued duplicate that ran later against a spent batch is worse
    than one refused now. The authority is the guard, which is provable without Gradio.
  * **`_clips_working_frame` is a disable-only mover.** It is the fifth entry in the mover identity
    set in `tests/test_clips_gui_integration.py` and the **enabler set is unchanged** — Confirm's
    enabled state still comes from `store.counts()` through `_clips_render_current` and
    `_on_clips_scan` and nowhere else (R5-P3 / F8). `_on_clips_refresh` gained one further
    *disabling* case for the same reason.
  * **`_clips_decide` refuses `transfer_in_progress`** while this owner — or another session on the
    same folder — is sorting, through the existing `refuse(...)` helper, so nothing is appended and
    no revision moves.
  * **Nothing is yielded from the `finally`**, which is what makes an abandoned Gradio event safe,
    and **no coordinator lock is held across the moves**: two locks, two spans, never nested.
  * **The generation decides what a finished transfer may publish.** Still newest, re-enumerate;
    superseded — by a newer scan or by R11's `invalidate` — repaint the *authoritative* page
    instead. No second notion of "the current page" is introduced, and a test pins that the handler
    names only `_CLIPS_SCANS.is_current`.

  Full contract: `.claude/rules/video-review-transfer.md`.
- **Video Review's Confirm has THREE admission rules and still ONE transfer (UX-ZERO-KEEP).** A
  page with nothing worth keeping could not be filed at all, because `plan.can_sort` wants a Keep.
  Two further **named** rules on the shared `SortPlan` fix that, and `can_sort` itself is untouched
  because Audio Review is admitted by it too.

  ```
  clips_confirm_btn      -> _clips_confirm_frames       can_sort  OR  can_sort_discard_only
  clips_proceed_btn      -> _clips_confirm_frames       the arming decides which gate it completes
  clips_discard_all_btn  -> _clips_discard_all_frames   can_discard_whole_page
  ```

  * **`_clips_discard_all_frames` sets one keyword-only flag and `yield from`s the generator.**
    `discard_all` is **not a widget value**, and Gradio passes a click's `inputs` positionally, so
    the browser cannot ask for the bulk rule through the one input the handler takes. No second
    handler, no second guard call, no second signature, no second sort.
  * **The arming token carries which confirmation was agreed**, as a prefix
    (`fork_clips.arm_token` / `read_arm_token`). It authorises nothing — a token whose signature no
    longer matches a freshly derived plan fails the comparison and the gate is shown again — and a
    bare signature still means the ordinary sweep, so no previously armed batch changes meaning.
  * **`clips_discard_all_btn` carries no `interactive=`.** A second server-managed button state
    would mean widening every frame this tab's handlers emit, for presentation; the authorization
    boundary here is never a widget, so the server refuses the press instead. The mover and
    **enabler** identity sets in `tests/test_clips_gui_integration.py` are therefore unchanged —
    what changed is the enablers' *derivation*, still from `store.counts()` and still in those two
    functions only: `counts[SELECTED] > 0 or counts[REJECTED] > 0`.
  * **The client-side readiness answer tracks it** (`counts.SELECTED > 0 || counts.REJECTED > 0`)
    so the hint cannot announce an enable that is not coming. It still enables nothing.

  Full contract: `.claude/rules/clips-preview.md` ("Three admission rules, one transfer") and
  `.claude/rules/video-review-transfer.md` ("A third entry point").
- **Prepare & Verify's four operations stream in-flight activity, and the two diagnostics gate
  inside GENERATORS now (UX-PREP-ACTIVITY).** Verify Sources and Sample Decode each returned one
  final string with `show_progress='hidden'`, so an accepted click and a dead button looked
  identical for as long as the work took.

  ```
  prep_verify_btn -> _verify_sources_frames   generator; _on_verify_sources_click = collected form
  sample_btn      -> _sample_decode_frames    generator; _on_sample_decode_click  = collected form
  both            -> _activity_frames         the ONE shared stream: worker thread + bounded poll
  ```

  * **The mutex, the holder token, the revision pin and the staleness comparison MOVED one function
    inwards** — into the frames generators. The acquire/release site counts, the `finally`, the
    clear-then-release order and `_RENDER_LOCK.locked()` appearing nowhere are all unchanged, and
    the AST tests that pin them now name the generators.
  * **`_activity_frames` joins its worker in its own `finally`, BEFORE the caller releases the
    mutex.** `yield from` closes the inner generator first, so an abandoned event cannot free the
    lock while an FFprobe child is still reading the disk. Abandoning is not a cancellation.
  * **`inputs` and `outputs` are UNCHANGED on both events** — the activity is plain text inside the
    one existing report textbox, so no second component joins a pinned `outputs` list and the
    isolation contract (verification writes its own report and nothing else) survives untouched.
  * **The collected forms keep their exact signatures and string returns**, because tests call them
    directly and compare by equality. Do not collapse either pair.
  * **`_run_prep_in_worker`'s event wait is now a bounded poll**, so Scan and Analyze stay visibly
    alive through a phase that emits no `ProgressEvent`. Its notice goes in the existing
    `prep_status`, so the preparation event wiring is byte-identical.
  * **`_prep_phase` is one lock-guarded global**, sound because `_RENDER_LOCK` admits one operation
    at a time — the same invariant the R5 revision pin rests on. Diagnostic only; nothing branches
    on it.
  * **…and that soundness belongs to the mutex holders, so the slot is scoped to them (R2).** Scan
    and Analyze take **no** lock, so they really can overlap a Verify or a Sample. While
    `_run_prep_in_worker`'s notice read the slot, a silent Scan tick rendered `Scan Library —
    Reading media headers` during a Verify's header sweep. It now names
    `fork_prep_activity.PHASE_WORKING` unconditionally — **do not restore the
    `_prep_phase_now() or …` fallback.** The writer set is exactly the four lock-holding
    Verify/Sample functions and the reader set exactly `_activity_frames`, pinned as exact sets by
    `tests/test_prep_activity.py`. No second slot, coordinator, mutex or output was added.

  Full contract: `.claude/rules/prep-activity.md`.
- **…and Scan/Analyze's notice is a VISIBLE PANEL now, moved to where the press happens
  (UX-PREP-VISUAL-PROGRESS R1).** The owner's complaint was that a 6,363-source Scan shows
  `0 / 6363 (0.0%)` for minutes with only a small line below the report box to say anything is
  happening. The count is **true** — `classify_library_sources` emits `start(current=0, total=N)`
  and then runs its parallel identity pass, which emits nothing — so the fix is not to suppress or
  smooth it, but to answer "is this running?" (a state chip and a CSS animation, costing no
  measurement) separately from "how far has it got?" (measured counts, absent otherwise).

  ```
  prep_status     gr.Markdown, MOVED from below prep_analyze_btn to directly under prep_scan_btn
  PREP_ACTIVITY_CSS   appended to the Blocks css -- where the MOTION lives, one @keyframes
  prep_activity.activity_panel_html / status_panel_html   the running and the terminal panels
  ProgressView.active_measurement()   the read-only source of the phase and the counts
  ```

  * **No component was added and none was removed.** `prep_outputs` is byte-identical, the
    four-tuple arity is unchanged, and a base-vs-candidate build measured **516 = 516** components
    with no `elem_id` added or removed. Gradio matches `outputs` by position in the list, not on
    screen, which is what makes the move a layout change and nothing else.
  * **It may not move further, and it may not become `gr.HTML`.** Four other suites slice `gui.py`
    raw between `LABEL_PREP_SECTION` and the literal `prep_status = gr.Markdown`, and one requires
    `prep_batch_size = gr.Number(` to stay inside that span.
  * **The motion is CSS, not a timer.** No `setInterval`, no fourth JS installer, no second
    coordinator. Measured in the served app: one server frame on screen for 680 ms carried **17
    distinct** computed sweep positions. The sweep is a **sibling** of the fill spanning the whole
    track — on the fill, a determinate `0 / N` has zero width and the animation dies at exactly the
    count being complained about.
  * **The terminal state is classified from structure**: `library_prep.is_failure_report` (tests
    only `FAILURE_PREFIX`) and `library_prep.REFUSAL_NOTICE`, each with one definition. Refusal
    wins over failure. `_prep_ui_updates` gained three keyword-only arguments that **exactly one**
    caller passes — the terminal frame — so a `change` handler always renders the neutral idle
    panel and cannot leave a stale `Completed` chip over an invalidated scan.
  * **Measured limitation:** `gr.Markdown`'s sanitizer strips every `data-*`, `role` and `aria-*`
    attribute. `class` and `style` survive, so everything visual works and the state is readable as
    text — but the ARIA progressbar semantics do not reach the browser. The tests assert them on
    the server-side markup only; do not cite them as browser evidence.

  Full contract: `.claude/rules/prep-activity.md` (UX-PREP-VISUAL-PROGRESS R1 section) **+**
  `.claude/rules/progress-events.md` (`active_measurement`) **+**
  `.claude/rules/library-preparation.md` (the state machine it reads and does not move).
- **A folder field and its Browse button live in ONE row, and that is structural
  (UX-BROWSE-LAYOUT).** Both failures the owner reported had one cause — a picker that does not read
  as belonging to a particular field — but only one was cosmetic.

  Video Review kept the shape R8 removed from Settings: a row of fields, then a row of buttons
  underneath. Both buttons carry `scale=0`, so they bunched at the lower row's left while the fields
  spanned the row above — **the Discarded picker sat under the Media Library field**. That is a
  correctness problem, not a styling one: the operator cannot tell what the control does.

  The Settings half was vertical, and the cause is measured: `gr.Row` defaults to
  `equal_height=False` → class `unequal-height` → `align-items: flex-start` in gradio 6.19.0. A
  field's block is [label][input][info], so the button lands level with the **label**, floating
  above the input it fills. Do not restate this as the button being stretched.

  ```
  with gr.Row(elem_classes='bs-browse-row'):
      <field> = gr.Textbox(..., info=<its own helper text>)
      <field>_browse = gr.Button(LABEL_BROWSE_FOLDER, scale=0)
  ```

  * **One field per row, its picker immediately after it, and never two pickers in one row.** Pinned
    for Settings *and* Video Review in `tests/test_gui_tabs.py`, pair by pair **and** per row — the
    pair-by-pair rule alone cannot see two buttons sharing a row, which is the failure that caused
    the mispairing.
  * **`BROWSE_ROW_CSS` only tidies what the structure already fixed**: `align-items: flex-end` so
    the button moves to the bottom of the field's block rather than the top — level with the input
    for a field with **no** `info=`, and level with the helper line where `info` is present, which
    is a partial fix no cross-axis rule can improve on (the overshoot is text inside the field's own
    block); `flex: 0 0 auto`, `min-width: 0` so
    the *field* may shrink (this is what prevents horizontal overflow, not the button), and
    `flex-wrap: wrap`, plus a `max-width: 640px` stacked layout. Scoped to one class on exactly
    **twelve** rows and used by nothing else. **No absolute positioning, negative margins, pinned
    heights or colour** — same reasoning `BUILD_ID_CSS` records.
  * **Browse behaviour has exactly one copy and must keep it.** Every folder picker in the app is
    wired by one loop over `(button, field)` pairs with a single
    `.click(fn=_browse_folder, inputs=[_target], outputs=[_target])`, so a picker starts where its
    field already points, writes back to that same field, and can reach nothing else; a cancelled
    dialog returns `gr.update()` and changes nothing. Do not give a repositioned button its own
    registration — and when editing that table, check each button is paired with **its own** field,
    because a mis-paired row still looks correct in the markup.
  * Browsing **reads no directory**: it fills a box. Loading Settings still scans and creates
    nothing; the field values arrive through `_pref`.
- **A finished job's desktop notification is a CHAINED event and a per-session ledger, never a
  wider `outputs` list (R17-A).** Seven handlers own a terminal outcome worth announcing, and every
  one of them has a pinned `outputs` list, a pinned emitted arity, or a body three suites freeze.
  So nothing was appended to any of them:

  ```
  <job>.click(… unchanged …).then(fn=_notify_drain, inputs=[], outputs=[notify_envelope])
  _notify_publish(request, …)   the ONE ledger writer, the ONE place an identity is minted
  _notify_drain(request)        POPS, applies the saved toggle, writes the one hidden envelope
  notify_envelope.change(js=NOTIFY_DISPATCH_JS)    the ONE dispatch site
  ```

  * **…and a producer may not REBIND it (R4).** `render_selected_variants_guarded` assigned
    `build_request`'s `RenderBatchRequest` to `request`, shadowing the injected session, so the
    terminal `_notify_render_batch(request, outcome)` published nothing and **a finished Variant
    Lab batch announced nothing at all** — silently, because an unattributable record is refused by
    design. The batch's own record is `batch_request`; a test walks all seven producers for any
    `Store`/`Del` binding of `request`, and the batch's delivery is now executed end to end against
    the real ledger rather than asserted as an AST call count.
  * **`request: "gr.Request" = None` is injected, appended LAST, and absent from every `inputs`
    list** — on `process_video_guarded`, `render_selected_variants_guarded`, `_on_cut_run`,
    `_on_cut_batch_run_ui`, `_on_audio_cut`, `_on_prep_scan_click` and `_on_prep_analyze_click`.
    The browser gains no new way to name a session, and no submitted argument's index moved. The
    annotation is a **string** because every one of those bodies is executed against a synthesised
    namespace in which `gr` does not exist — the same def-time trap `repeat_music`'s integer
    literal records. `tests/conftest.py` carries the one shared `submitted_parameters` exclusion
    that the eight positional `inputs`-to-signature contracts now apply.
  * **Exactly six translators call the publisher**, and `_PRODUCER_CALLS` pins how many calls each
    handler may make. Every outcome is **translated** from the subsystem's own typed
    classification — `RENDER_OUTCOME_KEY`, `RenderBatchOutcome`, the cutter's `TERMINAL_*`
    vocabulary, `summarise`, `is_failure_report` — and never derived from a status string.
  * **…and a translated class is not always a complete answer (R2).** Three of the seven families
    announced a result they could not vouch for, all three in the translation layer alone. The
    Raw Cutter folder batch's `completed_with_failures` is produced for *any* failed source, so a
    batch whose every source failed announced `finished with problems`; a clean batch whose
    manifest never reached disk announced `finished` while the other four renderings said the
    record was lost; and a library analysis pass whose Qwen worker died announced `finished`
    because `is_failure_report` only recognises the marker `record_failure` writes. The batch's
    four classes now split into `_CUT_BATCH_RUN_OUTCOMES` (translated) and
    `_CUT_BATCH_RAN_TO_END` (folded from the measured counts, with `no_clips` and `partial` riding
    out of `summarise`), and the analysis pass carries
    `library_prep.analysis_run_outcome` through a **caller-owned `outcome_sink` dict** —
    per click, written on the success path, read after `thread.join()`. **An absent or unknown
    verdict is `finished with problems`, never a success.**
  * **A translator's arithmetic belongs in `desktop_notify`, not at the call site.** The six run
    *outside* `_notify_publish`'s broad guard, so a `TypeError` there would escape into a finished
    job's terminal path. `desktop_notify.total_count` is the total fold; R2 found
    `_notify_cut`'s crashed branch doing `(written or 0) > 0` and routed it through the same.
  * **Reset defaults is a writer of the notification panel (R2).** `empty_options()` returns the
    option to `off` in the file *and* in `_FOLDER_OPTIONS`, which is what the delivery gate reads,
    so `pref_reset_btn.click` writes `notify_enabled` and `notify_app_state` too — both from
    `_notify_settings_on_load()`, which also makes the failed-save path report what is still in
    force. And because Gradio's `.change` fires for a function update as well as a gesture,
    `_on_notifications_enabled_change` now returns early when nothing changed: without it, opening
    a tab rewrote `preferences.json` and raised an "ON" toast for a page just loaded. `.change` is
    kept rather than swapped for `.input`, exactly as `pref_collision.change` is.
  * **Nothing is published from a `finally`.** Abandonment is not a terminal outcome, and `.then()`
    does not run for an abandoned event either.
  * **`_notify_publish` cannot raise into a job's terminal path.** A notification is a courtesy; a
    job's result is not.
  * **The panel's whole server-side writer set is `notify_app_state`.** `notify_status` — the live
    browser-permission line — has **no** server writer, because only the page knows the answer, and
    `notify_envelope` has exactly one, `_notify_drain`. **R3 added a second line to that panel and
    no writer with it:** the diagnostic acknowledgement is another thing only the browser knows, so
    it is a second `div` *inside* `notify_status`, shipped empty, painted only by a deliberate
    button press.
  * **The two diagnostics are repeatable and they answer back (R3).** The test notification's tag
    was the fixed `beatsync-test`, and two notifications sharing a tag are one notification to the
    API — the second replaces the first silently, which is why the owner's second click appeared to
    do nothing. It is now `beatsync-test-<clock>-<n>`, minted per click; a **job's** tag is still
    the stable `beatsync-<id>`. And `NOTIFY_REFRESH_JS` delegates to a new `recheck()` rather than
    to `paint()`, which early-returns when the permission state is unchanged. All three diagnostic
    registrations stay `fn=None` with `inputs=[]` and `outputs=[]`: R3 adds words to a panel, not
    an endpoint.
  * **Four of the five scripts are one-line delegates and the installer holds every rule.** It is
    the **fourth** authorised `app.load(js=…)` installer; `requestPermission()` has one
    implementation, reachable only from one button. No script contains a network call, a service
    worker, a Push API reference or a timer.
  * **The two pre-existing option writers were corrected, and that was a real regression.**
    `save_preferences` replaces the file and defaults any option key the caller omits, so once a
    second option existed, picking a collision policy switched notifications back off. Both call
    sites now pass the complete set.

  Full contract: `.claude/rules/desktop-notifications.md`.
- **Settings preference consistency: the saved preference, the in-memory setting and the value on
  screen are one answer, read through one reader each** (Settings Preference Consistency R1). Two
  defects were measured on `main` at `2097822a` and closed; the rules they produced bind every
  future saved option in this panel.
  * **A component built with `value=<a saved setting>` is a per-PROCESS value, not a per-session
    one.** `create_ui()` runs once, so that expression is evaluated once and baked into the config
    every later browser session is served. R17-A found this for `notify_enabled` and fixed it; the
    collision radio two components away had it too and kept it — with `suffix` saved and in force, a
    fresh session was served the construction-time `skip`, so the radio said files would be skipped
    while both sorters were suffixing. **Any new saved option in this panel must be added to
    `_settings_on_load`**, or it ships with the same defect.
  * **`_settings_on_load` is the one server-side `app.load`, and it stays one.** F1 was fixed by
    widening the existing registration, never by adding a second: `app.load(` is pinned at **five**
    and "exactly one non-JavaScript `app.load`" is an asserted contract. It is a **composition of
    the existing readers** — `_notify_settings_on_load()`, `_collision_policy()` — and resolves
    nothing itself, because a second interpretation of a setting is a second place for it to drift.
    `_notify_settings_on_load` keeps its two-value shape; Reset defaults unpacks it.
    `show_progress='hidden'` is load-bearing for the measured reason recorded in the notifications
    rule.
  * **The `value=` is deliberately KEPT alongside it.** It makes the first paint right without
    waiting for a load event; the load event makes every later session right. Dropping it would
    leave the radio blank until the round trip returned.
  * **An immediately-persisted option control is registered on `.input`, never `.change`** — this
    is the R2 rule and it supersedes R1's reliance on a guard. `.change` fires for a *function
    update* as well as a gesture, so every programmatic write re-entered these handlers. R1 met
    that with an equality guard, which closes an **immediate** echo and cannot close a **delayed**
    one: the guard compares the arriving value against what is stored *at the moment it arrives*,
    so when another session changed the setting in between, the two genuinely differed and the
    stale value won. Measured on `97a056b9` in a real browser with the page-load reader held open:
    `_on_collision_policy_change('suffix')` → operator in another tab deliberately chooses
    `skip` → **six seconds later the held snapshot lands and writes `suffix` back**, with a
    "Saved" toast, while the second tab still displays `skip`.
    **Neither programmatic writer ever needed these handlers** — Reset persists the whole option
    set through `empty_options()` itself, and `_settings_on_load` only paints what is already
    stored — so the listener swap removes the echo instead of racing it. Measured on the pinned
    `gradio==6.19.0` (`probe_input_server.py` in the task evidence): an `app.load` write fired
    `change` and **not** `input`; a button write fired `change` and **not** `input`; a click fired
    **both**. The same ordering on the fixed tree produces no third call at all.
    The equality guards are **kept as an inner check** on redundant user-driven writes — they are
    no longer the protection, and their docstrings say so. They still compare **resolved** values
    through the setting's own reader, never the raw widget value and never the defaults table.
  * **A control that persists on its own is never also an input to a Save button.** `pref_collision`
    was an input to `pref_save_btn.click`, so Save defaults submitted whatever the radio happened
    to show *in that tab*: an older tab whose operator edited one folder and pressed Save silently
    reverted a policy chosen elsewhere and never touched there, reported as an unqualified success
    (measured on `97a056b9`, and live in the browser). It is no longer an input;
    `_on_save_folder_prefs` keeps the parameter with its `None` default, which already means
    "leave the options exactly as they are". Folder defaults are saved by an explicit press; the
    two options persist the moment they are changed. **Do not re-mix them.**
  * **A failed write may not be reported as a successful one.** R2 left a note that Reset's failure
    path returned nine blank folder boxes and the default radio "which is not accurate — nothing was
    cleared", deliberately deferred. It is now closed: the failure path repaints from **the same
    readers the panel is constructed from** — `_pref` per box, `_collision_policy()`,
    `_notify_settings_on_load()` — so a failed reset shows the settings that are still in force
    rather than inventing a cleared panel, and the operator is not left retyping nine paths that
    were never lost.
  * **Both of Reset's returns stay FLAT tuples of one value per output**, with no `*`-unpack and no
    nesting: Gradio matches `outputs` by position and two suites count the tuple's elements
    structurally. The nine `_pref` calls are in `user_prefs.DESTINATION_KEYS` order, which is the
    registration's order, and that correspondence is **asserted** rather than trusted — swapping two
    would hand the operator each other's folders.
  * **What is deliberately NOT claimed.** A page load still *paints* from a snapshot taken when
    the load began, so between that moment and the paint a tab can briefly **display** a value
    another session has since changed. It cannot **write** it, which is the whole point — the
    stored setting stays correct and the next load is right. The window is normally milliseconds;
    the R2 evidence widened it to ten seconds artificially to make the ordering observable, and
    the display was stale for exactly that window while the file was not. A *folder* textbox
    edited in one tab and saved from it still wins over another tab's edit of the same box, which
    is ordinary last-writer-wins on an explicitly saved form and is not a settings revert.
  * **No new preferences subsystem.** Same file, same `beatsync-folder-preferences-1` schema, same
    two `OPTION_KEYS`, same nine `DESTINATION_KEYS`; a test asserts each.

  Verified by `tests/test_settings_pref_consistency.py`, which executes the shipped bodies against
  the real store — **36 tests: 18 of the R1 set fail against pristine `2097822a`, and 7 of the 8
  R2 tests fail against the R1 candidate `97a056b9`**, each on its own assertion; everything that
  passes against an older tree is a scope invariant or a behaviour the suite pins against
  regression. Plus a real-`gradio` two-session before/after recorded in the task evidence.

  **When you add a saved option to this panel, three things are required, not one:** put it in
  `_settings_on_load`, register its control on `.input`, and keep it out of `pref_save_btn`'s
  `inputs`. Missing any one of them reintroduces a defect this section already paid for.
- **A full output volume stops the Raw Cutter, and it is reported as a FULL DRIVE rather than as a
  broken video or a crash (R4-D).** Both cut handlers gained one terminal path, and both name
  `cutter_export.StorageExhausted` **before** their generic `except Exception` — it is an ordinary
  `Exception`, exactly as `CutterCancelled` is, so a generic clause listed first reports a
  correctly diagnosed and correctly handled stop as a failure. That misreport is the owner's
  2026-11-16 incident, in which nine sources were presented as broken footage.

  ```
  capacity_for_export(...)      pre-admission in the batch; pre-encode in Single Video
  StorageExhausted              recorded first, then raised; no child is running
  TERMINAL_STORAGE_FULL         a FIFTH terminal class -- not a flavour of TERMINAL_FAILED
  ```

  The preflight refusal is a `refuse(...)` / early `yield`, so it holds no mutex, creates no
  directory and — like every other refusal here — **publishes no notification**. A storage stop
  resolves to PARTIAL or FAILED and **never to SUCCESS**. The clips that reached disk are still
  offered for review, because a full drive is a reason to stop writing and never a reason to
  withhold footage the operator already has. Full contract:
  `.claude/rules/raw-cutter-storage.md`.

  **R2 added a THIRD storage clause to `_on_cut_batch_run`** — an outer one, for a stop met before
  the batch has a directory or a source (`prepare_batch_directory`). Both in-loop clauses and this
  one call `note_storage_stop(exc)`, which records facts only; the operator-facing sentence is
  rendered by `storage_report()` at each terminal site, **after** every outcome is in `items`, so
  its clip count is the whole batch's. Composing it at the raise site was the R2 F3 defect. A stop
  detected inside `record` (the checkpoint write) cannot break the loop from there — it sets a flag
  the loop honours at the top of the next iteration, which is before that source is touched at all.
- **Music Source is a render-request control, and the repetition slider is renamed by a HEADING
  rather than by writing it (R16).** The Render tab's Input Files block now chooses between one
  track and an ordered playlist:

  ```
  music_source            gr.Radio   'single' (default) | 'playlist'
  single_track_group      the UNCHANGED gr.File drop zone, only WRAPPED so one mode shows at a time
  playlist_group          playlist_summary · playlist_selected · 7 buttons · playlist_notice
  playlist_state          gr.State(())   -- a tuple of (path, size, mtime_ns, duration) primitives
  repeat_music_heading    gr.Markdown    "Repeat Music" | "Repeat Playlist"
  ```

  * **`repeat_music` stays a ZERO-WRITER widget.** The owner asked for the control to read *Repeat
    Playlist* in playlist mode, and the easy way — `gr.update(label=…)` — would have made the
    slider that decides how long the video is writable by a handler. So the slider carries
    `show_label=False` and the name lives in a sibling Markdown, exactly as the Video Source radio
    already does it; the `label=` constant is still passed, so assistive technology and every test
    that reads it are unaffected. `test_music_repeat.py::test_the_slider_has_no_writer_anywhere_in_the_app`
    is unchanged and still passes.
  * **`music_source` and `playlist_state` were APPENDED to both render events**, after
    `repeat_music` and before the injected `request`, in the click list and the signature together
    — so every pre-existing positional index is unchanged. The four "appended last" ordinal guards
    (`test_music_repeat.py` ×2, `test_comfort_mix.py`, `test_library_preparation.py`,
    `test_variant_lab.py`) were amended, as each previous append amended them.
  * **The defaults are the literals `'single'` and `()`**, not `fork_playlist.MODE_SINGLE` /
    `fork_playlist.EMPTY`, for the measured def-time reason `repeat_music`'s integer literal
    records. Tests pin both equal to the real constants.
  * **`_on_repeat_music_change` is the ONE read-out function for both modes**, so the seven
    playlist handlers call it rather than formatting an estimate of their own. Its registration
    count is unchanged at two; its `inputs` and `outputs` each gained the playlist's half.
  * **The seven playlist buttons write ONE projection**, `playlist_outputs`, and write no execution
    widget other than the queue itself — so editing the soundtrack cannot clear a confirmed video
    source set, and `music_source.change` writes neither `audio_input` nor `playlist_state`, so
    switching modes discards neither the track nor the queue.
  * **`gui.py` gained no `subprocess` call site.** Add tracks' native multi-select dialog is
    delegated to `desktop_folders.pick_files`, exactly as every folder picker already is; the
    pinned site count of two (the delivery preview and the Director) is untouched.
  * **One new `gr.State`**, taking `_EXPECTED_STATE_COUNT` to 13, and `_on_playlist_shuffle` is the
    fifth entry in the exact `random_seed()` owner list — both pinned by name, not by count alone.
  * **R2: the gate refuses a queue it cannot render faithfully, not just an empty one.** The freeze
    returns a `FrozenQueue` carrying `submitted` / `usable` / `over_limit`, and **one** branch —
    `if refusal:` — covers empty, lossy and over-limit alike, because the pure record decides which
    sentence applies and the gate only decides what to do about it. It still happens before
    `RENDER_STARTED_KEY`, so a refused click raises no desktop notification.
  * **R2: a second capacity gate sits between the playlist master and R10**, inside the existing
    `music_repeat > 1` guard, classified `SHARED_FATAL` for a format refusal and `UNKNOWN_FATAL`
    for a space one. It is the only moment the measured cycle and the repeat count both exist, and
    refusing after R10's write is not refusing.

  Full contract: `.claude/rules/music-playlist.md`.
- **R7.3's fourth overflow mode decides the repeat count, and it is the ONE event in this
  application that writes `repeat_music` (Auto Repeat to Fit V1).** *If my voice clips do not fit,
  play the music again until they do* — the smallest count in 1…30 that places every clip in full,
  decided by the shipped planner under `strict` and never by summing durations.

  ```
  voice_overflow          the EXISTING gr.Radio, one choice appended LAST (value from fork_auto_repeat)
  voice_overflow.change   -> _on_voice_overflow_change: [repeat_music, repeat_music_estimate,
                                                         playlist_summary]
  _process_video_impl     auto_repeat: bool = False   -- appended before `lifecycle`
  ```

  * **The slider's writer list went from zero to exactly one, by name.** R10 asserted zero on the
    grounds that the length of the video is the operator's decision, and R16 renamed the control
    with a sibling heading rather than write it. Automatic mode is the operator *choosing to hand
    the length over*, so the guard is extended by one audited entry — the way the three Variant Lab
    audio writers were — and **never relaxed to a containment check**.
  * **`value=` is never written, and that is the load-bearing half.** The slider keeps the
    operator's number, so switching back to Strict / Skip / Trim restores it exactly. Asserted
    structurally over every `gr.update(` in the handler.
  * **`voice_overflow` now carries ONE registration** where `test_audio_layers_seam.py` had
    asserted none. The reason that rule existed — *"a handler could otherwise reach the gate"* — is
    now asserted **directly**: the handler's call graph reaches no gate, source or preparation
    function, and it writes no source, confirmation or state object. The radio itself is still a
    **zero-writer** configuration widget.
  * **No fabricated estimate.** `auto_repeat.estimate_markdown()` takes **no arguments**, because
    the count is decided from the real beat grid and the real sections: every figure composable
    before the render would be invented. `_on_repeat_music_change` checks automatic mode **first**,
    before the Single Track / Playlist branch, and `voice_overflow` is threaded into **all ten**
    writers of that read-out — matched positionally by name — because without it, editing the
    playlist queue while automatic mode was armed would repaint exactly the estimate the
    suppression exists to prevent.
  * **The boundary neutralises the slider rather than trusting it.** `repeat_music` is forced to 1
    in automatic mode, so the playlist's pre-analysis capacity gate, the playlist builder's
    pre-admission estimate and R10's whole block all read 1 until the resolver has answered. The
    pre-check is a **string literal** (`voice_overflow == 'auto_repeat'`) for the measured def-time
    reason `repeat_music`'s integer literal records.
  * **Every added statement sits behind an auto-repeat guard**, so a render in any of the three
    shipped modes resolves no new module — except the two bare `= None` declarations before the
    `try`, exactly as `repeated_master_path` and `playlist_master_path` are.
  * **Variant Lab needed no change**: the declaration rides on the already-batch-frozen
    `voice_overflow`, which the batch wrapper never assigns, and each candidate resolves
    independently inside its own boundary.
  * Progress is Stage-6 `STATE` events under `phase="auto_repeat"`, one per count tried. **Measured
    activity, never a percentage or an ETA** — how many counts will be tried is not known until one
    fits.

  Full contract: `.claude/rules/auto-repeat.md`.
- **The Render tab has a live activity panel above the Status box, and the render controls
  interlock while a render owns the mutex (UX-RENDER-ACTIVITY V1).** The owner's complaint was that
  a four-line `Status` textbox which has not changed for twenty minutes is indistinguishable from a
  frozen application. The answer is the third instance of a shape this file already carries twice:

  ```
  render_activity         gr.HTML, directly ABOVE status_output. gr.Markdown would strip every
                          data-* attribute and leave the browser timer nothing to read.
  RENDER_ACTIVITY_CSS     where the MOTION lives -- one @keyframes, no timer
  _RenderActivityReporter ONE per top-level render event, reusing raw_cutter_activity.ActivityClock
  _render_interlock_lock / _render_interlock_restore   the two halves of the control interlock
  _render_is_active       ONE diagnostic read of the EXISTING active-render slot
  ```

  * **Both render events' `fn`, `inputs` and emitted shape are unchanged except for one appended
    output.** `render_activity` is appended LAST to each `outputs` list (`process_btn` 6 → 7,
    `render_selected_variants_btn` 5 → 6), and the panel is projected by
    `_process_video_guarded_unlocked`, which already did the 3→6 projection — so
    `process_video_guarded` carries it out through its existing `yield from` with no loop of its
    own, and **`process_video` keeps its 3-value contract**.
  * **The panel rides on `session_state`**, exactly as the Audio Layers and Smart Mix read-outs do,
    and for the same reason: `ProgressView` lives inside `process_video`, the worker thread must
    never touch a Gradio component, and that generator's yield arity is pinned.
  * **`gr.skip()`, never `''`, when no panel was published for a frame** — an empty string blanks a
    `gr.HTML`. **A refusal carries no activity frame at all** (five yields), the rule the Raw
    Cutter's `refuse(...)` and Prepare & Verify's declined click already follow.
  * **No poll, timer, coordinator, worker or endpoint was added, and `status_queue.get()` is still
    unbounded.** The elapsed clocks are advanced by the browser (`CUT_ACTIVITY_JS`, anchored on
    `data-job-token`) and the animation is CSS, so a silent Stage 5 stretch stays alive with zero
    server frames. The installer gained **one selector token and one uniform field triple**;
    `app.load(fn=None, …)` is still four registrations and cutter behaviour is byte-identical.
  * **The interlock set is derived from the six non-blocking `_RENDER_LOCK.acquire()` callers**, not
    from sweeping the UI: `process_btn`, `render_selected_variants_btn`, `prep_verify_btn` and
    `sample_btn` are disabled. The two Raw Cutter buttons are **deliberately not**, because they
    already have their own server-managed interactive state and a render event writing them would
    be a second authority over one widget; they keep their own accurate refusal. The Audio Cutter
    holds no mutex at all. A test pins the holder count at six so a seventh forces a decision.
  * **The DISABLE half is a separate `.click` registration declared first; the RESTORE half is a
    chained `.then()`.** That is what keeps the render registration byte-identical, and — measured
    on the pinned version — a `.then()` link runs *after* the generator's `finally`, so the controls
    cannot come back until the worker was joined and the mutex released. A terminal yield could not
    promise that: it runs inside the `try`.
  * **Create Music Video is restored from the source gate, never to `True`**, and a render whose
    invocation id is the one THIS PAGE holds returns `gr.update()` for everything, so an older
    invocation's delayed `.then()` cannot unlock a newer job's controls.
  * **`_source_ui_updates` now reads `and not _render_is_active()`**, which closed a real hole:
    Scan and Confirm take no mutex, so re-confirming mid-render re-enabled Create from a completely
    unrelated handler.
  * **R2/F1: NEITHER render event declares a shared `concurrency_id`, and both carry
    `concurrency_limit=None`.** `RENDER_CONCURRENCY_ID` is gone. Re-measured in the real
    application over HTTP on the pinned version, the shared `concurrency_limit=1` lane did not
    refuse a competing render and did not drop it — it held the event undelivered and then ran it
    in full: **14 admissions and zero refusals across seven overlap cases**, the second render
    admitted 69 ms to 9.2 s after the first released, with a same-session duplicate behaving
    exactly like a cross-session one. (V1's "a duplicate is discarded" came from a standalone probe
    and was a browser-side `trigger_mode: "once"` effect.) This is the same trap, and the same fix,
    as MEDIA-VERIFY-S2-A R3. Afterwards: one admitted, the rest refused in 2.6 ms, in every case.
  * **R2/F1: a refusal leaves `render_invocation_state` alone** (`gr.skip()`, not `''`) — otherwise
    a delivered second click would blank the id and disarm Cancel for a render still in flight.
  * **R2/F2: the lock half writes NOTHING when a render is already active** — no greying for a page
    whose click is certain to be refused (so it cannot be left dead), and `gr.skip()` for the panel
    so the owning page's live clock is not replaced by a zeroed one.
  * **None of it is an authorization boundary.** `_RENDER_LOCK.acquire()` is still the sole
    admission authority and `_RENDER_LOCK.locked()` is still called nowhere. What R2 changed is
    that the mutex is now actually reached in the one state where its answer matters.
  * **R2/F2: Cancel's `outputs` are `[status_output, render_activity]`** — the one widget it
    gained. The active-render slot now carries the live reporter beside its lifecycle, so the
    Cancel event publishes a `Cancelling` panel with the render's REAL elapsed figures and its
    EXISTING job token: measured at 84 ms after the press, `data-job-token` and `data-phase-token`
    unchanged. V1 kept Cancel to the status line because the panel it could then have built would
    have reset the clock; that objection is removed, not accepted. `inputs` is still exactly the
    plain invocation id, and it still writes no execution widget, report panel or state object.
  * **R2/F3: the Variant Lab batch's terminal panel carries `outcome.headline()` as its detail** —
    the batch's own recorded counts, the same string the status line is built from.

  Full contract: `.claude/rules/render-activity.md`.
- **The Audio Cutter has a Folder Batch mode, and it holds a NARROW mutex of its own (R15-B).** One
  Start Folder Batch press cuts a folder of audio files and audio-bearing videos with no per-file
  approval. The tab gained a **Mode** radio and two visibility groups; there is **no new top-level
  tab** and **no second set of cutting settings** — the six controls are the same widgets both modes
  read, and `BatchSettings.as_settings()` returns the exact dict `_audio_settings` produces, pinned
  against that resolver's own `Return` node.

  ```
  _AUDIO_CUT_LOCK        a NEW narrow mutex, taken FIRST by _on_audio_cut AND _on_audio_batch_run
  _AUDIO_BATCH_JOB       (invocation_id, CutterJob) -- one slot, deliberately NOT _cutter_job
  _on_audio_batch_run    the loop; _on_audio_batch_run_ui is the presentation wrapper
  audio_handoff_state    the EXISTING R15-C state, written with MODE_BATCH
  audio_batch_invocation_state   this page's own batch id (R2/F1); the Cancel registration's
                                 ONE input, and the Start registration's EIGHTH output
  ```

  * **It is deliberately not `_RENDER_LOCK`.** That mutex exists because `create_music_video` clears
    a process-global `input/processing` directory and because S2-A/D0 traced clip-extraction
    timeouts to concurrent FFprobe reads against the drive a render extracts from. The Audio Cutter
    touches `input/processing` not at all, writes nothing into `output/`, and reads only the
    operator's own sources — so joining it would serialise audio cutting against every render for no
    reason the Audio Cutter can point at, and would force a **seventh** holder onto the count
    `tests/test_render_activity.py` pins at six precisely so a seventh has to be argued for. What it
    *does* serialise is Single File against Folder Batch, which is all the accepted scope asked for.
  * **All four registrations carry `concurrency_limit=None` and join no group.** Measured twice on
    the pinned `gradio==6.19.0` — MEDIA-VERIFY-S2-A R3, then UX-RENDER-ACTIVITY R2 in this
    application over HTTP — a shared lane of 1 holds a competing click **undelivered** and then runs
    it in full. **The mutex can only refuse an event the queue actually delivers.**
  * **ADMISSION IS FIRST, in both modes (R2/F2 — V1's ordering was a defect).** V1 ran the whole
    preflight before the mutex; that preflight holds an `-encoders` child, an FFprobe of the
    operator's file and **a full recursive folder scan**, so a competing press whose scan spanned
    the active job's release was measured being **admitted as a delayed second job**. Only pure
    widget resolution stays outside the lock now. Every refusal message and the validation order are
    unchanged, a refused batch still creates no directory and **publishes no notification**, and the
    mutex is handed back from the preflight's own `finally` — including under `GeneratorExit`.
    `validated` flips after `_audio_tools()`, which also closes a V1 gap where a missing FFmpeg
    stranded the mutex and locked the operator out of both modes.
  * **Cancel Batch names the batch it belongs to (R2/F1).** V1's handler took **no inputs** and
    reached the process-global token, so a stale press cancelled the *next* batch and a second
    browser session could cancel — and read the panel of — a batch it did not own. The slot now
    holds `(invocation_id, job)`, the id lives in per-session `gr.State`, and a page that never ran
    a batch holds `''` and matches nothing. A refused competing Start can no longer overwrite or
    clear the running batch's panel facts. Same shape as `_active_render_slot`, reused not reinvented.
  * **The handoff is R15-C's, untouched.** The batch writes `audio_handoff_state` and the existing
    `audio_open_preview_btn` / `_on_audio_open_in_library` read it unchanged, so there is no second
    review surface and no second source-discovery engine. Every running and refused frame writes
    `None`, so a batch still working cannot leave the offer pointing at the previous job.
  * **`audio_mode.change` writes VISIBILITY ONLY.** It is not an output of the source box, the folder
    box, any of the six cutting controls, the plan table, the report or any state — which is how
    "switching modes discards nothing" is guaranteed rather than intended.
  * **The batch writes no Single File widget.** Those keep their own accurate server-side refusal,
    the same trade UX-RENDER-ACTIVITY made for the two Raw Cutter buttons.
  * **`_cut_progress_html` gained one keyword-only `elem_prefix`** whose default reproduces the
    pre-R15-B markup **byte for byte**; a document-wide `id` may appear once and this is the third
    panel that renderer builds. A string default keeps its AST-extraction namespace at two names.
  * **`CUT_ACTIVITY_JS`'s selector gained ONE token** (`.bs-audio-activity`), exactly as
    UX-RENDER-ACTIVITY added its own. Still one installer, one interval, one anchor map, no network
    call — and the two assertions that spell the selector out in full were amended, which is the
    maintenance each append performs.
  * **`gui.py` gained no `subprocess.run` call site**: every child is launched by
    `audio_batch_export`, and the pinned count of two (the delivery preview and the Director) is
    untouched.
  * **ONE notification for the whole batch**, never one per source or clip, through the eighth
    authorised producer and a seventh translator. `skipped` joins `completed`/`no_clips`/`partial` on
    the "this went right" side, so a folder of silent screen recordings is not announced as a failure.

  Full contract: `.claude/rules/audio-batch.md`.
- **The asyncio Proactor patch that swallows benign `WinError 10054` pipe resets is intentional**, not
  dead code.

## Routing table

| Seam you are editing | Open |
|---|---|
| progress panel, `ProgressView`, event plumbing, Qwen live progress | `.claude/rules/progress-events.md` |
| the Raw Cutter's **Activity & Performance** panel, `_cut_activity` / `_cut_activity_final`, `CUT_ACTIVITY_JS` or `raw_cutter_activity.py` (R12) | the R12 bullet above **+** `ROADMAP.md` R12 for the product contract — and `tests/test_raw_cutter_activity.py`, which executes the pure timer rules rather than asserting about them |
| the Raw Cutter's capacity preflight, `StorageExhausted`, `measure_free_space`, `disk_guard.py`, `OUTCOME_STORAGE_FULL` / `TERMINAL_STORAGE_FULL`, or the batch manifest **checkpoint** (R4-D) | `.claude/rules/raw-cutter-storage.md` **+** `ROADMAP.md` R4-D for the product contract. A new terminal class must be added to **all four** keyed tables (`summary_text`'s headline dict, `_CUT_BATCH_ACTIVITY`, `_CUT_BATCH_HANDOFF`, and `_notify_cut_batch`'s rules) — the headline dict is a plain index and raises `KeyError` without it. `.claude/rules/desktop-notifications.md` too, since a storage stop may never be announced as a success |
| the **"Review these clips"** button, `cut_handoff_state`, `_cut_handoff`, `_on_cut_open_in_library`, `_CUT_BATCH_HANDOFF` or `cut_handoff.py` (R11) | the R11 bullet above **+** `ROADMAP.md` R11 for the product contract — and `tests/test_cut_handoff.py`, which executes the real `_on_cut_run` on every terminal path rather than asserting about it. `.claude/rules/clips-preview.md` too if you touch what Video Review does with the folder it receives |
| Video Review's **Confirm / Proceed / Discard all loaded clips** path, `_clips_confirm_frames`, `_clips_discard_all_frames`, `_clips_working_frame`, `_CLIPS_TRANSFERS`, `iter_sorted_clips`, `TransferTally`, `transfer_guard.py` (R13), or any `SortPlan` admission rule (UX-ZERO-KEEP) | `.claude/rules/video-review-transfer.md` **+** `.claude/rules/clips-preview.md` — the page lifecycle it decides against is the coordinator's, and `ROADMAP.md` R13 / UX-ZERO-KEEP for the product contract. `.claude/rules/audio-review.md` too if you touch `SortPlan.can_sort`, which Audio Review is admitted by |
| Video Source block, scan/confirm/gate, the shared gate core | `.claude/rules/input-gate.md` |
| the C3 2–4-candidate render seam, render mutex, continuation policy, batch summary | `.claude/rules/variant-lab.md` **+** `.claude/rules/input-gate.md` **+** `.claude/rules/pipeline-core.md` |
| the **Cancel Active Render** button, `render_invocation_state`, the active-render slot, `RenderLifecycle`, or any `lifecycle=` parameter on a pipeline function (C3-R1A) | `.claude/rules/render-worker.md` **+** `.claude/rules/variant-lab.md` (C3-R1A section) **+** `.claude/rules/pipeline-core.md` **+** `.claude/rules/progress-events.md` |
| R7.3's **fourth** overflow choice, `_on_voice_overflow_change`, `auto_repeat.py`, `prepare_cycle` / `repeat_prepared_cycle`, or anything that writes `repeat_music` (Auto Repeat to Fit V1) | `.claude/rules/auto-repeat.md` **+** `.claude/rules/audio-mixdown.md` (the three policies it must not disturb, and the planner it calls unmodified) **+** `.claude/rules/music-repeat.md` (the split, and the extension arithmetic it reuses) **+** `.claude/rules/music-playlist.md` (the one capacity calculator it generalised) — and `.claude/rules/variant-lab.md` if you touch what the batch freezes |
| the **Music Source** radio, the playlist queue, any of its seven buttons, `playlist_state`, `music_playlist.py` or `music_playlist_builder.py` (R16) | `.claude/rules/music-playlist.md` **+** `.claude/rules/music-repeat.md` (Repeat Playlist is R10's control over a different cycle) **+** `.claude/rules/pipeline-core.md` (the frame-locked timeline the soundtrack's duration feeds) — and `.claude/rules/audio-mixdown.md` if you touch where voice and SFX are placed against it |
| the six creative sliders, Variation Seed, Randomize | `.claude/rules/creative-controls.md` |
| the **AI Director** group, its instruction box, either Director button, `director_proposal_state`, or the one-shot model invocation | `.claude/rules/director.md` **+** `.claude/rules/creative-controls.md` **+** `.claude/rules/creative-presets.md` — Apply writes the seed, the six sliders and the preset label, so all three writer matrices apply |
| the Creative Preset selector and its `.input()` graph | `.claude/rules/creative-presets.md` |
| the **Freestyle** accordion, its checkbox, any of the ten section dropdowns, the summary textbox, or the tuple threaded through the render wrappers | `.claude/rules/freestyle.md` **+** `.claude/rules/creative-controls.md` — the rules modulate five of the six global controls, so both apply |
| Variant Lab **visual** widgets, master seed, Spread, Generate handlers | `.claude/rules/variant-lab.md` |
| Variant Lab **audio** subsection, or any of its three audio outputs (E2) | `.claude/rules/variant-lab.md` **+** `.claude/rules/audio-mixdown.md` |
| Variant Lab **comparison / Apply Selected** seam, candidate count, batch state (C3) | `.claude/rules/variant-lab.md` **+** `.claude/rules/creative-presets.md` **+** `.claude/rules/audio-mixdown.md` — Apply writes both creative and audio widgets, so all three writer matrices apply |
| voice clips, Smart Mix folder/roles/Amount/Level, the report panels | `.claude/rules/audio-mixdown.md` |
| Media Library Preparation scan/analyze, batch size | `.claude/rules/library-preparation.md` |
| the **Verify Sources** button, its report box, the FFprobe metadata probe, or render↔verification exclusion (S2-A) | `.claude/rules/source-verification.md` **+** `.claude/rules/library-preparation.md` (the cache question goes through `classify_library_sources`) **+** `.claude/rules/pipeline-core.md` (the probe shares `_run_media_command` and `FFPROBE_PATH`) — **+ `.claude/rules/prep-activity.md`** if you touch either frames generator, `_activity_frames`, `_prep_phase` or `_run_prep_in_worker`'s event wait |
| the in-flight **activity** for Scan / Analyze / Verify / Sample, `_activity_frames`, `_verify_sources_frames`, `_sample_decode_frames`, `_prep_phase` or `prep_activity.py` (UX-PREP-ACTIVITY) | `.claude/rules/prep-activity.md` **+** `.claude/rules/source-verification.md` (the mutex, the pin and the staleness rule it must not disturb) **+** `.claude/rules/progress-events.md` (the generator-lifetime rule the join rests on, and the ETA ban it restates) |
| the **Render Activity** panel, `render_activity`, `_RenderActivityReporter`, `_publish_render_activity`, either interlock handler, `_render_is_active`, `RENDER_ACTIVITY_CSS` or `render_activity.py` (UX-RENDER-ACTIVITY V1) | `.claude/rules/render-activity.md` **+** `.claude/rules/progress-events.md` (`active_measurement` / `completed_stages`, and the ETA ban) **+** `.claude/rules/render-worker.md` (the lifecycle it reads for `Cancelling`, and the generator-lifetime rule the chained restore rests on) **+** `.claude/rules/variant-lab.md` if you touch the batch's candidate context. Touching `CUT_ACTIVITY_JS` also means the Raw Cutter R12 bullet above and `tests/test_raw_cutter_activity.py`, which pins that installer |
| the Audio Cutter's **Mode** radio, its Folder Batch half, `_AUDIO_CUT_LOCK`, `_AUDIO_BATCH_JOB`, `audio_batch.py`, `audio_batch_activity.py` or `audio_batch_export.py` (R15-B) | `.claude/rules/audio-batch.md` **+** `.claude/rules/audio-review.md` (the single cut it composes over, and the one review surface its handoff lands on) **+** `.claude/rules/raw-cutter-storage.md` (the R4-D rules it reuses rather than re-derives) **+** `.claude/rules/desktop-notifications.md` (its outcome must stay a translation of `audio_batch`'s own typed class). Touching `CUT_ACTIVITY_JS` also means the Raw Cutter R12 bullet above, `tests/test_raw_cutter_activity.py` and `tests/test_render_activity.py` — **both** spell the selector out in full |
| Settings → **Video Analysis Cache**, the shared cache folder, the Import button, or Cache Management's analysis category | `.claude/rules/shared-analysis-cache.md` **+** `.claude/rules/stage5-cache-identity.md` (the directory is deliberately not part of identity) |
| `_settings_on_load`, the one server-side `app.load`, `pref_collision` / `_on_collision_policy_change`, `_on_reset_folder_prefs`, or **any new saved option in the Settings panel** | the *Settings preference consistency* bullet above **+** `.claude/rules/desktop-notifications.md` (the sibling option shares both the page-load reader and the no-op-guard rule) — and `tests/test_settings_pref_consistency.py`, which executes the shipped handlers against the real store rather than asserting about them. A new option is not finished until it is in `_settings_on_load` **and** its writer carries the no-op guard |
| Stage 0 / scan / planner timings surfaced in the UI | `.claude/rules/scale-diagnostics.md` |
| Settings → **Desktop notifications**, `notify_envelope`, `_notify_publish` / `_notify_drain`, any `_notify_*` translator, or any of the five `NOTIFY_*_JS` scripts (R17-A) | `.claude/rules/desktop-notifications.md` **+** the subsystem rule of whichever job you are touching the terminal point of — the outcome must stay a *translation* of that subsystem's own typed class, never a derivation from its status text |
| render modes, encoder branches, frame lock | `.claude/rules/pipeline-core.md` |
