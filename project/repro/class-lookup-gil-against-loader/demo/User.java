package demo;

/** Reflecting on this class makes the JVM load Param through the same loader. */
public class User
{
  public Param make(Param p)
  {
    return p;
  }
}
