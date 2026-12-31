import glob
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def javac(tmp, *sources):
    exe = os.path.join(os.environ["JAVA_HOME"], "bin", "javac")
    subprocess.run([exe, "-d", tmp] + list(sources), check=True)


def child(tmp, *args, env=None, timeout=60):
    """Run one case in its own process.  Returns (exit status, output lines)."""
    cmd = [sys.executable, "-u", os.path.abspath(__file__), "--child", tmp] + list(args)
    try:
        p = subprocess.run(cmd, cwd=tmp, timeout=timeout, text=True, env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except subprocess.TimeoutExpired:
        return "HANG", []
    return p.returncode, p.stdout.splitlines()


def show(title, rc, out):
    print("%s: exit=%s" % (title, rc))
    for line in out:
        print("    " + line)


def report(reproduced, control_ok):
    if not control_ok:
        print("NOT REPRODUCED (the control failed, so nothing is shown)")
        sys.exit(0)
    print("REPRODUCED" if reproduced else "NOT REPRODUCED")
    sys.exit(1 if reproduced else 0)


def attempt(label, fn):
    try:
        print("%s -> %r" % (label, fn()))
    except BaseException as ex:
        print("%s -> raised %s: %s" % (label, type(ex).__name__,
                                       str(ex).split("\n")[0][:150]))


def check(tag, proxy_for_java):
    import jpype
    H = jpype.JClass("Holder")
    attempt(tag + " r.equals(r)", lambda: bool(H.selfEquals(proxy_for_java)))
    attempt(tag + " list add r, contains r", lambda: bool(H.contains(proxy_for_java)))
    attempt(tag + " list add r, remove r", lambda: bool(H.remove(proxy_for_java)))
    attempt(tag + " r.hashCode() stable", lambda: bool(H.hashStable(proxy_for_java)))


def run_child(tmp):
    import jpype
    jpype.startJVM(classpath=[tmp])
    H = jpype.JClass("Holder")

    class Obj:
        def run(self):
            pass

    check("control convert=False", jpype.JProxy("java.lang.Runnable", inst=Obj(), convert=False))
    check("convert=True", jpype.JProxy("java.lang.Runnable", inst=Obj(), convert=True))
    check("convert=True dict", jpype.JProxy("java.lang.Runnable", dict={"run": lambda: None}, convert=True))
    check("lambda", lambda: None)
    for tag, p in [("control convert=False", jpype.JProxy("java.lang.Runnable", inst=Obj())),
                   ("convert=True", jpype.JProxy("java.lang.Runnable", inst=Obj(), convert=True)),
                   ("lambda", lambda: None)]:
        lst = jpype.JClass("java.util.ArrayList")()
        attempt(tag + " from Python: add p, contains p",
                lambda: (H.put(lst, p), bool(H.has(lst, p)))[1])


def main(tmp):
    javac(tmp, os.path.join(HERE, "Holder.java"))
    rc, out = child(tmp)
    show("Python", rc, out)
    res = dict(line.split(" -> ", 1) for line in out if " -> " in line)
    control = all(v == "True" for k, v in res.items()
                  if k.startswith("control") and "from Python" not in k)
    bad = any(v != "True" for k, v in res.items()
              if not k.startswith("control") and "from Python" not in k)
    report(bad, control and bool(res))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        run_child(sys.argv[2], *sys.argv[3:])
    else:
        with tempfile.TemporaryDirectory() as tmp:
            main(tmp)
