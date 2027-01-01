"""shutdownJVM() after a start that failed in its Python part raises AttributeError.

Run: python repro.py        (JAVA_HOME set)
Exit code 1: reproduced, 0: not reproduced, 2: not shown.
"""
import ctypes
import os
import subprocess
import sys


def child(mode):
    import jpype
    if mode == "fail":
        @jpype.onJVMStart
        def initializer():
            raise KeyError("my initializer failed")
    try:
        jpype.startJVM()
    except KeyError:
        print("startJVM raised KeyError, isJVMStarted()", jpype.isJVMStarted())
    try:
        jpype.shutdownJVM()
        print("RESULT ok")
    except BaseException as e:
        print("RESULT %s: %s" % (type(e).__name__, e))


def run(mode):
    p = subprocess.run([sys.executable, os.path.abspath(__file__), mode],
                       capture_output=True, text=True, timeout=60)
    print(p.stdout.rstrip())
    got = [line[7:] for line in p.stdout.splitlines() if line.startswith("RESULT ")]
    return got[0] if got else "failed (exit %s)" % p.returncode


def main():
    import jpype
    print("JPype", jpype.__version__)
    print("-- control: a start that works")
    if run("ok") != "ok":
        print("NOT SHOWN: control failed")
        return 2
    print("-- a start whose @onJVMStart function raises")
    bad = run("fail").startswith("AttributeError")
    print("REPRODUCED" if bad else "NOT REPRODUCED")
    return 1 if bad else 0


if __name__ == "__main__":
    try:
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
    except (AttributeError, OSError):
        pass
    if len(sys.argv) > 1:
        child(sys.argv[1])
    else:
        sys.exit(main())
