# [, ] or % in the path of a class path folder or jar makes imports or dir() fail

Wrong:

- With a class folder such as `build[1]/classes`, `JClass` works but `from p import A` and `JPackage("p").A` raise `RuntimeException: Failed to encode URI`. With a jar such as `lib[1].jar` the classes import, but `dir(package)` raises `Illegal character in path`.
- With a folder that has `%` in its name, such as `50%off` or `a%41b`, `dir(package)` raises or is empty (it was case b of #1826).

Run: `python repro.py` with `JAVA_HOME` set.

Expected: as for the same path without these characters.

Seen: as described. 3 of 3 runs on master.

Control: the same folder and jar with a plain name.

Cause (from reading the code): `JPypePackageManager.toURI` takes the decoded text of the URI, runs `URLDecoder` over it and builds a new URI. A `%` in the name is decoded a second time, and `[` and `]` are left raw, which is not legal in a path.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
