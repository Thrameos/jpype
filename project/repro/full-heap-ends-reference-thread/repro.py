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
        print("    no result after %s seconds" % timeout)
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
        print("%s: NOT SHOWN (the control failed, or no result)" % name)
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


def reference_thread(jpype):
    threads = jpype.JClass("java.lang.Thread").getAllStackTraces().keySet()
    return any(str(t.getName()) == "Python Reference Queue" for t in threads)


def case_refs(tmp, fill):
    import gc
    import time
    import weakref
    jpype = start(tmp, "-Xmx32m")
    from jpype.types import JArray, JByte
    full = jpype.JClass("java.lang.OutOfMemoryError")
    ArrayList = jpype.JClass("java.util.ArrayList")
    System = jpype.JClass("java.lang.System")
    before = reference_thread(jpype)
    hold = []
    if fill == "1":
        for size in (1 << 20, 1 << 12, 64):
            try:
                while True:
                    hold.append(JArray(JByte)(size))
            except full:
                pass
        # the thread looks at its queue every 0.25 seconds
        time.sleep(1)
        hold.clear()

    class Target:
        def run(self):
            pass

    def release(count, seconds):
        """Give Java count proxies, drop them, return how many targets stay."""
        refs = []
        for _ in range(count):
            target = Target()
            refs.append(weakref.ref(target))
            ArrayList().add(jpype.JProxy("java.lang.Runnable", inst=target))
            del target
        end = time.time() + seconds
        while time.time() < end and any(r() is not None for r in refs):
            System.gc()
            gc.collect()
            time.sleep(0.1)
        return sum(r() is not None for r in refs)

    kept = release(200, 15)
    result(heap_usable_again=len(JArray(JByte)(1 << 20)) == 1 << 20,
           thread_before=before, thread_after=reference_thread(jpype),
           objects_kept_of_200=kept)


def main(tmp):
    _, control = child(tmp, "refs", "0", timeout=90)
    _, out = child(tmp, "refs", "1", timeout=90)
    part("Python objects given to Java are never released", out.get("objects_kept_of_200", 0) > 100,
         control.get("objects_kept_of_200") == 0 and bool(out))

if __name__ == "__main__":
    run()
