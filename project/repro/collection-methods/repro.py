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


@case
def all_(tmp):
    import enum
    import jpype
    import numpy
    jpype.startJVM()
    ArrayList = jpype.JClass("java.util.ArrayList")
    HashMap = jpype.JClass("java.util.HashMap")

    class Color(enum.IntEnum):
        ONE = 1

    out = {}
    for label, v in (("int", 1), ("numpy.int64", numpy.int64(1)), ("IntEnum", Color.ONE)):
        j = ArrayList()
        j.add(1)
        j.add(1)
        p = [1, 1]
        out["count " + label] = [attempt(lambda: j.count(v)), attempt(lambda: p.count(v))]
        out["in " + label] = [attempt(lambda: v in j), attempt(lambda: v in p)]

    def extend(make, how, arg):
        x = make()
        x.add(0) if hasattr(x, "add") else x.append(0)
        if how == "extend":
            x.extend(arg())
        else:
            x += arg()
        return [int(i) for i in x]

    args = {"generator": lambda: (i for i in (1, 2)), "dict": lambda: {1: "a", 2: "b"},
            "list": lambda: [1, 2]}
    for how in ("extend", "+="):
        for label, arg in args.items():
            out["%s %s" % (how, label)] = [attempt(lambda: extend(ArrayList, how, arg)),
                                           attempt(lambda: extend(list, how, arg))]
    m = HashMap()
    for label, key in (("str", "x"), ("2-tuple", (1, 2)), ("1-tuple", (1,)), ("empty tuple", ())):
        out["map missing " + label] = [attempt(lambda: m[key]), attempt(lambda: {}[key])]
    return out


def main(tmp):
    got = child(tmp, "all_")
    if "died" in got:
        print(got)
        return
    for k, (j, p) in got.items():
        print("  %-22s java: %-60s python: %s" % (k, j, p))

    def group(title, keys, control_key, same=lambda j, p: j == p):
        bad = [k for k in keys if not same(*got[k])]
        part(title, bool(bad), same(*got[control_key]), "differing: %s" % (bad or "none"))

    for label in ("numpy.int64", "IntEnum"):
        group("count " + label, ["count " + label], "count int")
    for how in ("extend", "+="):
        for label in ("generator", "dict"):
            group("%s %s" % (how, label), ["%s %s" % (how, label)], how + " list")

    def same_error(j, p):
        return j.split(":")[0] == p.split(":")[0]
    for label in ("2-tuple", "1-tuple", "empty tuple"):
        group("map missing " + label, ["map missing " + label], "map missing str", same_error)


if __name__ == "__main__":
    run(main)
