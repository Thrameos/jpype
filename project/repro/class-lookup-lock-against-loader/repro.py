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


INSIDE = False
NAME = 'deadlock between the TypeManager lock and the loader'

LIMIT = 12


def case_c(tmp, listener_kind):
    jpype = start(tmp)
    import time
    Loader = jpype.JClass("demo.NotifyingLoader")

    def called():
        if INSIDE:
            Loader.awaitBlocked()
    listener = Loader.javaListener() if listener_kind == "java" else \
        jpype.JProxy("java.lang.Runnable", dict={"run": called})
    loader = Loader([jpype.java.io.File(tmp).toURI().toURL()], listener, not INSIDE)
    user = loader.loadClass("demo.User")
    other = loader.loadOther()
    loader.loading.await_()
    if INSIDE:
        time.sleep(0.3)  # let the listener start
    jpype.JClass(user)
    other.join()
    result(done=True)


def hang(tmp, kind):
    """Returns (hung, the JVM saw a Java level deadlock)."""
    import signal
    import time
    cmd = [sys.executable, os.path.abspath(__file__), "--child", tmp, "c", kind]
    p = subprocess.Popen(cmd, cwd=tmp, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        out = p.communicate(timeout=LIMIT)[0]
        if "RESULT" in out:
            return False, False
        print(out[-2000:])
        return None, False
    except subprocess.TimeoutExpired:
        p.send_signal(signal.SIGQUIT)  # the JVM prints a thread dump
        time.sleep(2)
        p.kill()
        out = p.communicate()[0]
        return True, "Java-level deadlock" in out


def main(tmp):
    javac(tmp, glob.glob(os.path.join(HERE, "demo", "*.java")))
    java = hang(tmp, "java")
    python = hang(tmp, "python")
    print("    Java listener: hung=%s; Python listener: hung=%s, Java level deadlock=%s" % (java[0], python[0], python[1]))
    part(NAME, python[0] is True and python[1] is not INSIDE, java[0] is False)


if __name__ == "__main__":
    run()
