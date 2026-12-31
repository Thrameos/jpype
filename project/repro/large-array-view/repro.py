"""Buffer views of large rectangular Java arrays, and bytes over 4 GiB.

Run: python repro.py        (needs about 3.6 GB of available memory)
Exit code 1: reproduced, 0: not reproduced, 2: not shown.
"""
import os
import subprocess
import sys
import tempfile

ROW = 1 << 20        # bytes in one row
CONTROL_ROWS = 2040  # just under 2 GiB
LARGE_ROWS = 2100    # just over 2 GiB


def available():
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) * 1024
    except OSError:
        pass
    return None


def view(rows, kind):
    import jpype
    jpype.startJVM("-Xmx256m")
    outer = jpype.JArray(jpype.JByte, 2)(rows)
    row = jpype.JArray(jpype.JByte)(ROW)
    row[0] = 1
    row[ROW - 1] = 2
    for i in range(rows):
        outer[i] = row   # every row is the same Java array: small Java heap
    print("array built", flush=True)
    if kind == "numpy":
        import numpy
        v = numpy.asarray(outer)
        ends = [(int(v[i, 0]), int(v[i, -1])) for i in (0, rows // 2, rows - 1)]
    else:
        v = memoryview(outer)
        ends = [(v[i, 0], v[i, ROW - 1]) for i in (0, rows // 2, rows - 1)]
    ok = ends == [(1, 2)] * 3 and v.shape == (rows, ROW)
    print("RESULT", "right data" if ok else "WRONG data %r %r" % (v.shape, ends))


def large_bytes(size):
    import jpype
    jpype.startJVM("-Xmx256m")
    data = bytes(size)   # zero pages, not committed until touched
    calls = (("method argument",
              lambda: jpype.java.io.ByteArrayInputStream(data).available()),
             ("JArray(JByte)", lambda: len(jpype.JArray(jpype.JByte)(data))))
    for name, call in calls:
        try:
            print("RESULT", name, "Java length", call(), "for", size, flush=True)
        except Exception as ex:
            print("RESULT", name, "raised", type(ex).__name__, str(ex)[:80], flush=True)


def run(args, cwd):
    try:
        p = subprocess.run([sys.executable, os.path.abspath(__file__)] + args,
                           capture_output=True, text=True, timeout=300, cwd=cwd)
    except subprocess.TimeoutExpired:
        return "timeout", []
    return p.returncode, [l[7:] for l in p.stdout.splitlines() if l.startswith("RESULT ")]


def main():
    import jpype
    print("JPype", jpype.__version__)
    free = available()
    if free is not None and free < (LARGE_ROWS * ROW) + (3 << 29):
        print("NOT SHOWN: only %d MB available" % (free >> 20))
        return 2
    with tempfile.TemporaryDirectory() as tmp:
        bad = False
        for kind in ("memoryview", "numpy"):
            if kind == "numpy":
                try:
                    import numpy  # noqa: F401
                except ImportError:
                    print("numpy not installed, skipped")
                    continue
            control = run(["view", str(CONTROL_ROWS), kind], tmp)
            large = run(["view", str(LARGE_ROWS), kind], tmp)
            print(kind, "control (%d MiB):" % CONTROL_ROWS, control)
            print(kind, "large (%d MiB):" % LARGE_ROWS, large)
            if control != (0, ["right data"]):
                print("NOT SHOWN: control failed")
                return 2
            bad = bad or large != (0, ["right data"])
        control = run(["bytes", "10"], tmp)
        large = run(["bytes", str((1 << 32) + 10)], tmp)
        print("bytes control (10):", control)
        print("bytes over 4 GiB:", large)
        short = large[0] != 0 or any("Java length" in r for r in large[1])
        print("bytes over 4 GiB:", "shortened or failed" if short else "refused both ways")
    print("REPRODUCED (array view)" if bad else "NOT REPRODUCED (array view)")
    if short:
        print("REPRODUCED (large bytes)")
    return 1 if bad or short else 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        try:
            import resource
            resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        except ImportError:
            pass
        if sys.argv[1] == "view":
            view(int(sys.argv[2]), sys.argv[3])
        else:
            large_bytes(int(sys.argv[2]))
    else:
        sys.exit(main())
