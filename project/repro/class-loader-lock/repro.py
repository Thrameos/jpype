"""Hang between JPype's class lookup and a class loader's lock.

usage: python repro.py [python|java|inside]

  python  the class loader calls a Python listener (hangs)
  java    control: the same, but the listener is written in Java
  inside  the Python listener is already running when the lookup starts
"""
import os
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
LIMIT = 8


def child(mode):
    import jpype
    out = os.path.join(HERE, "classes")
    gil = getattr(sys, "_is_gil_enabled", lambda: True)()
    print("python", sys.version.split()[0], "jpype", jpype.__version__, "gil", gil)
    jpype.startJVM(classpath=[out])
    Loader = jpype.JClass("demo.NotifyingLoader")
    File = jpype.JClass("java.io.File")

    def run():
        if mode == "inside":
            Loader.awaitBlocked()
        print("listener (Python) called", flush=True)

    if mode == "java":
        listener = Loader.javaListener()
    else:
        listener = jpype.JProxy("java.lang.Runnable", dict={"run": run})
    loader = Loader([File(out).toURI().toURL()], listener, mode != "inside")

    # Load User first.  Its members are not looked at yet, so Param is not loaded.
    user = loader.loadClass("demo.User")
    other = loader.loadOther()
    loader.loading.await_()
    if mode == "inside":
        time.sleep(0.3)  # let the listener start
    print("asking for the wrapper of demo.User", flush=True)
    User = jpype.JClass(user)
    print("got", User.__name__, hasattr(User, "make"), flush=True)
    other.join()
    print("DONE", flush=True)


def parent(mode):
    p = subprocess.Popen(
        ["timeout", "-s", "KILL", "60", sys.executable, os.path.abspath(__file__), "child", mode],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        text, _ = p.communicate(timeout=LIMIT)
        print(text)
        ok = p.returncode == 0 and "DONE" in text
        print("RESULT", "OK" if ok else "ERROR rc=%s" % p.returncode)
        return 0 if ok else 2
    except subprocess.TimeoutExpired:
        with open("/proc/%d/task/%d/children" % (p.pid, p.pid)) as f:
            pid = int(f.read().split()[0])
        os.kill(pid, signal.SIGQUIT)  # the JVM prints a thread dump
        time.sleep(2)
        os.kill(pid, signal.SIGKILL)
        text, _ = p.communicate()
        print(text)
        print("RESULT HANG")
        return 1


if __name__ == "__main__":
    if sys.argv[1:2] == ["child"]:
        child(sys.argv[2])
    else:
        sys.exit(parent(sys.argv[1] if len(sys.argv) > 1 else "python"))
