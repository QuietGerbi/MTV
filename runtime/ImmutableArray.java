import java.util.Arrays;

/** Funny nested arrays (T[][] and deeper). */
public final class ImmutableArray {
    private final Object[] values;

    public ImmutableArray(Object[] values) { this.values = values.clone(); }

    public int length() { return values.length; }

    public Object get(int index) { return values[index]; }

    public ImmutableArray update(int index, Object value) {
        Object[] copy = values.clone();
        copy[index] = value;
        return new ImmutableArray(copy);
    }

    @Override public boolean equals(Object other) {
        return other instanceof ImmutableArray
                && Arrays.equals(values, ((ImmutableArray) other).values);
    }

    @Override public int hashCode() { return Arrays.hashCode(values); }
}
