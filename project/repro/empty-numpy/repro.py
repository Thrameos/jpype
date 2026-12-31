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


def case_go(tmp, which):
    sys.path.insert(0, os.path.join(tmp, which))
    step = "import"
    try:
        import jpype
        step = "startJVM"
        jpype.startJVM()
        step = "use"
        jpype.JClass("java.lang.Math").abs(-1)
        result(ok=True)
    except BaseException as e:
        result(ok=False, failed_at=step, error="%s: %s" % (type(e).__name__, e),
               cause=repr(e.__cause__ or e.__context__), says_numpy="numpy" in str(e))


def main(tmp):
    for d in ["missing", "module", "folder"]:
        os.makedirs(os.path.join(tmp, d))
    with open(os.path.join(tmp, "missing", "numpy.py"), "w") as f:
        f.write("raise ImportError('no numpy here')\n")
    open(os.path.join(tmp, "module", "numpy.py"), "w").close()
    os.makedirs(os.path.join(tmp, "folder", "numpy"))
    _, control = child(tmp, "go", "missing")
    for d, label in [("module", "empty numpy.py first on sys.path"),
                     ("folder", "empty folder numpy first on sys.path")]:
        rc, out = child(tmp, "go", d)
        part(label, rc != 0 or not out.get("ok"), control.get("ok") is True)


if __name__ == "__main__":
    run()
