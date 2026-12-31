"""@JImplements("java.util.Comparator") with compare only.

Run: python repro.py        (JAVA_HOME set)
Exit code 1: reproduced, 0: not reproduced, 2: not shown.
"""
import sys

import jpype


def sort(comparator):
    items = jpype.java.util.ArrayList()
    for x in (3, 1, 2):
        items.add(jpype.JInt(x))
    jpype.java.util.Collections.sort(items, comparator)
    return [int(x) for x in items]


def main():
    print("JPype", jpype.__version__)
    jpype.startJVM()
    try:
        @jpype.JImplements("java.util.Comparator")
        class Both(object):
            @jpype.JOverride
            def compare(self, a, b):
                return int(a) - int(b)

            @jpype.JOverride
            def equals(self, other):
                return False

        control = sort(Both())
    except Exception as ex:
        control = repr(ex)
    print("control (compare and equals):", control)

    try:
        @jpype.JImplements("java.util.Comparator")
        class Only(object):
            @jpype.JOverride
            def compare(self, a, b):
                return int(a) - int(b)

        got = sort(Only())
    except Exception as ex:
        got = "%s: %s" % (type(ex).__name__, ex)
    print("compare only:", got)
    if control != [1, 2, 3]:
        print("NOT SHOWN: control failed")
        return 2
    print("REPRODUCED" if got != [1, 2, 3] else "NOT REPRODUCED")
    return 1 if got != [1, 2, 3] else 0


if __name__ == "__main__":
    sys.exit(main())
