# `__doc__` drops the second code part of a link

Wrong: a javadoc link with two code parts, `<a href="x.html"><code>a</code> <code>b</code></a>`, appears in
`__doc__` as `a`.  The text `b` is gone, without an error.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: both parts.
Seen: 3 of 3 runs.
Control: the same two parts outside a link.
Versions: JPype master (cbcc5e94), CPython 3.12, JDK 25, Linux x86-64.
