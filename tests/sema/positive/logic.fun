// Logic: implication, && and ||, bool equality, comparisons, unary operators.
function logic(a: int, b: int) returns (r: bool)
  requires a >= 0 ==> b >= 0
  ensures r == (a < b || a == b) && !(a > b)
{
  var p: bool = a < b;
  var q = !p;
  r = (p || q) && (a != b ==> a < b || a > b);
  r = r == true;
  var x: int = a;
  x = -x + +b * 2 / 1 % 5;
}
