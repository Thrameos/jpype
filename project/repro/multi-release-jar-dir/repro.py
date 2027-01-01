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


def start(tmp):
    import ctypes
    if sys.platform == "linux":
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
    import jpype
    import jpype.types
    jpype.startJVM(classpath=[tmp])
    return jpype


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


import shutil
import zipfile


def javac(out, name, source, tmp):
    os.makedirs(os.path.join(tmp, "src", name), exist_ok=True)
    path = os.path.join(tmp, "src", name, name.split("-")[-1] + ".java")
    with open(path, "w") as f:
        f.write(source)
    exe = os.path.join(os.environ["JAVA_HOME"], "bin", "javac")
    subprocess.run([exe, "--release", "11", "-d", out, path], check=True)


def read(path):
    with open(path, "rb") as f:
        return f.read()


def jar(path, entries):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with zipfile.ZipFile(path, "w") as z:
        for name, data in entries:
            z.writestr(name, data)


def names(jpype, package):
    return sorted(n for n in dir(jpype.JPackage(package)) if not n.startswith("_"))


def boot(classpath):
    import ctypes
    if sys.platform == "linux":
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
    import jpype
    import jpype.imports
    jpype.startJVM(classpath=classpath)
    return jpype


def case_dir(tmp, path):
    jpype = boot([path])
    result(names=attempt(lambda: names(jpype, "p")))


def main(tmp):
    base, over = os.path.join(tmp, "base"), os.path.join(tmp, "over")
    javac(base, "A", "package p; public class A {}", tmp)
    javac(base, "B", "package p; public class B {}", tmp)
    javac(over, "v-A", "package p; public class A {}", tmp)
    entries = [("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\r\nMulti-Release: true\r\n\r\n"),
               ("p/", b""), ("p/A.class", read(base + "/p/A.class")),
               ("p/B.class", read(base + "/p/B.class")),
               ("META-INF/versions/9/p/", b""),
               ("META-INF/versions/9/p/A.class", read(over + "/p/A.class"))]
    got = {}
    for folder in ("plain", "with space", "a!b", "a#b"):
        path = os.path.join(tmp, folder, "m.jar")
        jar(path, entries)
        got[folder] = child(tmp, "dir", path)[1].get("names")
    ok = got["plain"] == "['A', 'B']"
    for folder in ("with space", "a!b", "a#b"):
        part("jar in '%s': dir(p) is not ['A', 'B']" % folder, got[folder] != got["plain"], ok)


if __name__ == "__main__":
    run()
