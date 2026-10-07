// Errors in different functions are all reported (analysis does not stop at the first one).
function first(a: int) returns (r: int) {
  r = a + true;  // ERROR E_TYPE_MISMATCH col=11
}

function second(b: bool) returns (r: int) {
  r = b;  // ERROR E_TYPE_MISMATCH col=7
  r = missing;  // ERROR E_UNKNOWN_NAME col=7
}

function third(c: int[]) returns (r: bool) {
  r = c;  // ERROR E_TYPE_MISMATCH col=7
  r = first(true);  // ERROR E_TYPE_MISMATCH col=7; ERROR E_ARG_TYPE col=13
}
