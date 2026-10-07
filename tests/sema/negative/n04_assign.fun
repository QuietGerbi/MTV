// Assignment, initializer and array update mismatches.
function assigns(n0: int, f0: bool, a0: int[], g0: bool[][]) returns (r: int, ok: bool) { var n: int = n0; var f: bool = f0; var a: int[] = a0; var g: bool[][] = g0;
  n = f;  // ERROR E_TYPE_MISMATCH col=7
  f = 5;  // ERROR E_TYPE_MISMATCH col=7
  r = a;  // ERROR E_TYPE_MISMATCH col=7
  ok = r;  // ERROR E_TYPE_MISMATCH col=8
  a[0] = f;  // ERROR E_TYPE_MISMATCH col=10
  a[f] = 1;  // ERROR E_TYPE_MISMATCH col=5
  g[0][1] = 3;  // ERROR E_TYPE_MISMATCH col=13
  g[0] = true;  // ERROR E_TYPE_MISMATCH col=10
  n[1] = 2;  // ERROR E_NOT_ARRAY col=3
  var v: int = true;  // ERROR E_TYPE_MISMATCH col=16
  var w: bool[] = a;  // ERROR E_TYPE_MISMATCH col=19
}
