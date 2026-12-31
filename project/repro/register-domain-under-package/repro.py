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


FORMS = {
    "import mypkg.jutil": "import mypkg.jutil\nr = mypkg.jutil.ArrayList",
    "from mypkg.jutil import ArrayList": "from mypkg.jutil import ArrayList\nr = ArrayList",
    "from mypkg import jutil": "from mypkg import jutil\nr = jutil.ArrayList",
    "import jutil_top": "import jutil_top\nr = jutil_top.ArrayList",
    "from jutil_top import ArrayList": "from jutil_top import ArrayList\nr = ArrayList",
    "import mypkg.plain": "import mypkg.plain\nr = mypkg.plain.VALUE",
}


@case
def form(tmp, key):
    sys.path.insert(0, tmp)
    import jpype
    import jpype.imports
    jpype.startJVM()
    jpype.imports.registerDomain("mypkg.jutil", alias="java.util")
    jpype.imports.registerDomain("jutil_top", alias="java.util")

    def go():
        scope = {}
        exec(FORMS[key], scope)
        r = scope["r"]
        return r if isinstance(r, str) else r.class_.getName()
    return attempt(go)


def main(tmp):
    os.makedirs(os.path.join(tmp, "mypkg"))
    open(os.path.join(tmp, "mypkg", "__init__.py"), "w").close()
    with open(os.path.join(tmp, "mypkg", "plain.py"), "w") as f:
        f.write("VALUE = 'plain'\n")
    got = {k: child(tmp, "form", k) for k in FORMS}
    for k, v in got.items():
        print("  %-36s %s" % (k, v))
    control = all(str(got[k]).startswith("ok") for k in FORMS if "jutil_top" in k or "plain" in k)
    failed = [k for k in FORMS if "mypkg" in k and not str(got[k]).startswith("ok")]
    part("domain under a package", bool(failed), control, "failing: %s" % (failed or "none"))


if __name__ == "__main__":
    run(main)
