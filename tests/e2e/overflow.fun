// int is 32-bit on the JVM; constant folding must wrap the same way.
// RUN: wraps 0 => false
function wraps(x: int) returns (r: bool) {
  var big: int = 2147483647;
  r = big + 1 > x;
}
