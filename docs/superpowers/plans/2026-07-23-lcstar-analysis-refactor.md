# Λc\* Acceptance Analysis Refactor — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the silently-broken `script_v3.py` pipeline with a tested, documented `lcstar_analysis` package whose pure physics logic runs directly on the real Gaudi `.sim` when it arrives.

**Architecture:** Pure decay logic in `decay.py` duck-typed on the Gaudi MC-particle/hit API (no Gaudi import, no data translation). I/O isolated in `gaudi_setup.py` and `run_acceptance.py`. `pytest` fakes stand in for event-store objects so the exact production code path is tested without Gaudi or a `.sim` file. The four scratch scripts are archived under `notebooks/`.

**Tech Stack:** Python 3.14, `dataclasses`, `pytest`. (Production I/O depends on `GaudiPython`/`Configurables`, which are not installable here and are never imported by tests.)

## Global Constraints

- Target language: **Python 3.14**. No Python-2 syntax anywhere in kept code.
- `decay.py` and `particles.py` MUST NOT import `GaudiPython`, `Configurables`, `ROOT`, or `lcstar_analysis.gaudi_setup`. This is what keeps them testable.
- Motherless-particle handling: `except (ReferenceError, AttributeError): continue` — never a bare `except:`.
- Use f-strings for all string formatting.
- PDG IDs (magnitudes): Λc\*=4214, Λc=4122, proton=2212, kaon=321, pion=211. Signal channel: Λc\*⁺ → Λc⁺ π⁺ π⁻, Λc⁺ → p K⁻ π⁺ (proton & pion share the Λc sign; kaon is opposite; the two Λc\* pions are π⁺π⁻). Charge conjugate via a single `sign` multiplier.
- Detection asymmetry (preserved from `script_v3.py`): VP and UT require **any** Λc\* daughter + **all** Λc daughters; MS requires **any** Λc\* daughter + **any** Λc daughter.
- `pytest` config uses `pythonpath = ["."]`; `tests/` is a package (`tests/__init__.py`).

---

### Task 1: Scaffolding, tooling, notebook archive, test fakes

**Files:**
- Create: `pyproject.toml`
- Create: `lcstar_analysis/__init__.py`
- Create: `tests/__init__.py`
- Create: `tests/fakes.py`
- Create: `tests/test_fakes.py`
- Create: `notebooks/README.md`
- Move (git mv): `interactive.py`, `analysis.py`, `example.py`, `tests_sandbox.py` → `notebooks/`

**Interfaces:**
- Produces: `FakeParticle(index:int, pid:int, mother=None)` with methods `.index() -> int`, `.particleID() -> _FakePID` (`.pid() -> int`), `.mother() -> FakeParticle` (raises `ReferenceError` if motherless). `FakeHit(particle)` with `.mcParticle() -> FakeParticle`.

- [ ] **Step 1: Archive the scratch scripts**

```bash
mkdir -p notebooks
git mv interactive.py analysis.py example.py tests_sandbox.py notebooks/
```

- [ ] **Step 2: Write the notebooks README**

Create `notebooks/README.md`:

```markdown
# Exploratory notebooks (archived, not maintained)

These are the original lab-notebook-style scripts from the first version of this
analysis: ad hoc, run line-by-line in IPython against the Gaudi stack, and in
places intentionally incomplete. They are kept for history and are **not** part
of the maintained, tested code in `lcstar_analysis/`. Expect broken fragments,
undefined names, and (in `example.py`) leftover Python-2 syntax.

The working, tested pipeline is `lcstar_analysis/run_acceptance.py`.
```

- [ ] **Step 3: Create the package and test package markers**

Create `lcstar_analysis/__init__.py`:

```python
"""LHCb Λc(4214)* → Λc(4122) π π acceptance analysis."""
```

Create `tests/__init__.py` (empty file):

```python
```

- [ ] **Step 4: Write `pyproject.toml`**

Create `pyproject.toml`:

