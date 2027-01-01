# HTML parser: a list after an open <p> is put inside the paragraph

Wrong: `<ul>` does not close an open `<p>`. This is `org.jpype.html`, which reads the javadoc pages.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the same result as for `<div><p>text</p><ul><li>a</li></ul></div>`.

Seen: `<p>text<ul>...</ul></p>`. 3 of 3 runs on master.

Control: `<div><p>text</p><ul><li>a</li></ul></div>`.

Cause (from reading the code): the table of optional closing tags has no entry for `p` before `ul`.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
