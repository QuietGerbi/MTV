// Bonus: type inference for locals without annotation.
function infer(n: int, a: int[]) returns (r: int) {
  x = n + 1;                 // x: int  (from the first assignment)
  flag = x > 3;              // flag: bool
  var y = a;                 // y: int[]  (from the initializer)
  var z;                     // the type will be fixed by the first assignment
  z = flag;                  // z: bool
  z = !z;
  y[0] = x;
  var k: int;                // explicit annotation without initializer
  k = length(y);
  if (flag && z) { r = x + k; } else { r = 0; }
}