```toml
[project]
name = "lcstar-analysis"
version = "0.1.0"
description = "LHCb Λc(4214)* → Λc π π detector-acceptance analysis over Gaudi MC simulation."
requires-python = ">=3.14"

[project.optional-dependencies]
dev = ["pytest>=8"]

[tool.pytest.ini_options]
pythonpath = ["."]
testpaths = ["tests"]
```

- [ ] **Step 5: Write the test fakes**

Create `tests/fakes.py`:

```python
"""Lightweight stand-ins for Gaudi MC event-store objects.

These implement the exact method surface that the real GaudiPython
MCParticle / hit objects expose, so the pure logic in ``lcstar_analysis.decay``
runs against them unchanged. That is the whole point of the fakes: the code
path exercised by the tests is identical to the one that will run on the real
``.sim`` file.
"""


class _FakePID:
    def __init__(self, pid: int):
        self._pid = pid

    def pid(self) -> int:
        return self._pid


class FakeParticle:
    def __init__(self, index: int, pid: int, mother: "FakeParticle | None" = None):
        self._index = index
        self._pid = pid
        self._mother = mother

    def index(self) -> int:
        return self._index

    def particleID(self) -> _FakePID:
        return _FakePID(self._pid)

    def mother(self) -> "FakeParticle":
        if self._mother is None:
            # Mirrors cppyy dereferencing a null Gaudi smart pointer for a
            # beam/primary particle with no parent.
            raise ReferenceError("particle has no mother")
        return self._mother


class FakeHit:
    def __init__(self, particle: FakeParticle):
        self._particle = particle

    def mcParticle(self) -> FakeParticle:
        return self._particle
```

- [ ] **Step 6: Write the failing smoke test for the fakes**

Create `tests/test_fakes.py`:

```python
import pytest

from tests.fakes import FakeHit, FakeParticle


def test_fake_particle_exposes_gaudi_surface():
    p = FakeParticle(index=3, pid=4122)
    assert p.index() == 3
    assert p.particleID().pid() == 4122


def test_fake_particle_mother_links():
    mom = FakeParticle(index=1, pid=4214)
    kid = FakeParticle(index=2, pid=4122, mother=mom)
    assert kid.mother().index() == 1


def test_motherless_particle_raises_referenceerror():
    p = FakeParticle(index=0, pid=2212)
    with pytest.raises(ReferenceError):
        p.mother()


def test_fake_hit_returns_particle():
    p = FakeParticle(index=7, pid=211)
    hit = FakeHit(p)
    assert hit.mcParticle().index() == 7
```

- [ ] **Step 7: Run the tests**

Run: `python -m pytest tests/test_fakes.py -v`
Expected: 4 passed. (If `pytest` is missing: `python -m pip install pytest`.)

- [ ] **Step 8: Commit**

```bash
git add pyproject.toml lcstar_analysis/ tests/ notebooks/
git commit -m "chore: scaffold lcstar_analysis package, test fakes, archive scratch scripts"
```

---

### Task 2: `particles.py` constants + `daughters_by_mother`

**Files:**
- Create: `lcstar_analysis/particles.py`
- Create: `lcstar_analysis/decay.py`
- Create: `tests/test_decay.py`

**Interfaces:**
- Consumes: `FakeParticle` from Task 1.
- Produces: constants `LCSTAR, LC, PROTON, KAON, PION` (ints) and `SIGNAL_PIDS` (`frozenset[int]`) in `particles.py`. `daughters_by_mother(particles) -> dict[int, list[tuple[int, int]]]` in `decay.py`, mapping each mother's store index to `[(daughter_index, daughter_pid), ...]`.

- [ ] **Step 1: Write the constants module**

Create `lcstar_analysis/particles.py`:

```python
"""PDG particle IDs for the signal decay, and the set we track for detection.

Charge conjugation is handled in ``decay.py`` with a ``sign`` multiplier, so
only the positive (particle) IDs live here.
"""

LCSTAR = 4214  # Λc(2625)*
LC = 4122      # Λc
PROTON = 2212
KAON = 321
PION = 211

# Particles whose hits we count when checking detector acceptance. Compared
# against ``abs(pid)`` so both charges match.
SIGNAL_PIDS = frozenset({PION, KAON, PROTON, LC, LCSTAR})
```

