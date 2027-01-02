public class Ok {
    public static String f(Cloneable a) { return "Cloneable"; }
    public static String f(java.io.Serializable a) { return "Serializable"; }
    public static String f(java.io.Serializable... a) { return "Serializable..."; }
}
