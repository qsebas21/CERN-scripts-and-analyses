"""Pure decay-reconstruction logic — no Gaudi import.

Every function here operates on the Gaudi MC-particle / hit method surface
(``.index()``, ``.particleID().pid()``, ``.mother().index()``, ``.mcParticle()``)
by duck typing, so it runs unchanged on the real event store and on the test
fakes alike.
"""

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
