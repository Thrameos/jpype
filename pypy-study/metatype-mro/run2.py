import sys, meta
if sys.argv[1] == "pymro":
    # A Python mro, as the JPype workaround does.
    meta.Meta.mro = lambda cls: type.mro(cls)
A = meta.make_by_call("A", (object,), {})
print(sys.argv[1], "ok:", A.__mro__, A.payload())
