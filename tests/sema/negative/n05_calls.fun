// Calls: argument count and types, non-callable, result count, builtin length.
function one(x: int) returns (r: int) { r = x; }
function two(x: int) returns (p: int, q: int) { p = x; q = x; }
function none(x: int) { assert x > 0; }

function calls(n: int, f: bool, a: int[]) returns (r: int) {
  r = one();  // ERROR E_ARG_COUNT col=10
  r = one(1, 2);  // ERROR E_ARG_COUNT col=10
  r = one(f);  // ERROR E_ARG_TYPE col=11
  r = one(1, true, a);  // ERROR E_ARG_COUNT col=10
  r = n(1);  // ERROR E_NOT_CALLABLE col=7
  r = two(1);  // ERROR E_CALL_RESULT col=7
  r = none(1);  // ERROR E_CALL_RESULT col=7
  r = length(n);  // ERROR E_ARG_TYPE col=14
  r = length(a, a);  // ERROR E_ARG_COUNT col=13
  r = length;  // ERROR E_BUILTIN_AS_VALUE col=7
  r = one;  // ERROR E_TYPE_MISMATCH col=7
  r = one(1)(2);  // ERROR E_NOT_CALLABLE col=7
}
