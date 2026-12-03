"""A tiny Celery-like framework with a Stamping API built on the Visitor pattern.

A Signature is one task call; a Group runs its tasks one after another. A StampingVisitor walks
the tree (Group -> its tasks, nested groups too) and returns stamps (a dict) for every node.
Stamps are kept in the node's ``headers``; the names of stamped headers go to ``headers["stamped_headers"]``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Callable, Iterator


class StampingVisitor(ABC):
    def on_group_start(self, group: Group) -> dict[str, Any]:
        return {}

    def on_group_end(self, group: Group) -> None:
        pass

    @abstractmethod
    def on_signature(self, signature: Signature) -> dict[str, Any]:
        """Stamps for one task."""


class Task(ABC):
    def __init__(self) -> None:
        self.headers: dict[str, Any] = {"stamped_headers": []}

    def _apply_stamps(self, stamps: dict[str, Any]) -> None:
        for key, value in stamps.items():
            self.headers[key] = value
            if key not in self.headers["stamped_headers"]:
                self.headers["stamped_headers"].append(key)

    @abstractmethod
    def stamp(self, visitor: StampingVisitor) -> None:
        """accept(visitor) in GoF terms."""

    @abstractmethod
    def apply(self) -> Any:
        """Run in the current process."""

    @abstractmethod
    def __iter__(self) -> Iterator[Signature]:
        """Iterate over all signatures inside, depth first."""


class Signature(Task):
    """One task call: ``Signature(add, 2, 3).apply() == 5``. TODO: implement stamp, apply, __iter__."""

    def __init__(self, func: Callable[..., Any], *args: Any, **kwargs: Any):
        super().__init__()
        self.func = func
        self.args = args
        self.kwargs = kwargs

    @property
    def name(self) -> str:
        return self.func.__name__

    def stamp(self, visitor: StampingVisitor) -> None:
        raise NotImplementedError

    def apply(self) -> Any:
        raise NotImplementedError

    def __iter__(self) -> Iterator[Signature]:
        raise NotImplementedError

    def __repr__(self) -> str:
        return f"{self.name}{self.args}"


class Group(Task):
    """A list of tasks (signatures or other groups) run one after another, with a unique ``id``.

    apply() first stamps the whole tree with GroupIdStampingVisitor(self.id) (unless an outer group
    already did), then runs the tasks and returns their results as a list.
    TODO: implement stamp (visit the group, then each task, then on_group_end), apply, __iter__, __len__.
    """

    def __init__(self, *tasks: Task):
        super().__init__()
        raise NotImplementedError

    def stamp(self, visitor: StampingVisitor) -> None:
        raise NotImplementedError

    def apply(self) -> list[Any]:
        raise NotImplementedError

    def __iter__(self) -> Iterator[Signature]:
        raise NotImplementedError

    def __len__(self) -> int:
        raise NotImplementedError


class GroupIdStampingVisitor(StampingVisitor):
    """Stamps ``{"group_id": ...}`` on the group and on every task inside it. TODO: implement."""

    def __init__(self, group_id: str):
        self.group_id = group_id

    def on_signature(self, signature: Signature) -> dict[str, Any]:
        raise NotImplementedError


class StampsCollector(StampingVisitor):
    """A visitor that stamps nothing and only records what it visited (useful in tests and logs)."""

    def __init__(self) -> None:
        self.visited: list[str] = []

    def on_group_start(self, group: Group) -> dict[str, Any]:
        self.visited.append(f"group[{len(group)}]")
        return {}

    def on_group_end(self, group: Group) -> None:
        self.visited.append("end")

    def on_signature(self, signature: Signature) -> dict[str, Any]:
        self.visited.append(signature.name)
        return {}
