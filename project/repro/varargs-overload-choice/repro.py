"""Variable-arity method beside fixed-arity ones: compare JPype with Java.

Run: python repro.py        (JAVA_HOME set)
Exit code 1: reproduced, 0: not reproduced, 2: not shown.
"""
import os
import subprocess
import sys
import tempfile

import jpype

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    print("JPype", jpype.__version__)
    javac = os.path.join(os.environ["JAVA_HOME"], "bin", "javac")
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.check_call([javac, "-d", tmp, os.path.join(HERE, "Overloads.java")])
        jpype.startJVM(classpath=[tmp])
        O = jpype.JClass("Overloads")
        i = jpype.JInt(5)
        s = jpype.JString("a")
        cases = {
            "widen(int)": lambda: O.widen(i),
            "floating(int)": lambda: O.floating(i),
            "pair(String,String)": lambda: O.pair(s, s),
            "head(String)": lambda: O.head(s),
            "control widen(long)": lambda: O.widen(jpype.JLong(5)),
            "control widen(int,int)": lambda: O.widen(i, i),
            "control pair(String,String,String)": lambda: O.pair(s, s, s),
        }
        differ, control_bad = [], []
        for name, call in cases.items():
            expect = str(O.java(name))
            try:
                got = str(call())
            except Exception as ex:
                got = "%s: %s" % (type(ex).__name__, str(ex).splitlines()[0])
            print("%-36s Java: %-26s JPype: %s" % (name, expect, got))
            if got != expect:
                (control_bad if name.startswith("control") else differ).append(name)
    if control_bad:
        print("NOT SHOWN: control differs", control_bad)
        return 2
    print("REPRODUCED %d case(s)" % len(differ) if differ else "NOT REPRODUCED")
    return 1 if differ else 0


if __name__ == "__main__":
    sys.exit(main())
