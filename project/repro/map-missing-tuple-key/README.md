# A missing tuple key of a Java Map raises TypeError in place of KeyError

Wrong: `m[(1, 2)]` and `m[()]` on a Java map without that key raise `TypeError` about string formatting.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: `KeyError`, as a dict raises.

Seen: `TypeError`. 3 of 3 runs on master.

Control: a missing string key raises `KeyError`.

Cause (from reading the code): `_JMap.__getitem__` raises `KeyError('%s' % ndx)`, and `%` takes a tuple as its arguments.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
