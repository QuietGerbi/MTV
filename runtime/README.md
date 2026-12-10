# Funny runtime

- `ImmutableIntArray` — `int[]` and `bool[]` (0/1).
- `ImmutableArray` — nested arrays.
- `FunnyRuntime` — parsing and printing values in the generated `main`.

`make runtime` builds `build/funny-runtime.jar` (Java 8 target); `compile`
builds it on demand and copies it next to the class:

```bash
python3 -m funnyc.cli compile examples/arrays.fun -o out --entry change
cd out && java -cp ".:funny-runtime.jar" Arrays "[4,5]"
```
