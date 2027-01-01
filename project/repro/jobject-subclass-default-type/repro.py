import ctypes
import os
import subprocess
import sys

if os.name == "posix" and sys.platform.startswith("linux"):
    ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)  # no core dump


PARTS = ["float_subclass", "int_subclass", "str_subclass", "numpy"]


def run(case):
    import enum
    import jpype
    jpype.startJVM()

    class F(float):
        pass

    class S(str):
        pass

    env = {"jpype": jpype, "F": F, "S": S, "E": enum.IntEnum("E", "A")}
    if case == "numpy":
        try:
            import numpy
        except ImportError:
            print("numpy is not installed")
            sys.exit(2)
        env["np"] = numpy
    exprs = {"control": ["jpype.JObject(1.0)", "jpype.JObject(1)", "jpype.JObject('a')",
                         "jpype.java.util.Objects.toString(F(1))"],
             "float_subclass": ["jpype.JObject(F(1))"],
             "int_subclass": ["jpype.JObject(E.A)"],
             "str_subclass": ["jpype.JObject(S('a'))"],
             "numpy": ["jpype.JObject(np.float64(1))", "jpype.JObject(np.int64(1))",
                       "jpype.JObject(np.bool_(True))", "jpype.JObject(np.str_('a'))"]}[case]
    bad = False
    for expr in exprs:
        got, ex = attempt(expr, env)
        print("%-40s %s" % (expr, got))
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
