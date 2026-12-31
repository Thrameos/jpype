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

import java.lang.reflect.Field;
import java.lang.reflect.Member;
import java.lang.reflect.Method;
import java.lang.reflect.Modifier;

/**
 * A private member the backend generates so that Python code in the class
 * can reach an inherited protected member through inheritance, exactly as a
 * Java subclass would (getfield/putfield/invokespecial from inside the
 * subclass), with no reflection or access overrides.
 */
public final class AccessorDecl
{

  public enum Kind
  {
    /** Read a protected field of a superclass. */
    GET,
    /** Write a protected, non-final field of a superclass. */
    SET,
    /** Invoke a superclass or default-interface implementation non-virtually. */
    SUPER
  }

  public final Kind kind;
  public final Member target;
  public final String name;

  AccessorDecl(Kind kind, Member target)
  {
    this.kind = kind;
    this.target = target;
    String prefix = kind == Kind.GET ? "jpype$get$" : kind == Kind.SET ? "jpype$set$" : "jpype$super$";
    this.name = prefix + target.getName();
  }

  public boolean isStatic()
  {
    return Modifier.isStatic(target.getModifiers());
  }

  public Field field()
  {
    return (Field) target;
  }

  public Method method()
  {
    return (Method) target;
  }
}
