# `@JOverride` puts the old method over a Java member named `_name`

A class has `foo()` and `_foo()`.  A customizer overrides `foo` with `@JOverride`.  The old
`foo` is stored as `_foo`, so Java's `_foo()` is gone and `obj._foo()` runs `foo()`.  No
warning.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: an error, a warning, or `_foo()` kept.
Seen: 3 of 3 runs, `_foo()` returns "foo".
Cause (read): `_jcustomizer.py` writes the rename target without looking at what has the name.
Control: the override itself, and `_foo()` without a customizer.
Versions: JPype master and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
