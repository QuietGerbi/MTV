function first(a: int[]) returns (r: int) {
    r = a[0];
}

function change(a: int[]) returns (r: int[]) {
    var b: int[] = a;
    b[0] = 9;
    r = b;
}

function size(a: int[]) returns (r: int) {
    r = length(a);
}
