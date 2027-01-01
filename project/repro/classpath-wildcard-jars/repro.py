"""A class path wildcard finds other jars than the java command does.

Run: python repro.py        (JAVA_HOME set)
Exit code 1: reproduced, 0: not reproduced, 2: not shown.
Linux and macOS: on Windows the file system ignores case.
"""
import ctypes
import os
import subprocess
import sys
import tempfile

CLASSES = ("Low", "Upper", "Hidden", "One", "Bracket")


def child(mode, entry):
    import jpype
    if mode == "add":
        jpype.addClassPath(entry)
        jpype.startJVM()
    else:
        jpype.startJVM(classpath=[entry])
    found = []
    for name in CLASSES:
        try:
            jpype.JClass(name)
            found.append(name)
        except Exception:
            pass
    print("RESULT", " ".join(sorted(found)) or "none")


def build(tmp):
    home = os.environ["JAVA_HOME"]
    src = os.path.join(tmp, "src")
    os.makedirs(src)
    for name in CLASSES + ("Find",):
        body = "public class %s {}\n" % name
        if name == "Find":
            body = ("public class Find { public static void main(String[] a) {"
                    " StringBuilder s = new StringBuilder(\"RESULT\");"
                    " for (String n : a) try { Class.forName(n); s.append(' ').append(n); }"
                    " catch (ClassNotFoundException e) {}"
                    " System.out.println(s.length() == 6 ? \"RESULT none\" : s.toString()); } }\n")
        with open(os.path.join(src, name + ".java"), "w") as f:
            f.write(body)
    subprocess.check_call([os.path.join(home, "bin", "javac"), "-d", src] +
                          [os.path.join(src, n + ".java") for n in CLASSES + ("Find",)])
    for folder, jar, name in (("lib", "low.jar", "Low"), ("lib", "upper.JAR", "Upper"),
                              ("lib", ".hidden.jar", "Hidden"),
                              ("pat", "x1.jar", "One"), ("pat", "x[1]a.jar", "Bracket")):
        os.makedirs(os.path.join(tmp, folder), exist_ok=True)
        subprocess.check_call([os.path.join(home, "bin", "jar"), "cf",
                               os.path.join(tmp, folder, jar), "-C", src, name + ".class"])


def run(cmd, cwd):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=120, cwd=cwd)
    got = [line[7:] for line in p.stdout.splitlines() if line.startswith("RESULT ")]
    return " ".join(sorted(got[0].split())) if got else "failed (exit %s)" % p.returncode


def main():
    import jpype
    print("JPype", jpype.__version__)
    java = os.path.join(os.environ["JAVA_HOME"], "bin", "java")
    me = os.path.abspath(__file__)
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp)
        lib = os.path.join(tmp, "lib", "*")
        pat = os.path.join(tmp, "pat", "x[1]*")
        src = os.path.join(tmp, "src")

        def javacp(entry):
            return run([java, "-cp", src + os.pathsep + entry, "Find",
                        "Low", "Upper", "Hidden"] if entry == lib else
                       [java, "-cp", os.path.join(src, "nothing") + os.pathsep + entry +
                        os.pathsep + src, "Find"], tmp)

        # control: a lower case, visible jar is found
        control = run([sys.executable, me, "list", lib], tmp)
        print("control classpath=[lib/*]:", control)
        if "Low" not in control.split():
            print("NOT SHOWN: control failed")
            return 2
        want = javacp(lib)
        print("java -cp lib/*         :", want)
        for label, mode, part in (("A .JAR, classpath=", "list", "Upper"),
                                  ("B .JAR, addClassPath", "add", "Upper"),
                                  ("C hidden jar, classpath=", "list", "Hidden"),
                                  ("D hidden jar, addClassPath", "add", "Hidden")):
            got = run([sys.executable, me, mode, lib], tmp)
            wrong = part in want.split() and part not in got.split()
            print("%-28s java finds %s, JPype got '%s': %s" % (
                label, part, got, "REPRODUCED" if wrong else "NOT REPRODUCED"))
            bad.append(wrong)
        # java takes only an entry that is "*" or ends with "/*" as a wildcard
        got = run([sys.executable, me, "list", pat], tmp)
        wrong = "One" in got.split() and "Bracket" not in got.split()
        print("E pat/x[1]*  (java: a literal name, no jar) JPype got '%s': %s" % (
            got, "REPRODUCED (read as a pattern)" if wrong else "NOT REPRODUCED"))
        bad.append(wrong)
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
