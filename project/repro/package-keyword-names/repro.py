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


def write(tmp, pkg, cls):
    d = os.path.join(tmp, "src", *pkg.split("."))
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, cls + ".java")
    with open(path, "w") as f:
        f.write("package %s;\npublic class %s {}\n" % (pkg, cls))
    return path


STATEMENTS = {
    "import com.foo.class_.Thing": "import com.foo.class_.Thing\nr = com.foo.class_.Thing",
    "import com.foo.class_": "import com.foo.class_\nr = com.foo.class_.Thing",
    "from com.foo.class_ import Thing": "from com.foo.class_ import Thing\nr = Thing",
    "JPackage com.foo.class_.Thing": "r = jpype.JPackage('com').foo.class_.Thing.class_",
    "JClass com.foo.class_.Thing": "r = jpype.JClass('com.foo.class_.Thing')",
    "import com.foo.klass.Thing": "import com.foo.klass.Thing\nr = com.foo.klass.Thing",
    "from com.foo.klass import Thing": "from com.foo.klass import Thing\nr = Thing",
    "JPackage com.foo.klass.Thing": "r = jpype.JPackage('com').foo.klass.Thing.class_",
    "JClass com.foo.klass.Thing": "r = jpype.JClass('com.foo.klass.Thing')",
    "import org.x.in_.Foo": "import org.x.in_.Foo\nr = org.x.in_.Foo",
    "import org.x.in_": "import org.x.in_\nr = org.x.in_.Foo",
    "from org.x.in_ import Foo": "from org.x.in_ import Foo\nr = Foo",
    "JPackage org.x.in_.Foo": "r = jpype.JPackage('org').x.in_.Foo.class_",
    "JClass org.x.in.Foo": "r = jpype.JClass('org.x.in.Foo')",
    "import org.x.out.Foo": "import org.x.out.Foo\nr = org.x.out.Foo",
    "from org.x.out import Foo": "from org.x.out import Foo\nr = Foo",
}


@case
def statement(tmp, key):
    import jpype
    import jpype.imports
    jpype.startJVM(classpath=[os.path.join(tmp, "classes")])

    def go():
        scope = {"jpype": jpype}
        exec(STATEMENTS[key], scope)
        r = scope["r"]
        if isinstance(r, jpype.JPackage):
            raise TypeError("got a package, not a class")
        return r.class_.getName() if hasattr(r, "class_") else r.getName()
    return attempt(go)


def main(tmp):
    files = [write(tmp, "com.foo.class_", "Thing"), write(tmp, "com.foo.klass", "Thing"),
             write(tmp, "org.x.in", "Foo"), write(tmp, "org.x.out", "Foo")]
    javac(os.path.join(tmp, "classes"), files)
    got = {k: child(tmp, "statement", k) for k in STATEMENTS}
    for k, v in got.items():
        print("  %-34s %s" % (k, v))
    ok = {k: str(v).startswith("ok") for k, v in got.items()}
    a = [k for k in STATEMENTS if "class_" in k]
    b = [k for k in STATEMENTS if "org.x.in" in k]
    for title, keys in (("class_ package", a), ("keyword package in_", b)):
        control = all(v for k, v in ok.items() if "klass" in k or "org.x.out" in k)
        failed = [k for k in keys if not ok[k]]
        part(title, bool(failed), control, "failing: %s" % (failed or "none"))


if __name__ == "__main__":
    run(main)
