/** The static initializer needs Source.LOCK. */
public class Constructor
{
  static { synchronized (Source.LOCK) { Source.initialized++; } }
  public static int VALUE = 1;
  public static int call() { return 1; }
}
