import glob
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def build(tmp):
    src = glob.glob(os.path.join(HERE, "*.java"))
    if src:
        javac = os.path.join(os.environ["JAVA_HOME"], "bin", "javac")
        subprocess.run([javac, "-d", tmp] + src, check=True)


def child(tmp, case, *args, timeout=45):
    """Run one case in its own process.  Returns (exit status, result dict)."""
    cmd = [sys.executable, os.path.abspath(__file__), "--child", tmp, case] + list(args)
    try:
        p = subprocess.run(cmd, cwd=tmp, timeout=timeout, text=True,
                           errors="backslashreplace",
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.TimeoutExpired:
        return "HANG", {}
    out = {}
    for line in p.stdout.splitlines():
        if line.startswith("RESULT "):
            out = json.loads(line[7:])
    for key, value in out.items():
        print("    %s: %s" % (key, value))
    if p.returncode != 0:
        print("    exit status %s: %s" % (p.returncode, p.stderr.strip().splitlines()[-3:]))
    return p.returncode, out


def result(**kw):
    print("RESULT " + json.dumps(kw))
    sys.stdout.flush()


def attempt(f):
    """The value of f() as text, or the exception it raised."""
    try:
        return repr(f())
    except BaseException as ex:
        return "raised %s: %s" % (type(ex).__name__, str(ex)[:200])


found = []


def part(name, reproduced, control_ok=True):
    if not control_ok:
        print("%s: NOT SHOWN (the control failed)" % name)
        return
    found.append(reproduced)
    print("%s: %s" % (name, "REPRODUCED" if reproduced else "NOT REPRODUCED"))


def run():
    if sys.argv[1:2] == ["--child"]:
        tmp, case = sys.argv[2], sys.argv[3]
        globals_ = sys.modules["__main__"].__dict__
        globals_["case_" + case](tmp, *sys.argv[4:])
        return
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp)
        sys.modules["__main__"].main(tmp)
    sys.exit(1 if any(found) else 0)


def state(a):
    return attempt(lambda: list(a))


def case_wrong(tmp, what):
    import jpype
    jpype.startJVM()
    a = jpype.JArray(jpype.JInt)([0, 1, 2, 3, 4])

    def f():
        if what == "empty":
            a[2:2] = [7, 8, 9]
        elif what == "reversed":
            a[4:1] = [7, 8, 9]
        else:
            a[1:3] = [7, 8, 9]
    try:
        f()
        result(raised=False, after=state(a))
    except Exception as e:
        result(raised=True, error="%s: %s" % (type(e).__name__, e), after=state(a))


def case_null(tmp, what):
    import jpype
    jpype.startJVM()
    a = jpype.JObject(None, jpype.JArray(jpype.JInt))

    def f():
        if what == "item":
            a[0] = 1
        elif what == "slice":
            a[0:1] = [1]
        elif what == "full":
            a[:] = []
        elif what == "read":
            return "len %d, a[0:1] is %r" % (len(a), a[0:1])
    try:
        got = f()
        result(raised=False, value=str(got))
    except Exception as e:
        result(raised=True, error="%s: %s" % (type(e).__name__, e))


def main(tmp):
    _, control = child(tmp, "wrong", "short")
    ok = control.get("raised") is True
    for what, label in [("empty", "a[2:2] = [7, 8, 9] is silently ignored"),
                        ("reversed", "a[4:1] = [7, 8, 9] is silently ignored")]:
        _, out = child(tmp, "wrong", what)
        part(label, out.get("raised") is False, ok)
    _, item = child(tmp, "null", "item")
    for what, label in [("slice", "a[0:1] = [1]"), ("full", "a[:] = []"),
                        ("read", "reading a[0:1]")]:
        rc, out = child(tmp, "null", what)
        part("%s of a null array does not raise" % label,
             rc != 0 or not out.get("raised"), item.get("raised") is True)


if __name__ == "__main__":
    run()