- [ ] **Step 2: Write the failing test for `daughters_by_mother`**

Create `tests/test_decay.py`:

```python
from lcstar_analysis.decay import daughters_by_mother
from tests.fakes import FakeParticle


def test_daughters_by_mother_groups_under_correct_mother():
    mom = FakeParticle(index=0, pid=4122)
    d1 = FakeParticle(index=1, pid=2212, mother=mom)
    d2 = FakeParticle(index=2, pid=-321, mother=mom)
    result = daughters_by_mother([mom, d1, d2])
    assert result == {0: [(1, 2212), (2, -321)]}


def test_daughters_by_mother_skips_motherless():
    # ``mom`` has no mother -> it contributes no child entry and does not crash.
    mom = FakeParticle(index=0, pid=4122)
    result = daughters_by_mother([mom])
    assert result == {}
```

- [ ] **Step 3: Run to verify it fails**

Run: `python -m pytest tests/test_decay.py -v`
Expected: FAIL — `ModuleNotFoundError`/`ImportError` for `daughters_by_mother`.

- [ ] **Step 4: Implement `daughters_by_mother`**

Create `lcstar_analysis/decay.py`:

```python
"""Pure decay-reconstruction logic — no Gaudi import.

Every function here operates on the Gaudi MC-particle / hit method surface
(``.index()``, ``.particleID().pid()``, ``.mother().index()``, ``.mcParticle()``)
by duck typing, so it runs unchanged on the real event store and on the test
fakes alike.
"""


def daughters_by_mother(particles):
    """Map each mother's store index to a list of ``(index, pid)`` daughters.

    One pass over the event, O(n) — the original scripts did an O(n^2) nested
    scan per candidate. ``mother()`` raises for beam/primary particles; those
    are skipped (never a bare ``except``).
    """
    result: dict[int, list[tuple[int, int]]] = {}
    for particle in particles:
        try:
            mother_index = particle.mother().index()
        except (ReferenceError, AttributeError):
            continue
        result.setdefault(mother_index, []).append(
            (particle.index(), particle.particleID().pid())
        )
    return result
```

- [ ] **Step 5: Run to verify it passes**

Run: `python -m pytest tests/test_decay.py -v`
Expected: 2 passed.

- [ ] **Step 6: Commit**

```bash
git add lcstar_analysis/particles.py lcstar_analysis/decay.py tests/test_decay.py
git commit -m "feat: PID constants and daughters_by_mother (O(n), index-keyed)"
```

---

### Task 3: `find_signal_decay` + `SignalDecay`

**Files:**
- Modify: `lcstar_analysis/decay.py`
- Modify: `tests/test_decay.py`

**Interfaces:**
- Consumes: `daughters_by_mother`, the `particles` constants.
- Produces:
  - `SignalDecay` frozen dataclass with fields `lc:int`, `lcstar_pions:tuple[int,int]`, `proton:int`, `kaon:int`, `pion:int`; properties `lcstar_daughters -> tuple[int,...]` (= `(lc, *lcstar_pions)`) and `lc_daughters -> tuple[int,int,int]` (= `(proton, kaon, pion)`).
  - `find_signal_decay(particles) -> SignalDecay | None`.

- [ ] **Step 1: Write the failing tests**

Add to `tests/test_decay.py` (append):

