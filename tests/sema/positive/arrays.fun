// Arrays: indexing, element update (ArrayUpdate), nested arrays, length.
function fill(a: int[], n: int) returns (r: int[])
  requires n >= 0 && n <= length(a)
  ensures length(r) == length(a)
{
  var i: int = 0;
  r = a;
  while (i < n) {
    r[i] = i * 2;
    i = i + 1;
  }
}

function grid(m: int[][], i: int, j: int) returns (r: int[][])
  requires 0 <= i && i < length(m) && 0 <= j && j < length(m[i])
{
  r = m;
  r[i][j] = r[i][j] + 1;
}

function flags(f: bool[], k: int) returns (b: bool) {
  var g: bool[] = f;
  g[k] = !g[k];
  b = g[k] || g[0];
}

function same(a: int[], b: int[]) returns (r: bool) {
  r = a == b;              // arrays of the same type can be compared
}
