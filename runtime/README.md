# Funny runtime

Value representation shared by generated JVM code.

- `ImmutableIntArray.java` — immutable `int[]` with `length`, `get` and
  functional `update`. Index errors are reported by the JVM as
  `ArrayIndexOutOfBoundsException`.
- Multiple return values are represented as `int[]` (one element per Funny
  result).

Build the runtime jar from the repository root:

```bash
mkdir -p build
javac -d build runtime/ImmutableIntArray.java
jar --create --file build/funny-runtime.jar -C build ImmutableIntArray.class
```

Generated classes are intended to be run as:

```bash
java -cp ".:build/funny-runtime.jar" Main
```
