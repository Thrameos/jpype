# HTML parser: a comment that starts with three dashes makes the parse fail

Wrong: `<!--- n -->` is refused. This is `org.jpype.html`, which reads the javadoc pages.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the same result as for `<x>a<!-- n -->b</x>`.

Seen: `RuntimeException: Bad comment(-)`. 3 of 3 runs on master.

Control: `<x>a<!-- n -->b</x>`.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
