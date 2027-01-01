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


NAMES = ["plain", "build[1]", "50%off", "a%41b"]


def case_c(tmp, path):
    jpype = start(tmp, classpath=[path])
    import jpype.imports
    result(jclass=attempt(lambda: str(jpype.JClass("p.A").class_.getName())),
           chain=attempt(lambda: str(jpype.JPackage("p").A.class_.getName())),
           listed=attempt(lambda: "A" in dir(jpype.JPackage("p"))))


def main(tmp):
    src = os.path.join(tmp, "A.java")
    with open(src, "w") as f:
        f.write("package p; public class A {}")
    out = {}
    for name in NAMES:
        folder = os.path.join(tmp, name)
        javac(folder, [src])
        jar = os.path.join(tmp, name + ".jar")
        subprocess.run([jdk("jar"), "cf", jar, "-C", folder, "."], check=True)
        out[name, "folder"] = child(tmp, "c", folder)[1]
        out[name, "jar"] = child(tmp, "c", jar)[1]

    def fine(v):
        return "p.A" in v.get("chain", "") and v.get("listed") == "True"
    for name in NAMES[1:]:
        for kind in ("folder", "jar"):
            part("%s %s" % (kind, name), not fine(out[name, kind]),
                 fine(out["plain", kind]) and "p.A" in out[name, kind].get("jclass", ""))


if __name__ == "__main__":
    run()
