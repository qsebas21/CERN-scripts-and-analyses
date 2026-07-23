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