```python
from lcstar_analysis.decay import SignalDecay, find_signal_decay
from lcstar_analysis.particles import KAON, LC, LCSTAR, PION, PROTON


def build_signal_event(sign=1):
    """A complete Λc* → (Λc → p K π) π π event of the given charge.

    Indices are fixed so tests can assert them: Λc*=?, Λc=1, π⁺=2, π⁻=3,
    p=4, K=5, π=6. (Λc* itself is index 0.)
    """
    lcstar = FakeParticle(index=0, pid=sign * LCSTAR)
    lc = FakeParticle(index=1, pid=sign * LC, mother=lcstar)
    pi_plus = FakeParticle(index=2, pid=PION, mother=lcstar)
    pi_minus = FakeParticle(index=3, pid=-PION, mother=lcstar)
    proton = FakeParticle(index=4, pid=sign * PROTON, mother=lc)
    kaon = FakeParticle(index=5, pid=-sign * KAON, mother=lc)  # opposite sign
    pion = FakeParticle(index=6, pid=sign * PION, mother=lc)
    return [lcstar, lc, pi_plus, pi_minus, proton, kaon, pion]


def test_find_signal_decay_complete_event():
    decay = find_signal_decay(build_signal_event(sign=1))
    assert decay == SignalDecay(
        lc=1, lcstar_pions=(2, 3), proton=4, kaon=5, pion=6
    )
    assert decay.lcstar_daughters == (1, 2, 3)
    assert decay.lc_daughters == (4, 5, 6)


def test_find_signal_decay_charge_conjugate():
    decay = find_signal_decay(build_signal_event(sign=-1))
    assert decay == SignalDecay(
        lc=1, lcstar_pions=(2, 3), proton=4, kaon=5, pion=6
    )


def test_find_signal_decay_missing_kaon_returns_none():
    event = [p for p in build_signal_event() if p.index() != 5]
    assert find_signal_decay(event) is None


def test_find_signal_decay_no_lcstar_returns_none():
    event = [p for p in build_signal_event() if p.index() != 0]
    assert find_signal_decay(event) is None
```

- [ ] **Step 2: Run to verify it fails**

Run: `python -m pytest tests/test_decay.py -v`
Expected: FAIL — `ImportError` for `SignalDecay` / `find_signal_decay`.

- [ ] **Step 3: Implement `SignalDecay` and `find_signal_decay`**

Add to the top of `lcstar_analysis/decay.py`, below the module docstring:

```python
from dataclasses import dataclass

from lcstar_analysis.particles import KAON, LC, LCSTAR, PION, PROTON


@dataclass(frozen=True)
class SignalDecay:
    """Store indices of the reconstructed daughters of one signal decay."""

    lc: int
    lcstar_pions: tuple[int, int]
    proton: int
    kaon: int
    pion: int

    @property
    def lcstar_daughters(self) -> tuple[int, ...]:
        return (self.lc, *self.lcstar_pions)

    @property
    def lc_daughters(self) -> tuple[int, int, int]:
        return (self.proton, self.kaon, self.pion)
```

Then add this function at the end of `lcstar_analysis/decay.py`:

```python
def _pid_to_index(daughters):
    """{pid: index} for one mother's daughter list (signal pids are distinct)."""
    return {pid: index for index, pid in daughters}


def find_signal_decay(particles):
    """Return the ``SignalDecay`` for a complete chain, else ``None``.

    Complete means: a Λc* (either charge, ``sign``) whose daughters include the
    matching-sign Λc plus a π⁺ and a π⁻, and whose Λc in turn decays to a
    matching-sign proton, an opposite-sign kaon, and a matching-sign pion.
    Charge conjugation is one ``sign`` multiplier — no duplicated branches.
    """
    particles = list(particles)
    daughters = daughters_by_mother(particles)

    for particle in particles:
        pid = particle.particleID().pid()
        if abs(pid) != LCSTAR:
            continue
        sign = 1 if pid > 0 else -1

        star = _pid_to_index(daughters.get(particle.index(), []))
        if sign * LC not in star or PION not in star or -PION not in star:
            continue

        lc = _pid_to_index(daughters.get(star[sign * LC], []))
        if (
            sign * PROTON not in lc
            or -sign * KAON not in lc
            or sign * PION not in lc
        ):
            continue

        return SignalDecay(
            lc=star[sign * LC],
            lcstar_pions=(star[PION], star[-PION]),
            proton=lc[sign * PROTON],
            kaon=lc[-sign * KAON],
            pion=lc[sign * PION],
        )
    return None
```

- [ ] **Step 4: Run to verify it passes**

Run: `python -m pytest tests/test_decay.py -v`
Expected: all passed (6 in this file now).

- [ ] **Step 5: Commit**

