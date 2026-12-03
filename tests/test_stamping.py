from workflow.stamping import (
    Group,
    GroupIdStampingVisitor,
    Signature,
    StampingVisitor,
    StampsCollector,
    Task,
)


def add(a, b):
    return a + b


def mul(a, b):
    return a * b


def test_signature_runs_its_function():
    assert Signature(add, 2, 3).apply() == 5
    assert Signature(add, a=1, b=1).apply() == 2


def test_group_runs_tasks_in_order():
    calls = []

    def log(x):
        calls.append(x)
        return x

    group = Group(Signature(log, 1), Signature(log, 2), Signature(log, 3))
    assert group.apply() == [1, 2, 3]
    assert calls == [1, 2, 3]


def test_groups_get_unique_ids():
    assert Group().id != Group().id


def test_group_apply_stamps_every_signature_with_its_id():
    a, b = Signature(add, 1, 1), Signature(mul, 2, 2)
    group = Group(a, b)
    group.apply()
    assert a.headers["group_id"] == group.id
    assert b.headers["group_id"] == group.id
    assert group.headers["group_id"] == group.id
    assert a.headers["stamped_headers"] == ["group_id"]


def test_nested_groups_are_stamped_with_the_outer_id():
    inner_sig = Signature(mul, 3, 4)
    inner = Group(inner_sig)
    outer = Group(Signature(add, 1, 1), inner)
    assert outer.apply() == [2, [12]]
    assert inner_sig.headers["group_id"] == outer.id


def test_custom_visitor_adds_its_own_stamps():
    class OwnerStamper(StampingVisitor):
        def on_signature(self, signature):
            return {"owner": "ucu", "task": signature.name}

    a, b = Signature(add, 1, 1), Signature(mul, 1, 1)
    group = Group(a, b)
    group.stamp(OwnerStamper())
    assert a.headers["owner"] == "ucu" and a.headers["task"] == "add"
    assert b.headers["task"] == "mul"
    assert set(a.headers["stamped_headers"]) == {"owner", "task"}
    group.stamp(GroupIdStampingVisitor("g-1"))
    assert a.headers["stamped_headers"] == ["owner", "task", "group_id"]


def test_visitor_sees_the_tree_in_order():
    tree = Group(Signature(add, 1, 1), Group(Signature(mul, 1, 1), Signature(add, 2, 2)))
    collector = StampsCollector()
    tree.stamp(collector)
    assert collector.visited == ["group[2]", "add", "group[2]", "mul", "add", "end", "end"]


def test_iterating_a_group_yields_all_signatures_depth_first():
    a, b, c = Signature(add, 1, 1), Signature(mul, 2, 2), Signature(add, 3, 3)
    tree = Group(a, Group(b, Group()), c)
    assert list(tree) == [a, b, c]
    assert list(a) == [a]


def test_everything_is_a_task():
    assert isinstance(Signature(add, 1, 1), Task)
    assert isinstance(Group(), Task)
