import ctypes
import os
import subprocess
import sys

if os.name == "posix" and sys.platform.startswith("linux"):
    ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)  # no core dump


PARTS = ["object", "string", "boxed", "nested"]


def run(case):
    import jpype
    jpype.startJVM()
    java = jpype.java

    def fill(component, init):
        a = jpype.JArray(component)(len(init))
        for i, v in enumerate(init):
            a[i] = v
        return a

    def plain(a):
        return [list(x) if isinstance(x, jpype.JArray) else None if x is None
                else str(x) for x in a]

    if case == "control":
        rows = [("int[]", fill(jpype.JInt, [1, 2, 3]), [7, 2**70, 9])]
    elif case == "object":
        rows = [("Object[]", fill(jpype.JObject, ["p", "q", "r"]), ["x", 2**70, "y"])]
    elif case == "string":
        rows = [("String[]", fill(jpype.JString, ["p", "q", "r"]), ["x", "\ud800", "y"])]
    elif case == "boxed":
        rows = [("Integer[]", fill(java.lang.Integer, [java.lang.Integer(i) for i in (1, 2, 3)]),
                 [java.lang.Integer(7), 2**40, java.lang.Integer(9)])]
    else:
        a = jpype.JArray(jpype.JInt, 2)([[1], [2], [3]])
        rows = [("int[][]", a, [[7], [2**70], [9]])]
    bad = False
    for name, a, values in rows:
        before = plain(a)
        try:
            a[:] = values
            err = "no error"
        except Exception as ex:
            err = type(ex).__name__
        after = plain(a)
        print("%-10s %s, before %s after %s" % (name, err, before, after))
        if case == "control":
            bad = bad or err == "no error" or after != before
        else:
            bad = bad or (err != "no error" and after != before)
    return bad


def child(case):
    """Run one part in its own process.  Returns True if it shows the fault."""
    cmd = [sys.executable, os.path.abspath(__file__), "--child", case]
    try:
        p = subprocess.run(cmd, timeout=60, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        print("  %s: HANG" % case)
        return None
    for line in p.stdout.splitlines():
        print("  " + line)
    return {0: False, 1: True}.get(p.returncode)


def main():
    control = child("control")
    if control is not False:
        print("NOT REPRODUCED (the control failed, so nothing is shown)")
        sys.exit(0)
    bad = False
    for name in PARTS:
        shown = child(name)
        word = {True: "REPRODUCED", False: "NOT REPRODUCED",
                None: "NOT REPRODUCED (the part did not run)"}[shown]
        print("%s: %s" % (name, word))
        bad = bad or bool(shown)
    print("REPRODUCED" if bad else "NOT REPRODUCED")
    sys.exit(1 if bad else 0)


def attempt(expr, env):
    try:
        return repr(eval(expr, env)), None
    except Exception as ex:
        return "%s: %s" % (type(ex).__name__, str(ex).split("\n")[0]), ex


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        sys.exit(1 if run(sys.argv[2]) else 0)
    main()
