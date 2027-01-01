# HTML parser: several <br/> make the parse fail

Wrong: a self closed void element is closed although it was never opened; after a few of them the parser raises, and a javadoc comment with several `<br/>` is lost from `__doc__`. This is `org.jpype.html`, which reads the javadoc pages.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the same result as for `<x>one<br>two<br>three<br>four<br>end</x>`.

Seen: `mismatch element br`; the javadoc of a class with four `<br/>` gives the plain listing. 3 of 3 runs on master.

Control: `<x>one<br>two<br>three<br>four<br>end</x>`.

Cause (from reading the code): `CompleteElement` calls `endElement` for a void element, which `startElement` did not push.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
