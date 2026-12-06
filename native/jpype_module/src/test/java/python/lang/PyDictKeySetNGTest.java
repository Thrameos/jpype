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

import java.util.Arrays;
import java.util.HashSet;
import java.util.Iterator;
import java.util.Set;
import static org.testng.Assert.*;
import org.testng.annotations.Test;

public class PyDictKeySetNGTest extends PyTestHarness
{


  private PyDict dictOf(Object... items)
  {
    PyDict dict = context.dict();
    for (int i = 0; i < items.length; i += 2)
      dict.putAny(items[i], items[i + 1]);
    return dict;
  }

  @Test(expectedExceptions = UnsupportedOperationException.class)
  public void testAddAllUnsupported()
  {
    PyDict dict = dictOf("a", 1);
    PyDictKeySet<Object> keys = new PyDictKeySet<>(dict);

    keys.addAll(Arrays.asList("b", "c"));
  }

  @Test(expectedExceptions = UnsupportedOperationException.class)
  public void testAddUnsupported()
  {
    PyDict dict = dictOf("a", 1);
    PyDictKeySet<Object> keys = new PyDictKeySet<>(dict);

    keys.add("b");
  }

  @Test
  public void testClearClearsUnderlyingDict()
  {
    PyDict dict = dictOf("a", 1, "b", 2);
    PyDictKeySet<?> keys = new PyDictKeySet<>(dict);

    keys.clear();

    assertTrue(keys.isEmpty());
    assertTrue(dict.isEmpty());
    assertEquals(dict.size(), 0);
  }

  @Test
  public void testContainsAll()
  {
    PyDict dict = dictOf("a", 1, "b", 2, "c", 3);
    PyDictKeySet<?> keys = new PyDictKeySet<>(dict);

    assertTrue(keys.containsAll(Arrays.asList("a", "b")));
    assertFalse(keys.containsAll(Arrays.asList("a", "z")));
  }

  @Test
  public void testContainsExistingKey()
  {
    PyDict dict = dictOf("a", 1, "b", 2);
    PyDictKeySet<?> keys = new PyDictKeySet<>(dict);

    assertTrue(keys.contains("a"));
    assertTrue(keys.contains("b"));
  }

  @Test
  public void testContainsMissingKey()
  {
    PyDict dict = dictOf("a", 1);
    PyDictKeySet<?> keys = new PyDictKeySet<>(dict);

    assertFalse(keys.contains("z"));
  }

  @Test
  public void testIsEmptyFalse()
  {
    PyDict dict = dictOf("a", 1);
    PyDictKeySet<?> keys = new PyDictKeySet<>(dict);

    assertFalse(keys.isEmpty());
  }

  @Test
  public void testIsEmptyTrue()
  {
    PyDict dict = context.dict();
    PyDictKeySet<?> keys = new PyDictKeySet<>(dict);

    assertTrue(keys.isEmpty());
  }

  @Test
  public void testIteratorYieldsAllKeys()
  {
    PyDict dict = dictOf("a", 1, "b", 2);
    PyDictKeySet<?> keys = new PyDictKeySet<>(dict);

    Set<String> out = new HashSet<>();
    Iterator<?> it = keys.iterator();
    while (it.hasNext())
      out.add(it.next().toString());

    assertEquals(out.size(), 2);
    assertTrue(out.contains("a"));
    assertTrue(out.contains("b"));
  }

  @Test
  public void testRemoveAllRemovesMappings()
  {
    PyDict dict = dictOf("a", 1, "b", 2);
    PyDictKeySet<?> keys = new PyDictKeySet<>(dict);

    assertTrue(keys.removeAll(Arrays.asList("a")));
    assertEquals(dict.size(), 1);
    assertFalse(dict.containsKey("a"));
  }

  @Test
  public void testRemoveRemovesMapping()
  {
    PyDict dict = dictOf("a", 1, "b", 2);
    PyDictKeySet<?> keys = new PyDictKeySet<>(dict);

    assertTrue(keys.remove("a"));
    assertFalse(keys.remove("a"));
    assertFalse(dict.containsKey("a"));
    assertEquals(dict.size(), 1);
  }

  @Test
  public void testRetainAllAndRemoveIf()
  {
    PyDict dict = dictOf("a", 1, "b", 2, "c", 3);
    PyDictKeySet<?> keys = new PyDictKeySet<>(dict);

    assertTrue(keys.retainAll(Arrays.asList("a", "b")));
    assertEquals(dict.size(), 2);
    assertTrue(keys.removeIf(k -> k.toString().equals("a")));
    assertEquals(dict.size(), 1);
    assertTrue(dict.containsKey("b"));
  }

  @Test
  public void testSize()
  {
    PyDict dict = dictOf("a", 1, "b", 2);
    PyDictKeySet<?> keys = new PyDictKeySet<>(dict);

    assertEquals(keys.size(), 2);
  }

  @Test
  public void testToArray()
  {
    PyDict dict = dictOf("a", 1, "b", 2);
    PyDictKeySet<?> keys = new PyDictKeySet<>(dict);

    Object[] array = keys.toArray();

    assertNotNull(array);
    assertEquals(array.length, 2);
  }

  @Test
  public void testToTypedArray()
  {
    PyDict dict = dictOf("a", 1, "b", 2);
    PyDictKeySet<?> keys = new PyDictKeySet<>(dict);

    Object[] array = keys.toArray(new Object[0]);

    assertNotNull(array);
    assertEquals(array.length, 2);
  }

  @Test
  public void testViewReflectsDictMutation()
  {
    PyDict dict = dictOf("a", 1);
    PyDictKeySet<?> keys = new PyDictKeySet<>(dict);

    assertTrue(keys.contains("a"));
    assertFalse(keys.contains("b"));

    dict.putAny("b", 2);
    assertTrue(keys.contains("b"));

    dict.remove("a");
    assertFalse(keys.contains("a"));
  }

}
