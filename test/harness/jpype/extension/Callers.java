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
package jpype.extension;

import java.util.HashSet;
import java.util.Set;
import java.util.concurrent.atomic.AtomicReference;

/** Java-side callers that reach overrides through base references. */
public class Callers
{

  public static int identityInt(Base b, int i)
  {
    return b.identity(i);
  }

  public static Object identityObject(Base b, Object o)
  {
    return b.identity(o);
  }

  public static String describe(Base b)
  {
    return b.describe();
  }

  public static Object make(Base b)
  {
    return b.make();
  }

  public static String computeOnThread(final Base b, final int i) throws Exception
  {
    final AtomicReference<String> out = new AtomicReference<>();
    final AtomicReference<Throwable> err = new AtomicReference<>();
    Thread t = new Thread(() ->
    {
      try
      {
        out.set(b.callCompute(i));
      } catch (Throwable ex)
      {
        err.set(ex);
      }
    });
    t.start();
    t.join();
    if (err.get() != null)
      throw new RuntimeException(err.get());
    return out.get();
  }

  public static void run(Runnable r)
  {
    r.run();
  }

  public static String hello(Greeter g)
  {
    return g.hello();
  }

  public static String stringOf(Object o)
  {
    return String.valueOf(o);
  }

  public static boolean inSet(Object a, Object b)
  {
    Set<Object> s = new HashSet<>();
    s.add(a);
    return s.contains(b);
  }

  public static Throwable callAndCatch(Base b, int i)
  {
    try
    {
      b.callCompute(i);
      return null;
    } catch (Throwable ex)
    {
      return ex;
    }
  }
}
