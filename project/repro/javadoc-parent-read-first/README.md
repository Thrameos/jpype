# __doc__: a class gets its parent's documentation when the parent was read first

Wrong: after `Parent.__doc__` was read, `Child.__doc__` is not the child's text.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the text of the child.

Seen: not the child's text. 3 of 3 runs on master.

Control: the child read first.

Cause (from reading the code): `_jclassDoc` in `jpype/_jclass.py` asks `hasattr(cls, "__javadoc__")`, which the child inherits from the parent.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
