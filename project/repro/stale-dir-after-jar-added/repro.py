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
    import jpype.imports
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


def case_p(tmp, how):
    import threading
    import zipfile
    # the folder of the compiled classes must not be on the class path
    jpype = start(tmp, classpath=[])

    def cls(r, name):
        with open(os.path.join(tmp, "q%d" % r, name + ".class"), "rb") as f:
            return f.read()

    def jar(name, entries):
        path = os.path.join(tmp, how + name)
        with zipfile.ZipFile(path, "w") as z:
            for entry, data in entries:
                z.writestr(entry, data)
        return path

    stale = 0
    unusable = 0
    healed = 0
    for r in range(8):
        a = jar("a%d.jar" % r, [("q%d/A.class" % r, cls(r, "A"))])
        # No directory entries, and many directories, so that the scan takes a while
        b = jar("b%d.jar" % r, [("r%d_%d/x" % (r, i), b"") for i in range(6000)] + [("q%d/B.class" % r, cls(r, "B"))])
        jpype.addClassPath(a)
        package = jpype.JPackage("q%d" % r)
        assert dir(package) == ["A"]
        t = threading.Thread(target=jpype.addClassPath, args=(b,))
        t.start()
        if how == "race":
            while t.is_alive():
                dir(package)
        t.join()
        if dir(package) != ["A", "B"]:
            stale += 1
            healed += dir(package) == ["A", "B"]
            # the class is there; only the list is old
            unusable += not hasattr(package, "B")
    result(stale="%d of 8" % stale, count=stale, right_on_a_second_read=healed, class_missing=unusable)


def main(tmp):
    files = []
    for r in range(8):
        os.makedirs(os.path.join(tmp, "src", str(r)))
        for name in ("A", "B"):
            files.append(os.path.join(tmp, "src", str(r), name + ".java"))
            with open(files[-1], "w") as f:
                f.write("package q%d; public class %s {}" % (r, name))
    javac(tmp, files)
    _, control = child(tmp, "p", "control", timeout=200)
    _, race = child(tmp, "p", "race", timeout=200)
    part("dir(package) stays old after a jar is added while it is read",
         race.get("count", 0) > 0 and race.get("right_on_a_second_read") == 0,
         control.get("count") == 0)


if __name__ == "__main__":
    run()
