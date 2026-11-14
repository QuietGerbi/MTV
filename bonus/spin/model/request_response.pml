/*
 * P09 request-response Kripke structure encoded in Promela.
 * Initial state s0; transitions are exactly those in P09:
 * s0 -> s1, s1 -> s1 or s2, s2 -> s0, and unreachable s3 -> s3.
 * No fairness assumption is imposed, so the request state may loop forever.
 */
mtype = { s0, s1, s2, s3 };
mtype state = s0;
bool req_seen = false;

#define idle  (state == s0)
#define req   (state == s1)
#define ack   (state == s2)
#define error (state == s3)

active proctype RequestResponse() {
    do
    :: state == s0 ->
        atomic { state = s1; req_seen = true }
    :: state == s1 ->
        state = s1
    :: state == s1 ->
        state = s2
    :: state == s2 ->
        atomic { state = s0; req_seen = false }
    :: state == s3 ->
        state = s3
    od
}

/* Safety properties. */
ltl p_mutex { [] !(req && ack) }
ltl p_no_error { [] !error }
ltl p_ack_after_request { [] (ack -> req_seen) }

/* Liveness properties: the s1 self-loop is a counterexample without fairness. */
ltl p_request_response { [] (req -> <> ack) }
ltl p_eventual_ack { <> ack }
