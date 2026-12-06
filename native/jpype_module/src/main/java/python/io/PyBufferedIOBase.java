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

import java.io.InputStream;
import java.io.OutputStream;
import python.lang.PyBytes;
import python.lang.PyBuffer;

/**
 * Java front-end interface for Python's {@code io.BufferedIOBase} — binary
 * streams with (Python-side) buffering, e.g. {@link PyBytesIO}.
 */
public interface PyBufferedIOBase extends PyIOBase
{

  /**
   * Reads and returns up to {@code size} bytes. If {@code size} is negative
   * or omitted, reads until EOF, matching {@code io.BufferedIOBase.read}.
   *
   * @param size the maximum number of bytes to read, or a negative value to
   * read until EOF.
   * @return the bytes read; empty (not {@code null}) at EOF.
   */
  PyBytes read(int size);

  /**
   * Equivalent to {@code read(-1)}: reads until EOF.
   *
   * @return the bytes read; empty (not {@code null}) at EOF.
   */
  PyBytes read();

  /**
   * Writes the contents of {@code buffer} to the stream.
   *
   * @param buffer the bytes to write.
   * @return the number of bytes written.
   */
  int write(PyBuffer buffer);

  /**
   * Reads bytes into part of an array, as Python's {@code readinto1}: at most
   * one read of the underlying stream, so it returns what is available (at
   * least one byte unless at end of stream) rather than waiting for
   * {@code length} bytes.
   *
   * @param buffer the array to fill.
   * @param offset where in the array to start.
   * @param length the most bytes to read.
   * @return the number of bytes read, 0 at end of stream.
   */
  int readInto1(byte[] buffer, int offset, int length);

  /**
   * Wraps this stream as a standard {@link java.io.InputStream}, so it can be
   * passed to Java APIs that expect one. The returned stream buffers reads
   * internally (default 8KB), refilling with a single
   * {@link #readInto1(byte[], int, int)} call, so single-byte {@code read()}
   * calls and small bulk requests don't each cost their own round trip into
   * Python; a request at least as large as the buffer bypasses it. Closing
   * it closes this stream.
   *
   * @return an {@code InputStream} view of this stream.
   */
  default InputStream asInputStream()
  {
    return asInputStream(true);
  }

  /**
   * Wraps this stream as a standard {@link java.io.InputStream}.
   *
   * @param closeStream whether the view owns this stream, as
   * {@link #asInputStream()} does.  Without it the view is for a stream the
   * caller goes on using, as when Python passes a stream to Java: it reads
   * no more than asked for, so the stream's position stays where Java
   * stopped, and closing the view leaves this stream open.
   * @return an {@code InputStream} view of this stream.
   */
  default InputStream asInputStream(boolean closeStream)
  {
    return new PyIOInputStream(this, closeStream ? PyIOInputStream.DEFAULT_BUFFER_SIZE : 0, closeStream);
  }

  /**
   * Wraps this stream as a standard {@link java.io.OutputStream}, so it can
   * be passed to Java APIs that expect one. The returned stream buffers
   * writes internally (default 8KB), flushing to a single
   * {@link #write(PyBuffer)} call when the buffer fills, on {@code flush()},
   * or on {@code close()} — a pending write is not visible on the underlying
   * stream until then. A request at least as large as the buffer bypasses it.
   * Closing it closes this stream.
   *
   * @return an {@code OutputStream} view of this stream.
   */
  default OutputStream asOutputStream()
  {
    return asOutputStream(true);
  }

  /**
   * Wraps this stream as a standard {@link java.io.OutputStream}.
   *
   * @param closeStream whether the view owns this stream, as
   * {@link #asOutputStream()} does.  Without it the view is for a stream the
   * caller goes on using, as when Python passes a stream to Java: each write
   * reaches this stream at once, as Java code may not flush it, and closing
   * the view flushes this stream and leaves it open (a ZipOutputStream over
   * a BytesIO must not close the BytesIO holding the archive).
   * @return an {@code OutputStream} view of this stream.
   */
  default OutputStream asOutputStream(boolean closeStream)
  {
    return new PyIOOutputStream(this, closeStream ? PyIOOutputStream.DEFAULT_BUFFER_SIZE : 0, closeStream);
  }

}
