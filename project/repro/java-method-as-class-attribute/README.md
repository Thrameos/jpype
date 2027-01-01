# A bound Java method stored in a class loses its receiver

Wrong: `class K: log = builder.append` and then `K().log("x")` passes the `K` object as the receiver and raises
`TypeError: No matching overloads`.  A bound Python method keeps its receiver there.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the call on `builder`.
Seen: 3 of 3 runs.
Control: the same with a bound method of a Python list.
Versions: JPype master (cbcc5e94) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
