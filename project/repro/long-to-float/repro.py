import glob
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def javac(tmp, *sources):
    exe = os.path.join(os.environ["JAVA_HOME"], "bin", "javac")
    subprocess.run([exe, "-d", tmp] + list(sources), check=True)


def child(tmp, *args, env=None, timeout=60):
    """Run one case in its own process.  Returns (exit status, output lines)."""
    cmd = [sys.executable, "-u", os.path.abspath(__file__), "--child", tmp] + list(args)
    try:
        p = subprocess.run(cmd, cwd=tmp, timeout=timeout, text=True, env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except subprocess.TimeoutExpired:
        return "HANG", []
    return p.returncode, p.stdout.splitlines()


def show(title, rc, out):
    print("%s: exit=%s" % (title, rc))
    for line in out:
        print("    " + line)


def report(reproduced, control_ok):
    if not control_ok:
        print("NOT REPRODUCED (the control failed, so nothing is shown)")
        sys.exit(0)
    print("REPRODUCED" if reproduced else "NOT REPRODUCED")
    sys.exit(1 if reproduced else 0)


def attempt(label, fn):
    try:
        print("%s -> %r" % (label, fn()))
    except BaseException as ex:
        print("%s -> raised %s: %s" % (label, type(ex).__name__,
                                       str(ex).split("\n")[0][:150]))


VALUES = [(1 << 60) + (1 << 36) + 1,
          -((1 << 60) + (1 << 36) + 1),
          (1 << 54) + (1 << 30) + 1,
          (1 << 24) + 1,
          123456789]


def run_child(tmp):
    import jpype
    jpype.startJVM(classpath=[tmp])
    S = jpype.JClass("Source")
    for n in VALUES:
        want = float(S.cast(n))
        got = {"JLong(n) argument": float(S.same(jpype.JLong(n))),
               "int argument": float(S.same(n))}
        arr = jpype.JArray(jpype.JFloat)(1)
        arr[0] = jpype.JLong(n)
        got["float[] element"] = float(arr[0])
        S.field = jpype.JLong(n)
        got["static float field"] = float(S.field)
        got["JFloat(JLong(n))"] = float(jpype.JFloat(jpype.JLong(n)))
        print("n=%d Java (float)n=%r" % (n, want))
        for k, v in got.items():
            print("    %-22s %r %s" % (k, v, "same" if v == want else "DIFFERS"))


def main(tmp):
    javac(tmp, os.path.join(HERE, "Source.java"))
    rc, out = child(tmp)
    show("Python", rc, out)
    # Control: values that a double holds exactly must agree with Java.
    small = out[out.index(next(l for l in out if l.startswith("n=16777217 "))):]
    control = rc == 0 and len(small) > 4 and not any("DIFFERS" in l for l in small)
    report(any("DIFFERS" in l for l in out), control)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        run_child(sys.argv[2], *sys.argv[3:])
    else:
        with tempfile.TemporaryDirectory() as tmp:
            main(tmp)
