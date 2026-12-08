import sys, meta
step = sys.argv[1]
if step == "call":
    A = meta.make_by_call("A", (object,), {})
    A.setpayload(1234); print("call: type", type(A).__name__, "payload", A.payload())
    B = meta.make_by_call("B", (A,), {})          # companion subclass, as JPype does
    print("call subclass:", B.__mro__ == (B, A, object), "payload", B.payload(), A().__class__.__name__)
elif step == "hand":
    A = meta.make_by_hand("A")
    print("hand: type", type(A).__name__, A.__mro__)
    B = meta.make_by_call("B", (A,), {})
    print("hand subclass:", B.__mro__)
