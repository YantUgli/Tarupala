#include "distance.h"

#include <math.h>

namespace trp {

float echo_us_to_cm(uint32_t echo_us) {
  if (echo_us == 0) return -1.0f;
  // 343 m/s = 0.0343 cm/us, halved for the round trip.
  return (float)echo_us * 0.01715f;
}

bool median_distance_cm(const float* samples, size_t n, float* out_cm) {
  if (samples == nullptr || n == 0 || out_cm == nullptr) return false;
  float valid[32];
  size_t count = 0;
  for (size_t i = 0; i < n && count < sizeof(valid) / sizeof(valid[0]); ++i) {
    const float v = samples[i];
    if (isfinite(v) && v > 0.0f) valid[count++] = v;
  }
  if (count == 0 || count * 2 < n) return false;

  // Insertion sort: n is tiny (TRP_US_SAMPLES, default 5).
  for (size_t i = 1; i < count; ++i) {
    const float key = valid[i];
    size_t j = i;
    while (j > 0 && valid[j - 1] > key) {
      valid[j] = valid[j - 1];
      --j;
    }
    valid[j] = key;
  }
  const double median = (count % 2 == 1)
                            ? (double)valid[count / 2]
                            : ((double)valid[count / 2 - 1] + (double)valid[count / 2]) / 2.0;
  *out_cm = (float)(round(median * 10.0) / 10.0);
  return true;
}

}  // namespace trp
