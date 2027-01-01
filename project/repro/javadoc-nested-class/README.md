# __doc__: a nested class gets no javadoc

Wrong: the documentation of a nested class is not found.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the text of its comment.

Seen: the plain listing. 3 of 3 runs on master.

Control: the outer class.

Cause (from reading the code): `JavadocExtractor.getDocumentationAsStream` builds the file name from `Class.getName()`, `Outer$Inner.html`; javadoc writes `Outer.Inner.html`.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
