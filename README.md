# LHCb Λc(4214)\* Acceptance Analysis

Measures the **detector acceptance** for the decay chain
**Λc(4214)\* → Λc(4122) π π** with **Λc → p K⁻ π⁺**, over LHCb Monte-Carlo
simulation (`.sim`) processed through the Gaudi/GaudiPython stack. For each
simulated event it identifies a complete signal decay and checks whether the
decay products leave hits in the VELO (VP), Upstream Tracker (UT), and Magnet
Stations (MS), then reports the gain `1 + ms/(vp+ut)` from adding MS coverage.

## Branches

- **`main`** — the original analysis as written in 2022: a set of interactive,
  lab-notebook-style scripts (`script_v3.py`, `interactive.py`, `analysis.py`,
  `example.py`, `tests_sandbox.py`).
- **`refactor/lcstar-analysis`** (this branch) — a 2026 AI-assisted refactor of
  that work into a tested, documented package. The 2022 scripts are preserved
  under `notebooks/` for reference.

### What the refactor changed

- Fixed two silent bugs in `script_v3.py` that made the acceptance loop count
  nothing: a daughters dict keyed by store-index but read by PID, and a `set`
  indexed positionally — both hidden by bare `except:`.
- Split the pipeline into `lcstar_analysis/`: pure reconstruction/detection
  logic (`decay.py`, no Gaudi import) separated from the Gaudi I/O
  (`gaudi_setup.py`, `run_acceptance.py`).
- Added a `pytest` suite (21 tests) that runs with no LHCb stack and no `.sim`
  file, using fakes that mimic the real Gaudi objects.
- Replaced copy-pasted particle/antiparticle branches with a single `sign`
  multiplier, narrowed the bare excepts, migrated to Python 3.14 syntax and
  f-strings, and deduplicated the Gaudi boilerplate.
- Archived the 2022 scratch scripts under `notebooks/` and added this README.

## Layout

| Path | Purpose |
|------|---------|
| `lcstar_analysis/particles.py` | PDG ID constants and the tracked-particle set. |
| `lcstar_analysis/decay.py` | Pure decay-reconstruction and detection logic. **No Gaudi import.** |
| `lcstar_analysis/gaudi_setup.py` | The one place that configures the Gaudi app / event store. |
| `lcstar_analysis/run_acceptance.py` | Entry point: wires the event store to the logic. |
| `tests/` | `pytest` suite with fakes standing in for Gaudi objects. |
| `notebooks/` | Archived exploratory scripts (not maintained). |

## Running against simulation

The Gaudi stack is launched via `lb-run`, e.g.:

```bash
lb-run -c best Gauss/v55r2 python -m lcstar_analysis.run_acceptance \
    /path/to/Lcstar2Lcpipi.sim -n 1000 -o output.txt
```

## Tests

The physics logic is decoupled from Gaudi, so it is tested with no LHCb stack
and no `.sim` file:

```bash
python -m pip install pytest
python -m pytest
```

The test fakes implement the same method surface as the real MC objects
(`.particleID().pid()`, `.mother().index()`, `.mcParticle()`), so the code path
under test is identical to the one that runs on real simulation.

## Design notes

The pure logic (`decay.py`) never imports Gaudi and runs directly on the real
event-store objects by duck typing — no translation layer — so the same code
applies to a real `.sim` by changing only the input path. Charge conjugation is
handled with a single `sign` multiplier rather than duplicated branches, and
motherless (beam) particles are skipped with a narrow
`except (ReferenceError, AttributeError)` rather than a bare `except`.
