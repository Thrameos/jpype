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

import java.util.ArrayList;
import java.util.List;

/** Base class for extension conformance tests. */
public abstract class Base
{

  public final List<String> events = new ArrayList<>();
  public int initCount = 0;
  protected int protectedField = 7;
  private int privateField = 3;
  public String seenInConstructor;

  public Base()
  {
    initCount++;
    events.add("Base()");
    // Virtual call from the constructor, before the subclass is set up.
    seenInConstructor = describe();
  }

  public Base(int i)
  {
    initCount++;
    events.add("Base(int)");
  }

  public String describe()
  {
    return "base";
  }

  public int identity(int i)
  {
    return i;
  }

  public Object identity(Object o)
  {
    return o;
  }

  protected abstract String compute(int i);

  public String callCompute(int i)
  {
    return compute(i);
  }

  protected String protectedHelper()
  {
    return "helper:" + privateField;
  }

  public final String fin()
  {
    return "final";
  }

  public static String stat()
  {
    return "static";
  }

  private String priv()
  {
    return "private";
  }

  String pkg()
  {
    return "package";
  }

  public Object make()
  {
    return "base";
  }
}
