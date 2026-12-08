# Each type's C slot calls the base type's slot function, e.g.
# PyLong_Type.tp_repr(self), as JPype's do.  JPype's Java classes are Python
# subclasses of those types, so both the C type and a Python subclass of it
# are tried.
import sys
import redispatch

sys.setrecursionlimit(200)


class Int(redispatch.Int):
    pass


class Float(redispatch.Float):
    pass


class Str(redispatch.Str):
    pass


class Obj(redispatch.Obj):
    x = 1


for where, I, F, S, O in [("C type", redispatch.Int, redispatch.Float,
                           redispatch.Str, redispatch.Obj),
                          ("Python subclass", Int, Float, Str, Obj)]:
    O.x = 1
    for label, call in [("int tp_repr", lambda: repr(I(5))),
                        ("int tp_str", lambda: str(I(5))),
                        ("int tp_hash", lambda: hash(I(5))),
                        ("int nb_int", lambda: int(I(5))),
                        ("int nb_index", lambda: list(range(9))[I(5)]),
                        ("float tp_repr", lambda: repr(F(1.5))),
                        ("str tp_repr", lambda: repr(S("a"))),
                        ("object tp_getattro", lambda: O().x)]:
        try:
            result = call()
        except RecursionError:
            result = "RecursionError"
        except Exception as ex:
            result = "%s: %s" % (type(ex).__name__, ex)
        print("%-15s %-18s -> %s" % (where, label, result))
