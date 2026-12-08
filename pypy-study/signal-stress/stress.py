# Throw Java exceptions in a tight loop while SIGINT arrives every ~200us.
# Every KeyboardInterrupt is caught and the loop continues.  A crash
# (fail-fast in JPJavaError::toPython) means a signal that lands while a
# Java exception is being converted kills the process.
import os, signal, subprocess, sys, time
import jpype
jpype.startJVM(interrupt=False)
Integer = jpype.JClass("java.lang.Integer")
killer = subprocess.Popen([sys.executable, "-c",
    "import os, signal, sys, time\n"
    "pid = int(sys.argv[1]); end = time.monotonic() + float(sys.argv[2])\n"
    "while time.monotonic() < end:\n"
    "    os.kill(pid, signal.SIGINT); time.sleep(0.0002)\n",
    str(os.getpid()), sys.argv[1]])
counts = [0, 0, 0]
seen = []
end = time.monotonic() + float(sys.argv[1]) + 0.5

def run():
    while time.monotonic() < end:
        try:
            Integer.parseInt("x")
        except jpype.JException:
            counts[0] += 1
        except RuntimeError as e:
            if not seen:
                seen.append(1)
                print("RUNTIMEERROR", repr(e)[:100], "context:", repr(e.__context__)[:100], "cause:", repr(e.__cause__)[:100], flush=True)
            counts[2] += 1

def outer():
    while True:
        try:
            run()
            return
        except KeyboardInterrupt:
            counts[1] += 1

while True:
    try:
        outer()
        break
    except KeyboardInterrupt:
        counts[1] += 1
killer.wait()
signal.signal(signal.SIGINT, signal.SIG_IGN)
print("survived", counts[0], "conversions,", counts[1], "interrupts,", counts[2], "RuntimeErrors")
