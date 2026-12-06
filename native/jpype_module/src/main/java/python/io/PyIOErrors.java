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
package python.io;

import java.io.IOException;
import python.exceptions.PyOSError;
import python.exceptions.PyValueError;

/**
 * Python I/O errors as Java's: an adapter's read, write, flush or close
 * throws {@link IOException} where the Python stream raised OSError, or
 * ValueError (as for an operation on a closed file, or bad encoded text).
 */
final class PyIOErrors
{

  private PyIOErrors()
  {
  }

  /**
   * Converts a Python I/O error; any other exception is rethrown as is.
   *
   * @param ex what the Python stream raised.
   * @return the IOException to throw.
   */
  static IOException toIOException(RuntimeException ex)
  {
    if (ex instanceof PyOSError || ex instanceof PyValueError)
      return new IOException(ex.getMessage(), ex);
    throw ex;
  }
}
