# A metaclass with a non-C3 mro, shaped like Java's List/AbstractList/ArrayList.
def java_mro(cls):
    bases = [cls]; i = 0
    while i < len(bases):
        for b in bases[i].__bases__:
            if not any(x is b for x in bases): bases.append(b)
        i += 1
    out = []
    while bases:
        front = bases.pop(0)
        for other in bases:
            if any(front is x for x in other.__bases__):
                bases.append(front); front = None; break
        if front is not None:
            out.append(front)
            nxt = front.__base__
            if nxt is not None:
                bases = [x for x in bases if x is not nxt]; bases.insert(0, nxt)
    return tuple(out)
class Meta(type):
    mro = java_mro
class JObject(metaclass=Meta): pass
class Object(JObject): pass
class Iterable(JObject): pass
class Collection(Iterable, JObject): pass
class List(Collection, JObject): pass
class AbstractCollection(Collection, Object): pass
class AbstractList(List, AbstractCollection): pass
print("AbstractList", [c.__name__ for c in AbstractList.__mro__])
try:
    class RandomAccess(JObject): pass
    class ArrayList(List, RandomAccess, AbstractList): pass
    print("ArrayList", [c.__name__ for c in ArrayList.__mro__])
except TypeError as e:
    print("ArrayList TypeError:", e)
