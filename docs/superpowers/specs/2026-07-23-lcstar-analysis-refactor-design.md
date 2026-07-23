# Λc\* Acceptance Analysis — Refactor Design

**Date:** 2026-07-23
**Status:** Approved (design phase)

## Goal

Turn a personal collection of LHCb Monte Carlo analysis scripts — currently
lab-notebook-quality, with silent correctness bugs — into a small, correct,
documented, and **unit-tested** Python package that reads like professional code.
The result must serve three purposes equally: a GitHub portfolio piece a hiring
manager reads cold, a repo the author can walk through in an interview without
cringing, and a genuine craftsmanship/learning exercise.

A hard constraint shapes the whole design: **the code must apply directly to the
real `.sim` file when it arrives**, changing only an input path — no logic edits.

## Background / current state

The repo analyses the decay chain **Λc(4214)\* → Λc(4122) π π** with **Λc → p K π**,
using the LHCb/Gaudi software stack (`GaudiPython`, `Configurables`, `ROOT`). PDG
IDs: `4214` (Λc\*), `4122` (Λc), `2212` (proton), `321` (kaon), `211` (pion);
antiparticles are the negated IDs. The analysis measures detector acceptance —
how many complete decays leave hits in VELO (`/Event/MC/VP/Hits`), Upstream
Tracker (`/Event/MC/UT/Hits`), and Magnet Stations (`/Event/MC/MS/Hits`) — and
reports the "gain" `1 + ms_decs / (vp_decs + ut_decs)` from adding MS coverage.

The Gaudi stack is **not pip-installable** and no `.sim` file exists in this
environment, so nothing here can be executed against real data today.

`script_v3.py` is the current "best" pipeline. It is **silently broken**:

1. **Dict keyed by store-index, read by PID.** `pid_dict[i.index()] = …` is written
   but read as `pid_dict[4214]`, always raising `KeyError`. (`tests_sandbox.py:290`
   had the correct pid-keying; `script_v3.py` regressed to index-keying.)
2. **A `set` is indexed positionally.** `parts_dict[…]` holds a `set`, then is read
   as `parts_dict[…][0]` — `TypeError`, sets are not subscriptable.

Both exceptions are swallowed by bare `except:`, so the program runs cleanly and
reports `0` decays for every subsystem, every run. Additional copy-paste bugs:
duplicate `211` check instead of `211`/`-211` (line 69), `and` where siblings use
`or` (line 121).

The four other files are exploratory scratch (`interactive.py`, `analysis.py`,
`example.py`, `tests_sandbox.py`), some containing intentionally broken notes and
Python-2 syntax.

## Design decisions (as agreed)

- **Audience:** portfolio + interview + personal craftsmanship, weighted equally →
  full polish (README, package layout, real tests).
- **Scratch files:** archived untouched into `notebooks/` with a README flagging
  them as exploratory and unmaintained. Not migrated, not deleted.
- **Testability seam via duck typing on the real Gaudi API** (revised from an
  earlier "translate to plain records" idea, which was rejected as too indirect).
  The pure logic operates directly on objects exposing the Gaudi method surface
  (`particle.index()`, `particle.particleID().pid()`, `particle.mother().index()`,
  `hit.mcParticle()`). Production passes the real event-store collections with
  **zero translation**; tests pass fakes implementing the same surface. The code
  path exercised by tests is identical to the one run against the real `.sim`.
- **Python 3.14**, f-strings, narrow exceptions.
- **Tooling:** minimal `pyproject.toml` with `pytest` as the single dev dependency.

## Target repository layout

```
CERN-scripts-and-analyses/
├── README.md                    # what it is, physics context, how to run, how it's tested
├── pyproject.toml               # project metadata + pytest dev dependency
├── lcstar_analysis/             # the real, importable package
│   ├── __init__.py
│   ├── particles.py             # PID constants + signal-decay PID structure
│   ├── decay.py                 # PURE physics logic — NO Gaudi import; duck-typed on Gaudi API
│   ├── gaudi_setup.py           # shared Gaudi/EventSelector boilerplate (imports Gaudi)
│   └── run_acceptance.py        # main entry: wires Gaudi → decay.py → output (replaces script_v3)
├── tests/
│   ├── fakes.py                 # FakeParticle / FakeHit builders resembling Gaudi MC objects
│   └── test_decay.py            # pytest tests of decay.py
├── docs/superpowers/specs/      # this spec
└── notebooks/                   # archived scratch
    ├── README.md
    ├── tests_sandbox.py
    ├── interactive.py
    ├── analysis.py
    └── example.py
```

## Module responsibilities and interfaces

### `lcstar_analysis/particles.py`

Named PID constants and the signal-decay PID structure. No logic beyond data.

```python
LCSTAR = 4214   # Λc(2625)*
LC     = 4122   # Λc
PROTON = 2212
KAON   = 321
PION   = 211

# Particles we care about for detection (magnitude comparison).
SIGNAL_PIDS = frozenset({PION, KAON, PROTON, LC, LCSTAR})
```

Charge conjugation is handled in `decay.py` via a `sign` multiplier, so `particles.py`
stores only the positive (particle) PIDs.

### `lcstar_analysis/decay.py` — pure, duck-typed, no Gaudi import

