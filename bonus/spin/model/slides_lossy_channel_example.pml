/*
 * Bounded lossy-channel model adapted from the worked example in HW5 slides.
 * Parameters: at most N=3 messages are sent; at most CAP=2 are in flight.
 * The environment may toggle loss nondeterministically. A message in flight
 * is either delivered or dropped. No fairness assumption is imposed.
 */
#define N 3
#define CAP 2

byte sent = 0;
byte received = 0;
byte dropped = 0;
byte in_flight = 0;
bool loss = false;

active proctype LossyChannel() {
    do
    :: (sent < N && in_flight < CAP) ->
        atomic { sent++; in_flight++ }
    :: (in_flight > 0 && !loss) ->
        atomic { received++; in_flight-- }
    :: (in_flight > 0 && loss) ->
        atomic { dropped++; in_flight-- }
    :: loss = true
    :: loss = false
    od
}

/* Safety: sent/received counters and the bounded in-flight queue stay valid. */
ltl p_sent_bound { [] (sent <= N) }
ltl p_receive_bound { [] (received <= sent) }
ltl p_capacity_bound { [] (in_flight <= CAP) }
ltl p_message_accounting { [] (sent == received + dropped + in_flight) }

/* Liveness: under an unconstrained lossy environment, both may be false. */
ltl p_delivery_response { [] ((sent == N) -> <> (received == N)) }
ltl p_eventual_completion { <> (received == N) }
