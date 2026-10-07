// Array indexing and element assignment.
function setElement(a: int[], i: int, value: int) returns (r: int[]) {
  var b: int[] = a;
  b[i] = value;
  r = b;
}