Consumes any iterable of objects exposing the Gaudi MC-particle surface. `mother()`
may fail for beam/primary particles (no parent). The established `try/except: continue`
pattern is kept but narrowed from the current bare `except:` to
`except (ReferenceError, AttributeError):` — `cppyy` raises `ReferenceError` when a
null Gaudi smart-pointer (a motherless `mother()`) is dereferenced, and `AttributeError`
covers a missing method. This exact type is an **inference from the existing scripts,
not a verified schema** (we cannot import Gaudi here); the call site carries a comment
saying so, and if the real `.sim` reveals a different type it is a one-line widening.
The test fakes raise `ReferenceError` from `mother()` to match.

Functions (exact signatures the tests and `run_acceptance.py` rely on):

- `daughters_by_mother(particles) -> dict[int, list[tuple[int, int]]]`
  Maps each mother's store index to a list of `(daughter_index, daughter_pid)`.
  Keyed by index consistently (fixes Bug 1). Uses a **list** for positional access
  (fixes Bug 2).

- `find_signal_decay(particles) -> SignalDecay | None`
  Returns a `SignalDecay` when the event contains the complete
  Λc\* → (Λc → p K π) π π chain (either charge), else `None`. Charge conjugation
  via a single `sign = -1 if -LCSTAR present else 1`, not duplicated blocks.

- `SignalDecay` (dataclass): the store indices of the reconstructed daughters,
  grouped by role — `lcstar_pions: list[int]` (the two π from Λc\*), and the Λc
  daughters `proton: int`, `kaon: int`, `pion: int`. Positional grouping by role,
  never `set[...][0]`.

- `is_detected(indices, hit_particle_indices, mode="all") -> bool`
  `mode="all"` requires every index in `indices` to appear in the hit set (VP, UT);
  `mode="any"` requires at least one (MS). Replaces the three duplicated VP/UT/MS
  blocks.

- `particle_indices_with_hits(hits, keep_pids=SIGNAL_PIDS) -> set[int]`
  Given a hit collection, returns the set of store indices of particles (whose
  `abs(pid)` is in `keep_pids`) that produced a hit. Duck-typed on `hit.mcParticle()`.

### `lcstar_analysis/gaudi_setup.py` — the one place that imports Gaudi

`configure_gaudi(input_file: str, *, print_freq=1, output_level=3) -> tuple[appMgr, evt]`

Encapsulates the ApplicationMgr / EventSelector / RootCnvSvc boilerplate currently
copy-pasted into four files. The **only** file that changes when the real `.sim`
arrives is the caller's `input_file` argument.

### `lcstar_analysis/run_acceptance.py` — main entry point

```python
def run(input_file: str, n_events: int) -> AcceptanceResult: ...
```

Per event: pull `parts`, `vp_hits`, `ut_hits`, `ms_hits` from `evt`; skip events
without a complete `find_signal_decay`; compute VP/UT/MS detection with
`is_detected`; tally. Writes the summary (VP/UT/MS decay counts and the gain) via
f-strings to `output.txt`. Guarded by `if __name__ == "__main__":`.

## Testing strategy

`tests/fakes.py` provides `FakeParticle` and `FakeHit` implementing the Gaudi
surface exactly:

```python
class FakeParticle:
    def __init__(self, index, pid, mother=None): ...
    def index(self): ...
    def particleID(self): return _FakePID(self._pid)   # .pid()
    def mother(self):
        if self._mother is None:
            raise ReferenceError   # mirrors cppyy null-pointer dereference
        return self._mother
```

`tests/test_decay.py` covers, at minimum:

1. `daughters_by_mother` groups daughters under the correct mother index.
2. `find_signal_decay` returns a populated `SignalDecay` for a hand-built complete
   Λc\* → (Λc → p K π) π π event.
3. `find_signal_decay` returns the correct result for the **charge-conjugate** event.
4. `find_signal_decay` returns `None` when a daughter is missing (e.g. no kaon).
5. `find_signal_decay` returns `None` when there is no Λc\* at all.
6. `is_detected(mode="all")` true only when every index is present; `mode="any"`
   true when at least one is present; both false on empty overlap.
7. `particle_indices_with_hits` keeps only signal-PID particles and returns their
   indices.
8. Motherless particles (`mother()` raises) are skipped without crashing.

All tests run with `pytest` in this environment — they need neither Gaudi nor a
`.sim` file, because the fakes stand in for the event-store objects.

## What is intentionally NOT in scope (YAGNI)

- No repackaging of the scratch notebooks into runnable programs (archived only).
- No attempt to install Gaudi/ROOT or fabricate a real `.sim` file.
- No CI configuration, no type-checker config, no packaging for PyPI.
- No new physics — behaviour matches the *intended* logic of `script_v3.py`, with
  the bugs fixed.

## Learning artifacts (the "I want to learn" goal)

The README and inline comments make the lessons explicit:
- bare `except:` hides bugs → catch narrowly;
- keep dict keys consistent between write and read;
- `set` vs `list` when positional access is needed;
- sign-based charge conjugation over copy-pasted branches;
- separating I/O (`gaudi_setup`, `run_acceptance`) from logic (`decay`) is what
  makes the logic testable without the real stack.

The `git diff` from `script_v3.py` to `run_acceptance.py` is itself a before/after
teaching artifact.
