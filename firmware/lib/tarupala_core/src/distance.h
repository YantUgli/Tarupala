#pragma once
#include <stddef.h>
#include <stdint.h>

namespace trp {

// Echo pulse width (microseconds, round trip) to distance in cm, using the
// speed of sound at ~20 °C (343 m/s). 0 means timeout and returns a negative
// value (invalid sample).
float echo_us_to_cm(uint32_t echo_us);

// Median of the valid samples (finite and > 0), rounded to 0.1.
// Returns false when fewer than half of the `n` samples are valid; the caller
// must then leave the reading out of the payload (never send 0 or a guess).
bool median_distance_cm(const float* samples, size_t n, float* out_cm);

}  // namespace trp
