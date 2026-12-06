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
import java.util.Arrays;
import java.util.Objects;

/**
 * Adapts a {@link PyBufferedIOBase} to {@link java.io.OutputStream}, backing
 * {@link PyBufferedIOBase#asOutputStream()}.
 *
 * Writes accumulate in an internal buffer (default 8KB) and are flushed to
 * a single bulk {@link PyBufferedIOBase#write(python.lang.PyBuffer)} call
 * when the buffer fills, on {@link #flush()}, or on {@link #close()} — so
 * single-byte {@code write(int)} calls and small {@code write(byte[], int,
 * int)} requests do not each cost a bridge round trip. A pending
 * write must be flushed (explicitly, or via {@code close()}) before its
 * bytes are visible to the underlying Python stream. A request at least as
 * large as the buffer flushes what's pending and is written directly.
 */
final class PyIOOutputStream extends java.io.OutputStream
{

  static final int DEFAULT_BUFFER_SIZE = 8192;

  private final PyBufferedIOBase stream;
  private final byte[] buffer;
  private final boolean closeStream;
  private int count;
  private boolean closed;

  PyIOOutputStream(PyBufferedIOBase stream)
  {
    this(stream, DEFAULT_BUFFER_SIZE);
  }

  PyIOOutputStream(PyBufferedIOBase stream, int bufferSize)
  {
    this(stream, bufferSize, true);
  }

  PyIOOutputStream(PyBufferedIOBase stream, int bufferSize, boolean closeStream)
  {
    this.stream = stream;
    this.buffer = new byte[bufferSize];
    this.closeStream = closeStream;
  }

  private void send(byte[] chunk) throws IOException
  {
    try
    {
      stream.write(stream.builtin().bytes(chunk));
    } catch (RuntimeException ex)
    {
      throw PyIOErrors.toIOException(ex);
    }
  }

  private void flushBuffer() throws IOException
  {
    if (count == 0)
      return;
    // Emptied first: a failed write is reported once, not sent again later.
    byte[] chunk = Arrays.copyOf(buffer, count);
    count = 0;
    send(chunk);
  }

  // OutputStream and Writer raise IOException once closed; the buffer would
  // otherwise take the write and never send it.
  private void ensureOpen() throws IOException
  {
    if (closed)
      throw new IOException("Stream closed");
  }

  @Override
  public void write(int b) throws IOException
  {
    ensureOpen();
    // Unbuffered: each write reaches the stream at once.
    if (buffer.length == 0)
    {
      send(new byte[]
      {
        (byte) b
      });
      return;
    }
    if (count >= buffer.length)
      flushBuffer();
    buffer[count++] = (byte) b;
  }

  @Override
  public void write(byte[] b, int off, int len) throws IOException
  {
    ensureOpen();
    Objects.checkFromIndexSize(off, len, b.length);
    if (len == 0)
      return;
    if (len >= buffer.length)
    {
      flushBuffer();
      send((off == 0 && len == b.length) ? b : Arrays.copyOfRange(b, off, off + len));
      return;
    }
    if (count + len > buffer.length)
      flushBuffer();
    System.arraycopy(b, off, buffer, count, len);
    count += len;
  }

  @Override
  public void flush() throws IOException
  {
    ensureOpen();
    flushBuffer();
    try
    {
      stream.flush();
    } catch (RuntimeException ex)
    {
      throw PyIOErrors.toIOException(ex);
    }
  }

  @Override
  public void close() throws IOException
  {
    if (closed)
      return;
    closed = true;
    try
    {
      flushBuffer();
    } finally
    {
      try
      {
        // A stream Python passed to Java stays open, flushed.
        if (closeStream)
          stream.close();
        else
          stream.flush();
      } catch (RuntimeException ex)
      {
        throw PyIOErrors.toIOException(ex);
      }
    }
  }
}
