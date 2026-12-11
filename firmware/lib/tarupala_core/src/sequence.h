#pragma once
#include <stdint.h>

namespace trp {

// Clock counts as synced once it is past 2025-01-01T00:00:00Z.
constexpr int64_t kClockValidAfterEpoch = 1735689600;

bool clock_synced(int64_t epoch_s);

// Next `seq` to send, given the value stored in NVS:
//   clock synced -> max(seq_nvs + 1, epoch_s)
//   otherwise    -> seq_nvs + 1
// Jumping to the epoch keeps seq ahead of anything sent before a flash erase,
// so the server never sees it as a duplicate or as going backwards (02 §6).
// The caller must store the result in NVS before sending.
uint32_t next_seq(uint32_t seq_nvs, bool time_ok, int64_t epoch_s);

}  // namespace trp
