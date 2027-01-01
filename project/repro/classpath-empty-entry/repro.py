"""An empty class path entry is dropped from a list and from -Djava.class.path.

Run: python repro.py        (JAVA_HOME set)
Exit code 1: reproduced, 0: not reproduced, 2: not shown.
"""
import ctypes
import os
import subprocess
import sys
import tempfile


def child(mode, jar):
    import jpype
    if mode == "list":
        jpype.startJVM(classpath=[jar, ""])
    elif mode == "option":
        jpype.startJVM("-Djava.class.path=" + jar + os.pathsep)
    elif mode == "string":
        jpype.startJVM(classpath=jar + os.pathsep)
    else:
        os.environ["CLASSPATH"] = jar + os.pathsep
        jpype.startJVM()
    try:
        jpype.JClass("Here")
        print("RESULT found")
    except Exception:
        print("RESULT missing")


def run(cmd, cwd):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=120, cwd=cwd)
    got = [line[7:] for line in p.stdout.splitlines() if line.startswith("RESULT ")]
    return got[0] if got else "failed (exit %s)" % p.returncode


def main():
    import jpype
    print("JPype", jpype.__version__)
    home = os.environ["JAVA_HOME"]
    me = os.path.abspath(__file__)
    with tempfile.TemporaryDirectory() as tmp:
        cwd = os.path.join(tmp, "cwd")
        src = os.path.join(tmp, "src")
        os.makedirs(cwd)
        os.makedirs(src)
        for name, body in (("Here", "public class Here {}"), ("Find",
                "public class Find { public static void main(String[] a) {"
                " try { Class.forName(\"Here\"); System.out.println(\"RESULT found\"); }"
                " catch (ClassNotFoundException e) { System.out.println(\"RESULT missing\"); } } }")):
            with open(os.path.join(src, name + ".java"), "w") as f:
                f.write(body)
        subprocess.check_call([os.path.join(home, "bin", "javac"), "-d", cwd,
                               os.path.join(src, "Here.java")])
        subprocess.check_call([os.path.join(home, "bin", "javac"), "-d", src,
                               os.path.join(src, "Find.java")])
        jar = os.path.join(tmp, "find.jar")
        subprocess.check_call([os.path.join(home, "bin", "jar"), "cf", jar,
                               "-C", src, "Find.class"])
        want = run([os.path.join(home, "bin", "java"), "-cp", jar + os.pathsep, "Find"], cwd)
        control = run([sys.executable, me, "env", jar], cwd)
        print("java -cp 'find.jar:'          ", want)
        print("control CLASSPATH='find.jar:' ", control)
        if want != "found" or control != "found":
            print("NOT SHOWN: control failed")
            return 2
        print("control classpath='find.jar:' ", run([sys.executable, me, "string", jar], cwd))
        bad = []
        for label, mode in (("A classpath=['find.jar', '']", "list"),
                            ("B -Djava.class.path=find.jar:", "option")):
            got = run([sys.executable, me, mode, jar], cwd)
            bad.append(got == "missing")
            print("%-31s %s: %s" % (label, got, "REPRODUCED" if bad[-1] else "NOT REPRODUCED"))
    return 1 if any(bad) else 0


if __name__ == "__main__":
    try:
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
    except (AttributeError, OSError):
        pass
    if len(sys.argv) > 1:
        child(sys.argv[1], sys.argv[2])
    else:
        sys.exit(main())
