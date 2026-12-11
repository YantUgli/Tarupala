#pragma once
#include <stddef.h>
#include <stdint.h>

namespace trp {

// Everything a payload (docs/02 §3–§4) needs. The firmware sends raw
// cumulative totals and the raw distance: no deltas, no offset, no unit
// conversion (02 principle 4).
struct PayloadInput {
  const char* device_id = "";
  uint32_t seq = 0;
  bool time_ok = false;
  int64_t epoch_s = 0;              // used for sent_at when time_ok
  int32_t utc_offset_s = 7 * 3600;  // Asia/Jakarta (WIB, no DST)
  bool has_rssi = false;
  int32_t rssi = 0;                 // clamped to -150..0
  uint32_t catch_total = 0;         // ir1
  uint32_t rain_tips_total = 0;     // btn1
  bool has_distance = false;        // us1 left out when false
  float water_distance_cm = 0.0f;
};

// "2026-12-16T09:12:30+07:00". Returns the length, 0 if `out` is too small.
size_t format_iso8601(int64_t epoch_s, int32_t utc_offset_s, char* out, size_t out_len);

int32_t clamp_rssi(int32_t rssi);

// Serializes one payload as a single JSON line (no newline).
// Returns the length written, 0 if `out` is too small.
size_t build_payload(const PayloadInput& in, char* out, size_t out_len);

}  // namespace trp
