"""usage: runchild.py N conc load tag script trials args...   runs N batches of `conc` concurrent children"""
import os, subprocess, sys, time, collections, re
N, C, LOAD, tag, script, trials = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5], sys.argv[6]
args = sys.argv[7:]
py = sys.executable
d = os.path.dirname(os.path.abspath(__file__)) + os.sep
burn = [subprocess.Popen([py, "-c", "while True: pass"]) for _ in range(LOAD)]
res = collections.Counter(); lines = []; nchild = 0
t0 = time.time()
try:
    for n in range(N):
        ps = [subprocess.Popen([py, d + script, trials] + args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for _ in range(C)]
        for p in ps:
            try:
                out = p.communicate(timeout=300)[0].decode("utf-8", "replace")
            except subprocess.TimeoutExpired:
                p.kill(); out = p.communicate()[0].decode("utf-8", "replace") + "\nRESULT TIMEOUT"
            nchild += 1
            m = re.findall(r"RESULT[^\n]*", out)
            r = m[-1] if m else "NORESULT rc=%s" % p.returncode
            r = re.sub(r"trial \d+", "trial N", r); r = re.sub(r"RESULT \d+ ", "RESULT ", r)
            res[r] += 1
            for l in out.splitlines():
                if l.startswith(("TRIAL", "TALLY")) or (not m): lines.append(l)
            if "OK" not in r: lines.append("  FAIL: " + (m[-1] if m else out[-600:]))
finally:
    for b in burn:
        b.kill(); b.wait()
open(os.path.join(os.environ.get("TMPDIR", "/tmp"), "sigint_race_%s.log" % tag), "w").write("\n".join(lines))
print("%s: children=%d conc=%d load=%d GIL=%s args=%s elapsed=%.0fs" % (tag, nchild, C, LOAD, os.environ.get("PYTHON_GIL", "-"), [trials] + args, time.time() - t0))
for k, v in res.items(): print("   %4d  %s" % (v, k))
