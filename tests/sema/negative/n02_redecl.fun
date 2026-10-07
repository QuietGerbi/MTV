// Redeclarations.
function dup(a: int, a: bool) returns (a: int) {  // ERROR E_REDECLARED col=22; ERROR E_REDECLARED col=40
  var b: int = 0;
  var b: int = 1;  // ERROR E_REDECLARED col=7
  var a: int = 2;  // ERROR E_REDECLARED col=7
  {
    var b: bool = true;
  }
}

function dup(x: int) returns (r: int) {  // ERROR E_REDECLARED col=10
  r = x;
}
