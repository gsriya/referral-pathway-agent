from rpa.checks import valid_nhs_number
from rpa.data import make
from run import evaluate


def test_nhs_check_digit():
    assert valid_nhs_number("9434765919")
    assert not valid_nhs_number("9434765918")


def test_every_planted_error_caught():
    for seed in range(1, 6):
        res, _, _ = evaluate(seed)
        assert res["recall"] == 1.0
        assert res["bad_bookings_with_agent"] == 0


def test_no_false_handoffs():
    for seed in range(1, 6):
        assert evaluate(seed)[0]["false_handoffs"] == 0


def test_every_referral_logged():
    res, agent, _ = evaluate()
    assert {a["ref"] for a in agent.audit} == {r["id"] for r in make()[0]}
