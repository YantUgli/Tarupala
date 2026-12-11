#include "interval.h"

namespace trp {

uint32_t next_interval_s(int http_code, bool has_next, int64_t next_s, uint32_t current_s,
                         uint32_t min_s, uint32_t max_s) {
  if (http_code != 200 || !has_next) return current_s;
  if (next_s < (int64_t)min_s) return min_s;
  if (next_s > (int64_t)max_s) return max_s;
  return (uint32_t)next_s;
}

}  // namespace trp
