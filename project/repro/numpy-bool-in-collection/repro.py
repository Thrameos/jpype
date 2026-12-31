import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def child(tmp, *args, timeout=60):
    """Run one case in its own process.  Returns (exit status, output lines)."""
    cmd = [sys.executable, os.path.abspath(__file__), "--child", tmp] + list(args)
    try:
        p = subprocess.run(cmd, cwd=tmp, timeout=timeout, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return "HANG", []
    return p.returncode, p.stdout.splitlines()


def report(reproduced, control_ok):
    if not control_ok:
        print("NOT REPRODUCED (the control failed, so nothing is shown)")
        sys.exit(0)
    print("REPRODUCED" if reproduced else "NOT REPRODUCED")
    sys.exit(1 if reproduced else 0)


def run_child(tmp):
    import numpy
    import jpype
    jpype.startJVM()
    ArrayList = jpype.JClass("java.util.ArrayList")
    HashMap = jpype.JClass("java.util.HashMap")

    def add(v):
        x = ArrayList()
        x.add(v)
        return x.get(0)

    def put(v):
        x = HashMap()
        x.put("k", v)
        return x.get("k")

    def objectArray(v):
        return jpype.JArray(jpype.JObject)([v])[0]

    for name, value in [("control", True), ("case", numpy.bool_(True))]:
        for label, f in [("List.add", add), ("Map.put", put), ("Object[]", objectArray)]:
            got = f(value)
            print(name, label, got.getClass().getName(), got)
        found = ArrayList([True]).contains(value)
        print(name, "contains", "java.lang.Boolean" if found else "not-found", found)


def main(tmp):
    rc, out = child(tmp)
    print("\n".join(out))

    def boolean(name):
        lines = [x.split() for x in out if x.startswith(name)]
        return len(lines) == 4 and all(x[2] == "java.lang.Boolean" for x in lines)
    report(rc == 0 and not boolean("case"), boolean("control"))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        run_child(sys.argv[2], *sys.argv[3:])
    else:
        with tempfile.TemporaryDirectory() as tmp:
            main(tmp)
