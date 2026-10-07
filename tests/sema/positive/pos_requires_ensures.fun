// Boolean precondition and postcondition.
function identity(n: int) returns (r: int)
  requires n >= 0
  ensures r >= 0
{
  r = n;
}
