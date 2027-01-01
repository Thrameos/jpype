# HTML parser: ; in an unquoted attribute value makes the parse fail

Wrong: an unquoted value with `;` is refused. This is `org.jpype.html`, which reads the javadoc pages.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the same result as for `<x><a href="a;b">t</a></x>`.

Seen: `RuntimeException: Need cleanup`. 3 of 3 runs on master.

Control: `<x><a href="a;b">t</a></x>`.

Cause (from reading the code): inside an element `;` is a token of its own, which is not merged back into the text.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
