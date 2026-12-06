/*
 *  Licensed under the Apache License, Version 2.0 (the "License"); you may not
 *  use this file except in compliance with the License. You may obtain a copy of
 *  the License at
 *
 *  http://www.apache.org/licenses/LICENSE-2.0
 *
 *  Unless required by applicable law or agreed to in writing, software
 *  distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
 *  WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
 *  License for the specific language governing permissions and limitations under
 *  the License.
 *
 *  See NOTICE file for details.
 */
package python.lang;

import java.util.Iterator;
import static org.testng.Assert.*;
import org.testng.annotations.Test;

/**
 * Exercises {@code PySequence}'s own default methods (contains, get(int),
 * get(PySubscript), get(PySubscript...), isEmpty, iterator, size), which
 * JPype's own concrete sequence types (PyList, PyTuple, ...) all shadow with
 * their own overrides - so a custom Python object cast via the structural
 * probe is the only way to reach them.
 */
public class PySequenceNGTest extends PyTestHarness
{

  private PySequence<?> customSequence(String pyItems)
  {
    context.exec(
            "import _jpype, jpype, collections.abc\n"
            + "class MySeq:\n"
            + "    def __init__(self, items): self._items = list(items)\n"
            + "    def __getitem__(self, i):\n"
            + "        if isinstance(i, tuple) and len(i) == 1: i = i[0]\n"
            + "        return self._items[i]\n"
            + "    def __len__(self): return len(self._items)\n"
            + "collections.abc.Sequence.register(MySeq)\n"
            + "_pi_seq = _jpype.pyobject(jpype.JClass('python.lang.PySequence'), MySeq(" + pyItems + "))\n"
    );
    return (PySequence<?>) context.eval("_pi_seq");
  }

  @Test
  public void testRemoveObjectRemovesValueNotIndex()
  {
    // List.remove(Object) removes by value even for an Integer;
    // remove(int) removes by index.
    for (String make : new String[]
    {
      "__import__('array').array('i', [5, 6, 7, 8, 9, 10, 11])",
      "__import__('collections').UserList([5, 6, 7, 8, 9, 10, 11])"
    })
    {
      @SuppressWarnings("unchecked")
      java.util.List<Object> seq = (java.util.List<Object>) context.eval(make);
      assertTrue(seq.remove((Object) Integer.valueOf(5)), make);
      assertEquals(seq.toString().replaceAll(".*\\[|\\].*", ""), "6, 7, 8, 9, 10, 11", make);
      assertFalse(seq.remove((Object) Integer.valueOf(99)), make);
      assertEquals(seq.indexOf(Integer.valueOf(9)), 3, make);
      assertEquals(seq.indexOf(Integer.valueOf(99)), -1, make);
      assertEquals(seq.remove(0).toString(), "6", make);
      assertEquals(seq.toString().replaceAll(".*\\[|\\].*", ""), "7, 8, 9, 10, 11", make);
    }
  }

  @Test
  public void testIndexesFollowListContract()
  {
    // java.util.List: no counting from the end, no clamping, and
    // IndexOutOfBoundsException when out of range.
    for (String make : new String[]
    {
      "[5, 6, 7]", "(5, 6, 7)", "bytearray(b'abc')", "b'abc'",
      "__import__('array').array('i', [5, 6, 7])",
      "__import__('collections').UserList([5, 6, 7])"
    })
    {
      @SuppressWarnings("unchecked")
      java.util.List<Object> seq = (java.util.List<Object>) context.eval(make);
      assertThrows(make, IndexOutOfBoundsException.class, () -> seq.get(-1));
      assertThrows(make, IndexOutOfBoundsException.class, () -> seq.get(3));
      boolean mutable = !make.startsWith("(") && !make.startsWith("b'");
      if (!mutable)
        continue;
      Object value = seq.get(0);
      assertThrows(make, IndexOutOfBoundsException.class, () -> seq.set(-1, value));
      assertThrows(make, IndexOutOfBoundsException.class, () -> seq.set(3, value));
      assertThrows(make, IndexOutOfBoundsException.class, () -> seq.remove(-1));
      assertThrows(make, IndexOutOfBoundsException.class, () -> seq.remove(3));
      assertEquals(seq.size(), 3, make);
    }
    PyList list = (PyList) context.eval("[5, 6, 7]");
    PyObject seven = list.get(2);
    assertThrows(IndexOutOfBoundsException.class, () -> list.add(-1, seven));
    assertThrows(IndexOutOfBoundsException.class, () -> list.add(4, seven));
    assertThrows(IndexOutOfBoundsException.class, () -> list.addAll(4, java.util.Arrays.asList(seven)));
    assertThrows(IndexOutOfBoundsException.class, () -> list.setAny(3, (Object) Integer.valueOf(1)));
    list.add(3, seven);
    assertEquals(list.toString(), "[5, 6, 7, 7]");
  }

