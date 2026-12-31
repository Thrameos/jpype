# `@JImplements` and inheritance

Wrong: (a) a subclass with `@JImplements` does not count methods of its base class and
raises `NotImplementedError`. (b) with `deferred=True`, if the parent is made first,
the child has the parent's interfaces instead of its own.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: inherited methods count; the child's interfaces do not depend on order.
Seen: both, 3 of 3 runs.
Control: methods in the class itself work; without `deferred` the child has its own.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
