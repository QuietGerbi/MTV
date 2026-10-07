// Function signature and argument checking on a valid call.
function add(a: int, b: int) returns (r: int) {
  r = a + b;
}

function useAdd(x: int) returns (r: int) {
  r = add(x, 2);
}
