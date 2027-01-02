import os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))


def run(arg):
    env = dict(os.environ, LC_ALL="C")
    p = subprocess.run([sys.executable, os.path.join(here, "repro_case.py"), arg], env=env,
                       capture_output=True, text=True, timeout=60)
    print(p.stdout.strip())
    return p.stdout


ok = "missing 0 of 12" in run("good")
bad = run("bad")
found = ok and "missing 0 of 12" not in bad
print("REPRODUCED" if found else "NOT REPRODUCED" if ok else "NOT SHOWN (the control failed)")
sys.exit(1 if found else 0)
