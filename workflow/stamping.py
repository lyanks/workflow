"""A tiny Celery-like framework with a Stamping API built on the Visitor pattern.

A Signature is one task call; a Group runs its tasks one after another. A StampingVisitor walks
the tree (Group -> its tasks, nested groups too) and returns stamps (a dict) for every node.
Stamps are kept in the node's ``headers``; the names of stamped headers go to ``headers["stamped_headers"]``.
"""

from __future__ import annotations

import uuid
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
    """One task call: ``Signature(add, 2, 3).apply() == 5``."""

    def __init__(self, func: Callable[..., Any], *args: Any, **kwargs: Any):
        super().__init__()
        self.func = func
        self.args = args
        self.kwargs = kwargs

    @property
    def name(self) -> str:
        return self.func.__name__

    def stamp(self, visitor: StampingVisitor) -> None:
        self._apply_stamps(visitor.on_signature(self))

    def apply(self) -> Any:
        return self.func(*self.args, **self.kwargs)

    def __iter__(self) -> Iterator[Signature]:
        yield self

    def __repr__(self) -> str:
        return f"{self.name}{self.args}"


class Group(Task):
    """A list of tasks (signatures or other groups) run one after another, with a unique ``id``.

    apply() first stamps the whole tree with GroupIdStampingVisitor(self.id) (unless an outer group
    already did), then runs the tasks and returns their results as a list.
    """

    def __init__(self, *tasks: Task):
        super().__init__()
        self.tasks: list[Task] = list(tasks)
        self.id = str(uuid.uuid4())

    def stamp(self, visitor: StampingVisitor) -> None:
        self._apply_stamps(visitor.on_group_start(self))
        for task in self.tasks:
            task.stamp(visitor)
        visitor.on_group_end(self)

    def apply(self) -> list[Any]:
        # A nested group was already stamped by the outermost group, which must keep its id on everything.
        if "group_id" not in self.headers:
            self.stamp(GroupIdStampingVisitor(self.id))
        return [task.apply() for task in self.tasks]

    def __iter__(self) -> Iterator[Signature]:
        for task in self.tasks:
            yield from task

    def __len__(self) -> int:
        return len(self.tasks)


class GroupIdStampingVisitor(StampingVisitor):
    """Stamps ``{"group_id": ...}`` on the group and on every task inside it."""

    def __init__(self, group_id: str):
        self.group_id = group_id

    def on_group_start(self, group: Group) -> dict[str, Any]:
        return {"group_id": self.group_id}

    def on_signature(self, signature: Signature) -> dict[str, Any]:
        return {"group_id": self.group_id}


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
