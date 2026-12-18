# Development Log — stable 0.2

This file is the chronological development record for the `stable/0.2` branch of EarthNG Plus.

It is intentionally version-specific. Future release lines must have their own logs (for example, `DEVELOPMENT_LOG_0.3.md`) rather than mixing work from different versions here.

## How this log is maintained

Record meaningful development work as it happens, including:

- features and improvements;
- bugs, investigations, fixes, and regressions;
- experiments and implementation decisions;
- tests performed, test conditions, and observed results;
- incomplete work, known limitations, and follow-up tasks;
- milestone summaries and release-readiness notes.

Distinguish confirmed results from hypotheses. Do not mark an item complete until its implementation and relevant verification are established. When a test is based on user observation, identify it as user-tested.

## Status key

- **Done** — implemented and verified to the level stated in the entry.
- **In progress** — work has started but is not complete.
- **Investigating** — cause or solution is still being examined.
- **Blocked** — cannot proceed until a dependency or external issue is resolved.
- **Planned** — recorded for future work; not started.

---

## 2026-12-18 — Initial log setup

### Ground Cover: vegetation streaming and persistence

**Status: Done — confirmed by user testing**

**Problem**

Ground cover/grass had a streaming or visibility issue during driving. The goal of this work was to prevent the grass from disappearing during a longer drive and to keep ground-cover loading stable as the player moved through the world.

**Work and verification**

- The ground-cover behavior was investigated and adjusted during development of the `stable/0.2` line.
- A diagnostic JSONL capture named `earthng_groundcover_diagnostics.jsonl` was reviewed.
- The capture covered approximately 13 minutes 16 seconds of driving, with a recorded peak speed of 257.24 km/h.
- The user reported that, during the extended drive, the grass remained visually present and did not meaningfully disappear. This is the primary visual verification for this entry.

**Diagnostic observations**

- 2,922 samples were present in the capture.
- Gather start/finish counts matched: 89 starts and 89 finishes.
- The capture recorded 23 move flushes and 24 committed moves.
- Patch processing completed 32,155 chunks during the capture.
- The final sample still showed active background patch processing: 1,412 total patches, 1,134 remaining, and patch processing active.
- The final sample reported 31 cover objects.
- No last error was recorded; stale state was false. Collision-disable errors and collision-sink fallbacks were both zero.

**Interpretation and caveats**

The diagnostic `groundCover.billboards` counter sometimes reached zero while driving. On its own, this counter does not establish that grass was visibly absent: cover objects remained present, patch processing continued, and the user's visual test did not show meaningful grass disappearance. Treat this counter as a diagnostic item to investigate if future captures or visual tests indicate a real regression. Do not interpret it as proof of a rendering failure by itself.

**Result**

The long-drive visual test was successful according to the user's observation. The ground-cover issue is recorded as resolved for the tested scenario. Broader testing across different maps, speeds, sessions, and streaming conditions may still be useful.

---

## Open follow-ups

- Continue monitoring ground-cover visibility during future performance and streaming tests.
- If the billboard counter reaches zero in later captures, correlate it with visual observations and the surrounding cover/patch state before classifying it as a failure.
- Add future work here chronologically, preserving the distinction between implementation status and verification status.
