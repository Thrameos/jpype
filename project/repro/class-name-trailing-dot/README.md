# JClass accepts a name with a trailing dot, and fails on a name of dots alone

Wrong: `JClass("java.lang.String.")` finds `java.lang.String`. `JClass(".")` raises `ArrayIndexOutOfBoundsException` (it was in #1828).

Run: `python repro.py` with `JAVA_HOME` set.

Expected: `TypeError`, not found, for both.

Seen: the class for the first, `ArrayIndexOutOfBoundsException: Index 0 out of bounds for length 0` for the second. 3 of 3 runs on master.

Control: the name without the dot is found; an unknown name and `java..lang.String` give `TypeError`.

Cause (from reading the code): one line: `TypeManager.lookupByName` splits the name with `name.split("\\.")`, and Java's `split` drops trailing empty parts. So the trailing dot is lost, and `"."` leaves no part at all, where `parts[0]` is read.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
