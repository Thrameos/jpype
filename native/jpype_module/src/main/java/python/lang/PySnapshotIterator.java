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

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.function.Consumer;
import java.util.function.Function;

/**
 * Iterates over a copy of a Python collection's items, with a working
 * {@code remove()}.
 *
 * <p>
 * A Python dict or set cannot change while it is iterated, so the items are
 * taken first. {@code remove()} removes the last item returned from the
 * collection itself, which is what {@code removeIf}, {@code removeAll} and
 * {@code retainAll} build on.</p>
 *
 * @param <E> the item as taken from the collection.
 * @param <T> the item as returned.
 */
final class PySnapshotIterator<E, T> implements Iterator<T>
{

  private final Iterator<E> items;
  private final Function<E, T> view;
  private final Consumer<E> remover;
  private E last;
  private boolean removable;

  PySnapshotIterator(Iterator<E> source, Function<E, T> view, Consumer<E> remover)
  {
    List<E> copy = new ArrayList<>();
    source.forEachRemaining(copy::add);
    this.items = copy.iterator();
    this.view = view;
    this.remover = remover;
  }

  @Override
  public boolean hasNext()
  {
    return items.hasNext();
  }

  @Override
  public T next()
  {
    last = items.next();
    removable = true;
    return view.apply(last);
  }

  @Override
  public void remove()
  {
    if (!removable)
      throw new IllegalStateException();
    removable = false;
    remover.accept(last);
  }
}
