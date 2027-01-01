public class Target {
  static void add(Thread t) throws Exception {
    Object c = Class.forName("org.jpype.JPypeContext").getMethod("getInstance").invoke(null);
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
}
