# __doc__: the words of a plain link and of a mail link are lost

Wrong: the text of a link whose address does not begin with `http:` or `https:` is replaced by a reference made from the address.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the words of the comment.

Seen: the words are gone, for `{@linkplain}` and `mailto:`. 3 of 3 runs on master.

Control: an `http:` link keeps its words.

Cause (from reading the code): `JavadocTransformer.formatLink` uses the link text only for `http:` and `https:` addresses.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
