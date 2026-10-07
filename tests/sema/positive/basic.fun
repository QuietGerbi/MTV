// Basic correct example: params, returns, contracts, var, while.
function sum(n: int) returns (s: int)
  requires n >= 0
  ensures s >= 0
{
  var i: int = 0;
  s = 0;
  while (i < n) {
    s = s + i;
    i = i + 1;
  }
  assert s >= 0 && i == n;
}

function isEven(x: int) returns (b: bool) {
  b = x % 2 == 0;
}
