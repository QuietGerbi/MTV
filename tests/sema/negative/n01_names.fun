// Unknown names, use before declaration, scope, assignment to a function.
function names(a: int) returns (r: int) {
  r = a + unknown;  // ERROR E_UNKNOWN_NAME col=11
  r = later + 1;  // ERROR E_USE_BEFORE_DECL col=7
  later = 5;
  if (a > 0) {
    inner = 1;
  }
  r = inner;  // ERROR E_UNKNOWN_NAME col=7
  r = nosuch(a);  // ERROR E_UNKNOWN_NAME col=7
  names = 3;  // ERROR E_ASSIGN_TO_FUNCTION col=3
  var w: int = w + 1;  // ERROR E_USE_BEFORE_DECL col=16
}
