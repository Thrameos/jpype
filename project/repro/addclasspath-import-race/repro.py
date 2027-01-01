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


import importlib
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


import threading


def case_race(tmp, kind):
    jpype = boot([])
    jpype.addClassPath(os.path.join(tmp, "stable.jar"))
    done = []

    def add():
        for k in range(30):
            jpype.addClassPath(os.path.join(tmp, kind, "%d.jar" % k))
        done.append(True)

    t = threading.Thread(target=add)
    t.start()
    count = failed = 0
    while not done:
        count += 1
        sys.modules.pop("stable", None)
        try:
            importlib.import_module("stable")
        except ImportError:
            failed += 1
    t.join()
    result(imports=count, failed=failed)


def main(tmp):
    jar(os.path.join(tmp, "stable.jar"), [("stable/pkg/r", b"")])
    for kind, dirs in (("bare", False), ("dirs", True)):
        for k in range(30):
            entries = []
            for i in range(4000):
                if dirs:
                    entries.append(("m%d_%d/" % (k, i), b""))
                entries.append(("m%d_%d/r" % (k, i), b""))
            jar(os.path.join(tmp, kind, "%d.jar" % k), entries)
    control = child(tmp, "race", "dirs", timeout=90)[1]
    out = child(tmp, "race", "bare", timeout=90)[1]
    part("imports of an old package fail while jars are added", out.get("failed", 1) > 0,
         control.get("failed") == 0)


if __name__ == "__main__":
    run()
