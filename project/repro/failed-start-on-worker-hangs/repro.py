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


def bad_jar(tmp, skip):
    """A copy of org.jpype.jar without the classes in skip, as JPype's own tests make it."""
    import zipfile
    from pathlib import Path
    import jpype._core
    original = Path(jpype._core.__file__).resolve().parent.parent / "org.jpype.jar"
    d = tempfile.mkdtemp(dir=tmp)
    with zipfile.ZipFile(original) as src, zipfile.ZipFile(os.path.join(d, "org.jpype.jar"), "w") as dst:
        for name in src.namelist():
            if not name.startswith(skip):
                dst.writestr(name, src.read(name))
    # startJVM looks for the jar relative to this file
    jpype._core.__file__ = os.path.join(d, "jpype", "_core.py")


def nodump():
    import ctypes
    if sys.platform == "linux":
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)

def case_w(tmp, where, jar):
    import threading
    nodump()
    import jpype
    if jar == "bad":
        bad_jar(tmp, "org/jpype/")

    def go():
        result(start=attempt(lambda: jpype.startJVM()))

    if where == "worker":
        t = threading.Thread(target=go)
        t.start()
        t.join()
    else:
        go()
    result(script_end="reached")


def main(tmp):
    rc_main, on_main = child(tmp, "w", "main", "bad", timeout=40)
    rc_good, good = child(tmp, "w", "worker", "good", timeout=40)
    rc, out = child(tmp, "w", "worker", "bad", timeout=40)
    part("a process whose start failed on a worker thread does not end",
         rc == "HANG", rc_main == 0 and rc_good == 0 and "raised" in on_main.get("start", "")
         and good.get("start") == "None")


if __name__ == "__main__":
    run()
