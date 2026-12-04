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
 * Supplies the hook handle for an extension class.
 *
 * This is the seam between the generated Java class and whatever runs the
 * hook bodies. The handle must implement the class's generated hook
 * interface (ClassDecl.getHooksName()). Every hook receives the Java
 * instance (or the Class, for static hooks) as its first argument.
 */
public interface DelegateProvider
{

  /**
   * Called by every generated constructor before the superclass
   * constructor runs, so virtual calls made from the base constructor
   * already reach the delegate.
   */
  Object newInstanceHandle(Class<?> cls);

  /**
   * Called from the static initializer when the class declares static
   * hooks.
   */
  Object newClassHandle(Class<?> cls);
}
