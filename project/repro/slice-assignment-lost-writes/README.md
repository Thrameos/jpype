# Slice assignment undoes Java writes to other elements

Wrong: `array[0:2] = values` writes the whole primitive array back, so a Java
write to any other element made meanwhile is lost.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: only the elements of the slice change.
Seen: 3 of 3 runs.  Forced order: the Java write to the last of 1,000,000
ints reads 0, not 99.  Free running for 2 s: thousands of writes lost.
Control: assigning the two elements one by one loses none.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
