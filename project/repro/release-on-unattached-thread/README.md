# An object dropped by a thread that never used Java is never freed

Wrong: when the last reference to a Java object is dropped (or collected) on a Python thread that has not used
Java, JPype skips `DeleteGlobalRef`.  The Java object lives until the JVM ends.  Any thread can run the garbage
collector, so this needs no special code.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: collected.
Seen: 10 of 10 objects stay, 3 of 3 runs.  1.7.1 frees them: a regression.
Control: the thread calls `System.nanoTime()` first.
Versions: JPype master (cbcc5e94), CPython 3.12, JDK 25, Linux x86-64.
