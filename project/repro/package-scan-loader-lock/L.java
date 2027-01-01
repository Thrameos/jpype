import java.io.IOException; import java.net.URL; import java.util.Enumeration;
public class L extends ClassLoader {
  public static final Object LOCK = new Object();
  public static volatile boolean entered;
  public L(ClassLoader parent) { super(parent); }
  @Override public Enumeration<URL> getResources(String n) throws IOException {
    if (n.equals("zz")) {
      entered = true;
      synchronized (LOCK) { return super.getResources(n); }
    }
    return super.getResources(n);
  }
}
