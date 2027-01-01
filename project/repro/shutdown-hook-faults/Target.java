public class Target {
  public static String state = "";
  public static volatile boolean blocked;

  static Object context() throws Exception {
    return Class.forName("org.jpype.JPypeContext").getMethod("getInstance").invoke(null);
  }

  static void add(Thread t) throws Exception {
    Object c = context();
    c.getClass().getMethod("addShutdownHook", Thread.class).invoke(c, t);
  }

  public static void register(final boolean bad) throws Exception {
    add(new Thread(() -> {
      try { Thread.sleep(2000); System.err.println("hook finished"); }
      catch (InterruptedException e) { System.err.println("hook interrupted"); }
    }));
    add(new Thread(() -> {
      try { Thread.sleep(300); } catch (InterruptedException e) {}
      if (!bad) return;
      for (java.util.Map.Entry<Thread, StackTraceElement[]> e : Thread.getAllStackTraces().entrySet())
        for (StackTraceElement f : e.getValue())
          if (f.getClassName().equals("org.jpype.JPypeContext") && f.getMethodName().equals("shutdown"))
            e.getKey().interrupt();
    }));
  }

  public static class Hook extends Thread {
    @Override public boolean equals(Object o) {
      Thread other = new Thread(() -> {
        try { add(new Thread()); } catch (Exception e) {}
      });
      other.setDaemon(true);
      other.start();
      try { other.join(3000); } catch (InterruptedException e) {}
      if (other.isAlive()) blocked = true;
      return this == o;
    }
    @Override public int hashCode() { return 1; }
  }
}
