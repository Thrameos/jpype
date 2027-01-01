"""An object of a class from a short-lived class loader keeps the loader for ever.

Run: python repro.py        (JAVA_HOME set)
Exit code 1: reproduced, 0: not reproduced, 2: not shown.
"""
import ctypes
import gc
import os
import subprocess
import sys
import tempfile

COUNT = 200


def child(mode, folder):
    import jpype
    from jpype import JArray, JClass
    jpype.startJVM("-Xmx256m")
    url = JClass("java.io.File")(folder).toURI().toURL()
    URL = JClass("java.net.URL")
    Loader = JClass("java.net.URLClassLoader")
    Weak = JClass("java.lang.ref.WeakReference")
    refs = []
    for _ in range(COUNT):
        loader = Loader(JArray(URL)([url]), None)
        cls = loader.loadClass("Plug")
        if mode == "instance":
            obj = cls.getDeclaredConstructor().newInstance()
            del obj
        refs.append(Weak(loader))
        loader.close()
        del cls, loader
    for _ in range(10):
        gc.collect()
        JClass("java.lang.System").gc()
        JClass("java.lang.Thread").sleep(100)
    print("RESULT", sum(r.get() is not None for r in refs))


def run(mode, folder):
    p = subprocess.run([sys.executable, os.path.abspath(__file__), mode, folder],
                       capture_output=True, text=True, timeout=120)
    got = [line[7:] for line in p.stdout.splitlines() if line.startswith("RESULT ")]
    return int(got[0]) if got else -1


def main():
    import jpype
    print("JPype", jpype.__version__)
    with tempfile.TemporaryDirectory() as tmp:
        java = os.path.join(tmp, "Plug.java")
        with open(java, "w") as f:
            f.write("public class Plug {}\n")
        out = os.path.join(tmp, "plug")
        subprocess.check_call([os.path.join(os.environ["JAVA_HOME"], "bin", "javac"),
                               "-d", out, java])
        control = run("class", out)
        print("control, only the Class object held: %d of %d loaders alive" % (control, COUNT))
        if not 0 <= control < COUNT // 10:
            print("NOT SHOWN: control failed")
            return 2
        case = run("instance", out)
        print("one instance returned to Python:     %d of %d loaders alive" % (case, COUNT))
    bad = case > COUNT // 2
    print("REPRODUCED" if bad else "NOT REPRODUCED")
    return 1 if bad else 0


if __name__ == "__main__":
    try:
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
    except (AttributeError, OSError):
        pass
    if len(sys.argv) > 1:
        child(sys.argv[1], sys.argv[2])
    else:
        sys.exit(main())
