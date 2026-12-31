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


def run_child(tmp, what, name=None, cast=None):
    import operator
    import jpype
    import jpype.imports
    jpype.startJVM("-XX:-CreateCoredumpOnCrash")
    from java.lang import Integer, Double, Character
    classes = {"Integer": Integer, "Double": Double, "Character": Character}
    if what == "cast":
        # One process for each cast, as a cast can crash.
        fn = {"JChar": jpype.JChar, "JInt": jpype.JInt, "int": int}[cast]
        null = jpype.JObject(None, classes[name])
        attempt("%s %s(null)" % (name, cast), lambda: fn(null))
        return
    ops = [("==", operator.eq), ("!=", operator.ne), ("<", operator.lt), (">", operator.gt)]
    for name, cls in classes.items():
        null = jpype.JObject(None, cls)
        other = jpype.JObject(None, cls)
        zero = cls("\0") if name == "Character" else cls(0)
        for op, f in ops:
            attempt("%s null %s 0" % (name, op), lambda: f(null, 0))
            attempt("%s 0 %s null" % (name, op), lambda: f(0, null))
            attempt("%s null %s boxed0" % (name, op), lambda: f(null, zero))
            attempt("%s boxed0 %s null" % (name, op), lambda: f(zero, null))
            attempt("%s null %s null2" % (name, op), lambda: f(null, other))
            attempt("%s control boxed0 %s 0" % (name, op), lambda: f(zero, 0))
        attempt("%s null == None" % name, lambda: null == None)
        attempt("%s control JInt(boxed0)" % name, lambda: jpype.JInt(zero))


def main(tmp):
    java = os.path.join(os.environ["JAVA_HOME"], "bin", "java")
    src = os.path.join(HERE, "Null.java")
    p = subprocess.run([java, src], capture_output=True, text=True, timeout=60)
    show("Java", p.returncode, (p.stdout + p.stderr).splitlines())
    rc, out = child(tmp, "compare")
    show("Python, comparisons", rc, out)
    res = dict(line.split(" -> ", 1) for line in out if " -> " in line)
    for name in ["Integer", "Double", "Character"]:
        for cast in ["JChar", "JInt", "int"]:
            key = "%s %s(null)" % (name, cast)
            rc, out = child(tmp, "cast", name, cast)
            lines = [l for l in out if l.startswith(key + " -> ")]
            res[key] = lines[0].split(" -> ", 1)[1] if lines else "CRASH exit=%s" % rc
            print("%s -> %s" % (key, res[key]))
    control = (p.returncode == 0 and "NullPointerException" in p.stdout
               and res.get("Integer control boxed0 == 0") == "True"
               and res.get("Integer control boxed0 < 0") == "False")
    bad = []
    for name in ["Integer", "Double", "Character"]:
        for op in ["==", "!=", "<", ">"]:
            for a, b in [("0", "null"), ("boxed0", "null")]:
                mirror = {"<": ">", ">": "<"}.get(op, op)
                x = res["%s %s %s %s" % (name, b, mirror, a)]
                y = res["%s %s %s %s" % (name, a, op, b)]
                if x.split(":")[0] != y.split(":")[0]:
                    bad.append("order: %s null %s %s is %s, mirrored %s" % (name, mirror, a, x, y))
        for k in ["JChar(null)", "JInt(null)", "int(null)"]:
            v = res["%s %s" % (name, k)]
            if not v.startswith("raised"):
                bad.append("no error: %s %s -> %s" % (name, k, v))
        for op in ["<", ">"]:
            for b in ["0", "boxed0", "null2"]:
                v = res["%s null %s %s" % (name, op, b)]
                if not v.startswith("raised"):
                    bad.append("no error: %s null %s %s -> %s" % (name, op, b, v))
    for line in bad:
        print(line)
    report(bool(bad), control)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        run_child(sys.argv[2], *sys.argv[3:])
    else:
        with tempfile.TemporaryDirectory() as tmp:
            main(tmp)
