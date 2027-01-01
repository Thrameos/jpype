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


def child(tmp, case, env=None, flags=(), timeout=60):
    """Run one case in its own process.  Returns (exit status, result dict)."""
    cmd = [sys.executable] + list(flags) + [os.path.abspath(__file__), "--child", tmp, case]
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
        return repr(f())
    except BaseException as ex:
        return "raised %s: %s" % (type(ex).__name__, str(ex)[:200])


found = []


def part(name, reproduced, control_ok=True):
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
        sys.modules["__main__"].__dict__["case_" + case](tmp)
        return
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp)
        sys.modules["__main__"].main(tmp)
    # 1: a fault is there.  2: nothing shown because a control failed.  0: gone.
    sys.exit(1 if any(found) else 2 if None in found else 0)


import shutil

PROBE = '''
import ctypes, sys
ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
import jpype
try:
    jpype.startJVM()
except Exception as ex:
    print("start raised:", type(ex).__name__, flush=True)
print("running:", jpype.isJVMStarted(), flush=True)
try:
    jpype.JClass("java.util.ArrayList")
except Exception as ex:
    print("call raised:", type(ex).__name__, flush=True)
'''


def probe(tmp, name, jar):
    import jpype
    import _jpype
    copy = os.path.join(tmp, name)
    shutil.copytree(os.path.dirname(jpype.__file__), os.path.join(copy, "jpype"))
    shutil.copy(_jpype.__file__, copy)
    if jar:
        with open(os.path.join(copy, "x.txt"), "w") as f:
            f.write("x")
        subprocess.run([os.path.join(os.environ["JAVA_HOME"], "bin", "jar"), "cf", "org.jpype.jar", "x.txt"],
                       cwd=copy, check=True)
    path = os.pathsep.join([copy] + [p for p in sys.path if p and p != HERE])
    p = subprocess.run([sys.executable, "-S", "-c", PROBE], cwd=tmp, env=dict(os.environ, PYTHONPATH=path),
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=60)
    lines = [x for x in p.stdout.splitlines() if x.startswith(("start ", "running", "call "))]
    print("    %s: %s, exit status %s" % (name, lines, p.returncode))
    return p.returncode, lines


def main(tmp):
    status, control = probe(tmp, "nojar", False)
    ok = status == 0 and "running: False" in control
    status, lines = probe(tmp, "brokenjar", True)
    part("isJVMStarted() after the failed start", "running: True" in lines, ok)
    part("crash on the next call", status != 0, ok)


if __name__ == "__main__":
    run()
