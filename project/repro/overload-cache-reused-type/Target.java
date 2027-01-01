import java.util.function.Consumer;

public class Target {
  public static String f(Runnable r) { return "f(Runnable)"; }
  public static String f(Consumer<?> c) { return "f(Consumer)"; }
}
