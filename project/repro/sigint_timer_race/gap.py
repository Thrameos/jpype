import sys, threading, time
n = int(sys.argv[1]); jvm = sys.argv[2] == "jvm"
if jvm:
    import jpype; jpype.startJVM(interrupt=False)
    Thread = jpype.JClass("java.lang.Thread")
g = []
for i in range(n):
    t = threading.Timer(0.0, lambda: None)
    t0 = time.monotonic(); t.start(); g.append(time.monotonic() - t0)
    t.join()
    if jvm: Thread.sleep(20)
    else: time.sleep(0.02)
g.sort()
print("TALLY gil=%s jvm=%s n=%d >1ms=%d >5ms=%d >10ms=%d median=%.5f max=%.4f" % (sys._is_gil_enabled(), jvm, n, sum(x>0.001 for x in g), sum(x>0.005 for x in g), sum(x>0.01 for x in g), g[n//2], g[-1]))
print("RESULT OK", flush=True); import os; os._exit(0)
