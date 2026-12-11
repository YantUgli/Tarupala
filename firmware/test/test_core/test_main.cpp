// Native tests for lib/tarupala_core (`pio test -e native`).
// Also writes sample payloads to TRP_TEST_OUT_DIR; tools/check_payload_samples.py
// validates them against contracts/device-payload.schema.json (`just test`).
#include <math.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unity.h>

#include <string>

#include "tarupala_core.h"

using namespace trp;

void setUp() {}
void tearDown() {}

// ---------------------------------------------------------------- counters

void test_ir_two_edges_within_lock_count_once() {
  EdgeCounter ir(300);
  TEST_ASSERT_TRUE(ir.onEdge(1000, true));
  TEST_ASSERT_FALSE(ir.onEdge(1200, true));
  TEST_ASSERT_EQUAL_UINT32(1, ir.total());
}

void test_ir_two_edges_past_lock_count_twice() {
  EdgeCounter ir(300);
  ir.onEdge(1000, true);
  ir.onEdge(1301, true);
  TEST_ASSERT_EQUAL_UINT32(2, ir.total());
}

void test_ir_exactly_lock_counts() {
  EdgeCounter ir(300);
  ir.onEdge(0, true);
  ir.onEdge(300, true);
  TEST_ASSERT_EQUAL_UINT32(2, ir.total());
}

void test_button_lock_50ms() {
  EdgeCounter btn(50);
  btn.onEdge(10, true);
  btn.onEdge(40, true);  // bounce
  TEST_ASSERT_EQUAL_UINT32(1, btn.total());
  btn.onEdge(100, true);
  TEST_ASSERT_EQUAL_UINT32(2, btn.total());
}

void test_button_release_bounce_ignored() {
  EdgeCounter btn(50);
  btn.onEdge(0, true);     // press
  btn.onEdge(3, false);    // press bounce
  btn.onEdge(5, true);
  btn.onEdge(600, false);  // release after a long press
  btn.onEdge(604, true);   // release bounce
  btn.onEdge(607, false);
  TEST_ASSERT_EQUAL_UINT32(1, btn.total());
}

void test_counter_starts_from_nvs_and_survives_millis_wrap() {
  EdgeCounter ir(300, 57);
  ir.onEdge(0xFFFFFF00u, true);
  ir.onEdge(0x00000100u, true);  // 512 ms later, across the wrap
  TEST_ASSERT_EQUAL_UINT32(59, ir.total());
}

// ------------------------------------------------------------------ median

void test_median_odd() {
  const float s[] = {44.0f, 43.1f, 43.5f, 90.0f, 43.4f};
  float out = 0;
  TEST_ASSERT_TRUE(median_distance_cm(s, 5, &out));
  TEST_ASSERT_FLOAT_WITHIN(0.001f, 43.5f, out);
}

void test_median_even_rounds_to_tenth() {
  const float s[] = {43.42f, 43.0f, 44.0f, 43.61f};
  float out = 0;
  TEST_ASSERT_TRUE(median_distance_cm(s, 4, &out));
  TEST_ASSERT_FLOAT_WITHIN(0.001f, 43.5f, out);  // (43.42 + 43.61) / 2 = 43.515
}

void test_median_drops_failed_samples() {
  const float s[] = {-1.0f, 43.5f, NAN, 43.7f, 43.3f};
  float out = 0;
  TEST_ASSERT_TRUE(median_distance_cm(s, 5, &out));
  TEST_ASSERT_FLOAT_WITHIN(0.001f, 43.5f, out);
}

void test_median_skips_when_less_than_half_valid() {
  const float s[] = {-1.0f, 43.5f, -1.0f, 0.0f, 43.3f};  // 2 of 5
  float out = 123.0f;
  TEST_ASSERT_FALSE(median_distance_cm(s, 5, &out));
  TEST_ASSERT_EQUAL_FLOAT(123.0f, out);
  const float none[] = {-1.0f, -1.0f, -1.0f};
  TEST_ASSERT_FALSE(median_distance_cm(none, 3, &out));
}

void test_median_exactly_half_valid_is_kept() {
  const float s[] = {-1.0f, 43.5f, -1.0f, 43.3f};  // 2 of 4
  float out = 0;
  TEST_ASSERT_TRUE(median_distance_cm(s, 4, &out));
  TEST_ASSERT_FLOAT_WITHIN(0.001f, 43.4f, out);
}

