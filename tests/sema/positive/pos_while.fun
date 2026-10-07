// A bool while condition, loop body, and variable updates.
function sumTo(n: int) returns (r: int) {
  var i: int = 0;
  r = 0;
  while (i < n) {
    r = r + i;
    i = i + 1;
  }
}
