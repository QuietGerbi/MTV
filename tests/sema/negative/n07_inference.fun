// Local type inference: contradictions and impossible inference.
function infer(n: int) returns (r: int) {
  x = 1;
  x = true;  // ERROR E_INFER_CONFLICT col=7
  var y;
  var z;
  var q;  // ERROR E_CANNOT_INFER col=7
  z = y;  // ERROR E_NO_TYPE_YET col=7
  y = 5;
  var u = n;
  u = n < 1;  // ERROR E_INFER_CONFLICT col=7
  w = 1 + true;  // ERROR E_TYPE_MISMATCH col=11
  w = false;  // ERROR E_INFER_CONFLICT col=7
  r = x;
}
