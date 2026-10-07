// Lexical errors are all reported.
function lex(a: int) returns (r: int) {
  r = a @ 1;  // ERROR E_LEX col=9
  r = a # 2;  // ERROR E_LEX col=9
}
