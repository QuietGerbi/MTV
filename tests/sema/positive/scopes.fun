// Scopes: nested blocks, shadowing via var, same names in sibling blocks.
function scopes(n: int) returns (r: int) {
  var x: int = 1;
  {
    var x: bool = true;        // shadows the outer x inside the block
    if (x) { r = 1; }
  }
  r = x;                       // int again here
  if (n > 0) {
    t = 5;                     // t is local to the then-block
    r = r + t;
  } else {
    t = true;                  // a different t (bool) in the sibling block: no conflict
    if (t) { r = 0; }
  }
  var rest: int = n;
  while (rest > 0) {
    var step = 1;
    rest = rest - step;
  }
}
