"""A JConversion from one Java class to an array type and its effect on others.

Exit status 1 while the fault is there, 0 when it is gone.

    python repro.py            conversion registered from java.util.ArrayList
    python repro.py control    the same conversion from a Python class

Needs javac, found through JAVA_HOME or PATH.
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PRIMITIVES = ["boolean", "byte", "char", "short", "int", "long", "float", "double"]
BOXES = ["String", "Object", "Integer", "Long", "Double", "Character", "Boolean"]


def javac():
    home = os.environ.get("JAVA_HOME")
    return os.path.join(home, "bin", "javac") if home else shutil.which("javac")


def start(classes):
    import jpype
    jpype.startJVM(classpath=[classes])
    return jpype


class PythonSource:
    pass


def converter(jcls, obj):
    raise AssertionError("never called: no ArrayList is ever passed")


def make(jpype, name):
    """A Java array of two elements of the named type."""
    if name in PRIMITIVES:
        value = {"boolean": True, "char": "a"}.get(name, 1)
        return jpype.JArray(getattr(jpype, "J" + name.capitalize()))([value, value])
    if name == "String":
        return jpype.JArray(jpype.JString)(["a", "a"])
    cls = jpype.JClass("java.lang." + name)
    if name == "Object":
        value = jpype.JClass("java.lang.Integer").valueOf(1)
    elif name == "Character":
        value = cls.valueOf("a")
    elif name == "Boolean":
        value = cls.valueOf(True)
    else:
        value = cls.valueOf(1)
    return jpype.JArray(cls)([value, value])


def array_class(jpype, name):
    if name in PRIMITIVES:
        return jpype.JArray(getattr(jpype, "J" + name.capitalize()))
    return jpype.JArray(jpype.JClass("java.lang." + name))


def type_name(name):
    return name + "[]" if name in PRIMITIVES else "java.lang." + name + "[]"


def matrix(jpype, source):
    names = PRIMITIVES + BOXES
    Harness = jpype.JClass("Harness")
    arrays = {s: make(jpype, s) for s in names}
    targets = {t: array_class(jpype, t) for t in names}

    def rate():
        return {(s, t): str(targets[t]._canConvertToJava(arrays[s]))
                for s in names for t in names}

    before = rate()
    for t in names:
        jpype.JConversion(type_name(t), instanceof=source)(converter)
    after = rate()
    changed = [k for k in before if before[k] != after[k]]
    print("MATRIX changed pairs: %d of %d" % (len(changed), len(before)))
    print("  %-12s %-12s %-6s %-9s %-10s %s" % ("passed", "parameter", "before",
                                                  "after", "call", "Java's write"))
    for s, t in changed:
        arg = make(jpype, s)
        old = str(arg[0])
        try:
            result = getattr(Harness, "poke_" + t)(arg)
        except Exception as ex:
            call, seen = type(ex).__name__, "-"
        else:
            call = "accepted"
            written = str(result[0])
            if str(arg[0]) == written:
                seen = "reaches caller"
            elif str(arg[0]) == old:
                seen = "lost (caller keeps %s, Java wrote %s)" % (old, written)
            else:
                seen = "other"
        print("  %-12s %-12s %-6s %-9s %-10s %s" % (s + "[]", t + "[]",
              before[(s, t)], after[(s, t)], call, seen))
    return len(changed)


def calls(jpype, source):
    Harness = jpype.JClass("Harness")
    JShortArray = jpype.JArray(jpype.JShort)

    def attempts():
        rows = []
        small = JShortArray([5, 6])
        for label, func, args in [
                ("f(short[]{5,6})", Harness.f, (small,)),
                ("g(short[]{5,6}, 5)", Harness.g, (JShortArray([5, 6]), 5))]:
            try:
                got = str(func(*args))
            except Exception as ex:
                got = "%s: %s" % (type(ex).__name__, str(ex).splitlines()[0])
            if label.startswith("f("):
                got += "; caller then holds %s" % list(small)
            rows.append((label, got))
        return rows

    before = attempts()
    jpype.JConversion("int[]", instanceof=source)(converter)
    after = attempts()
    changed = 0
    print("CALLS (only int[] given a conversion)")
    for (label, old), (_, new) in zip(before, after):
        changed += old != new
        print("  %s\n    before: %s\n    after:  %s" % (label, old, new))
    print("CALLS changed: %d of %d" % (changed, len(before)))
    return changed


def child(part, mode, classes):
    jpype = start(classes)
    source = PythonSource if mode == "control" else jpype.JClass("java.util.ArrayList")
    n = {"calls": calls, "matrix": matrix}[part](jpype, source)
    sys.stdout.flush()
    os._exit(10 if n else 0)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "fault"
    with tempfile.TemporaryDirectory() as classes:
        subprocess.run([javac(), "-d", classes, os.path.join(HERE, "Harness.java")],
                       check=True, timeout=120)
        codes = []
        for part in ("calls", "matrix"):
            codes.append(subprocess.run(
                [sys.executable, os.path.abspath(__file__), "child", part, mode, classes],
                timeout=120).returncode)
    if any(c not in (0, 10) for c in codes):
        print("RESULT %s: unexpected, child status %s" % (mode, codes))
        return 2
    print("RESULT %s: %s" % (mode, "behaviour CHANGED" if 10 in codes else "nothing changed"))
    return 1 if 10 in codes else 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "child":
        child(*sys.argv[2:5])
    sys.exit(main())
