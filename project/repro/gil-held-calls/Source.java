import java.util.*;
import java.util.concurrent.*;
/** hold() takes a lock on a new thread, then calls Python while holding it. */
public class Source {
  public static final Object LOCK = new Object();
  public static volatile int initialized;
  public static void hold(final Object lock, final Runnable cb) throws InterruptedException {
    final CountDownLatch held = new CountDownLatch(1);
    Thread t = new Thread(() -> { synchronized (lock) { held.countDown();
      try { Thread.sleep(500); } catch (InterruptedException e) {}
      if (cb != null) cb.run(); } });
    t.setDaemon(true); t.start(); held.await();
  }
  public static class Obj implements Comparable<Obj> {
    public synchronized String toString() { return "obj"; }
    public synchronized int hashCode() { return 7; }
    public synchronized boolean equals(Object o) { return o == this; }
    public synchronized int compareTo(Obj o) { return 0; }
    public synchronized int ping() { return 1; }
  }
  public static class Lst extends ArrayList<Object> {
    public synchronized int size() { return super.size(); }
    public synchronized Object get(int i) { return super.get(i); }
    public synchronized boolean contains(Object o) { return super.contains(o); }
    public synchronized Iterator<Object> iterator() { return super.iterator(); }
    public synchronized boolean add(Object o) { return super.add(o); }
  }
  public static class Mp extends HashMap<Object,Object> {
    public synchronized Object get(Object k) { return super.get(k); }
    public synchronized boolean containsKey(Object k) { return super.containsKey(k); }
    public synchronized int size() { return super.size(); }
  }
  public static class Num extends Number {
    public synchronized int intValue() { return 3; }
    public synchronized long longValue() { return 3; }
    public synchronized float floatValue() { return 3; }
    public synchronized double doubleValue() { return 3; }
  }
  public static class Err extends RuntimeException {
    public synchronized String getMessage() { return "m"; }
    public static Err make() { return new Err(); }
  }
  public static class Res implements AutoCloseable { public synchronized void close() {} }
}
