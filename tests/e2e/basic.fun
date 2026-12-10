// RUN: sum_to 6 => 15
// RUN: sum_to 0 => 0
// RUN: fact 5 => 120
// RUN: divide -7 2 => -3
// RUN: divide 1 0 => !ArithmeticException
// RUN: positive 1 => 1
// RUN: positive -1 => !AssertionError
// RUN: short_circuit 0 => true
// RUN: higher 4 => 26
function sum_to(n: int) returns (r: int) {
  var i: int = 0;
  r = 0;
  while (i < n) { r = r + i; i = i + 1; }
}
function fact(n: int) returns (r: int) {
  if (n <= 1) { r = 1; } else { r = n * fact(n - 1); }
}
function divide(a: int, b: int) returns (r: int) {
  r = a / b;
}
function positive(x: int) returns (r: int) {
  assert x > 0;
  r = x;
}
function short_circuit(x: int) returns (r: bool) {
  r = (x == 0 || 1 / x > 0) && !(x != 0 && 1 / x > 0) && (x != 0 ==> 1 / x > 0);
}
function square(x: int) returns (r: int) {
  r = x * x;
}
function higher(x: int) returns (r: int) {
  g = square;
  r = g(x) + fact(3) + 4;
}
