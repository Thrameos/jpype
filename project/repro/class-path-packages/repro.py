import glob
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = {}
PARTS = []


def case(fn):
    CASES[fn.__name__] = fn
    return fn


def jdk(tool):
    return os.path.join(os.environ["JAVA_HOME"], "bin", tool)


def javac(out, files=None):
    files = files or glob.glob(os.path.join(HERE, "**", "*.java"), recursive=True)
    subprocess.run([jdk("javac"), "-d", out] + files, check=True)


def child(tmp, name, *args, timeout=60):
    """Run one case in its own process and return what it printed as JSON."""
    cmd = [sys.executable, os.path.abspath(__file__), "--child", tmp, name]
    try:
        p = subprocess.run(cmd + list(args), cwd=tmp, timeout=timeout, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.TimeoutExpired:
        return {"died": "HANG"}
    for line in p.stdout.splitlines():
        if line.startswith("RESULT "):
            return json.loads(line[7:])
    return {"died": "exit %s %s" % (p.returncode, p.stderr.strip()[-300:])}


def attempt(fn):
    """'ok <value>' or 'error <type>: <first line of the message>'."""
    try:
        value = fn()
    except BaseException as ex:
        text = str(ex).strip().split("\n")[0]
        return "error %s: %s" % (type(ex).__name__, text[:120])
    return "ok %s" % (str(value)[:200],)


def part(name, reproduced, control_ok, seen):
    if not control_ok:
        word = "NOT SHOWN (the control failed)"
    else:
        word = "REPRODUCED" if reproduced else "NOT REPRODUCED"
    PARTS.append(control_ok and reproduced)
    print("%-28s %s | %s" % (name, word, seen))


def run(main):
    if sys.argv[1:2] == ["--child"]:
        result = CASES[sys.argv[3]](sys.argv[2], *sys.argv[4:])
        print("\nRESULT " + json.dumps(result))
        return
    with tempfile.TemporaryDirectory() as tmp:
        main(tmp)
    sys.exit(1 if any(PARTS) else 0)


import zipfile


def make_jar(path, classdir, top, dirs):
    """A jar holding top/b/c/X.class with directory entries only for ``dirs``."""
    with zipfile.ZipFile(path, "w") as z:
        for d in dirs:
            z.writestr(d, b"")
        z.write(os.path.join(classdir, top, "b", "c", "X.class"), top + "/b/c/X.class")


def look(jpype, top):
    import jpype.imports
    import importlib

    def chain():
        return jpype.JPackage(top).b.c.X.class_.getName()

    def imp(name):
        return lambda: importlib.import_module(name).__name__

    return {
        "JClass": attempt(lambda: jpype.JClass(top + ".b.c.X").class_.getName()),
        "import " + "top": attempt(imp(top)),
        "import top.b": attempt(imp(top + ".b")),
        "import top.b.c": attempt(imp(top + ".b.c")),
        "JPackage": attempt(chain),
    }


@case
def jar(tmp, kind, when):
    import jpype
    path = os.path.join(tmp, kind + ".jar")
    if when == "at-start":
        jpype.startJVM(classpath=[path])
    else:
        jpype.startJVM()
        jpype.addClassPath(path)
    return look(jpype, kind)


@case
def folder(tmp, name, when):
    import jpype
    path = os.path.join(tmp, "dirs", name)
    if when == "at-start":
        jpype.startJVM(classpath=[path])
    else:
        jpype.startJVM()
        jpype.addClassPath(path)
    import jpype.imports
    import importlib
    return {
        "JClass": attempt(lambda: jpype.JClass("pct.X").class_.getName()),
        "import pct": attempt(lambda: importlib.import_module("pct").__name__),
        "JPackage": attempt(lambda: jpype.JPackage("pct").X.class_.getName()),
        "dir": attempt(lambda: dir(jpype.JPackage("pct"))),
    }


def count_fds(root):
    n = 0
    for fd in os.listdir("/proc/self/fd"):
        try:
            if os.readlink("/proc/self/fd/" + fd).startswith(root):
                n += 1
        except OSError:
            pass
    return n


@case
def handles(tmp, kind):
    import shutil
    import jpype
    where = os.path.join(tmp, "fd", kind)
    if kind == "folder":
        root = path = os.path.join(where, "cp")
    else:
        root = where
        path = os.path.join(where, "cp.jar")
    jpype.startJVM(classpath=[path])
    System = jpype.JClass("java.lang.System")
    out = {}
    pkg = jpype.JPackage("many")
    dir(pkg)
    before = count_fds(root)
    for i in range(100):
        dir(pkg)
    out["100 dir()"] = count_fds(root) - before
    before = count_fds(root)
    for i in range(100):
        dir(getattr(pkg, "p%d" % i))
    out["first look at 100 sub-packages"] = count_fds(root) - before
    before = count_fds(root)
    for i in range(100):
        extra = os.path.join(tmp, "extra", kind, str(i))
        os.makedirs(extra)
        jpype.addClassPath(extra)
        dir(pkg)
    System.gc()
    out["100 x (addClassPath, dir)"] = count_fds(root) - before
    return out


@case
def location(tmp, when):
    import jpype
    path = os.path.join(tmp, "good.jar")
    if when == "at-start":
        jpype.startJVM(classpath=[path])
    else:
        jpype.startJVM()
        jpype.addClassPath(path)
    cls = jpype.JClass("good.b.c.X").class_

    def get():
        return cls.getProtectionDomain().getCodeSource().getLocation().toString().split("/")[-1]
    return {"location": attempt(get), "loader": str(cls.getClassLoader().getClass().getName())}


def main(tmp):
    classes = os.path.join(tmp, "classes")
    files = []
    for top in ("part", "none", "good"):
        d = os.path.join(tmp, "src", top, "b", "c")
        os.makedirs(d)
        files.append(os.path.join(d, "X.java"))
        with open(files[-1], "w") as f:
            f.write("package %s.b.c;\npublic class X {}\n" % top)
    javac(classes, files)
    make_jar(os.path.join(tmp, "part.jar"), classes, "part", ["part/"])
    make_jar(os.path.join(tmp, "none.jar"), classes, "none", [])
    make_jar(os.path.join(tmp, "good.jar"), classes, "good", ["good/", "good/b/", "good/b/c/"])

    # (a)
    got = {(k, w): child(tmp, "jar", k, w)
           for k in ("part", "none", "good") for w in ("added", "at-start")}
    for key, v in got.items():
        print("  jar %-4s %-8s %s" % (key[0], key[1], {a: b if b.startswith("error") else "ok" for a, b in v.items()} if "died" not in v else v))

    def bad(v):
        return [a for a, b in v.items() if not str(b).startswith("ok")]
    for when in ("added", "at-start"):
        control = not bad(got[("good", when)])
        part("a partial dirs, " + when, bool(bad(got[("part", when)])), control,
             "failing: %s" % (bad(got[("part", when)]) or "none"))
        part("a no dirs, " + when, bool(bad(got[("none", when)])), control,
             "failing: %s" % (bad(got[("none", when)]) or "none"))

    # (b)
    src = os.path.join(tmp, "pctsrc", "X.java")
    os.makedirs(os.path.dirname(src))
    with open(src, "w") as f:
        f.write("package pct;\npublic class X {}\n")
    names = ["plain", "a%41b", "50%off", "a%20b"]
    for name in names:
        javac(os.path.join(tmp, "dirs", name), [src])
    for when in ("added", "at-start"):
        res = {n: child(tmp, "folder", n, when) for n in names}
        for n, v in res.items():
            print("  folder %-8s %-8s %s" % (n, when, v))

        def ok(v):
            return "died" not in v and all(x.startswith("ok") for x in v.values()) and "'X'" in v["dir"]
        for n in names[1:]:
            part("b folder %s, %s" % (n, when), not ok(res[n]), ok(res["plain"]),
                 "failing: %s" % ([a for a, b in res[n].items() if not b.startswith("ok") or (a == "dir" and "'X'" not in b)] or res[n].get("died", "none")))

    # (c)
    for kind in ("folder", "jar"):
        base = os.path.join(tmp, "fd", kind)
        cp = os.path.join(base, "cp")
        files = []
        os.makedirs(os.path.join(tmp, "fdsrc", kind))
        for i in range(100):
            f = os.path.join(tmp, "fdsrc", kind, "C%d.java" % i)
            with open(f, "w") as out:
                out.write("package many.p%d;\npublic class C%d {}\n" % (i, i))
            files.append(f)
        javac(cp, files)
        if kind == "jar":
            subprocess.run([jdk("jar"), "cf", os.path.join(base, "cp.jar"), "-C", cp, "."], check=True)
    res = {k: child(tmp, "handles", k) for k in ("folder", "jar")}
    for k, v in res.items():
        print("  open files, %-6s %s" % (k, v))
    control = "died" not in res["jar"] and "died" not in res["folder"]
    part("c files left open (folder)", control and any(v > 10 for v in res["folder"].values()),
         control and all(v <= 10 for v in res["jar"].values()),
         "folder %s jar %s" % (res["folder"], res["jar"]))

    # (d)
    res = {w: child(tmp, "location", w) for w in ("added", "at-start")}
    for k, v in res.items():
        print("  code source %-8s %s" % (k, v))
    part("d code source, added", not res["added"].get("location", "").startswith("ok good.jar"),
         res["at-start"].get("location", "").startswith("ok good.jar"),
         "added: %s" % res["added"].get("location"))
    part("d code source, at start", not res["at-start"].get("location", "").startswith("ok good.jar"),
         True, "at start: %s" % res["at-start"].get("location"))


if __name__ == "__main__":
    run(main)
