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


def start(tmp, *jvmargs, **kw):
    import ctypes
    if sys.platform == "linux":
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
    import jpype
    import jpype.types
    jpype.startJVM(*jvmargs, classpath=[tmp], **kw)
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


def case_dir(tmp, when):
    """ Add a folder with the package p.added, during or before the scan of p. """
    import threading
    jpype = start(tmp, "-Djava.system.class.loader=jpype.classloader.LockingClassLoader")
    L = jpype.JClass("jpype.classloader.LockingClassLoader")
    Package = jpype.JClass("org.jpype.pkg.JPypePackage")
    more = os.path.join(tmp, "more")
    os.makedirs(os.path.join(more, "p", "added"), exist_ok=True)
    out = []
    worker = threading.Thread(target=lambda: out.append(Package("p")), daemon=True)
    if when == "before":
        jpype.addClassPath(more)
        worker.start()
    else:
        L.watch("p", True)
        with jpype.synchronized(L.LOCK):
            worker.start()
            L.entered.await_()
            jpype.addClassPath(more)
    worker.join(20)
    names = [str(s) for s in out[0].getContents()]
    fresh = [str(s) for s in Package("p").getContents()]
    result(**{"package made " + when: names, "a new package object": fresh})


def main(tmp):
    os.makedirs(os.path.join(tmp, "p", "old"))
    r, c = child(tmp, "dir", "before")
    ok = r == 0 and "added" in c.get("package made before", [])
    r, o = child(tmp, "dir", "during")
    part("the folder added during the scan is never seen",
         r == 0 and "added" not in o["package made during"], ok and r == 0)


run()
