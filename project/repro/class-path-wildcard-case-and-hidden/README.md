# Class path: lib/* misses jars that java finds (.JAR, hidden jars)

Wrong: `lib/*` misses a jar with the ending `.JAR`. With `classpath=` it also misses hidden jars; `addClassPath` finds those.

Run: `python repro.py` with `JAVA_HOME` set (Linux or macOS).

Expected: the jars that `java -cp lib/*` finds.

Seen: only the visible lower case jar. 3 of 3 runs on master.

Control: the visible `.jar` is found.

Cause (from reading the code): the wildcard is expanded with a glob of `*.jar`, which is case sensitive and skips names that begin with a dot.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
