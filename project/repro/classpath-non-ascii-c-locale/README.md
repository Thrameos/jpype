# A class path with a non ASCII name ends the process in a C locale

With `LC_ALL=C` (cron jobs, some containers) `startJVM(classpath=[...])` with a non ASCII path
does not raise.  The JVM prints `InvalidPathException` and the process exits.  The same with
`-Djava.class.path=`.  `java -cp` with that path starts.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: a start, or a Python exception.
Seen: 3 of 3 runs, the process exits with status 1.
Cause: `Paths.get` on each class path entry in `org.jpype` (`JPypeClassLoader` at start, and
`JPypeContext.scanExistingJars`) throws for a name the locale cannot encode, and nothing
catches it while the JVM starts.
Control: an ASCII path in the same locale; the non ASCII path in a UTF-8 locale.
Versions: JPype master and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
