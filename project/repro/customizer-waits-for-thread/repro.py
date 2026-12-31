"""A __jclass_init__ hook that waits for a thread using a new Java class.

Exit status 1 while the hang is there, 0 when it is gone.

    python repro.py            fault: the other thread's class is new
    python repro.py control    same, but that class was used once before
    python repro.py return     the new class reaches the thread as a return value
    python repro.py timed      the hook gives up after 5 s and returns
"""
import os
import shutil
import subprocess
import sys
import threading

LIMIT = 30   # seconds before the child is killed
DUMP_AT = 12  # seconds after start at which a Java thread dump is taken


def child(mode):
    import jpype
    jpype.startJVM()
    List = jpype.JClass("java.util.List")
    if mode == "control":
        jpype.JClass("java.util.ArrayDeque")

    def other():
        if mode == "return":
            List.of()  # its implementation class has no wrapper yet
        else:
            jpype.JClass("java.util.ArrayDeque")
        print("thread: done", flush=True)

    @jpype.JImplementationFor("java.util.Vector")
    class _Vector:
        def __jclass_init__(cls):
            t = threading.Thread(target=other, name="other", daemon=True)
            t.start()
            print("hook: waiting", flush=True)
            t.join(5 if mode == "timed" else None)
            print("hook: returning, thread alive =", t.is_alive(), flush=True)
            cls._worker = t

    Vector = jpype.JClass("java.util.Vector")
    Vector._worker.join(10)
    print("OK", flush=True)
    sys.stdout.flush()
    os._exit(0)


def jstack():
    home = os.environ.get("JAVA_HOME")
    if home:
        return os.path.join(home, "bin", "jstack")
    return shutil.which("jstack")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "fault"
    proc = subprocess.Popen([sys.executable, os.path.abspath(__file__), "child", mode],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        out = proc.communicate(timeout=DUMP_AT)[0]
    except subprocess.TimeoutExpired:
        tool = jstack()
        if tool:
            dump = subprocess.run([tool, str(proc.pid)], capture_output=True,
                                  text=True, timeout=15).stdout
            print("---- Java threads holding or waiting for a monitor ----")
            for block in dump.split("\n\n"):
                if "newWrapper" in block:
                    print(block)
                    print()
        try:
            out = proc.communicate(timeout=LIMIT - DUMP_AT)[0]
        except subprocess.TimeoutExpired:
            proc.kill()
            out = proc.communicate()[0]
    print(out.strip())
    if proc.returncode == 0 and "OK" in out:
        print("RESULT %s: no hang" % mode)
        return 0
    if proc.returncode < 0 and "hook: waiting" in out:
        print("RESULT %s: HANG (child killed after %d s)" % (mode, LIMIT))
        return 1
    print("RESULT %s: unexpected, child status %s" % (mode, proc.returncode))
    return 2


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "child":
        child(sys.argv[2])
    sys.exit(main())