void test_echo_conversion() {
  TEST_ASSERT_TRUE(echo_us_to_cm(0) < 0);
  TEST_ASSERT_FLOAT_WITHIN(0.05f, 43.5f, echo_us_to_cm(2536));
}

// --------------------------------------------------------------------- seq

void test_seq_increments_without_clock() {
  TEST_ASSERT_EQUAL_UINT32(1, next_seq(0, false, 0));
  TEST_ASSERT_EQUAL_UINT32(1533, next_seq(1532, false, 1765851150));
}

void test_seq_jumps_to_epoch_when_synced() {
  const int64_t epoch = 1797387150;  // 2026-12-16T02:12:30Z
  TEST_ASSERT_EQUAL_UINT32((uint32_t)epoch, next_seq(5, true, epoch));
}

void test_seq_never_goes_down() {
  const int64_t epoch = 1797387150;
  uint32_t seq = next_seq(0, true, epoch);           // epoch
  seq = next_seq(seq, true, epoch);                  // same second -> +1
  TEST_ASSERT_EQUAL_UINT32((uint32_t)epoch + 1, seq);
  seq = next_seq(seq, false, 0);                     // clock lost
  TEST_ASSERT_EQUAL_UINT32((uint32_t)epoch + 2, seq);
  seq = next_seq(seq, true, epoch - 3600);           // clock behind seq
  TEST_ASSERT_EQUAL_UINT32((uint32_t)epoch + 3, seq);
  uint32_t prev = 0;
  for (int i = 0; i < 100; ++i) {
    const uint32_t next = next_seq(prev, i % 3 == 0, epoch + i / 10);
    TEST_ASSERT_TRUE(next > prev);
    prev = next;
  }
}

void test_clock_synced_threshold() {
  TEST_ASSERT_FALSE(clock_synced(0));
  TEST_ASSERT_FALSE(clock_synced(86400));  // 1970, before NTP
  TEST_ASSERT_TRUE(clock_synced(1797387150));
}

// ---------------------------------------------------------------- interval

void test_interval_clamps_server_value() {
  TEST_ASSERT_EQUAL_UINT32(60, next_interval_s(200, true, 86400, 10, 2, 60));
  TEST_ASSERT_EQUAL_UINT32(2, next_interval_s(200, true, 0, 10, 2, 60));
  TEST_ASSERT_EQUAL_UINT32(2, next_interval_s(200, true, 1, 10, 2, 60));
  TEST_ASSERT_EQUAL_UINT32(5, next_interval_s(200, true, 5, 10, 2, 60));
}

void test_interval_failure_keeps_current() {
  TEST_ASSERT_EQUAL_UINT32(10, next_interval_s(-1, false, 0, 10, 2, 60));   // network
  TEST_ASSERT_EQUAL_UINT32(5, next_interval_s(401, true, 2, 5, 2, 60));     // 4xx
  TEST_ASSERT_EQUAL_UINT32(5, next_interval_s(500, false, 0, 5, 2, 60));    // 5xx
  TEST_ASSERT_EQUAL_UINT32(5, next_interval_s(200, false, 0, 5, 2, 60));    // no field
}

// ----------------------------------------------------------------- payload

static void write_sample(const char* name, const char* json) {
  mkdir(TRP_TEST_OUT_DIR, 0755);
  const std::string path = std::string(TRP_TEST_OUT_DIR) + "/" + name;
  FILE* f = fopen(path.c_str(), "w");
  TEST_ASSERT_NOT_NULL_MESSAGE(f, path.c_str());
  fputs(json, f);
  fputc('\n', f);
  fclose(f);
}

void test_iso8601_jakarta() {
  char buf[32];
  TEST_ASSERT_TRUE(format_iso8601(1797387150, 7 * 3600, buf, sizeof(buf)) > 0);
  TEST_ASSERT_EQUAL_STRING("2026-12-16T09:12:30+07:00", buf);
  TEST_ASSERT_TRUE(format_iso8601(1797387150, 0, buf, sizeof(buf)) > 0);
  TEST_ASSERT_EQUAL_STRING("2026-12-16T02:12:30+00:00", buf);
  TEST_ASSERT_EQUAL(0, format_iso8601(1797387150, 0, buf, 10));
}

