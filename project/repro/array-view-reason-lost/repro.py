import ctypes
import os
import subprocess
import sys

if os.name == "posix" and sys.platform.startswith("linux"):
    ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)  # no core dump


PARTS = ["stepped_slice"]


def run(case):
    import hashlib
    import jpype
    jpype.startJVM()
    a = jpype.JArray(jpype.JInt)([1, 2, 3, 4, 5, 6])
    env = {"hashlib": hashlib, "a": a}
    if case == "control":
        got, ex = attempt("hashlib.sha256(a)", env)
        print("whole array: %s" % ("hashed" if ex is None else got))
        return ex is not None
    got, ex = attempt("hashlib.sha256(a[::2])", env)
    print("a[::2]: %s" % got)
    return ex is not None and "stride" not in str(ex) and "contiguous" not in str(ex)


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
