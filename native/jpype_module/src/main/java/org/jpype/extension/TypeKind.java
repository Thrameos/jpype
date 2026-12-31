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

/**
 * Classification of a Java type for code generation.
 *
 * Backend-neutral: an emitter maps each kind to its own load/return/box
 * instructions.
 */
public enum TypeKind
{
  BOOLEAN(Boolean.class, "booleanValue"),
  BYTE(Byte.class, "byteValue"),
  CHAR(Character.class, "charValue"),
  SHORT(Short.class, "shortValue"),
  INT(Integer.class, "intValue"),
  LONG(Long.class, "longValue"),
  FLOAT(Float.class, "floatValue"),
  DOUBLE(Double.class, "doubleValue"),
  VOID(Void.class, null),
  OBJECT(null, null);

  public final Class<?> boxed;
  public final String unboxMethod;

  TypeKind(Class<?> boxed, String unboxMethod)
  {
    this.boxed = boxed;
    this.unboxMethod = unboxMethod;
  }

  public boolean isWide()
  {
    return this == LONG || this == DOUBLE;
  }

  public static TypeKind of(Class<?> type)
  {
    if (type == null || type == Void.TYPE)
      return VOID;
    if (!type.isPrimitive())
      return OBJECT;
    if (type == Boolean.TYPE)
      return BOOLEAN;
    if (type == Byte.TYPE)
      return BYTE;
    if (type == Character.TYPE)
      return CHAR;
    if (type == Short.TYPE)
      return SHORT;
    if (type == Integer.TYPE)
      return INT;
    if (type == Long.TYPE)
      return LONG;
    if (type == Float.TYPE)
      return FLOAT;
    return DOUBLE;
  }
}
