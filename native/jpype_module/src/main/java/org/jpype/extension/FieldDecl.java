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

import java.lang.reflect.Modifier;

/**
 * A Java field declared by the Python class.
 *
 * Only fields declared this way become Java fields; every other attribute of
 * the Python class stays Python-only and is invisible to Java.
 */
public final class FieldDecl extends JavaDecl
{

  public final Class<?> type;
  public final String name;
  public final Object value;
  public final int modifiers;

  FieldDecl(Class<?> type, String name, Object value, int modifiers)
  {
    this.type = type;
    this.name = name;
    this.value = value;
    this.modifiers = modifiers;
  }

  public boolean isStatic()
  {
    return Modifier.isStatic(modifiers);
  }
}
