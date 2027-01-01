# A jar with directory entries for only some folders: sub-packages are not found

Wrong: in a jar that has a directory entry for the top folder and none below it, the sub-packages are not found.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: as for a complete jar, and for a jar with no directory entry at all when it is added later.

Seen: `import part.b` fails, at start and with `addClassPath`. 3 of 3 runs on master.

Control: a jar with all directory entries works; `JClass` finds the class in every jar.

Cause (from reading the code): `JPypeClassLoader.scanJar` returns at the first directory entry it meets, so the missing ones are not made up.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
