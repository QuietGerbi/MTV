import java.util.ArrayList;
import java.util.List;

/** Command-line values for the generated main: 5, true, [1,2], [[1],[]]. */
public final class FunnyRuntime {
    public static Object parse(String text, String type) {
        text = text.trim();
        if (type.equals("int")) return Integer.valueOf(text);
        if (type.equals("bool")) {
            if (!text.equals("true") && !text.equals("false"))
                throw new IllegalArgumentException("not a bool: " + text);
            return Boolean.valueOf(text);
        }
        if (!type.endsWith("[]") || !text.startsWith("[") || !text.endsWith("]"))
            throw new IllegalArgumentException("not a " + type + ": " + text);
        String element = type.substring(0, type.length() - 2);
        List<Object> items = new ArrayList<Object>();
        String body = text.substring(1, text.length() - 1).trim();
        int depth = 0, start = 0;
        for (int i = 0; i <= body.length() && !body.isEmpty(); i++) {
            char c = i < body.length() ? body.charAt(i) : ',';
            if (c == '[') depth++;
            else if (c == ']') depth--;
            else if (c == ',' && depth == 0) {
                items.add(parse(body.substring(start, i), element));
                start = i + 1;
            }
        }
        if (element.endsWith("[]")) return new ImmutableArray(items.toArray());
        int[] values = new int[items.size()];
        for (int i = 0; i < values.length; i++) {
            Object item = items.get(i);
            values[i] = item instanceof Boolean ? (((Boolean) item) ? 1 : 0) : (Integer) item;
        }
        return new ImmutableIntArray(values);
    }

    public static String format(Object value, String type) {
        if (value == null || !type.endsWith("[]")) return String.valueOf(value);
        String element = type.substring(0, type.length() - 2);
        StringBuilder out = new StringBuilder("[");
        int n = value instanceof ImmutableIntArray
                ? ((ImmutableIntArray) value).length() : ((ImmutableArray) value).length();
        for (int i = 0; i < n; i++) {
            if (i > 0) out.append(',');
            if (value instanceof ImmutableArray) {
                out.append(format(((ImmutableArray) value).get(i), element));
            } else {
                int x = ((ImmutableIntArray) value).get(i);
                out.append(element.equals("bool") ? String.valueOf(x != 0) : String.valueOf(x));
            }
        }
        return out.append(']').toString();
    }

    public static void print(Object value, String type) {
        System.out.println(format(value, type));
    }
}
