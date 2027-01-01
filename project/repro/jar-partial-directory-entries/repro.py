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


def jar(tmp, top, dirs):
    import zipfile
    src = os.path.join(tmp, "src_" + top, "X.java")
    os.makedirs(os.path.dirname(src))
    with open(src, "w") as f:
        f.write("package %s.b.c; public class X {}" % top)
    out = os.path.join(tmp, "cls_" + top)
    javac(out, [src])
    path = os.path.join(tmp, top + ".jar")
    with zipfile.ZipFile(path, "w") as z:
        for d in dirs:
            z.writestr(d, b"")
        z.write(os.path.join(out, top, "b", "c", "X.class"), top + "/b/c/X.class")
    return path


def case_c(tmp, top, when):
    import jpype
    path = os.path.join(tmp, top + ".jar")
    if when == "start":
        start(tmp, classpath=[path])
    else:
        start(tmp, classpath=[])
        jpype.addClassPath(path)
    import importlib
    import jpype.imports
    result(jclass=attempt(lambda: str(jpype.JClass(top + ".b.c.X").class_.getName())),
           sub=attempt(lambda: importlib.import_module(top + ".b").__name__),
           chain=attempt(lambda: str(jpype.JPackage(top).b.c.X.class_.getName())))


def main(tmp):
    jar(tmp, "part", ["part/"])
    jar(tmp, "good", ["good/", "good/b/", "good/b/c/"])
    for when in ("start", "added"):
        _, part_ = child(tmp, "c", "part", when)
        _, good = child(tmp, "c", "good", when)
        ok = not any(v.startswith("raised") for v in good.values()) and len(good) == 3 \
            and "part.b.c.X" in part_.get("jclass", "")
        part("sub-packages are not found, jar " + ("at start" if when == "start" else "added"),
             any(part_.get(k, "").startswith("raised") for k in ("sub", "chain")), ok)


if __name__ == "__main__":
    run()