  @Test
  public void testSubListIsAView()
  {
    PyList list = (PyList) context.eval("[0, 1, 2, 3, 4, 5]");
    java.util.List<PyObject> sub = list.subList(1, 4);
    assertEquals(sub.toString(), "[1, 2, 3]");
    PyObject nine = (PyObject) context.eval("9");
    sub.set(0, nine);
    sub.remove(2);
    sub.add(nine);
    assertEquals(list.toString(), "[0, 9, 2, 9, 4, 5]");
    sub.clear();
    assertEquals(list.toString(), "[0, 4, 5]");
    assertTrue(sub.isEmpty());
    assertThrows(IndexOutOfBoundsException.class, () -> list.subList(-1, 2));
    assertThrows(IndexOutOfBoundsException.class, () -> list.subList(0, 4));
    assertThrows(IllegalArgumentException.class, () -> list.subList(2, 1));

    PyTuple tuple = (PyTuple) context.eval("(0, 1, 2)");
    assertEquals(tuple.subList(1, 3).toString(), "[1, 2]");
    assertThrows(IndexOutOfBoundsException.class, () -> tuple.subList(0, 4));
  }

  @Test
  public void testListMethodsOnAnySequence()
  {
    for (String make : new String[]
    {
      "[1, 2, 1]", "(1, 2, 1)", "b'\\x01\\x02\\x01'", "bytearray(b'\\x01\\x02\\x01')",
      "memoryview(b'\\x01\\x02\\x01')",
      "__import__('collections').UserList([1, 2, 1])",
      "__import__('array').array('i', [1, 2, 1])"
    })
    {
      @SuppressWarnings("unchecked")
      java.util.List<Object> seq = (java.util.List<Object>) context.eval(make);
      Object one = seq.get(0);
      assertEquals(seq.toArray().length, 3, make);
      assertEquals(seq.toArray(new Object[0]).length, 3, make);
      assertEquals(new java.util.ArrayList<>(seq).size(), 3, make);
      assertEquals(seq.lastIndexOf(one), 2, make);
      assertTrue(seq.containsAll(java.util.Arrays.asList(one)), make);
      assertEquals(seq.listIterator(1).next().toString(), "2", make);
      boolean mutable = make.startsWith("[") || make.startsWith("bytearray") || make.contains("UserList") || make.contains("array(");
      if (!mutable)
      {
        assertThrows(make, UnsupportedOperationException.class, () -> seq.add(one));
        assertThrows(make, UnsupportedOperationException.class, () -> seq.removeAll(java.util.Arrays.asList(one)));
        assertThrows(make, UnsupportedOperationException.class, () -> seq.clear());
        continue;
      }
      assertTrue(seq.add(one), make);
      seq.add(0, seq.get(1));
      assertTrue(seq.addAll(java.util.Arrays.asList(one)), make);
      assertTrue(seq.addAll(1, java.util.Arrays.asList(one)), make);
      assertEquals(seq.size(), 7, make);
      assertTrue(seq.removeAll(java.util.Arrays.asList(one)), make);
      assertEquals(seq.size(), 2, make);
      seq.add(one);
      assertTrue(seq.retainAll(java.util.Arrays.asList(one)), make);
      assertEquals(seq.size(), 1, make);
      seq.clear();
      assertTrue(seq.isEmpty(), make);
    }
  }

  @Test
  public void testGetInt()
  {
    PySequence<?> seq = customSequence("[10, 20, 30]");
    assertEquals(seq.get(0).toString(), "10");
    assertEquals(seq.get(2).toString(), "30");
  }

  @Test
  public void testContains()
  {
    PySequence<?> seq = customSequence("[1, 2, 3]");
    assertTrue(seq.contains(context.eval("2")));
    assertFalse(seq.contains(context.eval("99")));
  }

  @Test
  public void testIsEmptyFalse()
  {
    PySequence<?> seq = customSequence("[1]");
    assertFalse(seq.isEmpty());
  }

  @Test
  public void testIsEmptyTrue()
  {
    PySequence<?> seq = customSequence("[]");
    assertTrue(seq.isEmpty());
  }

  @Test
  public void testIterator()
  {
    PySequence<?> seq = customSequence("[1, 2, 3]");
    Iterator<?> it = seq.iterator();
    int count = 0;
    while (it.hasNext())
    {
      it.next();
      count++;
    }
    assertEquals(count, 3);
  }

  @Test
  public void testSize()
  {
    PySequence<?> seq = customSequence("[1, 2, 3, 4]");
    assertEquals(seq.size(), 4);
  }

  @Test
  public void testGetWithSlice()
  {
    PySequence<?> seq = customSequence("[1, 2, 3, 4, 5]");
    PyObject result = seq.get(context.slice(1, 3));
    assertEquals(result.toString(), "[2, 3]");
  }

  @Test
  public void testGetWithSliceVarargs()
  {
    PySequence<?> seq = customSequence("[1, 2, 3, 4, 5]");
    PySubscript[] indices = new PySubscript[]
    {
      context.slice(1, 3)
    };
    PyObject result = seq.get(indices);
    assertEquals(result.toString(), "[2, 3]");
  }
}
