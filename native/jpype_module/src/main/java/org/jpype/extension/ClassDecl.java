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

import java.util.ArrayList;
import java.util.List;

/**
 * Backend-neutral description of a Java class defined from Python.
 *
 * The Python front end fills this in; Factory validates it against the Java
 * language and module rules; a ClassEmitter turns it into a class. Nothing in
 * here depends on how the class is generated or how hooks reach Python.
 */
public final class ClassDecl extends JavaDecl
{

  public final String module;
  public final String qualname;
  public final Class<?>[] bases;
  final List<MethodDecl> methods = new ArrayList<>();
  final List<FieldDecl> fields = new ArrayList<>();

  // Filled in by Factory.resolve
  Class<?> base;
  final List<Class<?>> interfaces = new ArrayList<>();
  final List<AccessorDecl> accessors = new ArrayList<>();
  String javaName;

  public ClassDecl(String module, String qualname, Class<?>[] bases)
  {
    this.module = module;
    this.qualname = qualname;
    this.bases = bases;
  }

  public FieldDecl addField(Class<?> type, String name, Object value, int modifiers)
  {
    FieldDecl f = new FieldDecl(type, name, value, modifiers);
    fields.add(f);
    return f;
  }

  public MethodDecl addConstructor(Class<?>[] params, String[] names, Class<?>[] exceptions, int modifiers)
  {
    MethodDecl m = new MethodDecl(MethodDecl.CTOR, null, params, names, exceptions, modifiers, false, methods.size());
    methods.add(m);
    return m;
  }

  public MethodDecl addMethod(String name, Class<?> ret, Class<?>[] params, String[] names,
          Class<?>[] exceptions, int modifiers, boolean override)
  {
    MethodDecl m = new MethodDecl(name, ret, params, names, exceptions, modifiers, override, methods.size());
    methods.add(m);
    return m;
  }

  public List<MethodDecl> getMethods()
  {
    return methods;
  }

  public List<FieldDecl> getFields()
  {
    return fields;
  }

  public Class<?> getBase()
  {
    return base;
  }

  public List<Class<?>> getInterfaces()
  {
    return interfaces;
  }

  public List<AccessorDecl> getAccessors()
  {
    return accessors;
  }

  /** Binary name of the generated class. */
  public String getJavaName()
  {
    return javaName;
  }

  /** Binary name of the generated hook interface. */
  public String getHooksName()
  {
    return javaName + "$Hooks";
  }

  public boolean hasStaticHooks()
  {
    for (MethodDecl m : methods)
      if (m.isStatic())
        return true;
    return false;
  }
}
