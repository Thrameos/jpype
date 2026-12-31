"""Two threads ask for one Java class for the first time.

usage: python repro.py [race|warm] [rounds]

  race  both threads ask at about the same time
  warm  control: the second thread asks when the first one has its class

Each round uses a new class loader, so demo.Outer is a new Java class each time.
"""
import os
import random
import sys
import threading
import time
import jpype

NAMES = "ABCDEFGH"


def main(mode, rounds):
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "classes")
    sys.setswitchinterval(1e-5)
    jpype.startJVM(classpath=[])
    URLClassLoader = jpype.JClass("java.net.URLClassLoader")
    urls = [jpype.JClass("java.io.File")(out).toURI().toURL()]
    rnd = random.Random()
    seen = errors = other = 0
    example = None
    for _ in range(rounds):
        jc = URLClassLoader(urls).loadClass("demo.Outer")
        gate = threading.Barrier(2)
        got = [None, None]
        first_done = threading.Event()
        # Creating the class takes a few milliseconds; spread the second
        # request over it.
        delay = rnd.random() * 0.003

        def ask(i):
            try:
                gate.wait()
                if i == 1:
                    if mode == "warm":
                        first_done.wait()
                    end = time.perf_counter() + delay
                    while time.perf_counter() < end:
                        pass
                cls = jpype.JClass(jc)
                missing = [n for n in NAMES if n not in cls.__dict__]
                got[i] = (cls, missing)
            except BaseException as ex:
                got[i] = ex
            if i == 0:
                first_done.set()

        ts = [threading.Thread(target=ask, args=(i,)) for i in (0, 1)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        if any(isinstance(g, BaseException) for g in got):
            errors += 1
            print("error:", got)
            continue
        if got[0][0] is not got[1][0]:
            other += 1
        for cls, missing in got:
            if missing:
                later = [n for n in missing if n not in cls.__dict__]
                seen += 1
                example = example or (missing, later)
    if example:
        print("example: missing when returned %s, still missing after both threads ended %s" % example)
    gil = getattr(sys, "_is_gil_enabled", lambda: True)()
    print("python", sys.version.split()[0], "jpype", jpype.__version__, "gil", gil)
    print("RESULT rounds=%d incomplete=%d errors=%d two_wrappers=%d"
          % (rounds, seen, errors, other), flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "race",
         int(sys.argv[2]) if len(sys.argv) > 2 else 200)
