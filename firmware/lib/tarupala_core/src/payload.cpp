#include "payload.h"

#include <ArduinoJson.h>
#include <math.h>
#include <stdio.h>

namespace trp {

namespace {

// Civil date from days since 1970-01-01 (Howard Hinnant's algorithm), so the
// formatting does not depend on gmtime/TZ of the host.
void civil_from_days(int64_t z, int* y, unsigned* m, unsigned* d) {
  z += 719468;
  const int64_t era = (z >= 0 ? z : z - 146096) / 146097;
  const unsigned doe = (unsigned)(z - era * 146097);
  const unsigned yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
  const int64_t yy = (int64_t)yoe + era * 400;
  const unsigned doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
  const unsigned mp = (5 * doy + 2) / 153;
  *d = doy - (153 * mp + 2) / 5 + 1;
  *m = mp < 10 ? mp + 3 : mp - 9;
  *y = (int)(yy + (*m <= 2));
}

}  // namespace

size_t format_iso8601(int64_t epoch_s, int32_t utc_offset_s, char* out, size_t out_len) {
  const int64_t local = epoch_s + utc_offset_s;
  int64_t days = local / 86400;
  int64_t secs = local % 86400;
  if (secs < 0) {
    secs += 86400;
    days -= 1;
  }
  int y;
  unsigned mo, d;
  civil_from_days(days, &y, &mo, &d);
  const char sign = utc_offset_s < 0 ? '-' : '+';
  const int32_t off = utc_offset_s < 0 ? -utc_offset_s : utc_offset_s;
  const int n = snprintf(out, out_len, "%04d-%02u-%02uT%02d:%02d:%02d%c%02d:%02d", y, mo, d,
                         (int)(secs / 3600), (int)(secs % 3600 / 60), (int)(secs % 60), sign,
                         (int)(off / 3600), (int)(off % 3600 / 60));
  if (n < 0 || (size_t)n >= out_len) return 0;
  return (size_t)n;
}

int32_t clamp_rssi(int32_t rssi) {
  if (rssi < -150) return -150;
  if (rssi > 0) return 0;
  return rssi;
}

size_t build_payload(const PayloadInput& in, char* out, size_t out_len) {
  JsonDocument doc;
  doc["schema"] = 1;
  doc["device_id"] = in.device_id;
  doc["seq"] = in.seq;
  if (in.time_ok) {
    char ts[32];
    if (format_iso8601(in.epoch_s, in.utc_offset_s, ts, sizeof(ts)) == 0) return 0;
    doc["sent_at"] = ts;  // copied into the document
  } else {
    doc["sent_at"] = nullptr;
  }
  doc["time_ok"] = in.time_ok;
  doc["via"] = "wifi";
  doc["gateway_id"] = nullptr;
  if (in.has_rssi) {
    doc["rssi"] = clamp_rssi(in.rssi);
  } else {
    doc["rssi"] = nullptr;
  }
  doc["battery_mv"] = nullptr;  // K14: no battery in the pilot

  JsonArray readings = doc["readings"].to<JsonArray>();
  JsonObject ir = readings.add<JsonObject>();
  ir["sensor"] = "ir1";
  ir["kind"] = "catch_total";
  ir["value"] = in.catch_total;
  JsonObject btn = readings.add<JsonObject>();
  btn["sensor"] = "btn1";
  btn["kind"] = "rain_tips_total";
  btn["value"] = in.rain_tips_total;
  if (in.has_distance && isfinite(in.water_distance_cm) && in.water_distance_cm > 0.0f) {
    JsonObject us = readings.add<JsonObject>();
    us["sensor"] = "us1";
    us["kind"] = "water_distance_cm";
    // Round through double so 43.5f prints as 43.5, not 43.50000763.
    us["value"] = round((double)in.water_distance_cm * 10.0) / 10.0;
  }

  if (doc.overflowed()) return 0;
  const size_t needed = measureJson(doc);
  if (needed + 1 > out_len) return 0;
  return serializeJson(doc, out, out_len);
}

}  // namespace trp
