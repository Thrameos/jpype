# A Java exception with a member `args` hides `BaseException.args`

Wrong: for an exception class with a field or method `args`, `ex.args` is that member, so
code that reads `args` as a tuple gets a Java string or a bound method.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: a tuple, and the Java member under the name `args_`, as the user guide says for names
that conflict with Python, and as `remove_` on Java collections.
Seen: 3 of 3 runs.
Control: `java.lang.RuntimeException("m").args` is a tuple. `str`, `traceback` and
`copy.copy` still work.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
