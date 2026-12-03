# Workflow: Chain of Responsibility, Visitor, Iterator (Lab 13, Python part)

Two small systems:

1. an **ATM** that hands out an amount in banknotes, built as a chain of trays;
2. a tiny **task framework** in the spirit of [Celery](https://docs.celeryq.dev/en/stable/):
   a `Signature` is one task call, a `Group` runs several tasks, and a **Stamping API** marks every
   task in a workflow (for example with the id of its group), the way Celery does it.

| Part | What you build | Pattern |
|---|---|---|
| 1 | `Tray.set_next`, `Tray.plan`, `ATM` in `workflow/atm.py` | **Chain of Responsibility** |
| 2 | `Signature`, `Group`, `GroupIdStampingVisitor` in `workflow/stamping.py` | **Visitor** |
| 3 | `Signature.__iter__`, `Group.__iter__` | **Iterator** (generators) |

Every method you need to write raises `NotImplementedError`, and the tests in `tests/` say exactly
what is expected. The questions marked **Think about** are for exam preparation: nothing to submit, but expect
them at the middle exam.

**The lab is done when `pytest` is green locally and in GitHub Actions.**

## Getting started

1. Click **Use this template → Create a new repository** (public, your own account).
2. Run the tests. All of them fail at first: that is your to-do list.

| Command | What it does | Needs |
|---|---|---|
| `make test` | create `.venv`, install the dependencies, run the tests locally | Python 3.11+ |
| `make run` | run the demo locally | Python 3.11+ |
| `make docker-test` | run the tests in a container | Docker only |
| `make docker-run` | run the demo in a container | Docker only |
| `make clean` | remove `.venv`, caches and containers | |

`make help` lists everything. On Windows without `make`, run the commands from the `Makefile`
by hand (`python -m venv .venv`, `.venv\Scripts\pip install -r requirements-dev.txt`, `pytest`).

## Part 1. Chain of Responsibility: the ATM

![Chain of Responsibility](docs/chain.png)

The input of the *change-making problem* is a set of denominations and a target amount. An ATM has
a limited number of notes of each denomination.

* `Tray(denomination, count)` is one handler. `set_next(tray)` links the next one and returns it.
* `Tray.plan(amount)` takes what it can from its own tray, passes the rest down the chain and
  returns `{denomination: notes}`. It does **not** change the counts.
* `ATM({500: 2, 200: 5, 100: 10, 50: 4})` builds the chain, largest note first.
  `withdraw(amount)` returns the notes and takes them out of the trays. It is **all or nothing**:
  * `InsufficientFundsError` if the ATM holds less than requested;
  * `CannotDispenseError` if the amount cannot be made from the notes left (130 with no 10s);
  * after any error, no note has left the ATM.

Make the greedy version pass first. Then look at `test_greedy_is_not_enough`: with one 50 and three
20s, 60 cannot be made by taking the 50 first, but 20 + 20 + 20 works. Change `plan` so that a tray
tries fewer of its own notes when the rest of the chain fails.

**Think about** (exam preparation, nothing to submit): what does the chain give us compared with one function with a loop over denominations?
Where else do you meet chains of handlers (hint: middleware in web frameworks, logging handlers,
exception handling)?

## Part 2. Visitor: the Stamping API

![Visitor, Composite, Iterator](docs/visitor.png)

Read the Celery docs on [stamping](https://docs.celeryq.dev/en/latest/userguide/canvas.html#stamping)
and run the [flask-celery demo](https://github.com/testdrivenio/flask-celery) if you want to see the
real thing (optional). Then implement a simplified version:

* `Signature(func, *args, **kwargs)`: `apply()` calls the function.
* `Group(*tasks)`: a unique `id` (`uuid4`); `apply()` runs the tasks in order and returns their
  results as a list (a nested group returns a nested list).
* **Stamping** is a visitor: `task.stamp(visitor)` is GoF's `accept`.
  * `Signature.stamp` asks `visitor.on_signature(self)` for stamps.
  * `Group.stamp` asks `visitor.on_group_start(self)`, then stamps each task, then calls
    `visitor.on_group_end(self)`.
  * Stamps are written into `headers` (already in `Task._apply_stamps`); their names are listed in
    `headers["stamped_headers"]`.
* `GroupIdStampingVisitor(group_id)` stamps `{"group_id": ...}` on the group and every task in it.
* `Group.apply()` stamps the whole tree with its own id before running it. A nested group keeps
  the id of the outermost group.

**Think about** (exam preparation, nothing to submit): why is stamping a visitor and not a method `stamp_group_id()` on every class? What do you
have to change to add a new kind of stamp, and what to add a new kind of task (say `Chain`)? That is
the trade-off of the Visitor pattern.

## Part 3. Iterator

`for sig in group:` yields every `Signature` in the tree, depth first, whatever the nesting
(`yield` and `yield from`). A `Signature` yields itself. `len(group)` is the number of direct tasks.

**Think about** (exam preparation, nothing to submit): the tree can be walked with a visitor (Part 2) and with an iterator (Part 3). When is
each one the better choice?

## What to submit

The link to your repository goes into Moodle together with the Java project (`ooad-order-service`).
The last commit before the deadline is graded:

* all the tests pass in **GitHub Actions** (green check);
* you did not change the given tests (you may add your own).
