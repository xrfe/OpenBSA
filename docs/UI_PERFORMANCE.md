# UI compatibility and performance

The desktop theme, summary layouts, typography, icons and original Run button
contract are preserved. Small-screen navigation switches between Configure,
View (the currently selected section summary/plot), and AI. It does not reset
configuration or force a different summary. The dashboard reflows to two columns
on tablet and one on phone; its original panels remain.

Viewport heights use dynamic viewport units. Focus indicators, labelled chat
input, focusable view headings, transition-only simulation announcements,
accessible result-recovery errors and reduced-motion support are included.
The running button still supports double-click cancellation and also accepts
Enter, Space or Escape when focused. No fake percentage progress is displayed.

## Data and update boundaries

- Full simulation and experimental arrays stay in session-owned server objects.
  Dash stores carry a 108-byte reference rather than the numerical result.
  Existing scientific callbacks resolve full data before analysis/export.
- References cannot load another session's object, including when a shared host
  cache root is configured. Old cache snapshots are pruned on new writes after
  30 days or beyond 128 objects/session. Durable jobs/history remain separate;
  expired references provide an accessible instruction to reload from History.
- Figures are sampled only at the callback output boundary. Lines retain
  endpoints and bucket extrema, at most 1,600 points/trace. Field plots use at
  most 256 x 256 uniform samples with original color-range limits. Field-grid
  sampling is not a method for detecting numerical extrema. A notice identifies
  sampled plots; analysis/export always use the full arrays.
- Simulation polling stops when idle/terminal. Manual submission enables it;
  the active AI stream forwards exact submitted job IDs and enables it for AI
  jobs. Foregrounding the browser makes one reconciliation probe.
- Streaming ticks carry small render state rather than posting conversation
  history. Changed text patches only the current response bubble. Completed
  history is rebuilt only on message changes; unchanged traces are not resent.
  Both timers pause in hidden tabs and finish/reconcile on return.

## Recorded local benchmark

From the repository root, run `python tools/benchmark_ui.py --workers` with the
project virtual environment active.
Output: `performance-results.json`. Runs and history are isolated under
`cache/performance-probe`; no cloud calls or user-session edits are made.

Python 3.12.10, four real PyBaMM CCCV models, five callback samples/model:

| Model | Full result JSON | Completion response | Median callback | Maximum callback |
|---|---:|---:|---:|---:|
| SPM | 10.46 MB | 687 B | 345 ms | 353 ms |
| SPMe | 12.03 MB | 687 B | 405 ms | 425 ms |
| DFN | 25.34 MB | 687 B | 874 ms | 910 ms |
| ECM | 158 KB | 687 B | 6.8 ms | 36.7 ms |

These are in-process Flask/Dash server callback timings, including resolution,
encoding and result-object handling; not browser paint/GPU/network benchmarks.
The report's model wall times include five completion callback measurements.
Two concurrent SPM/DFN jobs both completed in 12.85 seconds; observed concurrency
was two. Peak measured parent RSS was 365 MiB and summed child RSS was 773 MiB
in that scenario (separate peaks, not a synchronized combined-memory reading).

The explicitly synthetic 50,000-point display stress case shrank from 810,922 B
to a 108 B reference; its sampled figure was 22,752 B. Sampling took 9.6 ms,
retained the injected spike, and full-resolution round-trip equality passed.

Initial workstation acceptance targets: completion response under 2 KiB;
completion callback under 1.5 s for these reference workloads; no periodic
simulation requests when idle; line display bounded at 1,600 points; two admitted
workers complete without crossing session ownership. Recorded measurements meet
the server/payload/concurrency targets. Machine load and model size affect timings.

### Browser profile

`browser-performance-results.json` records a Chromium session at 1655 x 1188:
initial DFN dashboard restoration, section navigation, keyboard start, Escape
cancellation, then idle observation. Seven event-handler-to-next-frame samples
were 7.1–11.7 ms. Four long tasks occurred (maximum 116 ms). Final sampled JS heap
was 44.3 MB. A 24.0-second idle interval added **zero callbacks and zero bytes**.
These frame samples exclude pre-dispatch input queuing delay and do not constitute
a universal input-latency or zero-jank guarantee. Resource sizes are browser
PerformanceResourceTiming values; server callback sizes above are measured separately.

The profiler is opt-in at `/?profile_ui=1`, records counts/timings/memory only,
and exposes its local JSON readout in `#browser_performance_readout`. It records
no message text or parameters and makes no telemetry requests. Navigate back to
`/` to disable its observer/timer overhead. Profiling is off during normal use.

## Practical limits

This is a baseline, not a promise of zero lag. Real phone/tablet hardware,
Firefox/Safari, assistive-technology audits, extended browser long-frame/heap profiling,
large multi-cycle degradation/composite campaigns and shared-server saturation
remain broader release checks. Reference caches use local disk and result
decoding still costs CPU/RAM; complete numerical fields can be tens of MB.
