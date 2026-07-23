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
