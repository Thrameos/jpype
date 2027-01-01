# Small faults of array shapes

* `JArray(JInt)[0, 3]` raises `TypeError: Invalid array definition`; `JArray(JInt)[0]` works.
* `JArray.of(numpy.array("x"), JString)` (no dimensions) raises
  `Class Ljava.lang.String; is not found` and not the message of the primitive types.
* `JArray.of` keeps the product of the leading dimensions in an `int`.  From 2**31 on it raises
  `NegativeArraySizeException` or `ArrayIndexOutOfBoundsException`.  Such arrays need more
  memory in Java than most machines have.

Run: `python repro.py` with `JAVA_HOME` set (numpy needed).
Expected: an int[0][3]; "0-dimensional buffers cannot be converted"; a clear size error.
Seen: 3 of 3 runs.
Control: a positive shape and a small array.
Versions: JPype master, CPython 3.12, JDK 25, Linux x86-64.
