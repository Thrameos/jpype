# Which slot pointers of the built-in types are NULL.
import slots

for tp, slot, present in slots.probe():
    print(tp, slot, "set" if present else "NULL")
