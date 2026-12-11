#include "sequence.h"

namespace trp {

bool clock_synced(int64_t epoch_s) { return epoch_s > kClockValidAfterEpoch; }

uint32_t next_seq(uint32_t seq_nvs, bool time_ok, int64_t epoch_s) {
  uint32_t next = seq_nvs + 1;
  if (next == 0) next = seq_nvs;  // saturate instead of wrapping to 0
  if (time_ok && epoch_s > 0 && epoch_s <= (int64_t)UINT32_MAX && (uint32_t)epoch_s > next) {
    next = (uint32_t)epoch_s;
  }
  return next;
}

}  // namespace trp