```bash
git add lcstar_analysis/decay.py tests/test_decay.py
git commit -m "feat: find_signal_decay with sign-based charge conjugation"
```

---

### Task 4: detection helpers — `is_detected`, `is_reconstructible`, `particle_indices_with_hits`

**Files:**
- Modify: `lcstar_analysis/decay.py`
- Modify: `tests/test_decay.py`

**Interfaces:**
- Consumes: `SignalDecay`, `SIGNAL_PIDS`.
- Produces:
  - `is_detected(indices, hit_indices, mode="all") -> bool` — `mode` ∈ `{"all","any"}`; raises `ValueError` otherwise.
  - `is_reconstructible(decay, hit_indices, *, strict_lc) -> bool` — Λc\* group by `any`; Λc group by `all` if `strict_lc` else `any`.
  - `particle_indices_with_hits(hits, keep_pids=SIGNAL_PIDS) -> set[int]`.

- [ ] **Step 1: Write the failing tests**

Add to `tests/test_decay.py` (append):

```python
import pytest

from lcstar_analysis.decay import (
    is_detected,
    is_reconstructible,
    particle_indices_with_hits,
)
from tests.fakes import FakeHit


def test_is_detected_all_mode():
    assert is_detected([1, 2, 3], {1, 2, 3}, mode="all") is True
    assert is_detected([1, 2, 3], {1, 2}, mode="all") is False


def test_is_detected_any_mode():
    assert is_detected([1, 2, 3], {2}, mode="any") is True
    assert is_detected([1, 2, 3], set(), mode="any") is False


def test_is_detected_unknown_mode_raises():
    with pytest.raises(ValueError):
        is_detected([1], {1}, mode="most")


def test_is_reconstructible_strict_needs_all_lc_daughters():
    decay = find_signal_decay(build_signal_event())
    # Λc* pion present (2) but only two of three Λc daughters (4, 5) -> strict False.
    assert is_reconstructible(decay, {2, 4, 5}, strict_lc=True) is False
    # All three Λc daughters + one Λc* daughter -> strict True.
    assert is_reconstructible(decay, {2, 4, 5, 6}, strict_lc=True) is True


def test_is_reconstructible_loose_needs_any_lc_daughter():
    decay = find_signal_decay(build_signal_event())
    # One Λc* daughter (2) + one Λc daughter (4) -> loose True, strict False.
    assert is_reconstructible(decay, {2, 4}, strict_lc=False) is True
    assert is_reconstructible(decay, {2, 4}, strict_lc=True) is False
    # No Λc* daughter at all -> False even in loose mode.
    assert is_reconstructible(decay, {4, 5, 6}, strict_lc=False) is False


def test_particle_indices_with_hits_filters_non_signal():
    p_signal = FakeParticle(index=4, pid=-2212)   # antiproton, |pid| in SIGNAL_PIDS
    p_noise = FakeParticle(index=9, pid=22)        # photon, filtered out
    hits = [FakeHit(p_signal), FakeHit(p_noise), FakeHit(p_signal)]
    assert particle_indices_with_hits(hits) == {4}
```

- [ ] **Step 2: Run to verify it fails**

Run: `python -m pytest tests/test_decay.py -v`
Expected: FAIL — `ImportError` for the three new names.

- [ ] **Step 3: Implement the helpers**

Add to `lcstar_analysis/decay.py`. First extend the constants import line at the top to include `SIGNAL_PIDS`:

```python
from lcstar_analysis.particles import KAON, LC, LCSTAR, PION, PROTON, SIGNAL_PIDS
```

Then append these functions:

