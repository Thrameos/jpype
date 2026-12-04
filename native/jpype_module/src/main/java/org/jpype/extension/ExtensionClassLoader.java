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

import java.util.List;

/**
 * Dedicated loader for one extension class and its hook interface.
 *
 * Generated classes live in this loader's unnamed module, in a package of
 * their own; they are never injected into the base class's package, module
 * or loader. The unnamed module reads every module, so no readability edges
 * are added. Peers are the loaders of the bases and of any other type the
 * declaration names, so a base from a non-JDK loader resolves.
 */
public final class ExtensionClassLoader extends ClassLoader
{

  private final List<ClassLoader> peers;

  ExtensionClassLoader(ClassLoader parent, List<ClassLoader> peers)
  {
    super(parent);
    this.peers = peers;
  }

  @Override
  protected Class<?> findClass(String name) throws ClassNotFoundException
  {
    for (ClassLoader peer : peers)
    {
      try
      {
        return Class.forName(name, false, peer);
      } catch (ClassNotFoundException ex)
      {
        // try the next one
      }
    }
    throw new ClassNotFoundException(name);
  }

  /**
   * Define a generated class. Ordinary ClassLoader.defineClass: no JNI
   * DefineClass, no Lookup into a foreign package.
   */
  public Class<?> define(String name, byte[] bytes)
  {
    return defineClass(name, bytes, 0, bytes.length);
  }
}
