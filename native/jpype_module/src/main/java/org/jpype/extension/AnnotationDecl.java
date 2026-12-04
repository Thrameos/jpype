/* ****************************************************************************
  Licensed under the Apache License, Version 2.0 (the "License");
  you may not use this file except in compliance with the License.
  You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

  Unless required by applicable law or agreed to in writing, software
  distributed under the License is distributed on an "AS IS" BASIS,
  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
  See the License for the specific language governing permissions and
  limitations under the License.

  See NOTICE file for details.
**************************************************************************** */
package org.jpype.extension;

import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.reflect.Method;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * A runtime-visible annotation applied to a class, field, method or
 * parameter of an extension class.
 *
 * Holds only explicitly supplied element values; defaults stay in the
 * annotation type, as javac would emit them.
 */
public final class AnnotationDecl
{

  public final Class<?> type;
  final Map<String, Object> elements = new LinkedHashMap<>();

  public AnnotationDecl(Class<?> type)
  {
    if (!type.isAnnotation())
      throw new IllegalArgumentException(type.getName() + " is not an annotation");
    Retention retention = type.getAnnotation(Retention.class);
    if (retention == null || retention.value() != RetentionPolicy.RUNTIME)
      throw new IllegalArgumentException(type.getName() + " does not have RUNTIME retention");
    this.type = type;
  }

  /**
   * Set element values.
   *
   * @throws IllegalArgumentException if a name is not an element, a value
   * has the wrong type, or a required element is left unset.
   */
  public void addElements(Map<String, Object> values)
  {
    for (Map.Entry<String, Object> e : values.entrySet())
    {
      Method m = element(e.getKey());
      if (m == null)
        throw new IllegalArgumentException(type.getSimpleName() + " has no element '" + e.getKey() + "'");
      elements.put(e.getKey(), coerce(m.getReturnType(), e.getValue()));
    }
    for (Method m : type.getDeclaredMethods())
    {
      if (m.getDefaultValue() == null && !elements.containsKey(m.getName()))
        throw new IllegalArgumentException(type.getSimpleName() + " is missing a value for element '" + m.getName() + "'");
    }
  }

  public Map<String, Object> getElements()
  {
    return elements;
  }

  public Class<?> elementType(String name)
  {
    return element(name).getReturnType();
  }

  private Method element(String name)
  {
    try
    {
      return type.getDeclaredMethod(name);
    } catch (NoSuchMethodException ex)
    {
      return null;
    }
  }

  private static Object coerce(Class<?> t, Object v)
  {
    if (v == null)
      throw new IllegalArgumentException("annotation values may not be null");
    if (t == Byte.TYPE)
      return ((Number) v).byteValue();
    if (t == Short.TYPE)
      return ((Number) v).shortValue();
    if (t == Integer.TYPE)
      return ((Number) v).intValue();
    if (t == Long.TYPE)
      return ((Number) v).longValue();
    if (t == Float.TYPE)
      return ((Number) v).floatValue();
    if (t == Double.TYPE)
      return ((Number) v).doubleValue();
    return v;
  }
}
