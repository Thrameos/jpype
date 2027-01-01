# The reason is lost when a view of a Java array cannot be made

Wrong: `hashlib.sha256(a[::2])` raises `BufferError: Java array view failed`. The reason,
that a stepped slice needs strides, is replaced by this text and no cause is attached.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: a `BufferError` that says why.
Seen: 3 of 3 runs.
Control: the whole array is hashed.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
