// Missing and unknown type annotations.
function annot(a, b: int, c: string, d: array, e: foo[]) returns (r) {  // ERROR E_MISSING_TYPE col=16; ERROR E_UNKNOWN_TYPE col=30; ERROR E_UNKNOWN_TYPE col=41; ERROR E_UNKNOWN_TYPE col=51; ERROR E_MISSING_TYPE col=67
  var v: bar = 1;  // ERROR E_UNKNOWN_TYPE col=10
  r = b;
}
