// Three independent semantic errors from the presentation example.
function threeErrors() returns (r: int) {
  r = y;                  // ERROR E_UNKNOWN_NAME col=7
  var x: bool = 1;        // ERROR E_TYPE_MISMATCH col=17
  if (x) { r = true; }    // ERROR E_TYPE_MISMATCH col=16
}
