import os, subprocess, sys, tempfile, zipfile
here = os.path.dirname(os.path.abspath(__file__))

with tempfile.TemporaryDirectory() as tmp:
    javac = os.path.join(os.environ["JAVA_HOME"], "bin", "javac")
    names = ["Plain", "\u00c9tude"]
    for i, name in enumerate(names):
        with open(os.path.join(tmp, "s%d.java" % i), "w", encoding="utf-8") as f:
            f.write("class %s {}\n" % name)
    subprocess.run([javac, "-encoding", "utf-8", "-d", tmp] +
                   [os.path.join(tmp, "s%d.java" % i) for i in range(2)], check=True)
    jar = os.path.join(tmp, "x.jar")
    with zipfile.ZipFile(jar, "w") as z:
        for name in names:
            z.write(os.path.join(tmp, name + ".class"), name + ".class")
    p = subprocess.run([sys.executable, os.path.join(here, "case.py"), jar], capture_output=True, text=True,
                       env=dict(os.environ, LC_ALL="C"), timeout=60)
    print(p.stdout.strip())
    lines = p.stdout.splitlines()
    ok = bool(lines) and "Plain.f" in lines[0]
    found = ok and len(lines) > 1 and lines[1].endswith("None")
    print("REPRODUCED" if found else "NOT REPRODUCED" if ok else "NOT SHOWN (the control failed)")
    sys.exit(1 if found else 0)
