# extend() and += of a Java List refuse a generator and a dict

Wrong: `extend` and `+=` of a Java list raise `TypeError` for a generator or a dict.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the items are added, as for a Python list.

Seen: `TypeError: No matching overloads found for java.util.ArrayList.addAll`. 3 of 3 runs on master.

Control: `extend` of a list.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64. On 1.7.1 `+=` adds one element.
