function main() returns (r: int) {
  x = 1 + 2 * 3;
  assert x == 7;
  assume true;
  if (x > 0) {
    r = x;
  } else {
    r = 0;
  }
  while (r > 10) {
    r = r - 1;
  }
}
