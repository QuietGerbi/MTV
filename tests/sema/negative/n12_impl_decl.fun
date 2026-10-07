function f(){
    var x: bool = true;
    if (x == 1) { // ERROR E_TYPE_MISMATCH col=11
        r = y + 1 + z; // ERROR E_UNKNOWN_NAME col=13; ERROR E_UNKNOWN_NAME col=21
    }
}
