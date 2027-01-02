# After a failed load(), a JUnpickler reads the rest of that object as the next one

Run: `python repro.py` with `JAVA_HOME` set.

Wrong: `load()` fails in a Java `readObject`; the next `load()` of the same unpickler, on the next record of the file,
raises `java.io.OptionalDataException`.
Expected: the next record.
Cause (read): `ByteBufferInputStream` keeps the bytes that `Decoder.unpack` did not consume.
Control: the same two records when the first loads.
Versions: master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
Weak: needs one pickler and one unpickler for several records and a caller that goes on after an error; low.