void test_payload_full() {
  PayloadInput in;
  in.device_id = "TRP-D01";
  in.seq = 1797387150;
  in.time_ok = true;
  in.epoch_s = 1797387150;
  in.has_rssi = true;
  in.rssi = -61;
  in.catch_total = 57;
  in.rain_tips_total = 12;
  in.has_distance = true;
  in.water_distance_cm = 43.5f;
  char buf[512];
  TEST_ASSERT_TRUE(build_payload(in, buf, sizeof(buf)) > 0);
  TEST_ASSERT_EQUAL_STRING(
      "{\"schema\":1,\"device_id\":\"TRP-D01\",\"seq\":1797387150,"
      "\"sent_at\":\"2026-12-16T09:12:30+07:00\",\"time_ok\":true,\"via\":\"wifi\","
      "\"gateway_id\":null,\"rssi\":-61,\"battery_mv\":null,\"readings\":["
      "{\"sensor\":\"ir1\",\"kind\":\"catch_total\",\"value\":57},"
      "{\"sensor\":\"btn1\",\"kind\":\"rain_tips_total\",\"value\":12},"
      "{\"sensor\":\"us1\",\"kind\":\"water_distance_cm\",\"value\":43.5}]}",
      buf);
  write_sample("full.json", buf);
}

void test_payload_without_us1() {
  PayloadInput in;
  in.device_id = "TRP-D01";
  in.seq = 42;
  in.time_ok = true;
  in.epoch_s = 1797387150;
  in.has_rssi = true;
  in.rssi = -200;  // clamped
  in.catch_total = 3;
  in.rain_tips_total = 5;
  in.has_distance = false;
  char buf[512];
  TEST_ASSERT_TRUE(build_payload(in, buf, sizeof(buf)) > 0);
  TEST_ASSERT_NULL(strstr(buf, "us1"));
  TEST_ASSERT_NOT_NULL(strstr(buf, "\"rssi\":-150"));
  write_sample("no_us1.json", buf);
}

void test_payload_clock_not_synced() {
  PayloadInput in;
  in.device_id = "TRP-D01";
  in.seq = 7;
  in.time_ok = false;
  in.has_rssi = false;
  in.catch_total = 0;
  in.rain_tips_total = 0;
  in.has_distance = true;
  in.water_distance_cm = 61.27f;
  char buf[512];
  TEST_ASSERT_TRUE(build_payload(in, buf, sizeof(buf)) > 0);
  TEST_ASSERT_NOT_NULL(strstr(buf, "\"sent_at\":null,\"time_ok\":false"));
  TEST_ASSERT_NOT_NULL(strstr(buf, "\"rssi\":null"));
  TEST_ASSERT_NOT_NULL(strstr(buf, "\"value\":61.3}"));
  write_sample("no_clock.json", buf);
}

void test_payload_buffer_too_small() {
  PayloadInput in;
  in.device_id = "TRP-D01";
  char buf[40];
  TEST_ASSERT_EQUAL(0, build_payload(in, buf, sizeof(buf)));
}

// ------------------------------------------------------------ serial parser

void test_parse_simple_commands() {
  TEST_ASSERT_EQUAL(CommandType::Status, parse_command("status").type);
  TEST_ASSERT_EQUAL(CommandType::Status, parse_command("  status\r\n").type);
  TEST_ASSERT_EQUAL(CommandType::Send, parse_command("send").type);
  TEST_ASSERT_EQUAL(CommandType::Empty, parse_command("\r\n").type);
  TEST_ASSERT_EQUAL(CommandType::Invalid, parse_command("reset").type);
  TEST_ASSERT_EQUAL(CommandType::Invalid, parse_command("status now").type);
}

