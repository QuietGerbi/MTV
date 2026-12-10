import java.util.Arrays;

/** Funny int[] and bool[] (0/1). Arrays are values: update returns a copy. */
public final class ImmutableIntArray {
    private final int[] values;

    public ImmutableIntArray(int[] values) { this.values = values.clone(); }

    public static ImmutableIntArray of(int... values) { return new ImmutableIntArray(values); }

    public int length() { return values.length; }

    public int get(int index) { return values[index]; }

    public ImmutableIntArray update(int index, int value) {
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
