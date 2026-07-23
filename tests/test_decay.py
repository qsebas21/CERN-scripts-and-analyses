from lcstar_analysis.decay import daughters_by_mother, SignalDecay, find_signal_decay
from lcstar_analysis.particles import KAON, LC, LCSTAR, PION, PROTON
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
