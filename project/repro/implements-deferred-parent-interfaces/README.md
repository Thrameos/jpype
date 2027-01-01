# A deferred JImplements child gets its parent's interfaces when the parent is made first

Wrong: with `deferred=True`, if the parent class is instantiated first, the child has the parent's interfaces instead of its own.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the interfaces of the child, whatever the order.

Seen: the child is a `Runnable` and not a `Callable`. 3 of 3 runs on master.

Control: without `deferred`, and with the child made first.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
