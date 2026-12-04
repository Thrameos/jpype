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

import java.lang.reflect.Constructor;
import java.lang.reflect.Method;
import java.lang.reflect.Modifier;
import java.util.ArrayList;
import java.util.List;

/**
 * A constructor or method of an extension class whose body is supplied by
 * the delegate (Python, for now).
 *
 * Each one becomes one hook on the generated hook interface.
 */
public final class MethodDecl extends JavaDecl
{

  public static final String CTOR = "<init>";

  public final String name;
  public final ParameterDecl ret;
  public final ParameterDecl[] parameters;
  public final Class<?>[] exceptions;
  public final int modifiers;
  public final boolean override;
  public final int index;

  // Filled in by Factory.resolve
  Method overrides;
  final List<Method> bridges = new ArrayList<>();
  Constructor<?> superConstructor;

  MethodDecl(String name, Class<?> ret, Class<?>[] params, String[] names,
          Class<?>[] exceptions, int modifiers, boolean override, int index)
  {
    this.name = name;
    this.ret = new ParameterDecl(ret, "");
    this.parameters = new ParameterDecl[params.length];
    for (int i = 0; i < params.length; ++i)
      this.parameters[i] = new ParameterDecl(params[i], names == null ? "arg" + i : names[i]);
    this.exceptions = exceptions == null ? new Class<?>[0] : exceptions;
    this.modifiers = modifiers;
    this.override = override;
    this.index = index;
  }

  public boolean isConstructor()
  {
    return CTOR.equals(name);
  }

  public boolean isStatic()
  {
    return Modifier.isStatic(modifiers);
  }

  /**
   * Name of the hook on the generated hook interface. Unique per class, so
   * overloads never collide in a name-based dispatcher.
   */
  public String hookName()
  {
    return (isConstructor() ? "init" : name) + "$" + index;
  }

  public Class<?>[] parameterTypes()
  {
    Class<?>[] out = new Class<?>[parameters.length];
    for (int i = 0; i < out.length; ++i)
      out[i] = parameters[i].type;
    return out;
  }

  public ParameterDecl getParameter(String name)
  {
    for (ParameterDecl p : parameters)
      if (p.name.equals(name))
        return p;
    return null;
  }

  public Method getOverrides()
  {
    return overrides;
  }

  public List<Method> getBridges()
  {
    return bridges;
  }

  public Constructor<?> getSuperConstructor()
  {
    return superConstructor;
  }
}
