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
