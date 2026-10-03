function inc(x: int) returns (y: int)
requires x >= 0;
ensures y == x + 1;
{
  y = x + 1;
}
