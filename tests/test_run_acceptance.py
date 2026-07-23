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
