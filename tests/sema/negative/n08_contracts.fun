// Contracts: non-boolean clauses and visibility of return variables.
function contracts(n: int) returns (r: int)
  requires n + 1  // ERROR E_TYPE_MISMATCH col=12
  requires r > 0  // ERROR E_UNKNOWN_NAME col=12
  ensures r  // ERROR E_TYPE_MISMATCH col=11
  ensures n  // ERROR E_TYPE_MISMATCH col=11
{
  r = n;
}
