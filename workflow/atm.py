"""Chain of Responsibility: each tray hands out what it can and passes the rest to the next tray."""

from __future__ import annotations


class AtmError(Exception):
    pass


class InsufficientFundsError(AtmError):
    """The ATM holds less money than requested."""


class CannotDispenseError(AtmError):
    """There is enough money, but the amount cannot be made from the notes left."""


class Tray:
    """One handler of the chain: notes of a single denomination."""

    def __init__(self, denomination: int, count: int):
        if denomination <= 0 or count < 0:
            raise ValueError("denomination must be positive and count non-negative")
        self.denomination = denomination
        self.count = count
        self.next: Tray | None = None

    def set_next(self, tray: Tray) -> Tray:
        """Link the next handler and return it (so that a.set_next(b).set_next(c) works)."""
        self.next = tray
        return tray

    def capacity(self) -> int:
        """The most money this tray and all the trays after it can give."""
        return self.denomination * self.count + (self.next.capacity() if self.next else 0)

    def plan(self, amount: int) -> dict[int, int]:
        """Return {denomination: notes} for ``amount`` without touching the counts.

        Take what you can from this tray and pass the rest to ``self.next``.
        Raise CannotDispenseError if the chain cannot make the amount.

        The tray first tries to take as many of its own notes as it can (the greedy choice). If the rest
        of the chain cannot make the remainder, it takes one note fewer and asks again, down to none. That
        is what makes {50: 1, 20: 3} able to give 60 as 20 + 20 + 20.
        """
        if amount == 0:
            return {}
        rest_capacity = self.next.capacity() if self.next else 0
        for taken in range(min(self.count, amount // self.denomination), -1, -1):
            rest = amount - taken * self.denomination
            if rest > rest_capacity:
                break  # fewer notes here only make the remainder bigger
            if rest == 0:
                return {self.denomination: taken} if taken else {}
            if self.next is None:
                continue
            try:
                plan = self.next.plan(rest)
            except CannotDispenseError:
                continue
            return {self.denomination: taken, **plan} if taken else plan
        raise CannotDispenseError(f"cannot make {amount} from the notes left")


class ATM:
    """Builds the chain of trays, largest denomination first.

    withdraw() is all or nothing: the chain only *plans*, and the counts change only after a plan was found,
    so on any error no note leaves the ATM.
    """

    def __init__(self, cash: dict[int, int]):
        self._trays = [Tray(denomination, count) for denomination, count in sorted(cash.items(), reverse=True)]
        for tray, following in zip(self._trays, self._trays[1:]):
            tray.set_next(following)
        self._head: Tray | None = self._trays[0] if self._trays else None

    @property
    def balance(self) -> int:
        return sum(tray.denomination * tray.count for tray in self._trays)

    def notes(self) -> dict[int, int]:
        return {tray.denomination: tray.count for tray in self._trays}

    def withdraw(self, amount: int) -> dict[int, int]:
        if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
            raise ValueError(f"the amount must be a positive whole number, got {amount!r}")
        if amount > self.balance:
            raise InsufficientFundsError(f"asked for {amount}, but the ATM holds only {self.balance}")
        if self._head is None:
            raise CannotDispenseError(f"cannot make {amount}: the ATM has no trays")
        plan = self._head.plan(amount)
        for tray in self._trays:
            tray.count -= plan.get(tray.denomination, 0)
        return plan
