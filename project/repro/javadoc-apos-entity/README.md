# `&apos;` stays as written in `__doc__`

Wrong: a javadoc comment with `It&apos;s` shows as `It&apos;s`: `entities.txt` has no `apos`.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: `It's`.
Seen: 3 of 3 runs.
Control: `&quot;` is decoded.
On 1.7.1 it is worse: `Bad entity apos` and the whole javadoc is dropped, so the
script shows NOT SHOWN for the control there.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
