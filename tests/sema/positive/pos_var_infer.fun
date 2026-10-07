// Infer a local variable's type from its initializer: x has type int.
function infer() returns (r: int) {
  var x = 1;
  r = x;
}
