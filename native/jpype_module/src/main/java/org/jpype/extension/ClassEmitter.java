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
 * The one replaceable backend piece: turn a validated declaration into a
 * class.
 *
 * The JVM backend generates bytecode with java.lang.classfile and defines it
 * in an ExtensionClassLoader. A dex backend or J2NI would supply its own
 * implementation; the declaration model and the hook contract stay the same.
 */
public interface ClassEmitter
{

  /**
   * Generate and define the hook interface and the class.
   *
   * The returned class must not yet be initialized, so the delegate
   * provider can be registered before any static hook can fire.
   *
   * @param decl a declaration already resolved by Factory.
   * @param loader the dedicated loader to define into.
   * @return the defined class.
   */
  Class<?> emit(ClassDecl decl, ExtensionClassLoader loader) throws Exception;
}