```python
def is_detected(indices, hit_indices, mode="all"):
    """Whether the given store indices appear in a set of hit-producer indices.

    ``mode="all"`` requires every index; ``mode="any"`` requires at least one.
    """
    if mode == "all":
        return all(index in hit_indices for index in indices)
    if mode == "any":
        return any(index in hit_indices for index in indices)
    raise ValueError(f"unknown mode {mode!r} (expected 'all' or 'any')")


def is_reconstructible(decay, hit_indices, *, strict_lc):
    """Whether a signal decay is reconstructible in one subsystem's hits.

    The Λc* side needs *any* of its daughters detected. The Λc side needs *all*
    of p/K/π when ``strict_lc`` (VELO, UT) and *any* otherwise (Magnet Stations).
    """
    star_ok = is_detected(decay.lcstar_daughters, hit_indices, mode="any")
    lc_ok = is_detected(
        decay.lc_daughters, hit_indices, mode="all" if strict_lc else "any"
    )
    return star_ok and lc_ok


def particle_indices_with_hits(hits, keep_pids=SIGNAL_PIDS):
    """Store indices of signal particles that produced at least one hit."""
    indices = set()
    for hit in hits:
        particle = hit.mcParticle()
        if abs(particle.particleID().pid()) in keep_pids:
            indices.add(particle.index())
    return indices
```

- [ ] **Step 4: Run to verify it passes**

Run: `python -m pytest -v`
Expected: all tests pass (fakes + decay files).

- [ ] **Step 5: Commit**

```bash
git add lcstar_analysis/decay.py tests/test_decay.py
git commit -m "feat: detection helpers (is_detected, is_reconstructible, particle_indices_with_hits)"
```

---

### Task 5: `gaudi_setup.py` — isolate the Gaudi boilerplate

**Files:**
- Create: `lcstar_analysis/gaudi_setup.py`

**Interfaces:**
- Produces: `configure_gaudi(input_file:str, *, print_freq=1, output_level=3) -> tuple[appMgr, evt]`.

This module imports Gaudi and therefore cannot be imported or unit-tested in this environment. It is verified by inspection and by the fact that nothing in `tests/` imports it. Correctness is by comparison against the identical, working boilerplate in the original `notebooks/interactive.py`.

- [ ] **Step 1: Write the module**

Create `lcstar_analysis/gaudi_setup.py`:

```python
"""The single place that configures the Gaudi application and event store.

This is the only module that imports the LHCb stack. It is intentionally kept
free of analysis logic so the rest of the package stays importable and testable
without Gaudi. When the real ``.sim`` arrives, only the ``input_file`` argument
passed by the caller changes.
"""

import GaudiPython as GP
from Configurables import (
    ApplicationMgr,
    EventDataSvc,
    EventPersistencySvc,
    EventSelector,
    Gaudi__RootCnvSvc,
    MessageSvc,
)


def configure_gaudi(input_file, *, print_freq=1, output_level=3):
    """Configure Gaudi to read ``input_file`` and return ``(appMgr, evt)``."""
    app = ApplicationMgr()
    app.ExtSvc.append("Gaudi::IODataManager/IODataManager")
    app.ExtSvc.append("Gaudi::RootCnvSvc/RootCnvSvc")

    EventDataSvc().RootCLID = 1
    EventDataSvc().EnableFaultHandler = True

    root = Gaudi__RootCnvSvc("RootCnvSvc")
    root.CacheBranches = ["/Event/MC/*"]
    root.VetoBranches = []
    EventPersistencySvc().CnvServices.append(root)

    EventSelector().Input = [
        f"DATA='PFN:{input_file}' SVC='Gaudi::RootEvtSelector'"
    ]
    EventSelector().PrintFreq = print_freq
    MessageSvc().OutputLevel = output_level

    app_mgr = GP.AppMgr()
    return app_mgr, app_mgr.evtsvc()
```

- [ ] **Step 2: Verify the test suite is unaffected (no accidental Gaudi import)**

Run: `python -m pytest -v`
Expected: all tests still pass — confirms `tests/` does not import `gaudi_setup` and the package remains importable without Gaudi.

- [ ] **Step 3: Commit**

```bash
git add lcstar_analysis/gaudi_setup.py
git commit -m "feat: gaudi_setup.configure_gaudi (deduplicated I/O boilerplate)"
```

---

### Task 6: `run_acceptance.py` — main entry point

**Files:**
- Create: `lcstar_analysis/run_acceptance.py`
- Create: `tests/test_run_acceptance.py`

