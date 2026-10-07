// Calls: recursion, forward references, functions as values.
function fact(n: int) returns (r: int)
  requires n >= 0
{
  if (n <= 1) { r = 1; } else { r = n * fact(n - 1); }
}

function useLater(x: int) returns (r: int) {
  r = later(x) + later(x + 1);       // later is declared below
}

function later(y: int) returns (r: int) {
  r = y * y;
}

function ping(n: int) returns (r: bool) {        // mutual recursion
  if (n == 0) { r = true; } else { r = pong(n - 1); }
}
function pong(n: int) returns (r: bool) {
  if (n == 0) { r = false; } else { r = ping(n - 1); }
}

function higher(x: int) returns (r: int) {
  g = fact;                  // g: (int) -> int  (type inferred from the assignment)
  r = g(x) + g(2);
}
