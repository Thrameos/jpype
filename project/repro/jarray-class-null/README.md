# Assigning a null `java.lang.Class` to `JArray.class_`

Wrong: `jpype.JArray.class_ = JObject(None, java.lang.Class)` ends the process
with SIGABRT.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: a Python exception.
Seen: aborted, 2 of 2 runs (kept few on purpose).
Control: assigning `5` raises `TypeError`.
Note: the assignment is an internal one; no documentation asks a user to make it.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
