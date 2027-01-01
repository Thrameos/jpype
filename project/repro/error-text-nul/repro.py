"""A JPype error text stops at a NUL character.

Run: python repro.py        (JAVA_HOME set)
Exit code 1: reproduced, 0: not reproduced, 2: not shown.
"""
import ctypes
import os
import subprocess
import sys

NAME = "java.lang.Str\x00ing"


def child():
    import jpype
    jpype.startJVM()
    try:
        jpype.JClass("no.such.Name")
    except Exception as e:
        print("RESULT control", repr(str(e)))
    try:
        jpype.JClass(NAME)
    except Exception as e:
        print("RESULT case", repr(str(e)))


def main():
    import ast
    import jpype
    print("JPype", jpype.__version__)
    p = subprocess.run([sys.executable, os.path.abspath(__file__), "child"],
                       capture_output=True, text=True, timeout=60)
    got = {}
    for line in p.stdout.splitlines():
        if line.startswith("RESULT "):
            _, label, text = line.split(" ", 2)
            got[label] = ast.literal_eval(text)
            print(label, text)
    if "no.such.Name" not in got.get("control", "") or "case" not in got:
        print("NOT SHOWN: control failed")
        return 2
    bad = got["case"].endswith("java.lang.Str")
    print("REPRODUCED" if bad else "NOT REPRODUCED")
    return 1 if bad else 0


if __name__ == "__main__":
    try:
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
    except (AttributeError, OSError):
        pass
    if len(sys.argv) > 1:
        child()
    else:
        sys.exit(main())
