import glob
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def jdk(tool):
    return os.path.join(os.environ["JAVA_HOME"], "bin", tool)


def javac(out, files):
    subprocess.run([jdk("javac"), "-d", out] + files, check=True)


def build(tmp):
    src = glob.glob(os.path.join(HERE, "*.java"))
    if src:
        javac(tmp, src)


def child(tmp, case, *args, env=None, timeout=60):
    """Run one case in its own process.  Returns (exit status, result dict)."""
    cmd = [sys.executable, os.path.abspath(__file__), "--child", tmp, case] + list(args)
    try:
        p = subprocess.run(cmd, cwd=tmp, timeout=timeout, text=True,
                           errors="backslashreplace", env=dict(os.environ, **(env or {})),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.TimeoutExpired:
        print("    %s: no end after %d s" % (case, timeout))
        return "HANG", {}
    out = {}
    for line in p.stdout.splitlines():
        if line.startswith("RESULT "):
            out.update(json.loads(line[7:]))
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
        return "%s" % (repr(f()),)
    except BaseException as ex:
        return "raised %s: %s" % (type(ex).__name__, str(ex).split("\n")[0][:200])


found = []


def part(name, reproduced, control_ok):
    if not control_ok:
        print("%s: NOT SHOWN (the control failed)" % name)
        found.append(None)
        return
    found.append(reproduced)
    print("%s: %s" % (name, "REPRODUCED" if reproduced else "NOT REPRODUCED"))


def start(tmp, *args, **kwargs):
    import ctypes
    if sys.platform == "linux":
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
    import jpype
    import jpype.types
    kwargs.setdefault("classpath", [tmp])
    jpype.startJVM(*args, **kwargs)
    return jpype


def run():
    if sys.argv[1:2] == ["--child"]:
        tmp, case = sys.argv[2], sys.argv[3]
        sys.modules["__main__"].__dict__["case_" + case](tmp, *sys.argv[4:])
        return
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp)
        sys.modules["__main__"].main(tmp)
    # 1: the fault is there.  2: nothing shown because a control failed.  0: gone.
    sys.exit(1 if any(found) else 2 if None in found else 0)


def hidden(jpype, tmp):
    URL = jpype.JClass("java.net.URL")
    loader = jpype.JClass("java.net.URLClassLoader")(jpype.JArray(URL)(
        [jpype.java.io.File(os.path.join(tmp, "other")).toURI().toURL()]))
    return jpype.JClass("Hidden", loader=loader)


def case_c(tmp):
    os.makedirs(os.path.join(tmp, "src"))
    for name in ("Hidden", "Seen"):
        path = os.path.join(tmp, "src", name + ".java")
        with open(path, "w") as f:
            f.write("public class %s {}" % name)
        javac(os.path.join(tmp, "other" if name == "Hidden" else "cp"), [path])
    jpype = start(tmp, classpath=[os.path.join(tmp, "cp")])

    H, S = hidden(jpype, tmp), jpype.JClass("Seen")
    A = jpype.java.lang.reflect.Array
    result(array=attempt(lambda: jpype.JArray(H)), index=attempt(lambda: H[2]),
           control=attempt(lambda: len(jpype.JArray(S)(2))), java=attempt(lambda: len(A.newInstance(H, 2))))


def main(tmp):
    _, out = child(tmp, "c")
    ok = out.get("control") == "2" and out.get("java") == "2"
    part("JArray of the class fails", "not found" in out.get("array", ""), ok)
    part("C[2] fails", "not found" in out.get("index", ""), ok)


if __name__ == "__main__":
    run()
