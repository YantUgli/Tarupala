// Tarupala firmware, Skema Satu Papan (TRP-D01).
// Arduino glue only: ISR, NVS (Preferences), Wi-Fi, NTP, HTTP and Serial.
// All decisions (lockout, median, seq, payload, interval, command parsing)
// live in lib/tarupala_core and are covered by `pio test -e native`.
#include <Arduino.h>
#include <ArduinoJson.h>
#include <HTTPClient.h>
#include <Preferences.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <time.h>

#include "board_pins.h"
#include "tarupala_core.h"

#ifndef TRP_DEFAULT_DEVICE_ID
#define TRP_DEFAULT_DEVICE_ID "TRP-D01"
#endif
#ifndef TRP_DEFAULT_DEVICE_KEY
#define TRP_DEFAULT_DEVICE_KEY "trp-demo-key-d01"
#endif

static_assert(TRP_US_SAMPLES >= 1 && TRP_US_SAMPLES <= 32, "TRP_US_SAMPLES must be 1..32");
static_assert(TRP_MIN_INTERVAL_S >= 1 && TRP_MIN_INTERVAL_S <= TRP_MAX_INTERVAL_S,
              "interval bounds");

namespace {

constexpr char kFwVersion[] = "0.1.0";
constexpr char kNvsNamespace[] = "tarupala";
constexpr char kTz[] = "WIB-7";  // Asia/Jakarta, POSIX form (no DST)
constexpr int32_t kUtcOffsetS = 7 * 3600;
constexpr uint32_t kHttpTimeoutMs = 5000;
constexpr int kNoHttpYet = 0;

// NVS keys, exactly as docs/01 §6.
constexpr char kKeySeq[] = "seq";
constexpr char kKeyCatch[] = "catch_total";
constexpr char kKeyRain[] = "rain_total";
constexpr char kKeySsid[] = "wifi_ssid";
constexpr char kKeyPass[] = "wifi_pass";
constexpr char kKeyUrl[] = "server_url";
constexpr char kKeyId[] = "device_id";
constexpr char kKeyKey[] = "device_key";

Preferences prefs;

// Shared with the ISRs: only touched inside counter_mux.
trp::EdgeCounter ir_counter(TRP_IR_LOCK_MS);
trp::EdgeCounter btn_counter(TRP_BTN_LOCK_MS);
portMUX_TYPE counter_mux = portMUX_INITIALIZER_UNLOCKED;

struct Config {
  String ssid, pass, url, id, key;
} cfg;

uint32_t seq_nvs = 0;
uint32_t saved_catch = 0;
uint32_t saved_rain = 0;
uint32_t interval_s = TRP_FIRST_INTERVAL_S;
uint32_t next_send_ms = 0;
int last_http = kNoHttpYet;
bool send_requested = false;
bool wifi_was_connected = false;
String line_buf;

// ------------------------------------------------------------------ ISRs

void IRAM_ATTR on_ir_edge() {
  const bool active = digitalRead(pins::kIr) == LOW;
  portENTER_CRITICAL_ISR(&counter_mux);
  ir_counter.onEdge(millis(), active);
  portEXIT_CRITICAL_ISR(&counter_mux);
}

void IRAM_ATTR on_btn_edge() {
  const bool active = digitalRead(pins::kRainBtn) == LOW;
  portENTER_CRITICAL_ISR(&counter_mux);
  btn_counter.onEdge(millis(), active);
  portEXIT_CRITICAL_ISR(&counter_mux);
}

void read_counters(uint32_t* catch_total, uint32_t* rain_total) {
  portENTER_CRITICAL(&counter_mux);
  *catch_total = ir_counter.total();
  *rain_total = btn_counter.total();
  portEXIT_CRITICAL(&counter_mux);
}

// ------------------------------------------------------------------- NVS

void load_config() {
  prefs.begin(kNvsNamespace, false);
  // First flash: identity from build flags. Wi-Fi and server stay empty and
  // are filled over Serial (no passwords or laptop IPs in the repo).
  if (!prefs.isKey(kKeyId)) prefs.putString(kKeyId, TRP_DEFAULT_DEVICE_ID);
  if (!prefs.isKey(kKeyKey)) prefs.putString(kKeyKey, TRP_DEFAULT_DEVICE_KEY);
  cfg.id = prefs.getString(kKeyId, TRP_DEFAULT_DEVICE_ID);
  cfg.key = prefs.getString(kKeyKey, TRP_DEFAULT_DEVICE_KEY);
  cfg.ssid = prefs.isKey(kKeySsid) ? prefs.getString(kKeySsid, "") : String();
  cfg.pass = prefs.isKey(kKeyPass) ? prefs.getString(kKeyPass, "") : String();
  cfg.url = prefs.isKey(kKeyUrl) ? prefs.getString(kKeyUrl, "") : String();
  seq_nvs = prefs.getUInt(kKeySeq, 0);
  saved_catch = prefs.getUInt(kKeyCatch, 0);
  saved_rain = prefs.getUInt(kKeyRain, 0);
}

// Called from loop() only: NVS is never written inside an ISR.
void persist_counters(uint32_t catch_total, uint32_t rain_total) {
  if (catch_total != saved_catch && prefs.putUInt(kKeyCatch, catch_total) > 0) {
    saved_catch = catch_total;
  }
  if (rain_total != saved_rain && prefs.putUInt(kKeyRain, rain_total) > 0) {
    saved_rain = rain_total;
  }
}

// ----------------------------------------------------------- Wi-Fi / NTP

void wifi_connect() {
  WiFi.disconnect(false, true);
  wifi_was_connected = false;
  if (cfg.ssid.isEmpty()) {
    Serial.println("WIFI belum diisi. Ketik: wifi <ssid> <password>");
    return;
  }
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(cfg.ssid.c_str(), cfg.pass.isEmpty() ? nullptr : cfg.pass.c_str());
  Serial.printf("WIFI menyambung ke %s ...\n", cfg.ssid.c_str());
}

void wifi_watch() {
  const bool connected = WiFi.status() == WL_CONNECTED;
  if (connected && !wifi_was_connected) {
    Serial.printf("WIFI tersambung, IP %s, RSSI %d dBm\n", WiFi.localIP().toString().c_str(),
                  WiFi.RSSI());
    configTzTime(kTz, "pool.ntp.org", "time.google.com");  // (re)start SNTP
  } else if (!connected && wifi_was_connected) {
    Serial.println("WIFI terputus, mencoba lagi otomatis");
  }
  wifi_was_connected = connected;
}

bool clock_ok(time_t* now) {
  *now = time(nullptr);
  return trp::clock_synced((int64_t)*now);
}

// ------------------------------------------------------------ ultrasonic

bool measure_distance(float* out_cm) {
  float samples[TRP_US_SAMPLES];
  for (int i = 0; i < TRP_US_SAMPLES; ++i) {
    digitalWrite(pins::kUsTrig, LOW);
    delayMicroseconds(4);
    digitalWrite(pins::kUsTrig, HIGH);
    delayMicroseconds(TRP_US_TRIG_US);
    digitalWrite(pins::kUsTrig, LOW);
    const uint32_t echo_us = pulseIn(pins::kUsEcho, HIGH, TRP_US_TIMEOUT_US);
    samples[i] = trp::echo_us_to_cm(echo_us);
    if (i + 1 < TRP_US_SAMPLES) delay(TRP_US_GAP_MS);
  }
  return trp::median_distance_cm(samples, TRP_US_SAMPLES, out_cm);
}

// ------------------------------------------------------------------ send

void schedule_next() { next_send_ms = millis() + interval_s * 1000UL; }

int post_payload(const char* body, size_t len, bool* has_next, int64_t* next_s) {
  const String endpoint = cfg.url + "/api/v1/ingest";
  HTTPClient http;
  WiFiClient plain;
  WiFiClientSecure secure;
  bool begun;
  if (cfg.url.startsWith("https://")) {
    secure.setInsecure();  // pilot only, see README "Batasan"
    begun = http.begin(secure, endpoint);
  } else {
    begun = http.begin(plain, endpoint);
  }
  if (!begun) return HTTPC_ERROR_CONNECTION_REFUSED;
  http.setConnectTimeout(kHttpTimeoutMs);
  http.setTimeout(kHttpTimeoutMs);
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-Device-Key", cfg.key);
  const int code = http.POST((uint8_t*)body, len);
  if (code == 200) {
    JsonDocument resp;
    if (!deserializeJson(resp, http.getString()) && resp["next_interval_s"].is<long long>()) {
      *has_next = true;
      *next_s = resp["next_interval_s"].as<long long>();
    }
  }
  http.end();
  return code;
}

void send_once() {
  float distance = 0.0f;
  const bool has_distance = measure_distance(&distance);

  uint32_t catch_total, rain_total;
  read_counters(&catch_total, &rain_total);
  // Counters reach NVS before any server sees them, so a restart never
  // reports a lower total than one already sent (server would treat it as a
  // reset).
  persist_counters(catch_total, rain_total);

  time_t now;
  const bool time_ok = clock_ok(&now);
  const bool connected = WiFi.status() == WL_CONNECTED;
  const bool can_send = connected && !cfg.url.isEmpty();
  const uint32_t seq = trp::next_seq(seq_nvs, time_ok, (int64_t)now);

  if (can_send) {
    // seq is stored before sending: after a power loss no number is reused.
    if (prefs.putUInt(kKeySeq, seq) == 0) {
      Serial.println("GALAT menyimpan seq ke NVS; kiriman dibatalkan");
      schedule_next();
      return;
    }
    seq_nvs = seq;
  }

  trp::PayloadInput in;
  in.device_id = cfg.id.c_str();
  in.seq = seq;
  in.time_ok = time_ok;
  in.epoch_s = (int64_t)now;
  in.utc_offset_s = kUtcOffsetS;
  in.has_rssi = connected;
  in.rssi = connected ? WiFi.RSSI() : 0;
  in.catch_total = catch_total;
  in.rain_tips_total = rain_total;
  in.has_distance = has_distance;
  in.water_distance_cm = distance;

  char body[512];
  const size_t len = trp::build_payload(in, body, sizeof(body));
  if (len == 0) {
    Serial.println("GALAT menyusun payload");
    schedule_next();
    return;
  }
  Serial.print("PAYLOAD ");
  Serial.println(body);

  if (!can_send) {
    Serial.printf("HTTP - next=%u (belum dikirim: %s)\n", (unsigned)interval_s,
                  cfg.url.isEmpty() ? "url kosong" : "Wi-Fi belum tersambung");
    schedule_next();
    return;
  }

  bool has_next = false;
  int64_t next_s = 0;
  const int code = post_payload(body, len, &has_next, &next_s);
  last_http = code;
  interval_s = trp::next_interval_s(code, has_next, next_s, interval_s, TRP_MIN_INTERVAL_S,
                                    TRP_MAX_INTERVAL_S);
  if (code < 0) {
    Serial.printf("HTTP %d next=%u (%s)\n", code, (unsigned)interval_s,
                  HTTPClient::errorToString(code).c_str());
  } else {
    Serial.printf("HTTP %d next=%u\n", code, (unsigned)interval_s);
  }
  schedule_next();
}

// ---------------------------------------------------------------- Serial

void print_status() {
  uint32_t catch_total, rain_total;
  read_counters(&catch_total, &rain_total);
  time_t now;
  const bool synced = clock_ok(&now);
  const bool connected = WiFi.status() == WL_CONNECTED;
  Serial.println("STATUS");
  Serial.printf("  firmware      %s\n", kFwVersion);
  Serial.printf("  wifi          %s (ssid: %s)\n", connected ? "tersambung" : "tidak tersambung",
                cfg.ssid.isEmpty() ? "(kosong)" : cfg.ssid.c_str());
  Serial.printf("  ip            %s\n", connected ? WiFi.localIP().toString().c_str() : "-");
  if (connected) Serial.printf("  rssi          %d dBm\n", WiFi.RSSI());
  Serial.printf("  server_url    %s\n", cfg.url.isEmpty() ? "(kosong)" : cfg.url.c_str());
  Serial.printf("  device_id     %s\n", cfg.id.c_str());
  Serial.printf("  device_key    %s\n", cfg.key.isEmpty() ? "(kosong)" : "****");
  if (last_http == kNoHttpYet) {
    Serial.println("  http terakhir -");
  } else {
    Serial.printf("  http terakhir %d\n", last_http);
  }
  Serial.printf("  next_interval_s %u (kirim berikutnya ~%ld s lagi)\n", (unsigned)interval_s,
                (long)((int32_t)(next_send_ms - millis()) / 1000));
  Serial.printf("  catch_total   %u\n", (unsigned)catch_total);
  Serial.printf("  rain_total    %u\n", (unsigned)rain_total);
  Serial.printf("  seq           %u\n", (unsigned)seq_nvs);
  if (synced) {
    char ts[32];
    trp::format_iso8601((int64_t)now, kUtcOffsetS, ts, sizeof(ts));
    Serial.printf("  jam           sinkron (%s)\n", ts);
  } else {
    Serial.println("  jam           belum sinkron");
  }
}

void handle_line(const String& raw) {
  const trp::Command cmd = trp::parse_command(std::string(raw.c_str()));
  switch (cmd.type) {
    case trp::CommandType::Empty:
      return;
    case trp::CommandType::Invalid:
      Serial.printf("GALAT %s\n", cmd.error.c_str());
      return;
    case trp::CommandType::Status:
      print_status();
      return;
    case trp::CommandType::Send:
      Serial.println("OK kirim sekarang");
      send_requested = true;
      return;
    case trp::CommandType::Wifi:
      prefs.putString(kKeySsid, cmd.arg1.c_str());
      prefs.putString(kKeyPass, cmd.arg2.c_str());
      cfg.ssid = cmd.arg1.c_str();
      cfg.pass = cmd.arg2.c_str();
      Serial.printf("OK wifi disimpan (ssid: %s)\n", cfg.ssid.c_str());  // password never echoed
      wifi_connect();
      return;
    case trp::CommandType::Url:
      prefs.putString(kKeyUrl, cmd.arg1.c_str());
      cfg.url = cmd.arg1.c_str();
      Serial.printf("OK server_url = %s\n", cfg.url.c_str());
      return;
    case trp::CommandType::Id:
      prefs.putString(kKeyId, cmd.arg1.c_str());
      cfg.id = cmd.arg1.c_str();
      Serial.printf("OK device_id = %s\n", cfg.id.c_str());
      return;
    case trp::CommandType::Key:
      prefs.putString(kKeyKey, cmd.arg1.c_str());
      cfg.key = cmd.arg1.c_str();
      Serial.println("OK device_key disimpan (****)");
      return;
  }
}

void serial_poll() {
  while (Serial.available() > 0) {
    const char c = (char)Serial.read();
    if (c == '\n' || c == '\r') {
      if (!line_buf.isEmpty()) handle_line(line_buf);
      line_buf = "";
    } else if (line_buf.length() < 200) {
      line_buf += c;
    }
  }
}

}  // namespace

