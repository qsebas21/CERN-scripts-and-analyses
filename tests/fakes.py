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
