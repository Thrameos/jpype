import sys, checksig
n = sys.implementation.name
try:
    rc, pending = checksig.interrupt_then_check()
    print(n, "PyErr_CheckSignals() right after _thread.interrupt_main():", rc, "pending:", pending)
    for i in range(1000):
        pass
    print(n, "no KeyboardInterrupt afterwards either")
except KeyboardInterrupt:
    print(n, "KeyboardInterrupt raised later, at a bytecode boundary")
