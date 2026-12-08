import sys, seqcheck
n = sys.implementation.name
class Plain:
    def __getitem__(self, i):
        return i
    def __len__(self):
        return 3
class ListSub(list):
    pass
print(n, "plain class with __getitem__/__len__:", seqcheck.check(Plain()))
print(n, "list subclass:                       ", seqcheck.check(ListSub()))
print(n, "list / tuple / str / dict:           ", [seqcheck.check(x) for x in ([], (), "", {})])
