# LinkedList.pop() removes the first element, not the last

**Wrong**: the user guide, section Lists: "Java `List` classes, such as `ArrayList` and `LinkedList`, [...] support indexing and deletion, making them behave like Python lists." JPype registers them as `MutableSequence`. But `LinkedList.pop()` removes and returns the **first** element, with no error, and `pop(0)` raises `TypeError`. `Stack.pop(i)` raises too.

**Run**: `python repro.py` with `JAVA_HOME` set.

**Expected**: `pop()` removes the last element and `pop(i)` element i, as `ArrayList` does.

**Seen**: 3 of 3 runs.

**Control**: `ArrayList` does both.

**Cause**: the Java method `pop()` of the class (`Deque.pop`, `Stack.pop`) comes before `_JList.pop`, which the customizer of the interface `java.util.List` adds (`jpype/_jcollection.py`). `Stack.pop()` with no argument is right.

**Versions**: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
