function add_one(x: int) returns (r: int) {
    r = x + 1;
}

function sum_to(n: int) returns (total: int) {
    var i: int = 0;
    total = 0;
    while (i < n) {
        total = total + i;
        i = i + 1;
    }
}

function choose(n: int) returns (r: int) {
    if (n > 0) {
        r = add_one(n);
    } else {
        r = 0;
    }
}
