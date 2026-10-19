/**
 * Immutable integer array used as the Funny array representation.
 *
 * Funny arrays are values: an element update builds a new array instead of
 * mutating the old one. The compiler is expected to map `int[]` to this type.
 */
public final class ImmutableIntArray {
    private final int[] values;

    public ImmutableIntArray(int[] values) {
        this.values = values.clone();
    }

    public static ImmutableIntArray of(int... values) {
        return new ImmutableIntArray(values);
    }

    public int length() {
        return values.length;
    }

    public int get(int index) {
        return values[index];
    }

    public ImmutableIntArray update(int index, int value) {
        int[] copy = values.clone();
        copy[index] = value;
        return new ImmutableIntArray(copy);
    }

    public int[] toArray() {
        return values.clone();
    }

    @Override
    public String toString() {
        StringBuilder out = new StringBuilder("[");
        for (int i = 0; i < values.length; i++) {
            if (i > 0) {
                out.append(", ");
            }
            out.append(values[i]);
        }
        return out.append(']').toString();
    }
}