void setup() {
  Serial.begin(115200);
  delay(200);

  load_config();
  ir_counter.setTotal(saved_catch);
  btn_counter.setTotal(saved_rain);

  pinMode(pins::kIr, INPUT_PULLUP);
  pinMode(pins::kRainBtn, INPUT_PULLUP);  // GPIO0: input only, never OUTPUT
  pinMode(pins::kUsTrig, OUTPUT);
  digitalWrite(pins::kUsTrig, LOW);
  // Pull-down keeps an unconnected ECHO from reading noise as a distance
  // (README "Uji tanpa resistor"). With the 08 §4c divider fitted the line
  // still reads HIGH.
  pinMode(pins::kUsEcho, INPUT_PULLDOWN);
  attachInterrupt(digitalPinToInterrupt(pins::kIr), on_ir_edge, CHANGE);
  attachInterrupt(digitalPinToInterrupt(pins::kRainBtn), on_btn_edge, CHANGE);

  Serial.println();
  Serial.printf("Tarupala firmware %s, device_id %s, seq %u, catch_total %u, rain_total %u\n",
                kFwVersion, cfg.id.c_str(), (unsigned)seq_nvs, (unsigned)saved_catch,
                (unsigned)saved_rain);
  Serial.println("Perintah: status | wifi <ssid> <password> | url <http://...> | id <TRP-...> | "
                 "key <kunci> | send");
  if (cfg.url.isEmpty()) Serial.println("URL belum diisi. Ketik: url http://<IP laptop>");

  setenv("TZ", kTz, 1);
  tzset();
  wifi_connect();
  next_send_ms = millis() + TRP_FIRST_INTERVAL_S * 1000UL;
}

void loop() {
  serial_poll();
  wifi_watch();

  uint32_t catch_total, rain_total;
  read_counters(&catch_total, &rain_total);
  persist_counters(catch_total, rain_total);

  if (send_requested || (int32_t)(millis() - next_send_ms) >= 0) {
    send_requested = false;
    send_once();
  }
  delay(10);
}