void test_parse_wifi() {
  Command c = parse_command("wifi HotspotKu rahasia123");
  TEST_ASSERT_EQUAL(CommandType::Wifi, c.type);
  TEST_ASSERT_EQUAL_STRING("HotspotKu", c.arg1.c_str());
  TEST_ASSERT_EQUAL_STRING("rahasia123", c.arg2.c_str());
  c = parse_command("wifi Wokwi-GUEST");  // open network
  TEST_ASSERT_EQUAL(CommandType::Wifi, c.type);
  TEST_ASSERT_EQUAL_STRING("", c.arg2.c_str());
  c = parse_command("wifi Net kata sandi panjang");  // password with spaces
  TEST_ASSERT_EQUAL_STRING("kata sandi panjang", c.arg2.c_str());
  TEST_ASSERT_EQUAL(CommandType::Invalid, parse_command("wifi").type);
  TEST_ASSERT_EQUAL(CommandType::Invalid, parse_command("wifi Net pendek").type);
}

void test_parse_url() {
  Command c = parse_command("url http://192.0.2.10/");
  TEST_ASSERT_EQUAL(CommandType::Url, c.type);
  TEST_ASSERT_EQUAL_STRING("http://192.0.2.10", c.arg1.c_str());
  c = parse_command("url https://tarupala.example//");
  TEST_ASSERT_EQUAL_STRING("https://tarupala.example", c.arg1.c_str());
  TEST_ASSERT_EQUAL(CommandType::Invalid, parse_command("url 192.0.2.10").type);
  TEST_ASSERT_EQUAL(CommandType::Invalid, parse_command("url ftp://x").type);
  TEST_ASSERT_EQUAL(CommandType::Invalid, parse_command("url http://").type);
  TEST_ASSERT_EQUAL(CommandType::Invalid, parse_command("url").type);
}

void test_parse_id() {
  Command c = parse_command("id TRP-D01");
  TEST_ASSERT_EQUAL(CommandType::Id, c.type);
  TEST_ASSERT_EQUAL_STRING("TRP-D01", c.arg1.c_str());
  TEST_ASSERT_EQUAL(CommandType::Invalid, parse_command("id TRP-SIM-02").type);
  TEST_ASSERT_EQUAL(CommandType::Invalid, parse_command("id trp-d01").type);
  TEST_ASSERT_EQUAL(CommandType::Invalid, parse_command("id TRP-1").type);
  TEST_ASSERT_EQUAL(CommandType::Invalid, parse_command("id D01").type);
}

void test_parse_key() {
  Command c = parse_command("key trp-demo-key-d01");
  TEST_ASSERT_EQUAL(CommandType::Key, c.type);
  TEST_ASSERT_EQUAL_STRING("trp-demo-key-d01", c.arg1.c_str());
  TEST_ASSERT_EQUAL(CommandType::Invalid, parse_command("key").type);
  TEST_ASSERT_EQUAL(CommandType::Invalid, parse_command("key a b").type);
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_ir_two_edges_within_lock_count_once);
  RUN_TEST(test_ir_two_edges_past_lock_count_twice);
  RUN_TEST(test_ir_exactly_lock_counts);
  RUN_TEST(test_button_lock_50ms);
  RUN_TEST(test_button_release_bounce_ignored);
  RUN_TEST(test_counter_starts_from_nvs_and_survives_millis_wrap);
  RUN_TEST(test_median_odd);
  RUN_TEST(test_median_even_rounds_to_tenth);
  RUN_TEST(test_median_drops_failed_samples);
  RUN_TEST(test_median_skips_when_less_than_half_valid);
  RUN_TEST(test_median_exactly_half_valid_is_kept);
  RUN_TEST(test_echo_conversion);
  RUN_TEST(test_seq_increments_without_clock);
  RUN_TEST(test_seq_jumps_to_epoch_when_synced);
  RUN_TEST(test_seq_never_goes_down);
  RUN_TEST(test_clock_synced_threshold);
  RUN_TEST(test_interval_clamps_server_value);
  RUN_TEST(test_interval_failure_keeps_current);
  RUN_TEST(test_iso8601_jakarta);
  RUN_TEST(test_payload_full);
  RUN_TEST(test_payload_without_us1);
  RUN_TEST(test_payload_clock_not_synced);
  RUN_TEST(test_payload_buffer_too_small);
  RUN_TEST(test_parse_simple_commands);
  RUN_TEST(test_parse_wifi);
  RUN_TEST(test_parse_url);
  RUN_TEST(test_parse_id);
  RUN_TEST(test_parse_key);
  return UNITY_END();
}
