// Names from outer scopes remain visible in nested blocks.
function nested() returns (r: int) {
  var x: int = 1;
  {
    var y: int = 2;
    {
      var z: int = 3;
      r = x + y + z;
    }
  }
}
