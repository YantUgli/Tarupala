#pragma once
#include <stdint.h>

#include "trp_iram.h"

namespace trp {

// Cumulative counter for an active-LOW input with a lockout window.
//
// Feed it every edge of the line (attach the ISR on CHANGE). A count happens
// on an edge to the active level when the line has been quiet for at least
// `lock_ms` since the previous edge of either direction. That gives:
//   - two active edges within lock_ms  -> 1 count (bounce / flicker while
//     an object passes the IR beam);
//   - active edges further apart      -> 2 counts;
//   - contact bounce right after a release (an active edge a few ms after
//     the inactive one) is ignored, which a plain "lock after count" would
//     miss for long button presses.
// Time comes from the caller (`now_ms`, e.g. millis()); the unsigned
// subtraction is correct across millis() wrap-around.
class EdgeCounter {
 public:
  explicit EdgeCounter(uint32_t lock_ms, uint32_t initial_total = 0)
      : lock_ms_(lock_ms), total_(initial_total) {}

  // Returns true when this edge was counted.
  TRP_IRAM bool onEdge(uint32_t now_ms, bool active) {
    const bool quiet = !has_edge_ || (uint32_t)(now_ms - last_edge_ms_) >= lock_ms_;
    has_edge_ = true;
    last_edge_ms_ = now_ms;
    if (active && quiet) {
      total_ = total_ + 1;
      return true;
    }
    return false;
  }

  uint32_t total() const { return total_; }
  void setTotal(uint32_t total) { total_ = total; }

 private:
  uint32_t lock_ms_;
  volatile uint32_t total_;
  uint32_t last_edge_ms_ = 0;
  bool has_edge_ = false;
};

}  // namespace trp
