"""python -m workflow -- a short demo of both parts."""

from workflow.atm import ATM, AtmError
from workflow.stamping import Group, Signature


def add(a, b):
    return a + b


def mul(a, b):
    return a * b


def main() -> None:
    atm = ATM({500: 2, 200: 5, 100: 10, 50: 4})
    for amount in (1350, 30, 99999):
        try:
            print(f"withdraw {amount}: {atm.withdraw(amount)}")
        except AtmError as e:
            print(f"withdraw {amount}: {type(e).__name__}: {e}")
    print("left:", atm.notes())

    workflow = Group(Signature(add, 2, 2), Group(Signature(mul, 3, 4), Signature(add, 10, 5)))
    print("results:", workflow.apply())
    for sig in workflow:
        print(f"  {sig!r:16} group_id={sig.headers['group_id'][:8]} stamped={sig.headers['stamped_headers']}")


if __name__ == "__main__":
    main()
