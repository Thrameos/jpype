# testUnsupportedClassVersionMessage fails when JPype is installed in a non-ASCII folder

Run: `sh repro.sh VENV TREE` with `JAVA_HOME` set.

Wrong: `AssertionError: RuntimeError not raised`: the support jar is then not loaded from the class path that the test
shadows.  Expected: the test passes or is skipped (`@common.requireAscii`, as its neighbour).
Cause (read): the non-ASCII branch of `startJVM` (`_core.py`) puts only the support jar on `-Djava.class.path`.
Control: the same copy in an ASCII folder passes.
Versions: master (`cbcc5e94`), 3 of 3, CPython 3.12, JDK 25, Linux x86-64.  Test only.
