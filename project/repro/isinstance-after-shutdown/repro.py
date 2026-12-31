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


def run_child(tmp, group):
    import jpype
    jpype.startJVM("-XX:-CreateCoredumpOnCrash")
    import jpype.imports
    import java.util
    import java.lang
    try:
        java.lang.Integer.parseInt("x")
    except jpype.JException as ex:
        e = ex
    values = {"e": e,
              "ArrayList": java.util.ArrayList(),
              "HashMap": java.util.HashMap(),
              "String": java.lang.String("a"),
              "Integer": java.lang.Integer(1),
              "null Object": jpype.JObject(None, java.lang.Object),
              "int[]": jpype.JArray(jpype.JInt)(1),
              "Python list": [],
              "Python ValueError": ValueError()}
    types = {"jpype.JException": jpype.JException,
             "jpype.JInterface": jpype.JInterface,
             "jpype.JObject": jpype.JObject,
             "java.util.List": java.util.List,
             "java.util.Collection": java.util.Collection,
             "java.util.ArrayList": java.util.ArrayList,
             "java.lang.Throwable": java.lang.Throwable,
             "java.lang.Exception": java.lang.Exception,
             "java.lang.Object": java.lang.Object,
             "java.lang.Comparable": java.lang.Comparable}
    # JException and JInterface have their own process: they can abort.
    risky = ["jpype.JException", "jpype.JInterface"]
    if group == "risky":
        types = {k: types[k] for k in risky}
        values = {"e": e}
    else:
        types = {k: v for k, v in types.items() if k not in risky}

    def table():
        res = {}
        for tn, t in types.items():
            for vn, v in values.items():
                for label, fn in [("isinstance(%s, %s)", lambda: isinstance(v, t)),
                                  ("issubclass(type(%s), %s)", lambda: issubclass(type(v), t))]:
                    try:
                        res[label % (vn, tn)] = repr(fn())
                    except BaseException as ex:
                        res[label % (vn, tn)] = "raised " + type(ex).__name__
        return res

    before = table()
    jpype.shutdownJVM()
    print("JVM shut down")
    after = table()
    print("checked %d" % len(before))
    if group == "other":
        print("control %s %s" % (after["isinstance(e, java.lang.Exception)"],
                                 after["isinstance(ArrayList, java.util.ArrayList)"]))
    for k in before:
        if before[k] != after[k]:
            print("changed: %s: %s before, %s after" % (k, before[k], after[k]))


def main(tmp):
    rc, out = child(tmp, "other")
    show("Python", rc, out)
    control = rc == 0 and "control True True" in out
    rc2, out2 = child(tmp, "risky")
    show("Python, JException and JInterface", rc2, out2)
    changed = any(l.startswith("changed:") for l in out + out2)
    crashed = rc2 != 0 and "JVM shut down" in out2
    report(changed or crashed, control)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        run_child(sys.argv[2], *sys.argv[3:])
    else:
        with tempfile.TemporaryDirectory() as tmp:
            main(tmp)
