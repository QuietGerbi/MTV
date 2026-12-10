import java.util.Arrays;

/** Funny nested arrays (T[][] and deeper). */
public final class ImmutableArray {
    private final Object[] values;

    public ImmutableArray(Object[] values) { this.values = values.clone(); }

    public static ImmutableArray of(Object... values) { return new ImmutableArray(values); }

    public int length() { return values.length; }

    public Object get(int index) {
        if (index < 0 || index >= values.length) {
            throw new ArrayIndexOutOfBoundsException(index);
        }
        return values[index];
    }

    /** Functional update with growth: new length = max(len, idx+1), nulls in gaps. */
    public ImmutableArray with(int index, Object value) {
        if (index < 0) throw new ArrayIndexOutOfBoundsException(index);
        int newLen = Math.max(values.length, index + 1);
        Object[] copy = Arrays.copyOf(values, newLen);
        copy[index] = value;
        return new ImmutableArray(copy);
    }

    /** Legacy update without growth (for backward compat). */
    public ImmutableArray update(int index, Object value) {
        if (index < 0 || index >= values.length) {
            throw new ArrayIndexOutOfBoundsException(index);
        }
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
