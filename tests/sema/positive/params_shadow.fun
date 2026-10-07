// A local variable in a nested block may shadow a parameter.
function read_first(a: int[]) returns (r: int) {
  r = a[0];
  {
    var a: int = 5;
    a = a + 1;
    r = r + a;
  }
}
