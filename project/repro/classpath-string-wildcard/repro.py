"""startJVM(classpath=<one string>) with several entries, '*', or '['.

Run: python repro.py        (JAVA_HOME set)
Exit code 1: reproduced, 0: not reproduced, 2: not shown.
"""
import os
import subprocess
import sys
import tempfile

NAMES = ("Alpha", "Beta")


def child(mode, classpath):
    import jpype
    if mode == "list":
        jpype.startJVM(classpath=classpath.split(os.pathsep))
    elif mode == "option":
        jpype.startJVM("-Djava.class.path=" + classpath)
    elif mode == "add":
        for entry in classpath.split(os.pathsep):
            jpype.addClassPath(entry)
        jpype.startJVM()
    else:
        jpype.startJVM(classpath=classpath)
    found = []
    for name in NAMES:
        try:
            jpype.JClass(name)
            found.append(name)
        except Exception:
            pass
    print("RESULT", ",".join(found) or "none")


def build(tmp):
    home = os.environ["JAVA_HOME"]
    for name, folders in (("Alpha", ("one", "br[1]")), ("Beta", ("two",))):
        src = os.path.join(tmp, "src_" + name)
        os.makedirs(src)
        java = os.path.join(src, name + ".java")
        with open(java, "w") as f:
            f.write("public class %s {}\n" % name)
        subprocess.check_call([os.path.join(home, "bin", "javac"), "-d", src, java])
        for folder in folders:
            out = os.path.join(tmp, folder)
            os.makedirs(out, exist_ok=True)
            subprocess.check_call([os.path.join(home, "bin", "jar"), "cf",
                                   os.path.join(out, name + ".jar"),
                                   "-C", src, name + ".class"])


def main():
    import jpype
    print("JPype", jpype.__version__)
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp)
        j = os.path.join
        sep = os.pathsep
        a = j(tmp, "one", "Alpha.jar")
        b = j(tmp, "two", "Beta.jar")
        one, two, br = j(tmp, "one", "*"), j(tmp, "two", "*"), j(tmp, "br[1]", "*")
        # (label, mode, class path, expected)
        cases = [
            ("string jar:jar", "string", a + sep + b, "Alpha,Beta"),
            ("string dir/*", "string", one, "Alpha"),
            ("string dir/*:jar", "string", one + sep + b, "Alpha,Beta"),
            ("string jar:dir/*", "string", a + sep + two, "Alpha,Beta"),
            ("string dir/*:dir/*", "string", one + sep + two, "Alpha,Beta"),
            ("string br[1]/*", "string", br, "Alpha"),
            ("list br[1]/*", "list", br, "Alpha"),
            ("string br[1]/Alpha.jar", "string", j(tmp, "br[1]", "Alpha.jar"), "Alpha"),
            ("control list dir/*:jar", "list", one + sep + b, "Alpha,Beta"),
            ("control list jar:dir/*", "list", a + sep + two, "Alpha,Beta"),
            ("control -Djava.class.path dir/*:dir/*", "option", one + sep + two, "Alpha,Beta"),
            ("control addClassPath br[1]/*", "add", br, "Alpha"),
        ]
        wrong, control_bad = [], []
        for label, mode, cp, expect in cases:
            p = subprocess.run([sys.executable, os.path.abspath(__file__), mode, cp],
                               capture_output=True, text=True, timeout=120, cwd=tmp)
            got = [l[7:] for l in p.stdout.splitlines() if l.startswith("RESULT ")]
            got = got[0] if got else "failed (exit %s)" % p.returncode
            print("%-40s expected %-11s got %s" % (label, expect, got))
            if got != expect:
                (control_bad if label.startswith("control") else wrong).append(label)
    if control_bad:
        print("NOT SHOWN: control failed", control_bad)
        return 2
    print("REPRODUCED %d case(s)" % len(wrong) if wrong else "NOT REPRODUCED")
    return 1 if wrong else 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        child(sys.argv[1], sys.argv[2])
    else:
        sys.exit(main())
