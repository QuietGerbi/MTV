function update(a: array[], i: int, v: int) returns (b: array[]) {
  b = a[i];
  a[i] = v;
  assert i >= 0 && v != 0;
}
