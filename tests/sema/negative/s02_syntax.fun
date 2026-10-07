// Syntax errors are reported (with recovery), semantic analysis is skipped.
function syn(a: int) returns (r: int) {
  r = a +;  // ERROR E_SYNTAX col=10
  r = (a;  // ERROR E_SYNTAX col=9
  assert ;  // ERROR E_SYNTAX col=10
}