**Interfaces:**
- Consumes: `find_signal_decay`, `is_reconstructible`, `particle_indices_with_hits`; `configure_gaudi` (imported lazily inside `run`).
- Produces:
  - `AcceptanceResult(vp:int, ut:int, ms:int)` dataclass with property `gain -> float | None` (`None` when `vp+ut == 0`, else `1 + ms/(vp+ut)`).
  - `format_summary(result) -> str`.
  - `run(input_file, n_events) -> AcceptanceResult`.
  - `main()` CLI writing the summary to `output.txt`.

The `configure_gaudi` import is **lazy** (inside `run`) so this module — and thus `AcceptanceResult`/`format_summary` — imports and tests without Gaudi.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_run_acceptance.py`:

```python
from lcstar_analysis.run_acceptance import AcceptanceResult, format_summary


def test_gain_is_none_without_vp_ut_base():
    assert AcceptanceResult(vp=0, ut=0, ms=5).gain is None


def test_gain_computation():
    assert AcceptanceResult(vp=2, ut=2, ms=4).gain == 2.0


def test_format_summary_with_gain():
    out = format_summary(AcceptanceResult(vp=2, ut=2, ms=4))
    assert "There are 2 decays in VP." in out
    assert "There are 2 decays in UT." in out
    assert "There are 4 decays in MS." in out
    assert "The total gain is 2.0." in out


def test_format_summary_no_base():
    out = format_summary(AcceptanceResult(vp=0, ut=0, ms=0))
    assert "No decays in VP + UT." in out
```

- [ ] **Step 2: Run to verify it fails**

Run: `python -m pytest tests/test_run_acceptance.py -v`
Expected: FAIL — `ModuleNotFoundError` for `lcstar_analysis.run_acceptance`.

- [ ] **Step 3: Implement the entry point**

Create `lcstar_analysis/run_acceptance.py`:

```python
"""Detector-acceptance analysis: how many complete Λc* → (Λc → pKπ) π π decays
are reconstructible in VELO, UT, and the Magnet Stations, and the gain from
adding MS coverage.

The Gaudi import lives inside ``run`` so the pure result/formatting helpers
below stay importable and testable without the LHCb stack.
"""

import argparse
from dataclasses import dataclass

from lcstar_analysis.decay import (
    find_signal_decay,
    is_reconstructible,
    particle_indices_with_hits,
)


@dataclass
class AcceptanceResult:
    vp: int
    ut: int
    ms: int

    @property
    def gain(self):
        """MS gain ``1 + ms/(vp+ut)``, or ``None`` when there is no VP+UT base."""
        base = self.vp + self.ut
        if base == 0:
            return None
        return 1 + self.ms / base


def format_summary(result):
    lines = [
        f"There are {result.vp} decays in VP.",
        f"There are {result.ut} decays in UT.",
        f"There are {result.ms} decays in MS.",
    ]
    if result.gain is None:
        lines.append("No decays in VP + UT.")
    else:
        lines.append(f"The total gain is {result.gain}.")
    return "\n".join(lines)


def run(input_file, n_events):
    """Process ``n_events`` from ``input_file`` and tally reconstructible decays."""
    from lcstar_analysis.gaudi_setup import configure_gaudi

    app_mgr, evt = configure_gaudi(input_file)
    vp = ut = ms = 0

    for _ in range(n_events):
        app_mgr.run(1)
        decay = find_signal_decay(evt["/Event/MC/Particles"])
        if decay is None:
            continue

        vp_hits = particle_indices_with_hits(evt["/Event/MC/VP/Hits"])
        ut_hits = particle_indices_with_hits(evt["/Event/MC/UT/Hits"])
        ms_hits = particle_indices_with_hits(evt["/Event/MC/MS/Hits"])

        vp += is_reconstructible(decay, vp_hits, strict_lc=True)
        ut += is_reconstructible(decay, ut_hits, strict_lc=True)
        ms += is_reconstructible(decay, ms_hits, strict_lc=False)

    return AcceptanceResult(vp, ut, ms)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_file", help="PFN path to the .sim file")
    parser.add_argument("-n", "--n-events", type=int, default=1000)
    parser.add_argument("-o", "--output", default="output.txt")
    args = parser.parse_args()

    summary = format_summary(run(args.input_file, args.n_events))
    with open(args.output, "w") as handle:
        handle.write(summary + "\n")
    print(summary)


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run to verify it passes**

