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
import java.io.InputStream;
import java.util.Objects;

/**
 * Adapts a {@link PyBufferedIOBase} to {@link java.io.InputStream}, backing
 * {@link PyBufferedIOBase#asInputStream()}.
 *
 * Lets a {@code python.io} object stand in wherever Java code expects a
 * real {@code InputStream}. Reads are served out of an internal buffer
 * (default 8KB) refilled with a single
 * {@link PyBufferedIOBase#readInto1(byte[], int, int)} call, which copies
 * the bytes in bulk and returns what is available rather than waiting for a
 * full buffer (a pipe or socket is not held up); a request at least as large
 * as the buffer bypasses it and reads straight into the caller's array.
 * Python I/O errors, and reads once closed, are {@link IOException}s.
 */
final class PyIOInputStream extends InputStream
{

  static final int DEFAULT_BUFFER_SIZE = 8192;

  private final PyBufferedIOBase stream;
  private final byte[] buffer;
  private final boolean closeStream;
  private int pos;
  private int limit;
  private boolean closed;

  PyIOInputStream(PyBufferedIOBase stream)
  {
    this(stream, DEFAULT_BUFFER_SIZE);
  }

  PyIOInputStream(PyBufferedIOBase stream, int bufferSize)
  {
    this(stream, bufferSize, true);
  }

  PyIOInputStream(PyBufferedIOBase stream, int bufferSize, boolean closeStream)
  {
    this.stream = stream;
    this.buffer = new byte[bufferSize];
    this.closeStream = closeStream;
  }

  private int readInto(byte[] b, int off, int len) throws IOException
  {
    if (closed)
      throw new IOException("Stream closed");
    try
    {
      return stream.readInto1(b, off, len);
    } catch (RuntimeException ex)
    {
      throw PyIOErrors.toIOException(ex);
    }
  }

  /**
   * Refills {@code buffer} with a single call into Python.
   *
   * @return the number of bytes filled; {@code 0} at EOF.
   */
  private int fill() throws IOException
  {
    int n = readInto(buffer, 0, buffer.length);
    pos = 0;
    limit = n;
    return n;
  }

  @Override
  public int read() throws IOException
  {
    // Unbuffered: take no more from the stream than was asked for.
    if (buffer.length == 0)
    {
      byte[] one = new byte[1];
      return readInto(one, 0, 1) == 0 ? -1 : one[0] & 0xFF;
    }
    if (pos >= limit && fill() == 0)
      return -1;
    return buffer[pos++] & 0xFF;
  }

  @Override
  public int read(byte[] b, int off, int len) throws IOException
  {
    Objects.checkFromIndexSize(off, len, b.length);
    if (len == 0)
      return 0;
    if (pos >= limit)
    {
      // Buffer is empty: a request at least as large as the buffer gets no
      // benefit from buffering, so read straight into the caller's array.
      if (len >= buffer.length)
      {
        int n = readInto(b, off, len);
        return n == 0 ? -1 : n;
      }
      if (fill() == 0)
        return -1;
    }
    int n = Math.min(len, limit - pos);
    System.arraycopy(buffer, pos, b, off, n);
    pos += n;
    return n;
  }

  @Override
  public void close() throws IOException
  {
    if (closed)
      return;
    closed = true;
    pos = limit = 0;
    // A stream Python passed to Java stays open.
    if (!closeStream)
      return;
    try
    {
      stream.close();
    } catch (RuntimeException ex)
    {
      throw PyIOErrors.toIOException(ex);
    }
  }
}
