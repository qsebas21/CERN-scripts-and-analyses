import pytest

from lcstar_analysis.decay import (
    SignalDecay,
    daughters_by_mother,
    find_signal_decay,
    is_detected,
    is_reconstructible,
    particle_indices_with_hits,
)
from lcstar_analysis.particles import KAON, LC, LCSTAR, PION, PROTON
from tests.fakes import FakeHit, FakeParticle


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


def test_daughters_by_mother_separates_distinct_mothers():
    mom_a = FakeParticle(index=0, pid=4122)
    mom_b = FakeParticle(index=1, pid=-4122)
    a1 = FakeParticle(index=2, pid=2212, mother=mom_a)
    b1 = FakeParticle(index=3, pid=-2212, mother=mom_b)
    result = daughters_by_mother([mom_a, mom_b, a1, b1])
    assert result == {0: [(2, 2212)], 1: [(3, -2212)]}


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
