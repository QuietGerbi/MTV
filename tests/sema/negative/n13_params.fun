// Parameters are immutable, including array elements.
function param_write(n: int, a: int[]) returns (r: int) {
  n = n + 1;      // ERROR E_ASSIGN_TO_PARAM col=3
  a[0] = 7;       // ERROR E_ASSIGN_TO_PARAM col=3
  a = a;          // ERROR E_ASSIGN_TO_PARAM col=3
  r = n;
}
