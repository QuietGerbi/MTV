import java.util.Arrays;

/** Funny int[] and bool[] (0/1). Arrays are immutable values.
 *  with(idx, val) returns a new array of length max(len, idx+1),
 *  filling gaps with zeros. Negative index throws AIOOBE. */
public final class ImmutableIntArray {
    private final int[] values;

    public ImmutableIntArray(int[] values) { this.values = values.clone(); }

    public static ImmutableIntArray of(int... values) { return new ImmutableIntArray(values); }

    public static ImmutableIntArray copyOf(int[] src) { return new ImmutableIntArray(src.clone()); }

    public int length() { return values.length; }

    public int get(int index) {
        if (index < 0 || index >= values.length) {
            throw new ArrayIndexOutOfBoundsException(index);
        }
        return values[index];
    }

    /** Functional update with growth: new length = max(len, idx+1), zeros in gaps. */
    public ImmutableIntArray with(int index, int value) {
        if (index < 0) throw new ArrayIndexOutOfBoundsException(index);
        int newLen = Math.max(values.length, index + 1);
        int[] copy = Arrays.copyOf(values, newLen);
        copy[index] = value;
        return new ImmutableIntArray(copy);
    }

    /** Legacy update without growth (for backward compat). */
    public ImmutableIntArray update(int index, int value) {
        if (index < 0 || index >= values.length) {
            throw new ArrayIndexOutOfBoundsException(index);
        }
        int[] copy = values.clone();
        copy[index] = value;
        return new ImmutableIntArray(copy);
    }

    public int[] toArray() { return values.clone(); }

    @Override public boolean equals(Object other) {
        return other instanceof ImmutableIntArray
                && Arrays.equals(values, ((ImmutableIntArray) other).values);
    }

    @Override public int hashCode() { return Arrays.hashCode(values); }

    @Override public String toString() { return Arrays.toString(values); }
}
