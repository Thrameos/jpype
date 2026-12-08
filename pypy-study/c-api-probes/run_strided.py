# Copies of a strided buffer exported from C: the items are 0, 2 and 4.
import struct
import strided

m = memoryview(strided.Strided())
print("tolist   ", m.tolist())
print("tobytes  ", struct.unpack("3i", m.tobytes()))
print("bytes(m) ", struct.unpack("3i", bytes(m)))
