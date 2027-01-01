# message() of a Java exception without a message is the text None

Wrong: `ex.message()` of a Java exception without a message is the str `"None"`.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: None.

Seen: `'None'`. 3 of 3 runs on master.

Control: an exception with a message.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
