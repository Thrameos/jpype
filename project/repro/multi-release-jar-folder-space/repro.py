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


def jar(tmp, folder):
    import zipfile
    for name, cls, out in (("A", "A", "base"), ("B", "B", "base"), ("A2", "A", "over")):
        src = os.path.join(tmp, "src", name, cls + ".java")
        if not os.path.exists(src):
            os.makedirs(os.path.dirname(src))
            with open(src, "w") as f:
                f.write("package p; public class %s {}" % cls)
        subprocess.run([jdk("javac"), "--release", "11", "-d", os.path.join(tmp, out), src], check=True)

    def read(*p):
        with open(os.path.join(tmp, *p), "rb") as f:
            return f.read()
    path = os.path.join(tmp, folder, "m.jar")
    os.makedirs(os.path.dirname(path))
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\r\nMulti-Release: true\r\n\r\n")
        z.writestr("p/", b"")
        z.writestr("p/A.class", read("base", "p", "A.class"))
        z.writestr("p/B.class", read("base", "p", "B.class"))
        z.writestr("META-INF/versions/9/p/", b"")
        z.writestr("META-INF/versions/9/p/A.class", read("over", "p", "A.class"))
    return path


def case_c(tmp, path):
    jpype = start(tmp, classpath=[path])
    result(names=attempt(lambda: sorted(n for n in dir(jpype.JPackage("p")) if not n.startswith("_"))),
           jclass=attempt(lambda: str(jpype.JClass("p.B").class_.getName())))


def main(tmp):
    _, plain = child(tmp, "c", jar(tmp, "plain"))
    for folder in ("with space", "a#b"):
        _, out = child(tmp, "c", jar(tmp, folder))
        part("jar in '%s': dir(p) is not ['A', 'B']" % folder, out.get("names") != plain.get("names"),
             plain.get("names") == "['A', 'B']" and "p.B" in out.get("jclass", ""))


if __name__ == "__main__":
    run()
