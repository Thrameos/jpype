/** The static initializer needs Source.LOCK. */
public class StaticCall
{
  static { synchronized (Source.LOCK) { Source.initialized++; } }
  public static int VALUE = 1;
  public static int call() { return 1; }
}