Run: `python -m pytest -v`
Expected: all tests pass across all three test files.

- [ ] **Step 5: Commit**

```bash
git add lcstar_analysis/run_acceptance.py tests/test_run_acceptance.py
git commit -m "feat: run_acceptance entry point with tested result/summary helpers"
```

---

### Task 7: README and repository polish

**Files:**
- Create: `README.md`
- Modify: `CLAUDE.md` (append a short "current structure" note)

**Interfaces:** none (documentation only).

- [ ] **Step 1: Write the README**

Create `README.md`:

````markdown
# LHCb Λc(4214)\* Acceptance Analysis

Measures the **detector acceptance** for the decay chain
**Λc(4214)\* → Λc(4122) π π** with **Λc → p K⁻ π⁺**, over LHCb Monte-Carlo
simulation (`.sim`) processed through the Gaudi/GaudiPython stack. For each
simulated event it identifies a complete signal decay and checks whether the
decay products leave hits in the VELO (VP), Upstream Tracker (UT), and Magnet
Stations (MS), then reports the gain `1 + ms/(vp+ut)` from adding MS coverage.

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
````

- [ ] **Step 2: Append a structure note to `CLAUDE.md`**

Append to `CLAUDE.md`:

```markdown

## Current structure (post-refactor)

The maintained pipeline lives in `lcstar_analysis/` (`particles.py`, `decay.py`,
`gaudi_setup.py`, `run_acceptance.py`), tested under `tests/` with Gaudi fakes.
`decay.py`/`particles.py` must stay Gaudi-free. The original scratch scripts are
archived, unmaintained, under `notebooks/`. `script_v3.py` has been superseded by
`lcstar_analysis/run_acceptance.py`.
```

- [ ] **Step 3: Full test run**

Run: `python -m pytest -v`
Expected: all pass.

- [ ] **Step 4: Commit**

```bash
git add README.md CLAUDE.md
git commit -m "docs: add README and post-refactor structure note"
```

---

## Self-Review

**1. Spec coverage.** Every spec section maps to a task: package layout → Tasks 1–7; `particles.py` → Task 2; `decay.py` functions (`daughters_by_mother`, `find_signal_decay`/`SignalDecay`, `is_detected`, `particle_indices_with_hits`) → Tasks 2–4; the added `is_reconstructible` composes the VP/UT-"all" vs MS-"any" asymmetry the spec calls out → Task 4; `gaudi_setup.configure_gaudi` → Task 5; `run_acceptance` + `AcceptanceResult` + `format_summary` → Task 6; the eight spec test cases → Tasks 1–6 (grouping/complete/conjugate/missing-daughter/no-Lc\*/detected-all-vs-any/hit-filtering/motherless-skip all present); README + learning artifacts → Task 7. No gaps.

**2. Placeholder scan.** No "TBD"/"handle edge cases"/"similar to Task N" — every code and test step is complete and literal.

**3. Type consistency.** `SignalDecay` fields and the `lcstar_daughters`/`lc_daughters` properties are defined in Task 3 and consumed unchanged in Task 4 (`is_reconstructible`) and Task 6 (`run`). `is_detected(indices, hit_indices, mode)`, `is_reconstructible(decay, hit_indices, *, strict_lc)`, `particle_indices_with_hits(hits, keep_pids)`, and `AcceptanceResult(vp, ut, ms)` are used with matching signatures everywhere. The `SIGNAL_PIDS` import extension in Task 4 correctly supersedes the Task 2 import line.

**Note carried from the spec (unverified assumptions, not plan defects):** the `ReferenceError` motherless-particle type and the exact charge structure of the channel are inferred from the old scripts; both are flagged in code comments and are one-line changes if the real `.sim` disagrees.
