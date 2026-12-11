#pragma once
#include <stdint.h>

namespace trp {

// Interval after a send attempt.
//   HTTP 200 with next_interval_s -> clamp(next_interval_s, min_s, max_s)
//   anything else (network error, 4xx, 5xx, 200 without the field)
//                                  -> current_s (retry at the same pace,
//                                     never faster; cumulative counters make
//                                     that safe)
uint32_t next_interval_s(int http_code, bool has_next, int64_t next_s, uint32_t current_s,
                         uint32_t min_s, uint32_t max_s);

}  // namespace trp
