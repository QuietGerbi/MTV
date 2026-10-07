// Two unknown names should produce two errors, with no operator/assignment cascades.
function noCascade() returns (r: int) {
  r = y + 1 + z;          // ERROR E_UNKNOWN_NAME col=7; ERROR E_UNKNOWN_NAME col=15
}
