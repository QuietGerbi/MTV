// RUN: first [4,5] => 4
// RUN: first [] => !ArrayIndexOutOfBoundsException
// RUN: change [4,5] => [9,5]
// RUN: grid [[1,2],[3]] => [[1,3],[3]]
// RUN: flip [true,false] => [false,false]
// RUN: size [1,2,3] => 3
function first(a: int[]) returns (r: int) { r = a[0]; }
function change(a: int[]) returns (r: int[]) {
  r = a;
  r[0] = 9;
}
function grid(m: int[][]) returns (r: int[][]) {
  r = m;
  r[0][1] = r[0][1] + 1;
}
function flip(f: bool[]) returns (r: bool[]) {
  r = f;
  r[0] = !r[0];
}
function size(a: int[]) returns (r: int) { r = length(a); }
