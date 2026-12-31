# Indexing a Java string with a letter above U+FFFF

Wrong: `s[1]` is half a letter (U+D83D) while `s[1:2]` is the whole letter; `len(s)`
counts UTF-16 units and the slice counts code points.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: index and slice agree.
Seen: as described, 3 of 3 runs. The length is documented; the slice is not.
Control: a Python `str` has `s[1] == s[1:2]`.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
