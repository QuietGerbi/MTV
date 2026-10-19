function fail() returns (r: bool) {
    assert false;
    r = true;
}

function short_and() returns (r: bool) {
    r = false && fail();
}

function short_or() returns (r: bool) {
    r = true || fail();
}
