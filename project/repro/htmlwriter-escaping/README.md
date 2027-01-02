# org.jpype.html.HtmlWriter writes broken markup and refuses a Document

Run: `python repro.py` with `JAVA_HOME` set.

Wrong: an attribute value with a `"` is written as it is; `asString(document)` raises `unhandled class DocumentImpl`.
Expected: `&quot;`; the document written.
Cause: `HtmlWriter.writeElement` does not escape; `write` has no `DOCUMENT_NODE` case.
Control: a plain attribute value comes out right.
Versions: master (`cbcc5e94`), CPython 3.12, JDK 25, Linux x86-64.
Weak: nothing in JPype calls this class.  The third claim (`é` written as `?` before Java 18 in an ASCII locale) was
not run: no such JDK here.
