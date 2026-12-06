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
package python.lang;

import java.util.AbstractList;
import java.util.RandomAccess;

/**
 * A Python sequence as a {@link java.util.List}, for
 * {@link PySequence#subList(int, int)}.
 *
 * <p>
 * Reads and writes go to the sequence. Changes made to the sequence other
 * than through this list are not detected.</p>
 *
 * @param <T> is the type of the items.
 */
final class PySequenceView<T extends PyObject> extends AbstractList<T> implements RandomAccess
{

  private final PySequence<T> sequence;

  PySequenceView(PySequence<T> sequence)
  {
    this.sequence = sequence;
  }

  @Override
  public T get(int index)
  {
    return sequence.get(index);
  }

  @Override
  public int size()
  {
    return sequence.size();
  }

  @Override
  public T set(int index, T element)
  {
    return sequence.set(index, element);
  }

  @Override
  public void add(int index, T element)
  {
    sequence.add(index, element);
    modCount++;
  }

  @Override
  public T remove(int index)
  {
    T out = sequence.remove(index);
    modCount++;
    return out;
  }
}
