// Both function signatures are collected before either body is checked.
function isEven(n: int) returns (r: bool) {
  if (n == 0) { r = true; } else { r = isOdd(n - 1); }
}

function isOdd(n: int) returns (r: bool) {
  if (n == 0) { r = false; } else { r = isEven(n - 1); }
}
