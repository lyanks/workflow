import pytest

from workflow.atm import ATM, CannotDispenseError, InsufficientFundsError, Tray


@pytest.fixture
def atm():
    return ATM({500: 2, 200: 5, 100: 10, 50: 4})


def test_dispenses_largest_notes_first(atm):
    assert atm.withdraw(1350) == {500: 2, 200: 1, 100: 1, 50: 1}


def test_counts_go_down(atm):
    atm.withdraw(700)
    assert atm.notes() == {500: 1, 200: 4, 100: 10, 50: 4}
    assert atm.balance == 3200 - 700


def test_uses_smaller_notes_when_large_run_out(atm):
    atm.withdraw(1000)  # both 500s
    assert atm.withdraw(600) == {200: 3}


def test_insufficient_funds(atm):
    with pytest.raises(InsufficientFundsError):
        atm.withdraw(10_000)


def test_amount_that_cannot_be_made(atm):
    with pytest.raises(CannotDispenseError):
        atm.withdraw(130)


def test_failed_withdrawal_takes_nothing(atm):
    before = atm.notes()
    with pytest.raises(CannotDispenseError):
        atm.withdraw(3180)
    assert atm.notes() == before


def test_greedy_is_not_enough():
    # 50 first leaves 10, which nobody can give; the chain must try again without the 50
    atm = ATM({50: 1, 20: 3})
    assert atm.withdraw(60) == {20: 3}
    assert atm.notes() == {50: 1, 20: 0}


def test_invalid_amount(atm):
    with pytest.raises(ValueError):
        atm.withdraw(0)


def test_trays_form_a_chain():
    a, b = Tray(100, 1), Tray(50, 1)
    assert a.set_next(b) is b
    assert a.next is b
    assert a.plan(150) == {100: 1, 50: 1}
    assert a.count == 1  # planning does not dispense
