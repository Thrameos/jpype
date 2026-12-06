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
package org.jpype.proxy;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import python.lang.PyObject;

/**
 * equals and hashCode of a Python object seen from Java.
 *
 * <p>
 * Where Java defines them, they follow Java: a Python object that is a
 * {@link List}, {@link Set} or {@link Map} is equal to any list, set or map
 * with equal contents and hashes as Java's do. Otherwise a Python object is
 * equal only to another Python object, by Python's {@code ==}, so that
 * equals stays symmetric with Java objects (a Python str is not equal to a
 * String, as a String is not equal to it).</p>
 */
final class ObjectContract
{

  /**
   * Returned when Python decides.
   */
  static final Object PYTHON = new Object();

  private ObjectContract()
  {
  }

  static Object invoke(Object self, String name, Object[] args)
  {
    if (name.equals("equals") && args != null && args.length == 1)
      return equals(self, args[0]);
    if (name.equals("hashCode") && (args == null || args.length == 0))
      return hashCode(self);
    return PYTHON;
  }

  // Copies give the Java semantics of each contract exactly.
  private static Object equals(Object self, Object other)
  {
    if (self == other)
      return true;
    if (self instanceof List)
      return new ArrayList<>((List<?>) self).equals(other);
    if (self instanceof Set)
      return new HashSet<>((Set<?>) self).equals(other);
    if (self instanceof Map)
      return new HashMap<>((Map<?, ?>) self).equals(other);
    if (!(other instanceof PyObject))
      return false;
    return PYTHON;
  }

  private static Object hashCode(Object self)
  {
    if (self instanceof List)
      return new ArrayList<>((List<?>) self).hashCode();
    if (self instanceof Set)
      return new HashSet<>((Set<?>) self).hashCode();
    if (self instanceof Map)
      return new HashMap<>((Map<?, ?>) self).hashCode();
    return PYTHON;
  }
}
