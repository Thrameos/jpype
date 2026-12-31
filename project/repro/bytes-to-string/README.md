# bytes that are not UTF-8, given where Java wants a String

Wrong: no error.  The string is cut at the first bad byte (`b"a\xffbcdef"`
arrives as `"a"`, `b"\xffabc"` as `""`).  Encoded surrogates and the
overlong `b"\xc0\xaf"` arrive as other characters.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: an error such as UnicodeDecodeError.
Seen: 6 of 6 inputs, 3 of 3 runs.
Control: valid UTF-8, including a NUL byte, arrives whole.
`JString(bytes)` and `String @ bytes` cut the same way.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
