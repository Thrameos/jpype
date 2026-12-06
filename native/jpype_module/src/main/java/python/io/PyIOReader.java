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
import java.io.Reader;
import java.util.Objects;

/**
 * Adapts a {@link PyTextIOBase} to {@link java.io.Reader}, backing
 * {@link PyTextIOBase#asReader()}.
 *
 * Lets a {@code python.io} text object stand in wherever Java code expects a
 * real {@code Reader}. Reads are served out of the text returned by the
 * last bulk {@link PyTextIOBase#read(int)} call, which asks for at least
 * the buffer size (default 8K) characters, so single-char {@code read()}
 * calls (via {@link Reader}'s default {@code read()}, which delegates to
 * {@code read(char[], int, int)}) and small bulk requests do not cost one
 * bridge round trip each; a request at least as large as the buffer is
 * served by a single call sized to the request.
 *
 * A stream that is not seekable (a pipe, a terminal, a socket) is read a
 * line at a time instead: its {@code read(n)} waits for n characters or the
 * end, where a {@code Reader} returns what is available.
 *
 * Python counts string length in code points while Java counts UTF-16
 * units, so a chunk holding non-BMP characters can be longer than the
 * number of characters requested. The undelivered remainder is kept and
 * returned by the following calls.
 */
final class PyIOReader extends Reader
{

  static final int DEFAULT_BUFFER_SIZE = 8192;

  private final PyTextIOBase stream;
  private final int bufferSize;
  private String pending = "";
  private int pos;
  private boolean closed;
  // Whether the stream is seekable, asked on the first read.
  private Boolean seekable;

  PyIOReader(PyTextIOBase stream)
  {
    this(stream, DEFAULT_BUFFER_SIZE);
  }

  PyIOReader(PyTextIOBase stream, int bufferSize)
  {
    this.stream = stream;
    this.bufferSize = bufferSize;
  }

  @Override
  public int read(char[] cbuf, int off, int len) throws IOException
  {
    synchronized (lock)
    {
      Objects.checkFromIndexSize(off, len, cbuf.length);
      if (closed)
        throw new IOException("Stream closed");
      if (len == 0)
        return 0;
      if (pos >= pending.length())
      {
        String chunk;
        try
        {
          if (seekable == null)
            seekable = stream.seekable();
          chunk = seekable
                  ? stream.read(Math.max(len, bufferSize)).toString()
                  : stream.readline().toString();
        } catch (RuntimeException ex)
        {
          throw PyIOErrors.toIOException(ex);
        }
        if (chunk.isEmpty())
          return -1;
        pending = chunk;
        pos = 0;
      }
      int n = Math.min(len, pending.length() - pos);
      pending.getChars(pos, pos + n, cbuf, off);
      pos += n;
      return n;
    }
  }

  @Override
  public void close() throws IOException
  {
    synchronized (lock)
    {
      if (closed)
        return;
      closed = true;
      pending = "";
      pos = 0;
      try
      {
        stream.close();
      } catch (RuntimeException ex)
      {
        throw PyIOErrors.toIOException(ex);
      }
    }
  }

}
