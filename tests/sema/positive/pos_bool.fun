// Boolean logic, negation, and comparisons.
function valid(a: int, b: int) returns (r: bool) {
  r = !(a < b) && (a != 0 || b >= 0);
}
