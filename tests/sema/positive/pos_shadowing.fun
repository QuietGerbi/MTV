// A local declaration shadows an outer name only inside its block.
function shadowing() returns (r: int) {
  var x: int = 7;
  {
    var x: bool = true;
    if (x) { r = 1; }
  }
  r = r + x;
}
