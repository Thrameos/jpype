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

import org.jpype.Script;
import org.jpype.MainInterpreter;
import org.testng.annotations.BeforeClass;
import static org.testng.Assert.*;
import org.testng.annotations.Test;

/**
 *
 * @author nelson85
 */
public class PyObjectNGTest extends PyTestHarness
{


  public PyObjectNGTest()
  {
  }



  private static void assertEqualBothWays(Object a, Object b, String what)
  {
    assertTrue(a.equals(b), what);
    assertTrue(b.equals(a), what);
    assertEquals(a.hashCode(), b.hashCode(), what);
  }

  private static void assertUnequalBothWays(Object a, Object b, String what)
  {
    assertFalse(a.equals(b), what);
    assertFalse(b.equals(a), what);
  }

  @Test
  public void testCollectionsKeepJavaEqualsContract()
  {
    Object list = context.eval("[1, 2]");
    assertEqualBothWays(list, context.eval("[1, 2]"), "list, list");
    assertEqualBothWays(list, new java.util.ArrayList<>((java.util.List<?>) list), "list, ArrayList");
    assertEqualBothWays(list, context.eval("(1, 2)"), "list, tuple");
    assertUnequalBothWays(list, java.util.Arrays.asList(1, 2), "list, Integer list");
    assertUnequalBothWays(list, context.eval("[2, 1]"), "list, reordered");
    java.util.Set<Object> lists = new java.util.HashSet<>();
    lists.add(list);
    assertTrue(lists.contains(context.eval("[1, 2]")));

    Object dict = context.eval("{'a': 1}");
    assertEqualBothWays(dict, new java.util.HashMap<>((java.util.Map<?, ?>) dict), "dict, HashMap");
    assertEqualBothWays(((java.util.Map<?, ?>) dict).entrySet(),
            new java.util.HashMap<>((java.util.Map<?, ?>) dict).entrySet(), "dict entries");

    Object set = context.eval("{1, 2}");
    assertEqualBothWays(set, new java.util.HashSet<>((java.util.Set<?>) set), "set, HashSet");
    assertEqualBothWays(set, context.eval("frozenset({2, 1})"), "set, frozenset");
    Object keys = context.eval("{1: 'a', 2: 'b'}.keys()");
    assertEqualBothWays(keys, set, "keys, set");

    context.exec(
            "import _jpype, jpype, collections.abc\n"
            + "class _EqMap(collections.abc.Mapping):\n"
            + "    def __init__(self): self._d = {'a': 1}\n"
            + "    def __getitem__(self, k): return self._d[k]\n"
            + "    def __iter__(self): return iter(self._d)\n"
            + "    def __len__(self): return len(self._d)\n"
            + "_eq_map = _jpype.pyobject(jpype.JClass('python.lang.PyMapping'), _EqMap())\n");
    PyMapping<?, ?> mapping = (PyMapping<?, ?>) context.eval("_eq_map");
    java.util.Map<Object, Object> copy = new java.util.HashMap<>(mapping);
    assertEqualBothWays(mapping.keySet(), copy.keySet(), "mapping keys");
    assertEqualBothWays(mapping.entrySet(), copy.entrySet(), "mapping entries");
  }

  @Test
  public void testOtherObjectsEqualOnlyPythonObjects()
  {
    Object str = context.eval("'abc'");
    assertUnequalBothWays(str, "abc", "str, String");
    assertEqualBothWays(str, context.eval("'ab' + 'c'"), "str, str");
    Object one = context.eval("1");
    assertUnequalBothWays(one, 1, "int, Integer");
    assertEqualBothWays(one, context.eval("1.0"), "int, float");

    // Unhashable, and == that has no truth value: no exception, and
    // equal to itself.
    context.exec(
            "class _NoTruth:\n"
            + "    def __bool__(self): raise ValueError('ambiguous')\n"
            + "class _Arrayish:\n"
            + "    __hash__ = None\n"
            + "    def __eq__(self, other): return _NoTruth()\n"
            + "_arrayish = _Arrayish()\n");
    Object arrayish = context.eval("_arrayish");
    assertTrue(arrayish.equals(arrayish));
    assertFalse(arrayish.equals(context.eval("_Arrayish()")));
    assertEquals(arrayish.hashCode(), context.eval("_Arrayish()").hashCode());
  }

  @Test
  public void testStringProtocol()
  {
    // Assume Interpreter is already started
    PyObject strObj = (PyObject) context.eval("'Hello JPype'");

    // 1. Test toString() mapping to Python str()
    assertEquals("Hello JPype", strObj.toString());

    // 2. Test Attributes Protocol
    PyAttributes attrs = strObj.getAttributes();
    PyObject upperFunc = attrs.get("upper");

    // 3. Test Duck Typing (Check if it's callable)
    assertTrue(upperFunc instanceof PyCallable, "upper should be callable");
  }

  @Test
  public void testIdentity()
  {
    context.exec("identity_probe = 'A'");
    // Two separate lookups of one Python object give two Java references.
    PyObject str1 = (PyObject) context.eval("identity_probe");
    PyObject sameObject = (PyObject) context.eval("identity_probe");
    PyObject str2 = (PyObject) context.eval("'B'");

    assertTrue(str1.equals(sameObject), "Two references to one Python object must be equal");
    assertEquals(str1.hashCode(), sameObject.hashCode(),
            "Two references to one Python object must share a hash code");
    assertFalse(str1.equals(str2), "Unequal Python objects must not be equal");

    // Verify hashCode consistency
    int initialHash = str1.hashCode();
    assertEquals(initialHash, str1.hashCode(), "Hash code must be stable");
  }
}
