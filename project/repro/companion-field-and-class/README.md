# A static field and a nested class of one name

Wrong: with `public static final Companion Companion` (the shape of a Kotlin
companion object), `Outer.Companion` is the nested class, not the field's object.
`Outer.Companion.greet()` raises `TypeError` (no matching static overload).
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the field's object, so that `Outer.Companion.greet()` works as in Java.
Seen: 3 of 3 runs. The field can be reached only by reflection:
`Outer.class_.getField("Companion").get(None)`.
Control: the same field under another name (`INSTANCE`) works; so does Java.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
