# __doc__: a javadoc comment with <kbd> is lost

Wrong: a class whose comment has `<kbd>` gets no documentation from javadoc at all.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the text of the comment.

Seen: the plain `Java class 'jd.Kbd'` listing. 3 of 3 runs on master.

Control: the same comment with `<code>`.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
