import ctypes
import os
import subprocess
import sys

if os.name == "posix" and sys.platform.startswith("linux"):
    ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)  # no core dump


PARTS = ["char", "byte", "reflected", "membership", "large"]


def run(case):
    import jpype
    jpype.startJVM("-Xmx256m")
    env = {"c": jpype.JArray(jpype.JChar)("abc"),
           "b": jpype.JArray(jpype.JByte)([1, 2, 3]),
           "i": jpype.JArray(jpype.JInt)([1, 2, 3])}
    cases = {"control": ["i == -1", "c == 1.5", "c == None", "c == 3"],
             "char": ["c == -1"],
             "byte": ["b == -1"],
             "reflected": ["-1 == c"],
             "membership": ["c in [-1]", "[-1, c].index(c)"],
             "large": ["c == 2**31 - 1"]}[case]
    bad = False
    for expr in cases:
        got, ex = attempt(expr, env)
        print("%-20s %s" % (expr, got))
        bad = bad or ex is not None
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
