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
package org.jpype;

import static org.testng.Assert.*;
import org.testng.SkipException;
import org.testng.annotations.Test;
import python.lang.PyTestHarness;

public class BootstrapLoaderNGTest extends PyTestHarness
{

  @Test
  public void testLoadFailureIsReported()
  {
    // The harness started Python, so on Linux the bootstrap library is
    // loaded.  A library that cannot be loaded is an error naming it.
    if (System.getProperty("os.name").toLowerCase().startsWith("windows"))
      throw new SkipException("no bootstrap load on Windows");
    UnsatisfiedLinkError ex = expectThrows(UnsatisfiedLinkError.class,
            () -> BootstrapLoader.loadLibrary("/nonexistent/libpython-missing.so"));
    assertTrue(ex.getMessage().contains("libpython-missing.so"), ex.getMessage());
  }
}
