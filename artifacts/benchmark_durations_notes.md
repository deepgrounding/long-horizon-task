# Figure 5 data notes

Real, sourced data only -- no fabricated or estimated numbers for benchmarks that
don't report a human-time-to-complete baseline.

## Included (see benchmark_durations.csv)

- **GAIA Levels 1/2/3** (6.8 / 10.5 / 17.7 min): directly quoted from the GAIA paper's own
  annotator-reported averages (arXiv:2311.12983, verified via full-text fetch).
- **METR HCAST/RE-Bench/SWAA composite** (4 min - 4 hr): not the suite's literal min/max
  task length, but the human-time band METR's own paper (arXiv:2503.14499) uses to
  characterize where frontier-model success falls from ~100% to <10% -- the most
  defensible "range" the paper itself states.
- **SWE-Bench Pro** (illustrative 4hr-24hr band): the paper (arXiv:2509.16941) only states
  tasks "may require hours to days for a professional software engineer" without a precise
  distribution; plotted as an illustrative band and labeled as such in the source column,
  not presented as a measured distribution.

## Explicitly excluded for lack of a real, sourced number

- **SWE-bench / SWE-bench Verified** (original): the SWE-bench paper itself (arXiv:2310.06770)
  reports no human-resolution-time statistic (checked directly). METR's paper says it used
  "independently collected human time data based on estimates" for SWE-bench Verified but a
  specific number/table wasn't extractable from the sources checked in this session.
- **WebArena**: no human-completion-time statistic found.
- **OSWorld**: no human-completion-time statistic found (fetch of the paper's full text did
  not surface one; may exist in the paper's tables but wasn't confirmed).
- **AgentBench, tau-bench, Vending-Bench**: no comparable human-time-to-complete baseline.
  Vending-Bench reports an agent token budget (>20M tokens/run for a continuous business
  simulation), which isn't a bounded-task human-time comparison and would need reframing to
  belong on this axis.

This was originally scoped as a richer multi-benchmark scatter (per PLAN.md Sec 6); a
dedicated research pass hit a session usage limit partway through, and the direct follow-up
research (done in the main session) prioritized verifying a smaller set of numbers against
primary sources over covering more benchmarks with weaker sourcing. The resulting figure is
sparser than originally planned but every point is traceable to a primary source. The sparsity
itself is arguably informative: most agentic benchmarks do not report a human-time baseline at
all, which the Sec 7 prose notes explicitly.
