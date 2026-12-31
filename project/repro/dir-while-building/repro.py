"""dir() of a Java class while another thread uses the class for the first time.

usage: python repro.py [race|warm|plain] [rounds]

  race   one thread asks for a new class, the other asks for it and calls dir()
  warm   control: the same, but the class was used once before the threads start
  plain  no Java class: dir() of a Python class that gets attributes meanwhile

Each round uses a new class loader, so demo.Outer is a new Java class each time.
"""
import collections
import os
import random
import sys
import threading
import time
import jpype


def main(mode, rounds):
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "classes")
    sys.setswitchinterval(1e-5)
    jpype.startJVM(classpath=[])
    URLClassLoader = jpype.JClass("java.net.URLClassLoader")
    urls = [jpype.JClass("java.io.File")(out).toURI().toURL()]
    bad = calls = grew = 0
    kinds = collections.Counter()
    for _ in range(rounds):
        if mode == "plain":
            target = type("Plain", (), {"m%d" % i: i for i in range(12)})
        else:
            jc = URLClassLoader(urls).loadClass("demo.Outer")
            if mode == "warm":
                jpype.JClass(jc)
        gate = threading.Barrier(2)
        done = threading.Event()
        res = []

        def use():
            gate.wait()
            try:
                if mode == "plain":
                    for n in "ABCDEFGH":
                        setattr(target, n, 1)
                else:
                    jpype.JClass(jc)
            except BaseException as ex:
                kinds["use: " + repr(ex)] += 1
            done.set()

        # A request made too early waits for the finished class, so spread it.
        delay = 0 if mode == "plain" else random.random() * 0.003

        def look():
            gate.wait()
            end = time.perf_counter() + delay
            while time.perf_counter() < end:
                pass
            last = False
            while not last:
                last = done.is_set()
                try:
                    cls = target if mode == "plain" else jpype.JClass(jc)
                except BaseException as ex:
                    kinds["JClass: " + repr(ex)] += 1
                    continue
                try:
                    res.append(len(dir(cls)))
                except BaseException as ex:
                    res.append(ex)

        ts = [threading.Thread(target=f) for f in (use, look)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        ex = [r for r in res if isinstance(r, BaseException)]
        ok = [r for r in res if not isinstance(r, BaseException)]
        kinds.update("dir: " + repr(e) for e in ex)
        calls += len(res)
        bad += bool(ex)
        grew += len(set(ok)) > 1
    for k, n in kinds.items():
        print(n, k)
    gil = getattr(sys, "_is_gil_enabled", lambda: True)()
    print("python", sys.version.split()[0], "jpype", jpype.__version__, "gil", gil)
    print("RESULT rounds=%d rounds_raised=%d dir_calls=%d rounds_dir_grew=%d"
          % (rounds, bad, calls, grew), flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "race",
         int(sys.argv[2]) if len(sys.argv) > 2 else 200)
