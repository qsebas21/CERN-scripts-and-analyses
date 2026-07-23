# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repository is

A personal collection of Python scripts for LHCb (CERN) Monte Carlo simulation analysis, written
against the Gaudi/GaudiPython framework. There is no build system, package manifest, or test
suite — these are physics-analysis scripts, many originally written and run interactively
(line-by-line or cell-by-cell in IPython) rather than executed end-to-end as programs. Several
files are unfinished or contain known-broken code (undefined variables, stray syntax) left in
place as work-in-progress or notes-to-self; do not assume a file runs top-to-bottom without
checking it first.

**Target language version: Python 3.14.** Several existing files still contain Python 2-only
syntax (print statements without parentheses, `except TypeError, e`) left over from when these
scripts ran under an older LHCb software stack. When touching this code, migrate it to valid
Python 3.14 rather than preserving Python 2 syntax.

## Runtime environment

These scripts are written against `GaudiPython`, `Configurables`, `ROOT`, and `GaudiConf` — the
LHCb/Gaudi software stack, normally launched via `lb-run` against a specific Gauss/LHCb
application version and an IPython shell, e.g. (see the comment header in `interactive.py`):

```
lb-run -c best Gauss/v55r2 ipython
```

That stack is not installable via pip and is not available in this environment, and these
libraries cannot be imported or exercised locally — do not attempt to `pip install` them or invent
a local run/test command for code that depends on them.

**No `.sim` files are available.** These scripts read LHCb event-simulation output via
`EventSelector().Input` (e.g. `DATA='PFN:/path/to/file.sim'`), and none of that simulation output
exists in this environment. As a result nothing here can be executed or validated against real
data — treat all work as static reading/editing/refactoring of the logic. When making changes,
reason carefully about correctness by inspection (variable definitions, loop bounds, PID logic)
since there is no way to run the script and observe behavior to catch mistakes.

## Physics/domain context

The analysis targets the decay chain **Λc(4214)\* → Λc(4122) π π**, with **Λc → p K π**. Key PDG
particle IDs used throughout (and their antiparticles, negated):

- `4214` — Λc(2625)\* ("Lcstar")
- `4122` — Λc ("Lc")
- `2212` — proton, `321` — kaon, `211` — pion

Scripts generally walk `evt['/Event/MC/Particles']` (a `GaudiPython` event-store collection of
MC particles) to find these particles, build a `mother -> daughters` PID map by matching
`particle.mother().index()`, and check whether the expected daughter PIDs are present to identify
"good"/complete decays. Charge conjugates are handled by checking both the PID and its negation
(sign flip) since either Λc\* or anti-Λc\* may appear in an event.

Detector hit collections referenced (used to check whether decay products are actually detectable):
- `/Event/MC/VP/Hits` — VELO (vertex locator) hits ("vp")
- `/Event/MC/UT/Hits` — Upstream Tracker hits ("ut")
- `/Event/MC/MS/Hits` — Magnet Stations hits ("ms")

A recurring pattern across scripts is computing an acceptance/efficiency ratio between detector
subsystems, e.g. `1 + ms_decs / (vp_decs + ut_decs)` — "gain" from adding Magnet Station coverage
on top of VELO+UT coverage.

## File-by-file notes

- `interactive.py` / `analysis.py` — early Gaudi app setup + ad hoc interactive exploration
  (listing event-store nodes, one-off particle counting). Treat as reference/scratch, not a
  reusable module.
- `script_v3.py` — the most complete, structured version: sets up the Gaudi app, then for each
  event builds `pid_dict`/`parts_dict` of Λc\*/Λc daughters, determines if a full decay is present,
  and tallies how many such decays leave hits in VP/UT/MS, writing a summary to `output.txt`.
  This is the closest thing to a "current best" algorithm in the repo.
- `tests_sandbox.py` — a long, linear sequence of one-off checks and experiments (counting
  γ→e+e− conversions in VELO, checking for both Λc\* and anti-Λc\* in the same event, plotting
  origin vertices with matplotlib, writing hit coordinates to text files, several iterations of
  the decay-reconstruction logic later refined in `script_v3.py`). It's a lab notebook, not a
  test suite in the pytest sense — don't confuse it with automated tests.
- `example.py` — an unfinished/broken port from an FT/UT-based hit analysis to VP hits (mixed
  variable names like `phits_ft_data` used without being defined, a dangling `f=TFile(` call).
  Useful as a reference for the hits→DataFrame record schema (position, momentum, mother PID,
  etc.) but not runnable as-is.

## Working conventions to preserve

- `try/except: continue` around `.mother()`/`.index()` lookups is the established pattern for
  skipping MC particles without a mother (e.g. beam particles) — keep using it rather than adding
  explicit None-checks everywhere.
- Comments like `#doesn't work` or `#what does this do?` mark known-broken or not-understood code
  left intentionally as a note; check with the repo owner before assuming these should be deleted
  vs. fixed.

## Git commit messages

- Do NOT add a `Claude-Session:` trailer (or any session link) to commit messages.

## Current structure (post-refactor)

The maintained pipeline lives in `lcstar_analysis/` (`particles.py`, `decay.py`,
`gaudi_setup.py`, `run_acceptance.py`), tested under `tests/` with Gaudi fakes.
`decay.py`/`particles.py` must stay Gaudi-free. The original scratch scripts are
archived, unmaintained, under `notebooks/`. `script_v3.py` has been superseded by
`lcstar_analysis/run_acceptance.py`.
