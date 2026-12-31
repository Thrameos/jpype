import glob
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def build(tmp):
    javac = os.path.join(os.environ["JAVA_HOME"], "bin", "javac")
    src = glob.glob(os.path.join(HERE, "*.java"))
    subprocess.run([javac, "-d", tmp] + src, check=True)


def child(tmp, *args, timeout=60):
    """Run one case in its own process.  Returns (exit status, output lines)."""
    cmd = [sys.executable, os.path.abspath(__file__), "--child", tmp] + list(args)
    try:
        p = subprocess.run(cmd, cwd=tmp, timeout=timeout, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return "HANG", []
    return p.returncode, p.stdout.splitlines()


def report(reproduced, control_ok):
    if not control_ok:
        print("NOT REPRODUCED (the control failed, so nothing is shown)")
        sys.exit(0)
    print("REPRODUCED" if reproduced else "NOT REPRODUCED")
    sys.exit(1 if reproduced else 0)


from concurrent.futures import ThreadPoolExecutor


def with_(obj):
    with obj:
        pass


def new(cls, *items):
    obj = cls()
    for item in items:
        obj.put(*item) if isinstance(item, tuple) else obj.add(item)
    return obj


# name: (make the object, the operation on it)
OPS = {
    "obj.ping()": ("Obj", lambda o: o.ping()),
    "str(obj)": ("Obj", str),
    "repr(obj)": ("Obj", repr),
    "hash(obj)": ("Obj", hash),
    "obj == obj": ("Obj", lambda o: o == o),
    "obj != obj": ("Obj", lambda o: o != o),
    "obj == 'x'": ("Obj", lambda o: o == "x"),
    "obj < obj": ("Obj", lambda o: o < o),
    "'%s' % obj": ("Obj", lambda o: "%s" % o),
    "f'{obj}'": ("Obj", lambda o: f"{o}"),
    "{obj: 1}": ("Obj", lambda o: {o: 1}),
    "len(list)": ("Lst", len),
    "bool(list)": ("Lst", bool),
    "list[0]": ("Lst", lambda o: o[0]),
    "1 in list": ("Lst", lambda o: 1 in o),
    "list(list)": ("Lst", list),
    "map['a']": ("Mp", lambda o: o["a"]),
    "'a' in map": ("Mp", lambda o: "a" in o),
    "len(map)": ("Mp", len),
    "number == 3": ("Num", lambda o: o == 3),
    "hash(number)": ("Num", hash),
    "str(exception)": ("Err", str),
    "with closeable:": ("Res", with_),
    # A class that no code has used yet: looked up and used under the lock
    "first field read": ("FieldGet", lambda c: c().VALUE),
    "first field write": ("FieldSet", lambda c: setattr(c(), "VALUE", 2)),
    "first static call": ("StaticCall", lambda c: c().call()),
    "first construction": ("Constructor", lambda c: c()()),
}


def run_child(tmp, name, mode):
    import jpype
    jpype.startJVM(classpath=[tmp])
    Source = jpype.JClass("Source")
    kind, op = OPS[name]
    if kind in ("Obj", "Lst", "Mp", "Num", "Err", "Res"):
        cls = jpype.JClass("Source$" + kind)
        if kind == "Lst":
            target = new(cls, 1)
        elif kind == "Mp":
            target = new(cls, ("a", 1))
        elif kind == "Err":
            target = cls.make()
        else:
            target = cls()
        lock = target
    else:
        def target():
            return jpype.JClass(kind)
        lock = Source.LOCK
    ran = []
    callback = None
    if mode == "python":
        callback = jpype.JProxy("java.lang.Runnable", dict={"run": lambda: ran.append(1)})
    Source.hold(lock, callback)
    assert Source.initialized == 0      # no initializer has run yet
    op(target)
    if kind not in ("Obj", "Lst", "Mp", "Num", "Err", "Res"):
        assert Source.initialized == 1  # it ran during the operation
    print("finished", flush=True)


def main(tmp):
    def case(name):
        return (name,
                child(tmp, name, "python", timeout=20)[0],
                child(tmp, name, "none", timeout=20)[0])

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(case, OPS))
    bad = []
    control = True
    print("%-20s %-14s %s" % ("operation", "lock+callback", "lock only (control)"))
    for name, rc, plain in results:
        print("%-20s %-14s %s" % (name, rc, plain))
        control = control and plain == 0
        if rc != 0:
            bad.append(name)
    control = control and results[0][1] == 0     # obj.ping()
    print("%d of %d did not finish" % (len(bad), len(results)))
    report(bool(bad), control)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        run_child(sys.argv[2], *sys.argv[3:])
    else:
        with tempfile.TemporaryDirectory() as tmp:
            build(tmp)
            main(tmp)
