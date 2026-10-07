// Type errors in expressions and conditions.
function exprs(n: int, f: bool, a: int[]) returns (r: int) { var g: bool = true;
  r = n + f;  // ERROR E_TYPE_MISMATCH col=11
  r = f * 2;  // ERROR E_TYPE_MISMATCH col=7
  g = !n;  // ERROR E_TYPE_MISMATCH col=8
  r = -f;  // ERROR E_TYPE_MISMATCH col=8
  if (n) { r = 1; }  // ERROR E_TYPE_MISMATCH col=7
  while (a) { r = 2; }  // ERROR E_TYPE_MISMATCH col=10
  assert n + 1;  // ERROR E_TYPE_MISMATCH col=10
  assume a;  // ERROR E_TYPE_MISMATCH col=10
  g = n < f;  // ERROR E_TYPE_MISMATCH col=11
  g = f && n;  // ERROR E_TYPE_MISMATCH col=12
  g = n ==> f;  // ERROR E_TYPE_MISMATCH col=7
  g = n == f;  // ERROR E_TYPE_MISMATCH col=9
  g = a == n;  // ERROR E_TYPE_MISMATCH col=9
  g = 1 < 2 < 3;  // ERROR E_TYPE_MISMATCH col=7
  r = n[0];  // ERROR E_NOT_ARRAY col=7
  r = a[f];  // ERROR E_TYPE_MISMATCH col=9
  r = a[0][1];  // ERROR E_NOT_ARRAY col=7
}
