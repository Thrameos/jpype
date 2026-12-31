# Traceback of a Python callback before 3.12

Wrong: an error raised in `__index__` or in a `JConversion` function while an argument
is converted reaches the caller without the frame of that function.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the traceback shows where the error was raised.
Seen: on Python 3.8 the frame is missing in all three cases, 3 of 3 runs.
On Python 3.12 the frame is there, 3 of 3 runs.
Control: the same callback called from plain Python shows its frame.
Versions: JPype 1.8.2.dev0, Python 3.8 and 3.12 (3.9 to 3.11 not tried), JDK 25, Linux.
